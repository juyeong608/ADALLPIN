"""Report Writer — 인사이트 기반 마케팅 분석 보고서 생성 (LLM)."""

from __future__ import annotations

import json
from typing import Any

from app.core.logging import get_logger
from app.dream_agent.llm_manager.client import get_llm_client
from app.dream_agent.models import ExecutionContext
from app.dream_agent.tools.base_tool import BaseTool
from app.dream_agent.tools.shared.helpers import find_in_previous

logger = get_logger(__name__)

SYSTEM_PROMPT = "당신은 한국 뷰티 브랜드의 마케팅 분석 보고서를 작성하는 전문 카피라이터입니다."

USER_TEMPLATE = """아래 인사이트와 데이터를 바탕으로 한국어 마케팅 분석 보고서를 작성하세요.

[감성 분포]
{sentiment}

[상위 키워드]
{keywords}

[핵심 인사이트]
{insights}

구성:
1. 핵심 성과 요약 (2~3문장)
2. 원인 분석 (감성/키워드 근거)
3. 다음 액션 권고 (3가지, 불릿 포인트)

마크다운 사용 가능. 분량: 500자 내외."""


class ReportWriter(BaseTool):
    async def execute(
        self,
        params: dict[str, Any],
        context: ExecutionContext,
    ) -> dict[str, Any]:
        previous = context.previous_results or {}
        sentiment = find_in_previous(previous, "sentiment_distribution") or {}
        keywords = find_in_previous(previous, "top_keywords") or []
        insights = find_in_previous(previous, "insights") or []

        prompt = USER_TEMPLATE.format(
            sentiment=json.dumps(sentiment, ensure_ascii=False),
            keywords=json.dumps(keywords, ensure_ascii=False),
            insights=json.dumps(insights, ensure_ascii=False, indent=2),
        )

        client = get_llm_client("execution")
        text = await client.generate(prompt=prompt, system_prompt=SYSTEM_PROMPT)

        logger.info("report_writer completed", length=len(text))

        return {
            "report_text": text,
            "word_count": len(text.split()),
            "char_count": len(text),
        }
