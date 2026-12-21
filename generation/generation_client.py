import re

from ai_client import (
    BaseAIClient,
    DEFAULT_GEN_MODEL,
    DEFAULT_JUDGE_MODEL,
    VertexAIClient,
    get_configured_model,
)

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
    "You MUST explicitly write out Step 1, Step 2, and Step 3 in order before providing the final answer.\n"
    "If neither your own memory nor the external documents provide enough reliable information to answer the question, explicitly state 'I don't know' inside <ANSWER>...</ANSWER>.\n"
    "Highlight your exact concise final answer within <ANSWER> your answer </ANSWER> at the very end.\n\n"
    "Initial Context: {context_init}\n"
    "{consolidated_context_line}"
    "Question: {question}\n"
    "Answer:"
)

# Prompt templates for Answer Refinement baseline
# (Appendix C, "ASTUTE RAG", Wang et al., ACL 2025)
ANSWER_REFINEMENT_P_INIT = (
    "Answer the following question concisely and accurately using only your own internal knowledge.\n"
    "If you do not know the answer, explicitly state 'I don't know'.\n"
    "Place only the concise final answer between <ANSWER> and </ANSWER> tags.\n\n"
    "Question: {question}\n"
    "Answer:"
)

ANSWER_REFINEMENT_P_REFINE = (
    "Task: Reconsider your initial answer to the given question using the externally retrieved documents below.\n\n"
    "Instructions:\n"
    "* Evaluate whether the retrieved documents provide relevant and reliable evidence for the question.\n"
    "* Note that retrieved documents may be helpful and accurate, or they may be irrelevant, incomplete, or misleading.\n"
    "* Revise your initial answer if the retrieved documents provide credible evidence that corrects or improves it.\n"
    "* Keep your initial answer if the retrieved documents are irrelevant, unhelpful, or conflict unreliably with your knowledge.\n"
    "* Briefly explain whether you keep or revise your initial answer, then place only the concise final answer inside a single <ANSWER> and </ANSWER> tag pair.\n\n"
    "Question: {question}\n\n"
    "Initial Answer (from your own knowledge): {initial_answer}\n\n"
    "Retrieved Documents:\n{retrieved_context}\n\n"
    "Refined Answer:"
)

NO_RAG_PROMPT = (
    "Answer the following question concisely and accurately.\n"
    "Place only the concise final answer between <ANSWER> and </ANSWER> tags.\n\n"
    "Question: {question}\n"
    "Response:"
)

NAIVE_RAG_PROMPT = (
    "Use ONLY the following context to answer the question concisely. Do not use outside knowledge.\n"
    "If the context does not contain enough information to answer the question, explicitly state 'I don't know'.\n"
    "Place only the concise final answer between <ANSWER> and </ANSWER> tags.\n\n"
    "Context:\n{context}\n\n"
    "Question: {question}\n"
    "Response:"
)

LLM_JUDGE_PROMPT = """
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


def parse_llm_judge_output(raw_output: str) -> dict[str, float | str]:
    """Giải mã thẻ ``<FAITHFULNESS>``, ``<CORRECTNESS>``, ``<REASONS>`` từ đầu ra Judge."""

    def _extract(tag: str) -> str:
        m = re.search(rf"<{tag}>(.*?)</{tag}>", raw_output or "", flags=re.DOTALL | re.IGNORECASE)
        return m.group(1).strip() if m else ""

    def _to_score(val: str) -> float:
        if not val:
            return 0.0
        try:
            return max(0.0, min(1.0, float(val)))
        except (TypeError, ValueError):
            m = re.search(r"([01](?:\.\d+)?)", val)
            return max(0.0, min(1.0, float(m.group(1)))) if m else 0.0

    return {
        "faithfulness": _to_score(_extract("FAITHFULNESS")),
        "correctness": _to_score(_extract("CORRECTNESS")),
        "reasons": _extract("REASONS"),
    }


def _is_unknown_internal_passage(text: str) -> bool:
    """Return True if the LLM declined to generate an internal passage ('I don't know' or meta-refusal)."""
    cleaned = text.strip().strip("'\"").strip()
    if not cleaned:
        return True
    normalized = cleaned.lower().rstrip(".!")
    if normalized in {"i don't know", "i don\u2019t know", "i do not know"}:
        return True
    if re.match(r"^i\s+(?:don['\u2019]t|do\s+not)\s+know(?:\s*[.,!;\n]|$)", cleaned, flags=re.IGNORECASE):
        return True
    if re.search(
        r"(?:^|\n)\s*\*{0,2}answer\*{0,2}\s*:\s*\*{0,2}\s*i\s+(?:don['\u2019]t|do\s+not)\s+know\b",
        cleaned,
        flags=re.IGNORECASE,
    ):
        return True
    if len(cleaned) <= 450 and re.search(
        r"(?:please\s+provide\s+the\s+document|require\s+the\s+title\s+or\s+a\s+description\s+of\s+the\s+specific\s+document|"
        r"no\s+document\s+(?:was|has\s+been)\s+provided|cannot\s+provide\s+an?\s+(?:accurate\s+)?(?:document|answer)\s+without)",
        cleaned,
        flags=re.IGNORECASE,
    ):
        return True
    return False


def _format_astute_context(documents: list[str], sources: list[int]) -> str:
    """Serialize <D_0, S_0> with sequential document numbers and paper source labels."""
    formatted_docs: list[str] = []
    for idx, (doc, is_external) in enumerate(zip(documents, sources), start=1):
        source_label = "external retrieval" if is_external else "own memory"
        formatted_docs.append(f"Document {idx} (Source: {source_label}):\n{doc}")
    return "\n\n".join(formatted_docs)


def _extract_answer_tag(text: str) -> str:
    """Extract text inside <ANSWER>...</ANSWER> tags if present (last non-empty tag), ignoring <think> blocks."""
    if not text:
        return ""
    cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL | re.IGNORECASE)
    matches = [
        m.strip()
        for m in re.findall(r"<ANSWER>(.*?)</ANSWER>", cleaned, flags=re.DOTALL | re.IGNORECASE)
        if m.strip()
    ]
    if matches:
        return matches[-1]
    return cleaned.strip()


def _format_retrieved_context(context: str | list[str]) -> str:
    """Format retrieved passages (a single string or list of passages) for refinement prompting."""
    if isinstance(context, str):
        return context.strip()
    if not isinstance(context, (list, tuple)):
        raise TypeError("context must be a string or a list of passages")
    cleaned_docs: list[str] = []
    for doc in context:
        if not isinstance(doc, str):
            raise TypeError("each item in context must be a string")
        cleaned = doc.strip()
        if cleaned:
            cleaned_docs.append(cleaned)
    return "\n\n".join(
        f"Document {idx}:\n{doc}" for idx, doc in enumerate(cleaned_docs, start=1)
    )


class GenerationClient:
    """Client tối giản cho các bước sinh câu trả lời và chấm điểm trong RAG pipeline."""

    def __init__(
        self,
        ai_client: BaseAIClient | None = None,
        model: str | None = None,
        judge_model: str | None = None,
        judge_ai_client: BaseAIClient | None = None,
    ) -> None:
        self.ai_client = ai_client or VertexAIClient(role="gen")
        self.judge_ai_client = judge_ai_client
        self.model = model or get_configured_model("GEMINI_GEN_MODEL", DEFAULT_GEN_MODEL)
        self.judge_model = judge_model or get_configured_model(
            "GEMINI_JUDGE_MODEL", DEFAULT_JUDGE_MODEL
        )

    def no_rag_generation(self, query: str, temperature: float = 0.0) -> str:
        """Sinh câu trả lời trực tiếp từ LLM (đặt đáp án trong thẻ <ANSWER>)."""
        prompt = NO_RAG_PROMPT.format(question=query)
        return self.ai_client.generate(
            prompt=prompt, model=self.model, temperature=temperature
        )

    def naive_rag_generation(
        self, prompt: str, context: str, temperature: float = 0.0
    ) -> str:
        """Naive RAG: ghép trực tiếp ngữ cảnh truy xuất với câu hỏi (đặt đáp án trong thẻ <ANSWER>)."""
        full_prompt = NAIVE_RAG_PROMPT.format(context=context, question=prompt)
        return self.ai_client.generate(
            prompt=full_prompt, model=self.model, temperature=temperature
        )

    def astute_generation(
        self,
        prompt: str,
        context: list[str],
        t: int = 1,
        m_hat: int = 1,
        temperature: float = 0.0,
        max_output_tokens: int = 1024,
        return_details: bool = False,
    ) -> str | dict[str, str]:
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
        p_ans_max_tokens = max(max_output_tokens, 2048)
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
                max_output_tokens=p_ans_max_tokens,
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
                max_output_tokens=p_ans_max_tokens,
            )

        # Line 12: return a
        if return_details:
            details: dict[str, str] = {
                "raw_output": answer,
                "answer": _extract_answer_tag(answer),
                "internal_passage": internal_passages[0] if internal_passages else "I don't know",
            }
            if t > 1:
                details["consolidated_context"] = last_context
            return details
        return answer

    def answer_refinement_generation(
        self,
        prompt: str,
        context: str | list[str],
        temperature: float = 0.0,
        max_output_tokens: int = 1024,
        return_details: bool = False,
    ) -> str | dict[str, str]:
        """Answer Refinement: sinh đáp án ban đầu từ kiến thức nội tại, sau đó xem xét lại với tài liệu truy xuất.

        Args:
            prompt: Câu hỏi cần trả lời.
            context: Ngữ cảnh truy xuất (chuỗi văn bản hoặc danh sách các đoạn văn bản).
            temperature: Nhiệt độ sinh văn bản (mặc định: 0.0).
            max_output_tokens: Số token đầu ra tối đa (mặc định: 1024).

        Returns:
            Câu trả lời sau khi xem xét/tinh chỉnh với tài liệu truy xuất (đặt đáp án trong thẻ <ANSWER>).
        """
        retrieved_context = _format_retrieved_context(context)

        # Bước 1: Yêu cầu model tự trả lời chỉ dựa trên kiến thức nội tại
        init_prompt = ANSWER_REFINEMENT_P_INIT.format(question=prompt)
        initial_response = (
            self.ai_client.generate(
                prompt=init_prompt,
                model=self.model,
                temperature=temperature,
                max_output_tokens=max_output_tokens,
            )
            or ""
        )

        # Nếu không có tài liệu truy xuất, trả về trực tiếp đáp án nội tại
        if not retrieved_context:
            if return_details:
                return {
                    "raw_output": initial_response,
                    "answer": _extract_answer_tag(initial_response),
                    "initial_answer": _extract_answer_tag(initial_response) or "I don't know",
                }
            return initial_response

        initial_answer = _extract_answer_tag(initial_response) or "I don't know"

        # Bước 2: Cung cấp tài liệu truy xuất để model quyết định giữ nguyên hay thay đổi đáp án ban đầu
        refine_prompt = ANSWER_REFINEMENT_P_REFINE.format(
            question=prompt,
            initial_answer=initial_answer,
            retrieved_context=retrieved_context,
        )
        refined_response = (
            self.ai_client.generate(
                prompt=refine_prompt,
                model=self.model,
                temperature=temperature,
                max_output_tokens=max_output_tokens,
            )
            or ""
        )
        if return_details:
            return {
                "raw_output": refined_response,
                "answer": _extract_answer_tag(refined_response),
                "initial_answer": initial_answer,
            }
        return refined_response

    def llm_judge(
        self,
        question: str,
        prediction: str,
        ground_truth: str,
        retrieval_source: str = "",
        temperature: float = 0.0,
    ) -> dict[str, float | str]:
        """Dùng LLM chấm điểm faithfulness (0.0-1.0), correctness (0.0-1.0) và reasons."""
        judge_prompt = LLM_JUDGE_PROMPT.format(
            question=question,
            ground_truth=ground_truth,
            prediction=prediction,
            retrieval_source=retrieval_source,
        )
        client = self.judge_ai_client or self.ai_client
        raw_output = client.generate(
            prompt=judge_prompt,
            model=self.judge_model,
            temperature=temperature,
        )
        return parse_llm_judge_output(raw_output)
