"""Route a question to retrieval agents and generate a grounded answer."""

import asyncio
import json
from pathlib import Path
from typing import Any

from agents.Structured_agent import structured_agent
from agents.Unstructured_agent import unstructured_agent
from tools.groq_provider import llm_call
from tools.laya_provider import get_default_provider

_PROMPT_PATH = Path(__file__).resolve().parents[1] / "prompts" / "answer_generation.txt"


class LogicPipeline:
    """Classify a question, gather context, and generate its final answer."""

    def __init__(self, query: str) -> None:
        if not isinstance(query, str) or not query.strip():
            raise ValueError("query must be a non-empty string")
        self.query = query.strip()

    async def run(self) -> dict[str, Any]:
        use_structured, use_unstructured = await self._select_agents()
        calls = []
        agent_names = []

        if use_structured:
            agent_names.append("structured")
            calls.append(("structured", structured_agent.run(self.query)))
        if use_unstructured:
            agent_names.append("unstructured")
            calls.append(("unstructured", unstructured_agent.run(self.query)))

        results = await asyncio.gather(*(call for _, call in calls))
        context = {
            name: result
            for (name, _), result in zip(calls, results)
        }
        prompt = _PROMPT_PATH.read_text(encoding="utf-8")
        prompt = prompt.replace("{query}", self.query)
        prompt = prompt.replace(
            "{context}", json.dumps(context, ensure_ascii=False, default=str, indent=2)
        )
        answer = await asyncio.to_thread(llm_call, prompt)
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError("Answer generation returned no text")
        return {
            "answer": answer.strip(),
            "agents_used": agent_names,
            "context": context,
        }

    async def _select_agents(self) -> tuple[bool, bool]:
        provider = get_default_provider()
        structured, unstructured = await asyncio.gather(
            provider.evaluate_binary_choice(
                context="Structured agent: generates a SQL query and retrieves matching rows from the final relational database.",
                question=self.query,
                choice_key="use_structured",
                instructions="Should the structured SQL agent be used to answer this question?",
                yes_criteria="Answering requires querying tables, columns, records, totals, or other structured relational data.",
                no_criteria="The question is about information in uploaded document text or does not require relational database records.",
            ),
            provider.evaluate_binary_choice(
                context="Unstructured agent: retrieves relevant passages from uploaded documents using the FAISS index.",
                question=self.query,
                choice_key="use_unstructured",
                instructions="Should the unstructured document-retrieval agent be used to answer this question?",
                yes_criteria="Answering requires searching or citing information in uploaded document text.",
                no_criteria="The question can be answered from structured relational data without document passages.",
            ),
        )
        return self._is_yes_no(structured), self._is_yes_no(unstructured)

    @staticmethod
    def _is_yes_no(decision: str) -> bool:
        normalized = decision.strip().lower()
        if normalized == "yes":
            return True
        if normalized == "no":
            return False
        raise RuntimeError(f"Laya agent selection failed: {decision}")