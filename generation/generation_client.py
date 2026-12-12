import re

from ai_client import BaseAIClient, VertexAIClient

# Verbatim prompt templates from Appendix A of:
# "ASTUTE RAG: Overcoming Imperfect Retrieval Augmentation and Knowledge Conflicts
# for Large Language Models" (Wang et al., ACL 2025)
ASTUTE_P_GEN = (
    "Generate a document that provides accurate and relevant information to answer the given question.\n"
    "If the information is unclear or uncertain, explicitly state 'I don't know' to avoid any hallucinations.\n\n"
    "Question: {question} Document:"
)

ASTUTE_P_CON = (
    "Task: Consolidate information from both your own memorized documents and externally retrieved documents in response to the given question.\n\n"
    "* For documents that provide consistent information, cluster them together and summarize the key details into a single, concise document.\n"
    "* For documents with conflicting information, separate them into distinct documents, ensuring each captures the unique perspective or data.\n"
    "* Exclude any information irrelevant to the query.\n"
    "For each new document created, clearly indicate:\n"
    "* Whether the source was from memory or an external retrieval.\n"
    "* The original document numbers for transparency.\n\n"
    "Initial Context: {context_init}\n"
    "Last Context: {last_context}\n"
    "Question: {question}\n"
    "New Context:"
)

ASTUTE_P_ANS = (
    "Task: Answer a given question using the consolidated information from both your own memorized documents and externally retrieved documents.\n\n"
    "Step 1: Consolidate information\n"
    "* For documents that provide consistent information, cluster them together and summarize the key details into a single, concise document.\n"
    "* For documents with conflicting information, separate them into distinct documents, ensuring each captures the unique perspective or data.\n"
    "* Exclude any information irrelevant to the query.\n"
    "For each new document created, clearly indicate:\n"
    "* Whether the source was from memory or an external retrieval.\n"
    "* The original document numbers for transparency.\n\n"
    "Step 2: Propose Answers and Assign Confidence\n"
    "For each group of documents, propose a possible answer and assign a confidence score based on the credibility and agreement of the information.\n\n"
    "Step 3: Select the Final Answer\n"
    "After evaluating all groups, select the most accurate and well-supported answer.\n"
    "Highlight your exact answer within <ANSWER> your answer </ANSWER>.\n\n"
    "Initial Context: {context_init}\n"
    "{consolidated_context_line}"
    "Question: {question}\n"
    "Answer:"
)


def _is_unknown_internal_passage(text: str) -> bool:
    """Return True if the LLM declined to generate an internal passage ('I don't know')."""
    cleaned = text.strip().strip("'\"").strip()
    if not cleaned:
        return True
    normalized = cleaned.lower().rstrip(".!")
    if normalized in {"i don't know", "i don\u2019t know", "i do not know"}:
        return True
    return bool(
        re.match(r"^i\s+(?:don['\u2019]t|do\s+not)\s+know(?:\s*[.,!;\n]|$)", cleaned, flags=re.IGNORECASE)
    )


def _format_astute_context(documents: list[str], sources: list[int]) -> str:
    """Serialize <D_0, S_0> with sequential document numbers and paper source labels."""
    formatted_docs: list[str] = []
    for idx, (doc, is_external) in enumerate(zip(documents, sources), start=1):
        source_label = "external retrieval" if is_external else "own memory"
        formatted_docs.append(f"Document {idx} (Source: {source_label}):\n{doc}")
    return "\n\n".join(formatted_docs)


class GenerationClient:
    """Client tối giản cho các bước sinh câu trả lời và chấm điểm trong RAG pipeline."""

    def __init__(
        self,
        ai_client: BaseAIClient | None = None,
        model: str = "gemini-3.1-flash-lite",
        judge_model: str = "gemini-3.8-flash",
    ) -> None:
        self.ai_client = ai_client or VertexAIClient()
        self.model = model
        self.judge_model = judge_model

    def no_rag_generation(self, query: str) -> str:
        """Sinh câu trả lời trực tiếp từ LLM (đặt đáp án trong thẻ <ANSWER>)."""
        prompt = (
            "Answer the following question concisely and accurately.\n"
            "Place only the concise final answer between <ANSWER> and </ANSWER> tags.\n\n"
            f"Question: {query}\n"
            "Response:"
        )
        return self.ai_client.generate(prompt=prompt, model=self.model)

    def naive_rag_generation(self, prompt: str, context: str) -> str:
        """Naive RAG: ghép trực tiếp ngữ cảnh truy xuất với câu hỏi (đặt đáp án trong thẻ <ANSWER>)."""
        full_prompt = (
            "Use the following context to answer the question concisely.\n"
            "If the context does not contain the answer, say you do not know.\n"
            "Place only the concise final answer between <ANSWER> and </ANSWER> tags.\n\n"
            f"Context:\n{context}\n\n"
            f"Question: {prompt}\n"
            "Response:"
        )
        return self.ai_client.generate(prompt=full_prompt, model=self.model)

    def astute_generation(
        self,
        prompt: str,
        context: list[str],
        t: int = 1,
        m_hat: int = 1,
        temperature: float = 0.0,
        max_output_tokens: int = 1024,
    ) -> str:
        """Astute RAG Generation (Algorithm 1 & Appendix A, Wang et al., ACL 2025).

        Args:
            prompt: Query q to answer.
            context: Retrieved passages E = [e_1, ..., e_n].
            t: Number of consolidation iterations (default: 1, Section 5.1).
            m_hat: Max number of generated internal passages (default: 1, Section 5.1).
            temperature: Generation temperature (default: 0.0, Section 5.1).
            max_output_tokens: Maximum output tokens (default: 1024, Section 5.1).
        """
        if t < 1:
            raise ValueError("t must be >= 1")
        if m_hat < 1:
            raise ValueError("m_hat must be >= 1")
        if m_hat > 1:
            raise ValueError(
                "Appendix A of the Astute RAG paper only specifies the prompt template p_gen for m_hat=1."
            )
        if isinstance(context, str):
            raise TypeError("context must be a list of passages")

        # Line 1 (Sec. 4.2): Adaptively generate passages: I <- M(p_gen, q, m_hat)
        p_gen_prompt = ASTUTE_P_GEN.format(question=prompt)
        generated_passage = self.ai_client.generate(
            prompt=p_gen_prompt,
            model=self.model,
            temperature=temperature,
            max_output_tokens=max_output_tokens,
        ).strip()

        internal_passages: list[str] = (
            [] if _is_unknown_internal_passage(generated_passage) else [generated_passage]
        )

        # Line 2 (Sec. 4.3): Combine internal and external passages: D_0 <- E (+) I
        d_0: list[str] = list(context) + internal_passages
        # Line 3 (Sec. 4.3): Assign passage sources: S_0 <- [1_{d in E} for d in D_0]
        s_0: list[int] = [1] * len(context) + [0] * len(internal_passages)

        context_init = _format_astute_context(d_0, s_0)

        # Lines 4-11 (Sec. 4.3 & Sec. 4.4): Iterative consolidation and answer finalization
        if t > 1:
            last_context = context_init
            for _ in range(t - 1):
                p_con_prompt = ASTUTE_P_CON.format(
                    context_init=context_init,
                    last_context=last_context,
                    question=prompt,
                )
                last_context = self.ai_client.generate(
                    prompt=p_con_prompt,
                    model=self.model,
                    temperature=temperature,
                    max_output_tokens=max_output_tokens,
                ).strip()

            p_ans_prompt = ASTUTE_P_ANS.format(
                context_init=context_init,
                consolidated_context_line=f"Consolidated Context: {last_context}\n",
                question=prompt,
            )
            answer = self.ai_client.generate(
                prompt=p_ans_prompt,
                model=self.model,
                temperature=temperature,
                max_output_tokens=max_output_tokens,
            )
        else:
            p_ans_prompt = ASTUTE_P_ANS.format(
                context_init=context_init,
                consolidated_context_line="",
                question=prompt,
            )
            answer = self.ai_client.generate(
                prompt=p_ans_prompt,
                model=self.model,
                temperature=temperature,
                max_output_tokens=max_output_tokens,
            )

        # Line 12: return a
        return answer

    def llm_judge(
        self,
        question: str,
        prediction: str,
        ground_truth: str,
        retrieval_source: str = "",
    ) -> dict[str, float | str]:
        """Dùng LLM chấm điểm faithfulness (0.0-1.0), correctness (0.0-1.0) và reasons."""
        judge_prompt = f"""
You are an impartial evaluator. Evaluate the Prediction for the given Question using the Ground Truth and Retrieval Source.

- faithfulness: score from 0.0 to 1.0 measuring whether the Prediction is supported by the Retrieval Source without hallucination.
- correctness: score from 0.0 to 1.0 measuring whether the Prediction matches the Ground Truth.
- reasons: brief explanation for both scores.

Respond strictly in this format:
<FAITHFULNESS>number between 0.0 and 1.0</FAITHFULNESS>
<CORRECTNESS>number between 0.0 and 1.0</CORRECTNESS>
<REASONS>your brief explanation</REASONS>

Question: {question}
Ground Truth: {ground_truth}
Prediction: {prediction}
Retrieval Source: {retrieval_source}
"""
        raw_output = self.ai_client.generate(
            prompt=judge_prompt, model=self.judge_model
        )

        def _extract(tag: str) -> str:
            m = re.search(rf"<{tag}>(.*?)</{tag}>", raw_output, flags=re.DOTALL | re.IGNORECASE)
            return m.group(1).strip() if m else ""

        faithfulness_str = _extract("FAITHFULNESS")
        correctness_str = _extract("CORRECTNESS")
        return {
            "faithfulness": float(faithfulness_str) if faithfulness_str else 0.0,
            "correctness": float(correctness_str) if correctness_str else 0.0,
            "reasons": _extract("REASONS"),
        }
