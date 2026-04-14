"""Summary Generator — 분석 결과 전체를 한 문장 요약 (LLM)."""

from __future__ import annotations

import json
from typing import Any

from app.core.logging import get_logger
from app.dream_agent.llm_manager.client import get_llm_client
from app.dream_agent.models import ExecutionContext
from app.dream_agent.tools.base_tool import BaseTool

logger = get_logger(__name__)

SYSTEM_PROMPT = "당신은 마케팅 분석 결과를 한 문장으로 간결하게 요약하는 전문가입니다."

USER_TEMPLATE = """다음 분석 결과 전체를 한국어 한 문장({max_length}자 이내)으로 요약하세요.
중요한 수치와 키워드는 반드시 포함하세요. 따옴표, 줄바꿈 금지.

[결과]
{payload}"""


class SummaryGenerator(BaseTool):
    async def execute(
        self,
        params: dict[str, Any],
        context: ExecutionContext,
    ) -> dict[str, Any]:
        merged = self.merge_params(params)
        max_length = int(merged.get("max_length", 100))

        previous = context.previous_results or {}
        payload = self._collect_payload(previous)

        prompt = USER_TEMPLATE.format(
            max_length=max_length,
            payload=json.dumps(payload, ensure_ascii=False, default=str)[:3000],
        )

        client = get_llm_client("execution")
        summary = await client.generate(prompt=prompt, system_prompt=SYSTEM_PROMPT)
        summary = summary.strip().strip('"').splitlines()[0][:max_length]

        logger.info("summary_generator completed", length=len(summary))

        return {"summary": summary}

    @staticmethod
    def _collect_payload(previous: dict) -> dict:
        """이전 결과 중 요약에 쓸만한 키만 추림."""
        keep = ["sentiment_distribution", "top_keywords", "insights", "report_text"]
        out: dict = {}
        for result in previous.values():
            data = result.get("data") if isinstance(result, dict) else None
            src = data if isinstance(data, dict) else (result if isinstance(result, dict) else {})
            for k in keep:
                if k in src and k not in out:
                    out[k] = src[k]
        return out
