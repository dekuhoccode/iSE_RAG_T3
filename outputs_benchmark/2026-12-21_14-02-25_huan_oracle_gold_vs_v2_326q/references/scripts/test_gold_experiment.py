from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from ai_client import BatchItemResult
from eval.analyze_results import run_offline_analysis
from eval.compare_gold_vs_baseline import (
    analyze_branch_pair,
    build_markdown_report,
    export_comparison_excel,
)
from eval.reporter import save_basic_metrics_excel, save_full_result
from run_wiki18_gold_experiment import (
    DEFAULT_GOLD_DATASETS,
    DEFAULT_REUSE_GEMINI_PATH,
    DEFAULT_REUSE_QWEN_PATH,
    GOLD_MODES,
    GOLD_RETRIEVER_NAME,
    _make_fresh_pred_entry,
    _make_reused_no_rag_entry,
    apply_combined_gold_judge_results,
    build_combined_gold_judge_requests,
    build_gemini_gold_single_wave_requests,
    build_gold_unjudged_record,
    load_baseline_reuse_map,
    make_combined_judge_key,
    parse_args,
    prepare_oracle_gold_datasets,
)


class TestGoldExperiment(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bundles, cls.ret_summary, cls.meta = prepare_oracle_gold_datasets(
            datasets=DEFAULT_GOLD_DATASETS,
            suite="wiki18",
            index_root="storage_wiki18",
            max_k=5,
            limit=None,
        )
        cls.reuse_gemini = load_baseline_reuse_map(Path(DEFAULT_REUSE_GEMINI_PATH))
        cls.reuse_qwen = load_baseline_reuse_map(Path(DEFAULT_REUSE_QWEN_PATH))

    def test_oracle_gold_counts_and_zero_distractors(self) -> None:
        self.assertEqual(len(self.bundles), 326)
        self.assertEqual(self.meta["dataset_stats"]["nq"]["kept_count"], 70)
        self.assertEqual(self.meta["dataset_stats"]["bioasq_short"]["kept_count"], 100)
        self.assertEqual(self.meta["dataset_stats"]["popqa"]["kept_count"], 65)
        self.assertEqual(self.meta["dataset_stats"]["triviaqa"]["kept_count"], 91)

        for b in self.bundles:
            tset = set(b.sample.relevant_doc_ids)
            self.assertGreaterEqual(len(b.formatted_chunks), 1)
            self.assertLessEqual(len(b.formatted_chunks), 5)
            for ch in b.formatted_chunks:
                self.assertIn(ch["doc_id"], tset)
            self.assertAlmostEqual(b.ret_info["precision"], 1.0, places=6)
            self.assertTrue(b.ret_info["hit"])
            self.assertTrue(b.has_gold_chunk)

    def test_cach_1_retains_all_non_yesno_and_uses_bm25_for_yesno(self) -> None:
        non_yesno = [b for b in self.bundles if not b.is_yesno]
        yesno = [b for b in self.bundles if b.is_yesno]
        self.assertEqual(len(non_yesno), 286)
        self.assertEqual(len(yesno), 40)

        for b in non_yesno:
            self.assertTrue(
                b.has_literal_answer,
                f"Lost literal answer on ({b.dataset}, {b.sample.question_id})",
            )

        for b in yesno:
            self.assertEqual(b.dataset, "bioasq_short")
            self.assertIn(
                b.selection_strategy,
                {"all_gold_fit", "bm25_top_k_yesno"},
            )

    def test_reuse_maps_complete(self) -> None:
        for b in self.bundles:
            key = (b.dataset, b.sample.question_id)
            self.assertIn(key, self.reuse_gemini)
            self.assertIn(key, self.reuse_qwen)
            self.assertIsNotNone(self.reuse_gemini[key]["no_rag"]["metrics"].get("correctness"))
            self.assertIsNotNone(self.reuse_qwen[key]["no_rag"]["metrics"].get("correctness"))

    def test_request_counts_and_no_answer_refinement(self) -> None:
        gen_items = build_gemini_gold_single_wave_requests(self.bundles, self.reuse_gemini)
        self.assertEqual(len(gen_items), 652)
        for item in gen_items:
            self.assertFalse(item.key.endswith("::no_rag"))
            self.assertFalse(item.key.endswith("::astute_gen"))
            self.assertNotIn("ar_init", item.key)
            self.assertNotIn("ar_refine", item.key)

        args = parse_args([])
        unjudged_by_branch: dict[str, list[dict]] = {"gemini": [], "qwen": []}
        for b_name, rmap in (("gemini", self.reuse_gemini), ("qwen", self.reuse_qwen)):
            for b in self.bundles:
                reused = rmap[(b.dataset, b.sample.question_id)]
                preds = {
                    "no_rag": _make_reused_no_rag_entry(b.sample, reused),
                    "standard_rag": _make_fresh_pred_entry(
                        b.sample, "standard_rag", b.sample.ground_truth, "<ANSWER>x</ANSWER>", ok=True
                    ),
                    "astute_rag": _make_fresh_pred_entry(
                        b.sample,
                        "astute_rag",
                        b.sample.ground_truth,
                        "<ANSWER>x</ANSWER>",
                        ok=True,
                        internal_passage=reused["internal_passage"],
                        internal_passage_reused=True,
                    ),
                }
                unjudged_by_branch[b_name].append(
                    build_gold_unjudged_record(b_name, "mock", b, preds, args, "mock.json")
                )

        judge_items = build_combined_gold_judge_requests(unjudged_by_branch)
        self.assertEqual(len(judge_items), 1304)
        for item in judge_items:
            self.assertNotIn("::judge::no_rag", item.key)
            self.assertNotIn("answer_refinement", item.key)

    def test_synthetic_end_to_end_pipeline_outputs(self) -> None:
        args = parse_args(["--datasets", "nq", "bioasq_short"])
        sample_bundles = [
            next(b for b in self.bundles if b.dataset == "nq"),
            next(b for b in self.bundles if b.dataset == "bioasq_short" and not b.is_yesno),
            next(b for b in self.bundles if b.dataset == "bioasq_short" and b.is_yesno),
        ]
        recs: list[dict] = []
        judge_results: dict[str, BatchItemResult] = {}
        for b in sample_bundles:
            reused = self.reuse_gemini[(b.dataset, b.sample.question_id)]
            preds = {
                "no_rag": _make_reused_no_rag_entry(b.sample, reused),
                "standard_rag": _make_fresh_pred_entry(
                    b.sample,
                    "standard_rag",
                    b.sample.ground_truth,
                    f"<ANSWER>{b.sample.ground_truth}</ANSWER>",
                    ok=True,
                ),
                "astute_rag": _make_fresh_pred_entry(
                    b.sample,
                    "astute_rag",
                    b.sample.ground_truth,
                    f"Step 1... Step 2... Step 3... <ANSWER>{b.sample.ground_truth}</ANSWER>",
                    ok=True,
                    internal_passage=reused["internal_passage"],
                    internal_passage_reused=True,
                ),
            }
            recs.append(build_gold_unjudged_record("gemini", "gemini-3.1-flash-lite", b, preds, args, DEFAULT_REUSE_GEMINI_PATH))
            for mode in ("standard_rag", "astute_rag"):
                k = make_combined_judge_key("gemini", b.dataset, b.sample.question_id, mode)
                judge_results[k] = BatchItemResult(
                    key=k,
                    text="<FAITHFULNESS>1.0</FAITHFULNESS><CORRECTNESS>1.0</CORRECTNESS><REASONS>ok</REASONS>",
                    ok=True,
                )

        gen_sum, final_recs = apply_combined_gold_judge_results(
            "gemini", recs, ["nq", "bioasq_short"], judge_results
        )
        # Reused no_rag judge score preserved identically
        for rec, fin in zip(recs, final_recs):
            self.assertEqual(
                fin["predictions"]["no_rag"]["metrics"]["correctness"],
                rec["predictions"]["no_rag"]["metrics"]["correctness"],
            )
            self.assertEqual(
                fin["predictions"]["no_rag"]["judge_reasons"],
                rec["predictions"]["no_rag"]["judge_reasons"],
            )
            self.assertNotIn("answer_refinement", fin["predictions"])

        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "gemini_gold"
            full_result = {
                "metadata": {
                    "model": "gemini-3.1-flash-lite",
                    "judge_model": "gemini-3.8-flash",
                    "context_mode": GOLD_RETRIEVER_NAME,
                    "modes": list(GOLD_MODES),
                },
                "retrieval_summary": {
                    ds: {GOLD_RETRIEVER_NAME: self.ret_summary[ds][GOLD_RETRIEVER_NAME]}
                    for ds in ("nq", "bioasq_short")
                },
                "generation_summary": gen_sum,
                "results": final_recs,
            }
            json_p = save_full_result(out_dir, full_result)
            excel_p = save_basic_metrics_excel(
                out_dir,
                ["nq", "bioasq_short"],
                full_result["retrieval_summary"],
                gen_sum,
                retriever_keys=(GOLD_RETRIEVER_NAME,),
                mode_keys=GOLD_MODES,
            )
            self.assertTrue(json_p.is_file())
            self.assertTrue(excel_p.is_file())
            analysis_paths, _, _ = run_offline_analysis(input_json=json_p, output_dir=out_dir)
            for p in analysis_paths.values():
                self.assertTrue(Path(p).is_file())

            # Compare synthetic gold vs real v2 baseline
            comp = analyze_branch_pair("gemini", Path(DEFAULT_REUSE_GEMINI_PATH), json_p)
            self.assertEqual(comp["n_shared"], 3)
            self.assertEqual(comp["no_rag_mismatches"], 0)
            comp_xlsx = export_comparison_excel([comp], Path(tmp) / "comp.xlsx")
            self.assertTrue(comp_xlsx.is_file())
            md = build_markdown_report([comp])
            self.assertIn("GEMINI", md)


if __name__ == "__main__":
    unittest.main()
