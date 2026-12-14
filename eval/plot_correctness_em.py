from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch

matplotlib.use("Agg")

# Font hỗ trợ đầy đủ tiếng Việt trên Windows / Linux
plt.rcParams["font.sans-serif"] = ["Segoe UI", "Arial", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

MODE_SPECS: tuple[tuple[str, str], ...] = (
    ("no_rag", "No RAG"),
    ("standard_rag", "Standard RAG"),
    ("answer_refinement", "Answer Refinement"),
    ("astute_rag", "ASTUTE RAG"),
)

# Bảng màu đồng bộ 4 vùng (EM x Correctness @ threshold)
COLOR_EM1_PASS = "#16A34A"  # Xanh lá: EM=1 & Corr >= threshold
COLOR_EM0_PASS = "#2563EB"  # Xanh dương: EM=0 & Corr >= threshold (Được cứu)
COLOR_EM1_FAIL = "#F59E0B"  # Vàng cam: EM=1 & Corr < threshold
COLOR_EM0_FAIL = "#DC2626"  # Đỏ: EM=0 & Corr < threshold (Sai thực sự)
COLOR_VALLEY_BG = "#FEF3C7"  # Nền highlight vùng thưa 0.70-0.75


def load_scores_and_counts(
    input_json: Path,
    mode_keys: list[str],
) -> tuple[list[float], np.ndarray, np.ndarray]:
    """Trích xuất toàn bộ mức điểm Correctness duy nhất và mảng đếm (EM=1, EM=0)."""
    data = json.loads(input_json.read_text(encoding="utf-8"))
    results = data["results"] if isinstance(data, dict) else data

    all_scores = sorted(
        {
            round(float(r["predictions"][m]["metrics"]["correctness"]), 2)
            for r in results
            for m, _ in MODE_SPECS
            if m in r.get("predictions", {})
        }
    )

    em1 = np.zeros(len(all_scores), dtype=int)
    em0 = np.zeros(len(all_scores), dtype=int)
    score_to_idx = {s: idx for idx, s in enumerate(all_scores)}

    for r in results:
        preds = r.get("predictions", {})
        for m in mode_keys:
            if m not in preds:
                continue
            metrics = preds[m]["metrics"]
            idx = score_to_idx[round(float(metrics["correctness"]), 2)]
            if float(metrics.get("em", 0.0)) >= 1.0:
                em1[idx] += 1
            else:
                em0[idx] += 1

    return all_scores, em1, em0


def _draw_stacked_panel(
    ax: plt.Axes,
    scores: list[float],
    em1: np.ndarray,
    em0: np.ndarray,
    *,
    threshold: float,
    title: str,
    zoom_mid: bool = False,
    highlight_valley: bool = True,
    show_ylabel: bool = True,
) -> None:
    """Vẽ 1 panel biểu đồ cột chồng EM=1 / EM=0 theo từng mức điểm Correctness."""
    if zoom_mid:
        keep = [i for i, s in enumerate(scores) if 0.0 < s < 1.0]
    else:
        keep = list(range(len(scores)))

    v_scores = [scores[i] for i in keep]
    v_em1 = em1[keep]
    v_em0 = em0[keep]
    v_tot = v_em1 + v_em0
    x = np.arange(len(v_scores))

    colors_em1 = [COLOR_EM1_PASS if s >= threshold else COLOR_EM1_FAIL for s in v_scores]
    colors_em0 = [COLOR_EM0_PASS if s >= threshold else COLOR_EM0_FAIL for s in v_scores]

    # Highlight vùng thưa 0.70 - 0.75 nếu có trên trục
    if highlight_valley:
        valley_indices = [i for i, s in enumerate(v_scores) if 0.70 <= s < threshold]
        if valley_indices:
            ax.axvspan(
                valley_indices[0] - 0.45,
                valley_indices[-1] + 0.45,
                color=COLOR_VALLEY_BG,
                alpha=0.65,
                zorder=0,
            )

    bar_w = 0.72
    ax.bar(
        x,
        v_em1,
        width=bar_w,
        color=colors_em1,
        edgecolor="white",
        linewidth=0.6,
        zorder=3,
    )
    ax.bar(
        x,
        v_em0,
        bottom=v_em1,
        width=bar_w,
        color=colors_em0,
        edgecolor="white",
        linewidth=0.6,
        zorder=3,
    )

    # Đường ngưỡng threshold (ví dụ 0.80)
    idx_thresh = next((i for i, s in enumerate(v_scores) if s >= threshold), None)
    max_y = max(int(v_tot.max()), 1)
    y_limit = max_y * (1.22 if zoom_mid else 1.18)

    if idx_thresh is not None:
        thresh_x = idx_thresh - 0.5
        ax.axvline(
            thresh_x,
            color="#111827",
            linestyle="--",
            linewidth=1.5,
            zorder=4,
        )
        # Đặt nhãn ở phía trái vạch ngưỡng (trên vùng thưa 0.70-0.75) khi phóng to để không đè lên cột 0.80-0.90
        label_x = thresh_x - 0.14 if zoom_mid else thresh_x + 0.14
        label_ha = "right" if zoom_mid else "left"
        ax.text(
            label_x,
            y_limit * 0.95,
            f"Ngưỡng {threshold:.2f}",
            color="#111827",
            fontsize=9.5,
            fontweight="bold",
            va="top",
            ha=label_ha,
            bbox={"boxstyle": "round,pad=0.22", "facecolor": "white", "edgecolor": "#D1D5DB", "alpha": 0.95},
            zorder=5,
        )

    # Nhãn số lượng trên đầu cột
    for i, tot in enumerate(v_tot):
        if tot <= 0:
            continue
        label = f"{tot}"
        # Nếu cột đủ cao và có cả EM=1 lẫn EM=0 (như cột 1.00), ghi rõ phần EM=1 bên dưới
        if v_em1[i] > 0 and v_em0[i] > 0 and (v_em1[i] / max_y) >= 0.12:
            ax.text(
                x[i],
                v_em1[i] / 2,
                f"{v_em1[i]}",
                ha="center",
                va="center",
                fontsize=8.5,
                fontweight="bold",
                color="white",
                zorder=5,
            )
        if v_em1[i] > 0 and v_em0[i] > 0 and (v_em0[i] / max_y) >= 0.12:
            ax.text(
                x[i],
                v_em1[i] + v_em0[i] / 2,
                f"{v_em0[i]}",
                ha="center",
                va="center",
                fontsize=8.5,
                fontweight="bold",
                color="white",
                zorder=5,
            )
        ax.text(
            x[i],
            tot + max_y * 0.02,
            label,
            ha="center",
            va="bottom",
            fontsize=8.5,
            fontweight="bold",
            color="#1F2937",
            zorder=5,
        )

    ax.set_xticks(x)
    ax.set_xticklabels([f"{s:.2f}" for s in v_scores], fontsize=8.5, rotation=35, ha="right")
    ax.set_ylim(0, y_limit)
    ax.set_xlabel("Điểm Correctness (LLM Judge)", fontsize=9.5, labelpad=6)
    if show_ylabel:
        ax.set_ylabel("Số lượng câu trả lời", fontsize=9.5)
    ax.set_title(title, fontsize=11, fontweight="bold", pad=10, color="#111827")
    ax.grid(axis="y", linestyle=":", alpha=0.55, zorder=1)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)


def _legend_handles(threshold: float) -> list[Patch]:
    return [
        Patch(facecolor=COLOR_EM1_PASS, label=f"EM = 1 & Corr ≥ {threshold:.2f} (Đúng cả 2)"),
        Patch(facecolor=COLOR_EM0_PASS, label=f"EM = 0 & Corr ≥ {threshold:.2f} (Được cứu bởi ngưỡng)"),
        Patch(facecolor=COLOR_EM1_FAIL, label=f"EM = 1 & Corr < {threshold:.2f} (Trùng chuỗi EM)"),
        Patch(facecolor=COLOR_EM0_FAIL, label=f"EM = 0 & Corr < {threshold:.2f} (Sai thực sự)"),
        Patch(facecolor=COLOR_VALLEY_BG, edgecolor="#F59E0B", label="Vùng thưa chuyển tiếp (0.70–0.75)"),
    ]


def _quadrant_summary(scores: list[float], em1: np.ndarray, em0: np.ndarray, threshold: float) -> str:
    s_arr = np.asarray(scores)
    q1 = int(em1[s_arr >= threshold].sum())
    q2 = int(em0[s_arr >= threshold].sum())
    q3 = int(em1[s_arr < threshold].sum())
    q4 = int(em0[s_arr < threshold].sum())
    tot = q1 + q2 + q3 + q4
    em_ok = q1 + q3
    comb_ok = q1 + q2 + q3
    return (
        f"Tổng: {tot} | EM=1: {em_ok} ({em_ok / tot * 100:.2f}%) | "
        f"Được cứu (EM=0, Corr≥{threshold:.2f}): {q2} ({q2 / tot * 100:.2f}%) | "
        f"Đúng theo cơ chế mới: {comb_ok}/{tot} ({comb_ok / tot * 100:.2f}%)"
    )


def plot_two_panel(
    scores: list[float],
    em1: np.ndarray,
    em0: np.ndarray,
    *,
    threshold: float,
    suptitle: str,
    output_path: Path,
) -> Path:
    """Vẽ hình 2 panel: toàn bộ 0.00-1.00 (trái) và phóng to 0.10-0.95 (phải)."""
    fig, (ax_full, ax_zoom) = plt.subplots(
        1,
        2,
        figsize=(14.5, 5.6),
        gridspec_kw={"width_ratios": [1.15, 1.0]},
    )

    _draw_stacked_panel(
        ax_full,
        scores,
        em1,
        em0,
        threshold=threshold,
        title="A. Toàn bộ phân phối (0.00 – 1.00)",
        zoom_mid=False,
        highlight_valley=True,
        show_ylabel=True,
    )
    _draw_stacked_panel(
        ax_zoom,
        scores,
        em1,
        em0,
        threshold=threshold,
        title="B. Phóng to vùng trung gian (0.10 – 0.95)",
        zoom_mid=True,
        highlight_valley=True,
        show_ylabel=False,
    )

    fig.suptitle(suptitle, fontsize=13.5, fontweight="bold", y=0.98, color="#0F172A")
    fig.text(
        0.5,
        0.915,
        _quadrant_summary(scores, em1, em0, threshold),
        ha="center",
        va="center",
        fontsize=10,
        color="#334155",
    )
    fig.legend(
        handles=_legend_handles(threshold),
        loc="lower center",
        ncol=3,
        frameon=True,
        facecolor="white",
        edgecolor="#E5E7EB",
        fontsize=9,
        bbox_to_anchor=(0.5, 0.01),
    )

    plt.tight_layout(rect=(0.0, 0.11, 1.0, 0.88))
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=300, facecolor="white")
    plt.close(fig)
    return output_path


def plot_four_modes_grid(
    input_json: Path,
    *,
    threshold: float,
    output_path: Path,
) -> Path:
    """Vẽ lưới 2x2 so sánh phân phối Correctness & EM của cả 4 chế độ Generation."""
    fig, axes = plt.subplots(2, 2, figsize=(15, 9.6))

    for idx, (mode_key, mode_label) in enumerate(MODE_SPECS):
        ax = axes[idx // 2][idx % 2]
        scores, em1, em0 = load_scores_and_counts(input_json, [mode_key])
        s_arr = np.asarray(scores)
        q1 = int(em1[s_arr >= threshold].sum())
        q2 = int(em0[s_arr >= threshold].sum())
        q3 = int(em1[s_arr < threshold].sum())
        tot = int((em1 + em0).sum())
        em_pct = (q1 + q3) / tot * 100 if tot else 0.0
        new_pct = (q1 + q2 + q3) / tot * 100 if tot else 0.0

        _draw_stacked_panel(
            ax,
            scores,
            em1,
            em0,
            threshold=threshold,
            title=f"{mode_label}  (EM=1: {em_pct:.2f}% → Cơ chế mới: {new_pct:.2f}%, cứu +{q2})",
            zoom_mid=False,
            highlight_valley=True,
            show_ylabel=(idx % 2 == 0),
        )

    fig.suptitle(
        "So sánh phân phối điểm Correctness & EM tương ứng giữa 4 chế độ Generation (Gemini — 400 câu/chế độ)",
        fontsize=13.5,
        fontweight="bold",
        y=0.985,
        color="#0F172A",
    )
    fig.legend(
        handles=_legend_handles(threshold),
        loc="lower center",
        ncol=3,
        frameon=True,
        facecolor="white",
        edgecolor="#E5E7EB",
        fontsize=9.5,
        bbox_to_anchor=(0.5, 0.008),
    )

    plt.tight_layout(rect=(0.0, 0.075, 1.0, 0.955))
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=300, facecolor="white")
    plt.close(fig)
    return output_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Vẽ biểu đồ phân phối điểm Correctness và EM tương ứng bằng matplotlib."
    )
    parser.add_argument(
        "--input-json",
        default="output gemini 13 12 2026/fullresult.json",
        help="Đường dẫn tới file fullresult.json.",
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help="Thư mục lưu ảnh PNG (mặc định: cùng thư mục chứa --input-json).",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.8,
        help="Ngưỡng điểm Correctness (mặc định: 0.8).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    input_json = Path(args.input_json)
    out_dir = Path(args.output_dir) if args.output_dir else input_json.parent

    # 1. Biểu đồ ASTUTE RAG (2 panel: toàn bộ + phóng to vùng giữa)
    scores_ast, em1_ast, em0_ast = load_scores_and_counts(input_json, ["astute_rag"])
    p_astute = plot_two_panel(
        scores_ast,
        em1_ast,
        em0_ast,
        threshold=args.threshold,
        suptitle="Phân phối điểm Correctness & EM tương ứng — ASTUTE RAG (400 câu)",
        output_path=out_dir / "correctness_em_astute.png",
    )

    # 2. Biểu đồ gộp cả 4 chế độ (2 panel: toàn bộ 1.600 lượt + phóng to vùng giữa)
    all_mode_keys = [m for m, _ in MODE_SPECS]
    scores_all, em1_all, em0_all = load_scores_and_counts(input_json, all_mode_keys)
    p_all = plot_two_panel(
        scores_all,
        em1_all,
        em0_all,
        threshold=args.threshold,
        suptitle="Phân phối điểm Correctness & EM tương ứng — Tổng hợp 4 chế độ (1.600 lượt)",
        output_path=out_dir / "correctness_em_combined_all.png",
    )

    # 3. Lưới 2x2 so sánh 4 chế độ
    p_grid = plot_four_modes_grid(
        input_json,
        threshold=args.threshold,
        output_path=out_dir / "correctness_em_4modes.png",
    )

    print("Đã xuất 3 biểu đồ PNG (300 DPI):")
    for p in (p_astute, p_all, p_grid):
        print(f"  - {p}")


if __name__ == "__main__":
    main()
