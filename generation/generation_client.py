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

    def astute_generation(
        self,
        prompt: str,
        context: list[str],
        t: int = 1,
    ) -> str:
        """Astute RAG - Based on Algorithm 1 (ACL 2025).

        Args:
            prompt: Question to answer.
            context: List of retrieved passages.
            t: Number of consolidation iterations (default: 1, total LLM calls = t + 1).
        """
        if t < 1:
            raise ValueError("t must be >= 1")

        if isinstance(context, str):
            raise TypeError("context must be a list of passages")

        # STEP 1: Adaptive Internal Knowledge Generation
        internal_prompt = f"""
Using only your internal knowledge, write at most one
passage containing accurate and relevant information
that can help answer the question.

If you do not have sufficiently reliable knowledge,
respond with "I don't know" rather than invent facts.

Question: {prompt}

Document:
"""
        internal_knowledge = self.ai_client.generate(
            prompt=internal_prompt,
            model=self.model,
        ).strip()

        # Assign source labels to original passages
        documents = [
            f"[E{i} | External Retrieval]\n{passage}"
            for i, passage in enumerate(context, start=1)
        ]

        if internal_knowledge and internal_knowledge.lower().rstrip(".") != "i don't know":
            documents.append(f"[I1 | Internal Memory]\n{internal_knowledge}")

        initial_context = "\n\n".join(documents)
        last_context = initial_context

        consolidation_rules = """
- Merge passages that agree into concise knowledge groups.
- Keep contradictory claims in separate groups.
- Remove material unrelated to the question.
- Retain all relevant competing interpretations.
- For every group, preserve the original document IDs
  and distinguish internal memory from external retrieval.
"""

        # STEP 2: Iterative Knowledge Consolidation (t - 1 rounds)
        for _ in range(t - 1):
            consolidate_prompt = f"""
Organize and refine the available knowledge.

Rules:
{consolidation_rules}

Original Context:
{initial_context}

Previous Consolidated Context:
{last_context}

Question:
{prompt}

Updated Knowledge Groups:
"""
            last_context = self.ai_client.generate(
                prompt=consolidate_prompt,
                model=self.model,
            )

        previous_context = (
            f"Previous Consolidated Context:\n{last_context}\n" if t > 1 else ""
        )

        # STEP 3: Final Consolidation + Answer Selection
        final_prompt = f"""
Answer the question by evaluating both internally
generated knowledge and externally retrieved evidence.

Stage 1 - Knowledge consolidation:
{consolidation_rules}

Stage 2 - Candidate answers:
Generate a possible answer from each relevant group.
Assign each candidate a confidence score from 0 to 100.

Evaluate reliability using:
- Origin and credibility of the supporting information.
- Agreement between internal and external knowledge.
- Frequency of supporting evidence.
- Relevance and completeness of the information.

Do not automatically favor either internal knowledge
or external retrieval.

Stage 3 - Final answer:
Compare all candidates and choose the best-supported
answer.

Place only the concise final answer between
<ANSWER> and </ANSWER> tags.

Original Context:
{initial_context}

{previous_context}

Question:
{prompt}

Response:
"""
        response = self.ai_client.generate(
            prompt=final_prompt,
            model=self.model,
        )

        # Extract final answer for benchmark evaluation
        match = re.search(
            r"<ANSWER>(.*?)</ANSWER>",
            response,
            flags=re.DOTALL | re.IGNORECASE,
        )
        if not match or not match.group(1).strip():
            raise ValueError("No valid final answer in model output")

        return match.group(1).strip()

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
