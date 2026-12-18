from __future__ import annotations

import random
import threading
import time
from collections import deque
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Callable, Iterator, TypeVar

T = TypeVar("T")


class FatalAPIError(RuntimeError):
    """Lỗi không thể thử lại (401/403/project bị khóa/vượt ngân sách/circuit breaker mở)."""


@dataclass(frozen=True)
class RateLimitConfig:
    """Cấu hình kiểm soát lưu lượng toàn cục (process-wide) cho Vertex AI.

    Mọi luồng (Embedding, Generation, Judge) dùng chung một limiter duy nhất để:
    - Tránh bắn burst request song song từ nhiều luồng cùng lúc.
    - Giới hạn cứng tốc độ RPM và số request đồng thời đang bay (in-flight).
    - Tự động hạ nhiệt (cooldown) toàn cục khi gặp 429 và ngắt mạch ngay (fail-fast) khi gặp 403/401.
    """

    max_rpm: float = 15.0
    max_concurrency: int = 2
    min_interval_seconds: float = 2.5
    jitter_min_seconds: float = 0.3
    jitter_max_seconds: float = 1.0
    cooldown_429_base_seconds: float = 30.0
    cooldown_429_max_seconds: float = 300.0
    max_consecutive_429: int = 5
    max_total_calls: int | None = None

    def __post_init__(self) -> None:
        if self.max_rpm <= 0:
            raise ValueError("max_rpm phải > 0")
        if self.max_concurrency < 1:
            raise ValueError("max_concurrency phải >= 1")
        if self.min_interval_seconds < 0:
            raise ValueError("min_interval_seconds phải >= 0")
        if self.jitter_min_seconds < 0 or self.jitter_max_seconds < self.jitter_min_seconds:
            raise ValueError("Khoảng jitter không hợp lệ")
        if self.max_total_calls is not None and self.max_total_calls < 1:
            raise ValueError("max_total_calls phải >= 1 hoặc None")


_FATAL_MARKERS: tuple[str, ...] = (
    "403",
    "401",
    "permission_denied",
    "permission denied",
    "unauthenticated",
    "api_key_invalid",
    "api key not valid",
    "consumer_suspended",
    "account_suspended",
    "project_suspended",
    "suspended",
    "billing_disabled",
    "billing account",
    "service_disabled",
    "access_not_configured",
    "tos violation",
    "terms of service",
)

_RATE_LIMIT_MARKERS: tuple[str, ...] = (
    "429",
    "resource_exhausted",
    "resource exhausted",
    "too many requests",
    "rate limit",
    "quota exceeded",
    "quota_exceeded",
)

_TRANSIENT_MARKERS: tuple[str, ...] = (
    "500",
    "502",
    "503",
    "504",
    "unavailable",
    "deadline_exceeded",
    "timeout",
    "timed out",
    "connection reset",
    "connection aborted",
    "remoteprotocolerror",
    "readerror",
    "connecterror",
    "internal",
    "overloaded",
)

_CLIENT_ERROR_MARKERS: tuple[str, ...] = (
    "400",
    "invalid_argument",
    "invalid argument",
    "bad request",
)


def classify_vertex_error(exc: Exception) -> str:
    """Phân loại lỗi API thành: ``fatal``, ``rate_limit``, ``transient``, ``client_error``."""
    if isinstance(exc, FatalAPIError):
        return "fatal"

    code = getattr(exc, "code", None) or getattr(exc, "status_code", None)
    if code in (401, 403):
        return "fatal"
    if code == 429:
        return "rate_limit"
    if code in (500, 502, 503, 504):
        return "transient"
    if code == 400:
        return "client_error"

    msg = f"{type(exc).__name__}: {exc}".lower()
    if any(m in msg for m in _FATAL_MARKERS):
        return "fatal"
    if any(m in msg for m in _RATE_LIMIT_MARKERS):
        return "rate_limit"
    if any(m in msg for m in _TRANSIENT_MARKERS):
        return "transient"
    if any(m in msg for m in _CLIENT_ERROR_MARKERS):
        return "client_error"
    return "transient"


class VertexRateLimiter:
    """Bộ điều tiết RPM + giới hạn concurrency + adaptive cooldown + circuit breaker an toàn đa luồng."""

    def __init__(
        self,
        config: RateLimitConfig | None = None,
        log_fn: Callable[[str], None] | None = None,
    ) -> None:
        self.config = config or RateLimitConfig()
        self._log_fn = log_fn

        self._sem = threading.BoundedSemaphore(self.config.max_concurrency)
        self._pacing_lock = threading.Lock()
        self._state_lock = threading.Lock()
        self._stop_event = threading.Event()

        self._call_timestamps: deque[float] = deque()
        self._last_dispatch_ts: float = 0.0
        self._cooldown_until: float = 0.0

        self._circuit_open: bool = False
        self._circuit_reason: str = ""
        self._consecutive_429: int = 0

        self._total_calls: int = 0
        self._calls_by_kind: dict[str, int] = {"embed": 0, "generate": 0, "judge": 0, "other": 0}
        self._rate_limit_hits: int = 0
        self._kind_local = threading.local()

    def _emit_log(self, msg: str) -> None:
        if self._log_fn is not None:
            self._log_fn(msg)

    def is_stopped(self) -> bool:
        with self._state_lock:
            return self._circuit_open or self._stop_event.is_set()

    def trip_circuit(self, reason: str) -> None:
        """Mở circuit breaker ngay lập tức để ngăn mọi luồng gửi thêm request tới GCP."""
        should_log = False
        with self._state_lock:
            if not self._circuit_open:
                self._circuit_open = True
                self._circuit_reason = reason
                self._stop_event.set()
                should_log = True
        if should_log:
            self._emit_log(f"  [CIRCUIT BREAKER OPEN] Dừng toàn bộ Vertex AI calls: {reason}")

    def stop(self, reason: str = "Đã nhận yêu cầu dừng (Ctrl+C / shutdown).") -> None:
        """Yêu cầu dừng mềm toàn bộ worker đang chờ gửi request."""
        self.trip_circuit(reason)

    def _check_circuit_and_budget(self, reserve: bool = False) -> None:
        with self._state_lock:
            if self._circuit_open or self._stop_event.is_set():
                raise FatalAPIError(
                    f"Vertex AI limiter đã dừng: {self._circuit_reason or 'stopped'}"
                )
            if self.config.max_total_calls is not None and self._total_calls >= self.config.max_total_calls:
                self._circuit_open = True
                self._circuit_reason = (
                    f"Đã chạm ngưỡng ngân sách --max-vertex-calls={self.config.max_total_calls}."
                )
                self._stop_event.set()
                raise FatalAPIError(self._circuit_reason)
            if reserve:
                self._total_calls += 1

    def _sleep_interruptible(self, seconds: float) -> None:
        """Ngủ có thể đánh thức ngay nếu circuit breaker mở hoặc người dùng nhấn Ctrl+C."""
        if seconds <= 0:
            return
        if self._stop_event.wait(timeout=seconds):
            self._check_circuit_and_budget(reserve=False)

    def _wait_for_pacing_slot(self, kind: str) -> None:
        """Giữ kỷ luật sliding-window RPM + min_interval + jitter + global cooldown."""
        cfg = self.config
        window_sec = 60.0

        with self._pacing_lock:
            while True:
                self._check_circuit_and_budget(reserve=False)
                now = time.monotonic()

                # 1. Tôn trọng thời gian hạ nhiệt toàn cục sau lỗi 429
                with self._state_lock:
                    cooldown_wait = max(0.0, self._cooldown_until - now)

                # 2. Xóa timestamp cũ hơn 60 giây khỏi sliding window
                while self._call_timestamps and (now - self._call_timestamps[0]) >= window_sec:
                    self._call_timestamps.popleft()

                rpm_wait = 0.0
                max_in_window = max(1, int(cfg.max_rpm))
                if len(self._call_timestamps) >= max_in_window:
                    rpm_wait = max(0.0, window_sec - (now - self._call_timestamps[0])) + 0.05

                # 3. Đảm bảo khoảng cách tối thiểu + jitter giữa 2 lần bắn request
                interval_wait = 0.0
                if self._last_dispatch_ts > 0.0 and cfg.min_interval_seconds > 0.0:
                    target_gap = cfg.min_interval_seconds + random.uniform(
                        cfg.jitter_min_seconds, cfg.jitter_max_seconds
                    )
                    interval_wait = max(0.0, target_gap - (now - self._last_dispatch_ts))

                wait_s = max(cooldown_wait, rpm_wait, interval_wait)
                if wait_s <= 0.0:
                    # Dự trữ 1 slot hợp lệ và ghi nhận thống kê
                    self._check_circuit_and_budget(reserve=True)
                    dispatch_ts = time.monotonic()
                    self._call_timestamps.append(dispatch_ts)
                    self._last_dispatch_ts = dispatch_ts
                    bucket = kind if kind in self._calls_by_kind else "other"
                    with self._state_lock:
                        self._calls_by_kind[bucket] += 1
                    return

                self._sleep_interruptible(wait_s)

    def record_success(self) -> None:
        with self._state_lock:
            self._consecutive_429 = 0

    def record_rate_limit(self, label: str = "") -> float:
        """Ghi nhận lỗi 429, kích hoạt cooldown toàn cục và mở circuit breaker nếu lặp quá ngưỡng."""
        cfg = self.config
        with self._state_lock:
            self._rate_limit_hits += 1
            self._consecutive_429 += 1
            consec = self._consecutive_429

            if consec >= cfg.max_consecutive_429:
                reason = (
                    f"Gặp lỗi 429/RESOURCE_EXHAUSTED {consec} lần liên tiếp "
                    f"({label or 'vertex'}) — tự ngắt để bảo vệ GCP project."
                )
                self._circuit_open = True
                self._circuit_reason = reason
                self._stop_event.set()
                raise FatalAPIError(reason)

            cooldown = min(
                cfg.cooldown_429_max_seconds,
                cfg.cooldown_429_base_seconds * (2 ** (consec - 1)),
            ) + random.uniform(1.0, 5.0)
            self._cooldown_until = max(self._cooldown_until, time.monotonic() + cooldown)

        self._emit_log(
            f"  [Vertex 429 Cooldown #{consec}] {label}: tạm dừng toàn cục {cooldown:.1f}s "
            f"để tránh spam GCP."
        )
        return cooldown

    @contextmanager
    def acquire(self, kind: str = "generate") -> Iterator[None]:
        """Context manager giữ giới hạn concurrency + pacing cho 1 cuộc gọi Vertex AI."""
        effective_kind = getattr(self._kind_local, "kind", None) or kind
        self._check_circuit_and_budget(reserve=False)
        self._sem.acquire()
        try:
            self._wait_for_pacing_slot(kind=effective_kind)
            yield
        finally:
            self._sem.release()

    def execute(
        self,
        fn: Callable[[], T],
        kind: str = "generate",
        max_retries: int = 3,
        base_delay: float = 3.0,
        label: str = "",
    ) -> T:
        """Thực thi 1 cuộc gọi Vertex AI kèm kiểm soát phân loại lỗi, cooldown 429 và fail-fast 403."""
        last_exc: Exception | None = None
        attempts = max(1, max_retries + 1)
        prev_kind = getattr(self._kind_local, "kind", None)
        self._kind_local.kind = kind
        try:
            for attempt in range(attempts):
                self._check_circuit_and_budget(reserve=False)
                try:
                    result = fn()
                    self.record_success()
                    return result
                except (ValueError, TypeError, KeyError, FileNotFoundError):
                    raise
                except Exception as exc:
                    last_exc = exc
                    err_kind = classify_vertex_error(exc)

                    if err_kind == "fatal":
                        self.trip_circuit(f"{label}: {type(exc).__name__}: {str(exc)[:220]}")
                        raise FatalAPIError(str(exc)) from exc

                    if err_kind == "client_error":
                        raise

                    if attempt + 1 >= attempts:
                        break

                    if err_kind == "rate_limit":
                        cooldown = self.record_rate_limit(label=label)
                        self._sleep_interruptible(cooldown)
                    else:
                        wait_s = base_delay * (2**attempt) + random.uniform(0.5, 2.0)
                        self._emit_log(
                            f"  [Vertex Retry {attempt + 1}/{max_retries}] {label}: "
                            f"{type(exc).__name__}: {str(exc)[:140]} (chờ {wait_s:.1f}s)"
                        )
                        self._sleep_interruptible(wait_s)

            assert last_exc is not None
            raise last_exc
        finally:
            self._kind_local.kind = prev_kind

    def stats(self) -> dict[str, object]:
        """Trả về thống kê lưu lượng hiện tại của Vertex AI limiter."""
        now = time.monotonic()
        with self._pacing_lock:
            while self._call_timestamps and (now - self._call_timestamps[0]) >= 60.0:
                self._call_timestamps.popleft()
            recent_rpm = len(self._call_timestamps)
        with self._state_lock:
            return {
                "total_calls": self._total_calls,
                "calls_by_kind": dict(self._calls_by_kind),
                "calls_last_60s": recent_rpm,
                "rate_limit_hits": self._rate_limit_hits,
                "circuit_open": self._circuit_open,
                "circuit_reason": self._circuit_reason,
                "max_rpm": self.config.max_rpm,
                "max_concurrency": self.config.max_concurrency,
                "min_interval_seconds": self.config.min_interval_seconds,
            }


_GLOBAL_LIMITER_LOCK = threading.Lock()
_GLOBAL_VERTEX_LIMITER: VertexRateLimiter | None = None


def configure_global_vertex_limiter(
    config: RateLimitConfig | None,
    log_fn: Callable[[str], None] | None = None,
) -> VertexRateLimiter | None:
    """Cài đặt (hoặc tắt nếu ``config=None``) limiter toàn cục cho mọi ``VertexAIClient``."""
    global _GLOBAL_VERTEX_LIMITER
    with _GLOBAL_LIMITER_LOCK:
        _GLOBAL_VERTEX_LIMITER = (
            VertexRateLimiter(config=config, log_fn=log_fn) if config is not None else None
        )
        return _GLOBAL_VERTEX_LIMITER


def get_global_vertex_limiter() -> VertexRateLimiter | None:
    """Lấy instance ``VertexRateLimiter`` toàn cục hiện tại (hoặc ``None`` nếu chưa bật)."""
    with _GLOBAL_LIMITER_LOCK:
        return _GLOBAL_VERTEX_LIMITER
