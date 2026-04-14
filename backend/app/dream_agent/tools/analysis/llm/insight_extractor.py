"""Insight Extractor — LLM으로 분석 결과에서 인사이트 도출.

입력: sentiment_distribution + top_keywords
출력: insights (list[{title, description, importance, evidence}])
"""

from __future__ import annotations

import json
from typing import Any

from app.core.logging import get_logger
from app.dream_agent.llm_manager.client import get_llm_client
from app.dream_agent.models import ExecutionContext
from app.dream_agent.tools.base_tool import BaseTool
from app.dream_agent.tools.shared.helpers import find_in_previous

logger = get_logger(__name__)

SYSTEM_PROMPT = "당신은 한국 화장품/뷰티 브랜드의 마케팅 분석 전문가입니다. 데이터 기반의 간결하고 실행 가능한 인사이트를 제공합니다."

USER_TEMPLATE = """다음 리뷰 분석 결과를 바탕으로 마케팅 관점의 핵심 인사이트 {max_insights}개를 JSON으로 추출하세요.

[감성 분포]
{sentiment}

[상위 키워드]
{keywords}

출력 형식 (반드시 유효한 JSON):
{{
  "insights": [
    {{
      "title": "간결한 인사이트 제목 (20자 이내)",
      "description": "인사이트 설명 (2~3문장)",
      "importance": "high | medium | low",
      "evidence": "근거가 된 데이터 언급"
    }}
  ]
}}"""


class InsightExtractor(BaseTool):
    async def execute(
        self,
        params: dict[str, Any],
        context: ExecutionContext,
    ) -> dict[str, Any]:
        merged = self.merge_params(params)
        max_insights = int(merged.get("max_insights", 5))

        previous = context.previous_results or {}
        sentiment = find_in_previous(previous, "sentiment_distribution") or {}
        keywords = find_in_previous(previous, "top_keywords") or []

        prompt = USER_TEMPLATE.format(
            max_insights=max_insights,
            sentiment=json.dumps(sentiment, ensure_ascii=False),
            keywords=json.dumps(keywords, ensure_ascii=False),
        )

        client = get_llm_client("execution")
        result = await client.generate_json(
            prompt=prompt,
            system_prompt=SYSTEM_PROMPT,
        )

        insights = result.get("insights", []) if isinstance(result, dict) else []

        logger.info("insight_extractor completed", count=len(insights))

        return {
            "insights": insights,
            "count": len(insights),
        }
