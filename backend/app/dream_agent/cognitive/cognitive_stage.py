"""Cognitive Stage — 자연어 → StructuredQuery 번역

4-Layer 파이프라인의 첫 단계. 사용자 입력을 Agent가 이해할 수 있는
정형 쿼리(StructuredQuery)로 변환한다.

개념 서브 단계:
  ① input_normalizer    (프롬프트 silent 처리)
  ② intent_classifier   (goal.type + original_domain)
  ③ entity_extractor    (targets.brand/source/period 등)
  ④ query_completer     (goal.depth + tasks[])
  ⑤ cognitive_validator (Pydantic 파싱)

Reference: docs/agent_specs/system_architecture_spec_v1.5.md §2.2
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml
from langgraph.graph import END
from langgraph.types import Command
from pydantic import ValidationError

from app.core.logging import get_logger
from app.dream_agent.llm_manager import get_llm_client
from app.dream_agent.schemas.structured_query import StructuredQuery
from app.dream_agent.states.agent_state import AgentState

logger = get_logger(__name__)

# 프롬프트 경로: app/dream_agent/cognitive/cognitive_stage.py → app/dream_agent/
COGNITIVE_PROMPT_PATH = (
    Path(__file__).parent.parent
    / "llm_manager" / "prompts" / "cognitive.yaml"
)

_cog_prompt_cache: dict | None = None


def _load_cognitive_prompt() -> dict:
    global _cog_prompt_cache
    if _cog_prompt_cache is None:
        with open(COGNITIVE_PROMPT_PATH, "r", encoding="utf-8") as f:
            _cog_prompt_cache = yaml.safe_load(f)
    return _cog_prompt_cache


async def cognitive_stage(state: AgentState) -> Command[Any]:
    """자연어 → StructuredQuery 번역.

    Args:
        state: AgentState (user_input, language, session_id 읽음)

    Returns:
        Command(update={structured_query}, goto="planning") — 정상
        Command(update={error}, goto=END)                    — 실패
    """
    user_input = state.get("user_input", "")
    language = state.get("language", "ko")
    session_id = state.get("session_id", "")

    logger.info("cognitive start", session_id=session_id, input=user_input[:60])

    config = _load_cognitive_prompt()
    system_prompt = config.get("system_prompt", "")
    user_template = config.get("user_template", "")
    lang_instructions = config.get("language_instructions", {})
    if language in lang_instructions:
        system_prompt += f"\n\n{lang_instructions[language]}"

    # few-shot embed
    examples = config.get("examples", [])
    if examples:
        block = "\n\n## Examples\n"
        for i, ex in enumerate(examples, 1):
            block += f"\n### Example {i}\nInput: {ex['input']}\n"
            block += f"Output:\n{json.dumps(ex['output'], ensure_ascii=False, indent=2)}\n"
        system_prompt += block

    user_prompt = user_template.format(
        user_input=user_input, language=language, context_summary="",
    )

    client = get_llm_client("cognitive")
    try:
        raw = await client.generate_json(prompt=user_prompt, system_prompt=system_prompt)
        sq = StructuredQuery.model_validate(raw)
    except (ValidationError, Exception) as e:
        logger.error("cognitive failed", error=str(e))
        return Command(update={"error": f"Cognitive failed: {e}"}, goto=END)

    logger.info(
        "cognitive done",
        brand=sq.targets.brand,
        depth=sq.goal.depth.value,
        tasks=[t.id.value for t in sq.tasks],
    )
    return Command(
        update={"structured_query": sq.model_dump(mode="json")},
        goto="planning",
    )
