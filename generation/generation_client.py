import re

from ai_client import BaseAIClient, VertexAIClient


class GenerationClient:
    """Client tối giản cho các bước sinh câu trả lời và chấm điểm trong RAG pipeline."""

    def __init__(
        self,
        ai_client: BaseAIClient | None = None,
        model: str = "gemini-3-flash-preview",
        judge_model: str | None = None,
    ) -> None:
        self.ai_client = ai_client or VertexAIClient()
        self.model = model
        self.judge_model = judge_model or model

    def no_rag_generation(self, query: str) -> str:
        """Sinh câu trả lời trực tiếp từ LLM, không dùng ngữ cảnh truy xuất."""
        prompt = (
            "Answer the following question concisely and accurately.\n\n"
            f"Question: {query}\n"
            "Answer:"
        )
        return self.ai_client.generate(prompt=prompt, model=self.model)

    def naive_rag_generation(self, prompt: str, context: str) -> str:
        """Naive RAG: ghép trực tiếp ngữ cảnh truy xuất với câu hỏi rồi gọi LLM."""
        full_prompt = (
            "Use the following context to answer the question concisely.\n"
            "If the context does not contain the answer, say you do not know.\n\n"
            f"Context:\n{context}\n\n"
            f"Question: {prompt}\n"
            "Answer:"
        )
        return self.ai_client.generate(prompt=full_prompt, model=self.model)

    def astute_generation(self, prompt: str, context: str) -> str:
        """Astute RAG (3 bước cơ bản):
        1. Sinh kiến thức nội tại (internal knowledge) từ chính LLM.
        2. Đối chiếu, hợp nhất và lọc mâu thuẫn giữa kiến thức nội tại và ngữ cảnh truy xuất.
        3. Sinh câu trả lời cuối cùng từ kiến thức đã kiểm chứng.
        """
        # Bước 1: Sinh kiến thức nội tại
        internal_prompt = (
            "Generate a brief, factual passage from your own knowledge "
            "that helps answer the following question.\n\n"
            f"Question: {prompt}\n"
            "Internal Knowledge:"
        )
        internal_knowledge = self.ai_client.generate(
            prompt=internal_prompt, model=self.model
        )

        # Bước 2: Đối chiếu & hợp nhất nguồn ngoài (context) với kiến thức nội tại
        consolidate_prompt = (
            "Compare the Internal Knowledge and External Context below for the question.\n"
            "Identify consistent facts, resolve any conflicts, discard unreliable or irrelevant info, "
            "and summarize only the verified facts.\n\n"
            f"Question: {prompt}\n\n"
            f"Internal Knowledge:\n{internal_knowledge}\n\n"
            f"External Context:\n{context}\n\n"
            "Consolidated Facts:"
        )
        consolidated = self.ai_client.generate(
            prompt=consolidate_prompt, model=self.model
        )

        # Bước 3: Sinh câu trả lời cuối cùng
        final_prompt = (
            "Based on the verified facts below, provide a concise and accurate final answer.\n\n"
            f"Verified Facts:\n{consolidated}\n\n"
            f"Question: {prompt}\n"
            "Final Answer:"
        )
        return self.ai_client.generate(prompt=final_prompt, model=self.model)

    def llm_judge(
        self,
        prediction: str,
        ground_truth: str,
        retrieval_source: str = "",
    ) -> float:
        """Dùng LLM chấm điểm câu trả lời (thang 0.0 đến 1.0) so với đáp án chuẩn."""
        judge_prompt = (
            "You are an impartial evaluator. Score how well the Prediction matches "
            "the Ground Truth on a scale from 0.0 (completely wrong) to 1.0 (fully correct).\n"
            "Also consider whether the prediction is supported by the Retrieval Source if provided.\n"
            "Return ONLY a single floating-point number between 0.0 and 1.0.\n\n"
            f"Ground Truth: {ground_truth}\n"
            f"Prediction: {prediction}\n"
            f"Retrieval Source: {retrieval_source}\n\n"
            "Score:"
        )
        raw_output = self.ai_client.generate(
            prompt=judge_prompt, model=self.judge_model
        )

        match = re.search(r"\d+(?:\.\d+)?", raw_output)
        if not match:
            return 0.0
        return max(0.0, min(1.0, float(match.group())))
