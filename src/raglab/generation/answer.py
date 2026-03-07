"""答案生成 + Citation 提取"""

from __future__ import annotations

import re
from typing import Any

from .llm import LLMClient
from .prompt import RAGPromptTemplate


class AnswerGenerator:
    """答案生成器"""

    def __init__(self, llm_client: LLMClient, prompt_template: RAGPromptTemplate | None = None):
        self.llm_client = llm_client
        self.prompt_template = prompt_template or RAGPromptTemplate()

    def generate(self, question: str, contexts: list[dict]) -> dict[str, Any]:
        system = self.prompt_template.get_system_prompt()
        context_str = self.prompt_template.format_context(contexts)
        formatted_question = self.prompt_template.format_question(question)

        answer = self.llm_client.generate(
            prompt=formatted_question,
            context=context_str,
            system=system,
        )

        citations = self._extract_citations(answer)
        return {"answer": answer, "citations": citations, "contexts": contexts}

    def _extract_citations(self, text: str) -> list[int]:
        matches = re.findall(r"\[(\d+)\]", text)
        return sorted({int(m) for m in matches})
