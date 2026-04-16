"""System Graph v2 — 4-Layer LangGraph 조립

Cognitive → Planning → Execution → Response, Command hand-off 기반.

Sprint 4: in-memory 실행 (checkpointer 없이). Sprint 5+에서 AsyncPostgresSaver 연결.

Reference: docs/.claude/4layer_system/system_architecture.md  System Graph
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command
from pydantic import ValidationError

from app.core.logging import get_logger
from app.dream_agent.execution.executor_v2 import ExecutorV2
from app.dream_agent.llm_manager import get_llm_client
from app.dream_agent.models import ExecutionContext
from app.dream_agent.planning.planner_v2 import Plan, PlannerV2
from app.dream_agent.response.responder_v2 import ResponderV2
from app.dream_agent.schemas.execution_result import ExecutionResult
from app.dream_agent.schemas.response_payload import ResponsePayload
from app.dream_agent.schemas.structured_query import StructuredQuery
from app.dream_agent.states.agent_state_v2 import AgentStateV2

logger = get_logger(__name__)

COGNITIVE_PROMPT_PATH = (
    Path(__file__).parent.parent
    / "llm_manager" / "prompts" / "structured_query.yaml"
)


# ────────────────────────────────────────────────────────
# Cognitive node (LLM 호출 — structured_query.yaml 프롬프트)
# ────────────────────────────────────────────────────────

_cog_prompt_cache: dict | None = None


def _load_cognitive_prompt() -> dict:
    global _cog_prompt_cache
    if _cog_prompt_cache is None:
        with open(COGNITIVE_PROMPT_PATH, "r", encoding="utf-8") as f:
            _cog_prompt_cache = yaml.safe_load(f)
    return _cog_prompt_cache


async def cognitive_node_v2(state: AgentStateV2) -> Command[Any]:
    """자연어 → StructuredQuery 번역"""
    user_input = state.get("user_input", "")
    language = state.get("language", "ko")
    session_id = state.get("session_id", "")

    logger.info("cognitive_v2 start", session_id=session_id, input=user_input[:60])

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
        logger.error("cognitive_v2 failed", error=str(e))
        return Command(update={"error": f"Cognitive failed: {e}"}, goto=END)

    logger.info(
        "cognitive_v2 done",
        brand=sq.targets.brand,
        depth=sq.goal.depth.value,
        tasks=[t.id.value for t in sq.tasks],
    )
    return Command(
        update={"structured_query": sq.model_dump(mode="json")},
        goto="planning",
    )


# ────────────────────────────────────────────────────────
# Planning node
# ────────────────────────────────────────────────────────

async def planning_node_v2(state: AgentStateV2) -> Command[Any]:
    sq_dict = state.get("structured_query")
    if not sq_dict:
        return Command(update={"error": "no structured_query"}, goto=END)

    sq = StructuredQuery.model_validate(sq_dict)

    # tasks가 비어있으면 (ambiguous/factual) → planning skip → 바로 response
    if not sq.tasks:
        logger.info("planning_v2 skipped (empty tasks)", reason="ambiguity or factual_lookup")
        return Command(
            update={"plan": {"todos": [], "dag": {}, "teams_selected": [],
                             "plan_notes": "tasks 비어있음 — Planning skip"}},
            goto="response",
        )

    planner = PlannerV2()
    plan, issues = await planner.plan(sq)
    if plan is None:
        return Command(update={"error": f"Planning failed: {issues}"}, goto=END)

    logger.info(
        "planning_v2 done",
        teams=plan.teams_selected,
        todos=len(plan.todos),
        issues=len(issues),
    )
    return Command(
        update={"plan": plan.model_dump(mode="json")},
        goto="execution",
    )


# ────────────────────────────────────────────────────────
# Execution node
# ────────────────────────────────────────────────────────

async def execution_node_v2(state: AgentStateV2) -> Command[Any]:
    plan_dict = state.get("plan") or {}
    session_id = state.get("session_id", "e2e")

    # 빈 plan (ambiguity / factual_lookup) → 스킵
    if not plan_dict.get("todos"):
        logger.info("execution_v2 skipped (empty plan)")
        return Command(
            update={
                "execution_result": ExecutionResult(
                    plan_id=session_id,
                    overall_status="completed",
                ).model_dump(mode="json"),
            },
            goto="response",
        )

    plan = Plan.model_validate(plan_dict)
    executor = ExecutorV2()
    context = ExecutionContext(session_id=session_id, plan_id=session_id)
    result = await executor.execute(plan, context)

    logger.info(
        "execution_v2 done",
        phases=len(result.phase_timings),
        todos=len(result.todos),
        status=result.overall_status.value,
    )
    return Command(
        update={"execution_result": result.model_dump(mode="json")},
        goto="response",
    )


# ────────────────────────────────────────────────────────
# Response node
# ────────────────────────────────────────────────────────

async def response_node_v2(state: AgentStateV2) -> Command[Any]:
    sq_dict = state.get("structured_query") or {}
    exec_dict = state.get("execution_result") or {}

    if not sq_dict:
        return Command(update={"error": "no structured_query for response"}, goto=END)

    sq = StructuredQuery.model_validate(sq_dict)
    exec_result = ExecutionResult.model_validate(exec_dict) if exec_dict else ExecutionResult()

    responder = ResponderV2()
    payload: ResponsePayload = await responder.respond(sq, exec_result)

    logger.info(
        "response_v2 done",
        format=payload.format.value if hasattr(payload.format, "value") else payload.format,
        attachments=len(payload.attachments),
    )
    return Command(update={"response": payload.model_dump(mode="json")}, goto=END)


# ────────────────────────────────────────────────────────
# Graph builder
# ────────────────────────────────────────────────────────

def build_graph_v2():
    """4-Layer LangGraph 조립. Sprint 4는 in-memory (checkpointer 없음)."""
    g = StateGraph(AgentStateV2)
    g.add_node("cognitive", cognitive_node_v2)
    g.add_node("planning", planning_node_v2)
    g.add_node("execution", execution_node_v2)
    g.add_node("response", response_node_v2)

    g.add_edge(START, "cognitive")
    # Cognitive ~ Response 간은 Command(goto=...) 로 라우팅되므로
    # add_edge 불필요. compile 시 에러 방지 위해 명시 안 함.

    return g.compile()
