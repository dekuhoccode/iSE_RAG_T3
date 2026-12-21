from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from google import genai
from google.genai import types

from .rate_limiter import VertexRateLimiter, get_global_vertex_limiter
from .vertex_client import (
    VALID_ROLES,
    _load_env,
    _missing_key_message,
    _resolve_ai_studio_api_key,
)

TERMINAL_JOB_STATES: frozenset[str] = frozenset(
    {
        "JOB_STATE_SUCCEEDED",
        "JOB_STATE_FAILED",
        "JOB_STATE_CANCELLED",
        "JOB_STATE_EXPIRED",
        "JOB_STATE_PARTIALLY_SUCCEEDED",
    }
)

SUCCESS_JOB_STATES: frozenset[str] = frozenset(
    {
        "JOB_STATE_SUCCEEDED",
        "JOB_STATE_PARTIALLY_SUCCEEDED",
    }
)


@dataclass(frozen=True)
class BatchRequestItem:
    """Một yêu cầu sinh văn bản đơn lẻ trong file JSONL gửi Batch API."""

    key: str
    prompt: str
    temperature: float | None = None
    max_output_tokens: int | None = None


@dataclass(frozen=True)
class BatchItemResult:
    """Kết quả giải mã cho một dòng trả về từ Batch API."""

    key: str
    text: str
    ok: bool
    error: str = ""
    finish_reason: str = ""


def _state_name(state: Any) -> str:
    if state is None:
        return "JOB_STATE_UNSPECIFIED"
    return str(getattr(state, "name", state))


def build_batch_jsonl_line(
    item: BatchRequestItem,
    backend: str,
) -> dict[str, Any]:
    """Tạo 1 đối tượng JSON chuẩn schema cho dòng JSONL của ``vertex_gcs`` hoặc ``gemini_api``."""
    request_payload: dict[str, Any] = {
        "contents": [
            {
                "role": "user",
                "parts": [{"text": item.prompt}],
            }
        ]
    }
    gen_cfg: dict[str, Any] = {}
    if item.temperature is not None:
        gen_cfg["temperature"] = float(item.temperature)
    if item.max_output_tokens is not None:
        gen_cfg["maxOutputTokens"] = int(item.max_output_tokens)
    if gen_cfg:
        request_payload["generationConfig"] = gen_cfg

    if backend == "vertex_gcs":
        return {"custom_id": item.key, "request": request_payload}
    if backend == "gemini_api":
        return {"key": item.key, "request": request_payload}
    raise ValueError(f"Batch backend không hợp lệ: '{backend}' (hỗ trợ: vertex_gcs, gemini_api)")


def write_batch_input_jsonl(
    items: list[BatchRequestItem],
    output_path: str | Path,
    backend: str,
) -> Path:
    """Ghi danh sách ``BatchRequestItem`` ra file ``.jsonl`` cục bộ đúng chuẩn backend."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for item in items:
            row = build_batch_jsonl_line(item, backend=backend)
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return path


def _extract_text_from_response_obj(response_obj: dict[str, Any]) -> tuple[str, str]:
    """Trích nội dung văn bản và finishReason từ object ``response`` trong JSONL output."""
    candidates = response_obj.get("candidates") or []
    if not candidates:
        return "", ""
    cand = candidates[0] if isinstance(candidates[0], dict) else {}
    finish_reason = str(cand.get("finishReason") or cand.get("finish_reason") or "")
    content = cand.get("content") or {}
    parts = content.get("parts") or []

    non_thought_texts: list[str] = []
    all_texts: list[str] = []
    for part in parts:
        if not isinstance(part, dict):
            continue
        txt = part.get("text")
        if txt is None:
            continue
        txt_str = str(txt)
        all_texts.append(txt_str)
        if not part.get("thought", False):
            non_thought_texts.append(txt_str)

    chosen = non_thought_texts if non_thought_texts else all_texts
    return "".join(chosen).strip(), finish_reason


def parse_batch_output_jsonl(jsonl_paths: list[Path] | Path) -> dict[str, BatchItemResult]:
    """Đọc và giải mã 1 hoặc nhiều file ``.jsonl`` kết quả trả về từ Batch API.

    Hỗ trợ đồng thời định dạng Vertex AI (``custom_id``) và Gemini Developer API (``key``).
    """
    paths = [jsonl_paths] if isinstance(jsonl_paths, Path) else list(jsonl_paths)
    results: dict[str, BatchItemResult] = {}

    for path in paths:
        if not path.is_file():
            continue
        for raw_line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = raw_line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(obj, dict):
                continue

            item_key = str(obj.get("custom_id") or obj.get("key") or "").strip()
            if not item_key:
                continue

            status_err = obj.get("status") or obj.get("error")
            response_obj = obj.get("response")
            if isinstance(response_obj, dict) and response_obj.get("candidates"):
                text, finish_reason = _extract_text_from_response_obj(response_obj)
                results[item_key] = BatchItemResult(
                    key=item_key,
                    text=text,
                    ok=True,
                    error="",
                    finish_reason=finish_reason,
                )
            else:
                err_msg = (
                    json.dumps(status_err, ensure_ascii=False)
                    if status_err
                    else "Batch row không có response.candidates"
                )
                results[item_key] = BatchItemResult(
                    key=item_key,
                    text="",
                    ok=False,
                    error=err_msg,
                )

    return results


def _split_gcs_uri(uri: str) -> tuple[str, str]:
    clean = uri.strip()
    if not clean.startswith("gs://"):
        raise ValueError(f"GCS URI phải bắt đầu bằng 'gs://', nhận được: '{uri}'")
    rest = clean[5:]
    if "/" not in rest:
        return rest, ""
    bucket_name, prefix = rest.split("/", 1)
    return bucket_name, prefix.strip("/")


def _import_gcs_storage():
    try:
        from google.cloud import storage  # type: ignore[import-not-found]
    except ImportError as exc:
        raise ImportError(
            "Chưa cài thư viện 'google-cloud-storage' để dùng chế độ Vertex AI Batch (vertex_gcs).\n"
            "Hãy chạy: pip install google-cloud-storage"
        ) from exc
    return storage


class GeminiBatchClient:
    """Client thống nhất chạy Batch Inference cho cả Vertex AI (GCS + gcloud ADC) và Gemini Developer API.

    - ``backend="vertex_gcs"`` (khuyến nghị cho phòng lab GCP): xác thực bằng ``gcloud`` CLI ADC
      (hoặc Service Account JSON qua ``GOOGLE_APPLICATION_CREDENTIALS``), upload/download JSONL qua GCS bucket.
    - ``backend="gemini_api"`` (Google AI Studio): xác thực bằng ``GEMINI_API_KEY``, upload/download JSONL
      trực tiếp qua Gemini Files API (không cần GCS hay gcloud).
    """

    def __init__(
        self,
        backend: str = "gemini_api",
        gcs_bucket: str | None = None,
        gcs_prefix: str = "wiki18_batch",
        project: str | None = None,
        location: str | None = None,
        api_key: str | None = None,
        env_path: str = ".env",
        rate_limiter: VertexRateLimiter | None = None,
        timeout_seconds: float = 120.0,
        role: str = "gen",
    ) -> None:
        self.backend = backend.strip().lower()
        if self.backend not in ("vertex_gcs", "gemini_api"):
            raise ValueError("backend phải là 'vertex_gcs' hoặc 'gemini_api'")

        normalized_role = role.strip().lower()
        if normalized_role not in VALID_ROLES:
            raise ValueError(
                f"role không hợp lệ: '{role}'. Chỉ chấp nhận: {sorted(VALID_ROLES)}."
            )
        self.role = normalized_role

        env = _load_env(env_path)
        self._rate_limiter = rate_limiter
        self.gcs_prefix = gcs_prefix.strip("/")

        http_options = types.HttpOptions(timeout=max(1000, int(timeout_seconds * 1000)))

        if self.backend == "vertex_gcs":
            self.project = (
                project
                or os.environ.get("GOOGLE_CLOUD_PROJECT")
                or os.environ.get("PLATFORM_PROJECT")
                or env.get("GOOGLE_CLOUD_PROJECT")
                or env.get("PLATFORM_PROJECT")
                or ""
            ).strip()
            self.location = (
                location
                or os.environ.get("GOOGLE_CLOUD_LOCATION")
                or os.environ.get("VERTEX_LOCATION")
                or env.get("GOOGLE_CLOUD_LOCATION")
                or env.get("VERTEX_LOCATION")
                or "us-central1"
            ).strip()
            raw_bucket = (
                gcs_bucket
                or os.environ.get("GCS_BATCH_BUCKET")
                or env.get("GCS_BATCH_BUCKET")
                or ""
            ).strip()
            if raw_bucket.startswith("gs://"):
                b_name, b_pref = _split_gcs_uri(raw_bucket)
                self.gcs_bucket = b_name
                if b_pref:
                    self.gcs_prefix = f"{b_pref}/{self.gcs_prefix}".strip("/")
            else:
                self.gcs_bucket = raw_bucket

            if not self.project:
                raise ValueError(
                    "Thiếu GCP Project ID cho vertex_gcs. Hãy truyền --project hoặc đặt "
                    "PLATFORM_PROJECT / GOOGLE_CLOUD_PROJECT trong .env."
                )
            if not self.gcs_bucket:
                raise ValueError(
                    "Thiếu GCS bucket cho vertex_gcs. Hãy truyền --gcs-bucket gs://<ten-bucket> "
                    "hoặc đặt GCS_BATCH_BUCKET trong .env."
                )

            self.client = genai.Client(
                vertexai=True,
                project=self.project,
                location=self.location,
                http_options=http_options,
            )
            self._storage_client = None
        else:
            self.project = ""
            self.location = ""
            self.gcs_bucket = ""
            self.api_key = _resolve_ai_studio_api_key(
                self.role, env, explicit_api_key=api_key
            )
            if not self.api_key:
                raise ValueError(_missing_key_message(self.role))
            self.client = genai.Client(
                vertexai=False,
                api_key=self.api_key,
                http_options=http_options,
            )
            self._storage_client = None

    def _get_storage_client(self):
        if self._storage_client is None:
            storage = _import_gcs_storage()
            self._storage_client = storage.Client(project=self.project)
        return self._storage_client

    def _active_limiter(self) -> VertexRateLimiter | None:
        return self._rate_limiter if self._rate_limiter is not None else get_global_vertex_limiter()

    def embed(
        self,
        texts: str | list[str],
        model: str = "gemini-embedding-001",
    ) -> list[list[float]]:
        """Gọi embedding (tự động đi qua limiter nếu có)."""
        from contextlib import nullcontext

        limiter = self._active_limiter()
        ctx = limiter.acquire(kind="embed") if limiter is not None else nullcontext()
        with ctx:
            response = self.client.models.embed_content(model=model, contents=texts)
        return [emb.values for emb in response.embeddings]

    def submit_batch_job(
        self,
        model: str,
        local_input_jsonl: Path,
        job_tag: str,
    ) -> dict[str, str]:
        """Upload file JSONL đầu vào và tạo Batch Job; trả về metadata job để lưu state."""
        safe_tag = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in job_tag)[:60]
        display_name = f"rag-eval-{safe_tag}"

        if self.backend == "vertex_gcs":
            storage_client = self._get_storage_client()
            bucket = storage_client.bucket(self.gcs_bucket)
            blob_in_path = f"{self.gcs_prefix}/{safe_tag}/input.jsonl"
            blob_in = bucket.blob(blob_in_path)
            blob_in.upload_from_filename(str(local_input_jsonl), content_type="application/jsonl")

            input_uri = f"gs://{self.gcs_bucket}/{blob_in_path}"
            output_uri_prefix = f"gs://{self.gcs_bucket}/{self.gcs_prefix}/{safe_tag}/output/"

            job = self.client.batches.create(
                model=model,
                src=input_uri,
                config=types.CreateBatchJobConfig(
                    display_name=display_name,
                    dest=output_uri_prefix,
                ),
            )
            return {
                "job_name": str(job.name),
                "display_name": display_name,
                "state": _state_name(job.state),
                "input_uri": input_uri,
                "output_uri_prefix": output_uri_prefix,
                "backend": self.backend,
                "model": model,
            }

        # backend == "gemini_api"
        uploaded = self.client.files.upload(
            file=str(local_input_jsonl),
            config=types.UploadFileConfig(
                display_name=f"{display_name}-input",
                mime_type="jsonl",
            ),
        )
        job = self.client.batches.create(
            model=model,
            src=uploaded.name,
            config=types.CreateBatchJobConfig(display_name=display_name),
        )
        return {
            "job_name": str(job.name),
            "display_name": display_name,
            "state": _state_name(job.state),
            "uploaded_file_name": str(uploaded.name),
            "backend": self.backend,
            "model": model,
        }

    def get_job_status(self, job_name: str) -> dict[str, Any]:
        """Kiểm tra trạng thái hiện tại của 1 Batch Job."""
        job = self.client.batches.get(name=job_name)
        dest = getattr(job, "dest", None)
        err = getattr(job, "error", None)
        return {
            "job_name": str(job.name),
            "state": _state_name(job.state),
            "error": str(err) if err else "",
            "dest_gcs_uri": str(getattr(dest, "gcs_uri", "") or ""),
            "dest_file_name": str(getattr(dest, "file_name", "") or ""),
            "has_inlined_responses": bool(getattr(dest, "inlined_responses", None)),
            "raw_job": job,
        }

    def wait_for_job(
        self,
        job_name: str,
        poll_interval: float = 30.0,
        log_fn: Callable[[str], None] | None = None,
        stop_event: Any | None = None,
    ) -> dict[str, Any]:
        """Poll định kỳ đến khi Batch Job đạt trạng thái kết thúc (hoặc nhận tín hiệu dừng)."""
        t0 = time.monotonic()
        while True:
            info = self.get_job_status(job_name)
            state = info["state"]
            elapsed_min = (time.monotonic() - t0) / 60.0
            if log_fn is not None:
                log_fn(
                    f"  [Batch Poll] {job_name} | state={state} | elapsed={elapsed_min:.1f} phút"
                )
            if state in TERMINAL_JOB_STATES:
                return info

            if stop_event is not None:
                if stop_event.wait(timeout=poll_interval):
                    return info
            else:
                time.sleep(poll_interval)

    def download_job_outputs(
        self,
        job_meta: dict[str, Any],
        job_status_info: dict[str, Any],
        local_output_dir: Path,
    ) -> list[Path]:
        """Tải toàn bộ file JSONL kết quả của Batch Job về thư mục cục bộ."""
        local_output_dir.mkdir(parents=True, exist_ok=True)
        downloaded: list[Path] = []

        if self.backend == "vertex_gcs":
            dest_uri = job_status_info.get("dest_gcs_uri") or job_meta.get("output_uri_prefix", "")
            if not dest_uri:
                raise RuntimeError("Không tìm thấy GCS output URI từ BatchJob.")
            bucket_name, prefix = _split_gcs_uri(dest_uri)
            storage_client = self._get_storage_client()
            blobs = list(storage_client.list_blobs(bucket_name, prefix=prefix))
            jsonl_blobs = [b for b in blobs if b.name.endswith(".jsonl")]
            if not jsonl_blobs:
                raise RuntimeError(
                    f"Không tìm thấy file .jsonl kết quả nào tại '{dest_uri}' "
                    f"(tổng blobs tìm thấy: {len(blobs)})."
                )
            for idx, blob in enumerate(sorted(jsonl_blobs, key=lambda b: b.name)):
                local_path = local_output_dir / f"predictions_{idx:03d}.jsonl"
                blob.download_to_filename(str(local_path))
                downloaded.append(local_path)
            return downloaded

        # backend == "gemini_api"
        dest_file_name = job_status_info.get("dest_file_name", "")
        if dest_file_name:
            content_bytes = self.client.files.download(file=dest_file_name)
            local_path = local_output_dir / "predictions_000.jsonl"
            local_path.write_bytes(content_bytes)
            downloaded.append(local_path)
            return downloaded

        # Fallback nếu server trả inlined_responses
        raw_job = job_status_info.get("raw_job")
        dest = getattr(raw_job, "dest", None)
        inlined = getattr(dest, "inlined_responses", None) or []
        if inlined:
            local_path = local_output_dir / "predictions_000.jsonl"
            with local_path.open("w", encoding="utf-8") as f:
                for idx, resp in enumerate(inlined):
                    dumped = resp.model_dump() if hasattr(resp, "model_dump") else dict(resp)
                    if "key" not in dumped and "custom_id" not in dumped:
                        dumped["key"] = str(idx)
                    f.write(json.dumps(dumped, ensure_ascii=False) + "\n")
            downloaded.append(local_path)
            return downloaded

        raise RuntimeError(
            f"BatchJob '{job_status_info.get('job_name')}' hoàn tất nhưng không có dest.file_name hay inlined_responses."
        )
