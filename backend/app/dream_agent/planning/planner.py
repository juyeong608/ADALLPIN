"""Planner — StructuredQuery → Plan (Todo[] + DAG)

3계층 프롬프트 (Sprint 9-2):
  Stage 1: team_selector  — "어느 팀?"
  Stage 2: agent_selector — "팀 내 어떤 Agent?"
  Stage 3: todo_builder   — "Agent의 Tool로 Todo + DAG"

각 단계 프롬프트가 분리되어 LLM이 관련 정보만 봄 → 집중도 향상.

Reference: docs/.claude/4layer_system/sprint9_hierarchical_plan_260417.md
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field, ValidationError

from app.core.logging import get_logger
from app.dream_agent.llm_manager import get_llm_client
from app.dream_agent.schemas.structured_query import StructuredQuery

logger = get_logger(__name__)

# Paths
CATALOG_PATH = Path(__file__).parent / "catalog" / "team_catalog.yaml"
PROMPTS_DIR = Path(__file__).parent.parent / "llm_manager" / "prompts"


# ───────────────────────────────────────────────────────
# Pydantic models (Plan output)
# ───────────────────────────────────────────────────────

class PlannedTodo(BaseModel):
    """Planning이 생성하는 단일 Todo (Execution이 소비)"""
    id: str
    task_type: str
    team: str | None = None
    agent: str | None = None
    tool: str | None = None
    tool_params: dict[str, Any] = Field(default_factory=dict)
    depends_on: list[str] = Field(default_factory=list)
    priority: int = 1
    rationale: str = ""


class Plan(BaseModel):
    """Planning 산출물"""
    teams_selected: list[str] = Field(default_factory=list)
    todos: list[PlannedTodo] = Field(default_factory=list)
    dag: dict[str, list[str]] = Field(default_factory=dict)
    plan_notes: str = ""


# ───────────────────────────────────────────────────────
# DAG validation
# ───────────────────────────────────────────────────────

def detect_cycle(dag: dict[str, list[str]]) -> str | None:
    WHITE, GRAY, BLACK = 0, 1, 2
    color: dict[str, int] = {k: WHITE for k in dag}
    parent: dict[str, str | None] = {k: None for k in dag}

    def dfs(u: str) -> list[str] | None:
        color[u] = GRAY
        for v in dag.get(u, []):
            if v not in color:
                continue
            if color[v] == GRAY:
                path = [v, u]
                x = parent[u]
                while x is not None and x != v:
                    path.append(x)
                    x = parent[x]
                if x == v:
                    path.append(v)
                return list(reversed(path))
            if color[v] == WHITE:
                parent[v] = u
                found = dfs(v)
                if found:
                    return found
        color[u] = BLACK
        return None

    for node in list(color.keys()):
        if color[node] == WHITE:
            cyc = dfs(node)
            if cyc:
                return " -> ".join(cyc)
    return None


def validate_dag(plan: Plan) -> list[str]:
    issues: list[str] = []
    todo_ids = {t.id for t in plan.todos}
    for t in plan.todos:
        for dep in t.depends_on:
            if dep not in todo_ids:
                issues.append(f"todo {t.id} depends on unknown id: {dep}")
    for tid, deps in plan.dag.items():
        if tid not in todo_ids:
            issues.append(f"dag references unknown todo: {tid}")
    cycle = detect_cycle(plan.dag)
    if cycle:
        issues.append(f"cycle detected: {cycle}")
    return issues


# ───────────────────────────────────────────────────────
# Prompt loader
# ───────────────────────────────────────────────────────

_prompt_cache: dict[str, dict] = {}


def _load_stage_prompt(stage_file: str) -> dict:
    if stage_file not in _prompt_cache:
        path = PROMPTS_DIR / stage_file
        with open(path, "r", encoding="utf-8") as f:
            _prompt_cache[stage_file] = yaml.safe_load(f)
    return _prompt_cache[stage_file]


def _build_prompt(config: dict, template_vars: dict) -> tuple[str, str]:
    """프롬프트 config에서 system_prompt + user_prompt 구성."""
    system_prompt = config.get("system_prompt", "")

    # few-shot embed
    examples = config.get("examples", [])
    if examples:
        block = "\n\n## Examples\n"
        for i, ex in enumerate(examples, 1):
            block += f"\n### Example {i}\n"
            block += f"Input:\n{json.dumps(ex.get('input', {}), ensure_ascii=False, indent=2)}\n"
            block += f"Output:\n{json.dumps(ex.get('output', {}), ensure_ascii=False, indent=2)}\n"
        system_prompt += block

    user_template = config.get("user_template", "")
    user_prompt = user_template.format(**template_vars)

    return system_prompt, user_prompt


# ───────────────────────────────────────────────────────
# Catalog helpers
# ───────────────────────────────────────────────────────

def _load_catalog() -> dict:
    with open(CATALOG_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def _get_teams_summary(catalog: dict) -> list[dict]:
    """팀 요약 리스트 (Stage 1용)."""
    teams = catalog.get("teams", {}) or {}
    return [
        {"name": name, "description": data.get("description", "")}
        for name, data in teams.items()
    ]


def _get_team_agents(catalog: dict, teams_selected: list[str]) -> dict:
    """선택 팀의 Agent 목록 (Stage 2용)."""
    result: dict[str, list[dict]] = {}
    teams = catalog.get("teams", {}) or {}
    for team_name in teams_selected:
        team_data = teams.get(team_name, {})
        agents = team_data.get("agents", {}) or {}
        result[team_name] = [
            {
                "name": agent_name,
                "description": agent_data.get("description", ""),
                "handles_tasks": agent_data.get("handles_tasks", []),
            }
            for agent_name, agent_data in agents.items()
        ]
    return result


def _get_agent_tools(catalog: dict, agents_selected: list[str]) -> dict:
    """선택 Agent의 Tool 상세 (Stage 3용)."""
    result: dict[str, dict] = {}
    teams = catalog.get("teams", {}) or {}
    for team_data in teams.values():
        agents = team_data.get("agents", {}) or {}
        for agent_name, agent_data in agents.items():
            if agent_name in agents_selected:
                result[agent_name] = {
                    "description": agent_data.get("description", ""),
                    "tools": agent_data.get("tools", []),
                }
    return result


# ───────────────────────────────────────────────────────
# Main Planner (3계층)
# ───────────────────────────────────────────────────────

class Planner:
    """3계층 LLM 기반 Planning — StructuredQuery → Plan"""

    def __init__(self):
        self.client = get_llm_client("planning")
        self._catalog = _load_catalog()

    async def plan(
        self,
        structured_query: StructuredQuery,
    ) -> tuple[Plan | None, list[str]]:
        sq_json = json.dumps(
            structured_query.model_dump(mode="json"),
            ensure_ascii=False, indent=2,
        )

        # ── Stage 1: 팀 선택 ──
        teams_selected = await self._select_teams(sq_json)
        logger.info("planning stage1 done", teams=teams_selected)

        if not teams_selected:
            return Plan(
                teams_selected=[],
                todos=[],
                dag={},
                plan_notes="팀 선택 0 — factual_lookup 또는 ambiguity",
            ), []

        # ── Stage 2: Agent 선택 ──
        agents_selected = await self._select_agents(sq_json, teams_selected)
        logger.info("planning stage2 done", agents=agents_selected)

        if not agents_selected:
            return Plan(
                teams_selected=teams_selected,
                todos=[],
                dag={},
                plan_notes="Agent 선택 0",
            ), ["no agents selected"]

        # ── Stage 3: Todo + DAG 생성 ──
        plan = await self._build_todos(sq_json, agents_selected)
        if plan is None:
            return None, ["stage3 todo_builder failed"]

        plan.teams_selected = teams_selected
        logger.info(
            "planning stage3 done",
            teams=plan.teams_selected,
            todos=len(plan.todos),
        )

        # DAG 검증
        issues = validate_dag(plan)
        if issues:
            logger.warning("planner DAG issues", issues=issues)

        return plan, issues

    # ── Stage 1 ──

    async def _select_teams(self, sq_json: str) -> list[str]:
        config = _load_stage_prompt("planning_stage1_team.yaml")
        teams_summary = _get_teams_summary(self._catalog)

        system_prompt, user_prompt = _build_prompt(config, {
            "structured_query_json": sq_json,
            "teams_json": json.dumps(teams_summary, ensure_ascii=False, indent=2),
        })

        try:
            result = await self.client.generate_json(
                prompt=user_prompt, system_prompt=system_prompt,
            )
            return result.get("teams_selected", []) or []
        except Exception as e:
            logger.error("stage1 team_selector failed", error=str(e))
            return []

    # ── Stage 2 ──

    async def _select_agents(self, sq_json: str, teams_selected: list[str]) -> list[str]:
        config = _load_stage_prompt("planning_stage2_agent.yaml")
        team_agents = _get_team_agents(self._catalog, teams_selected)

        system_prompt, user_prompt = _build_prompt(config, {
            "structured_query_json": sq_json,
            "team_agents_json": json.dumps(team_agents, ensure_ascii=False, indent=2),
        })

        try:
            result = await self.client.generate_json(
                prompt=user_prompt, system_prompt=system_prompt,
            )
            return result.get("agents_selected", []) or []
        except Exception as e:
            logger.error("stage2 agent_selector failed", error=str(e))
            return []

    # ── Stage 3 ──

    async def _build_todos(self, sq_json: str, agents_selected: list[str]) -> Plan | None:
        config = _load_stage_prompt("planning_stage3_todo.yaml")
        agent_tools = _get_agent_tools(self._catalog, agents_selected)

        system_prompt, user_prompt = _build_prompt(config, {
            "structured_query_json": sq_json,
            "agent_tools_json": json.dumps(agent_tools, ensure_ascii=False, indent=2),
        })

        try:
            result = await self.client.generate_json(
                prompt=user_prompt, system_prompt=system_prompt,
            )
        except Exception as e:
            logger.error("stage3 todo_builder LLM failed", error=str(e))
            return None

        try:
            plan = Plan.model_validate(result)
            return plan
        except ValidationError as e:
            logger.error("stage3 todo_builder parse failed", error=str(e))
            return None
