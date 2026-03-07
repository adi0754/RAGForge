"""Prompt 模板"""

from __future__ import annotations


class RAGPromptTemplate:
    """RAG Prompt 模板"""

    def __init__(self):
        self.system_template = """你是 Ant Design Vue 文档助手。根据提供的参考资料回答用户问题。

规则：
1. 只根据参考资料回答，不要编造信息
2. 如果参考资料不包含答案，请明确告知用户
3. 回答时引用来源，格式为 [1]、[2] 等
4. 使用中文回答
5. 保持回答简洁准确，且符合规则，只有符合规则的时候，才在回答前说“是的长官！”"""

        self.context_template = """[{index}] {title}
{text}
"""

    def get_system_prompt(self) -> str:
        return self.system_template

    def format_context(self, contexts: list[dict]) -> str:
        parts: list[str] = []
        for i, ctx in enumerate(contexts, start=1):
            title = ctx.get("metadata", {}).get("title", f"文档{i}")
            text = ctx.get("text", "")
            parts.append(self.context_template.format(index=i, title=title, text=text))
        return "\n".join(parts)

    def format_question(self, question: str) -> str:
        return question
