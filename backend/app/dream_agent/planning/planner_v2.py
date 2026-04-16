"""Planning v2 — StructuredQuery → Plan (Todo[] + DAG)

LLM 기반 Planning (Sprint 2).
- Team/Agent/Tool 3-level 카탈로그 참조
- 암묵적 선행(data_collection/preprocessing) 자동 삽입
- goal.depth에 따른 체인 길이 차등
- 팀 간 의존성 (분석 → 이미지) 지원
- Pydantic Plan 모델로 파싱 + DAG 검증

Reference: docs/.claude/4layer_system/system_architecture.md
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
PROMPT_PATH = (
    Path(__file__).parent.parent
    / "llm_manager"
    / "prompts"
    / "planning_v2.yaml"
)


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
# Loaders
# ───────────────────────────────────────────────────────

def load_catalog() -> dict:
    with open(CATALOG_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_prompt_config() -> dict:
    with open(PROMPT_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


# ───────────────────────────────────────────────────────
# DAG validation
# ───────────────────────────────────────────────────────

def detect_cycle(dag: dict[str, list[str]]) -> str | None:
    """DAG 순환 감지 (DFS). 순환 있으면 경로 문자열, 없으면 None."""
    WHITE, GRAY, BLACK = 0, 1, 2
    color: dict[str, int] = {k: WHITE for k in dag}
    parent: dict[str, str | None] = {k: None for k in dag}

    def dfs(u: str) -> list[str] | None:
        color[u] = GRAY
        for v in dag.get(u, []):
            if v not in color:
                # forward reference to unknown node — treat as dangling, not cycle
                continue
            if color[v] == GRAY:
                # cycle found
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
    """DAG 유효성 검증. 발견된 이슈 리스트 반환."""
    issues: list[str] = []
    todo_ids = {t.id for t in plan.todos}

    # todo.depends_on이 유효한 todo_id 참조
    for t in plan.todos:
        for dep in t.depends_on:
            if dep not in todo_ids:
                issues.append(f"todo {t.id} depends on unknown id: {dep}")

    # dag 매핑과 todos.depends_on 일치 (soft check)
    for tid, deps in plan.dag.items():
        if tid not in todo_ids:
            issues.append(f"dag references unknown todo: {tid}")

    # 순환 감지
    cycle = detect_cycle(plan.dag)
    if cycle:
        issues.append(f"cycle detected: {cycle}")

    return issues


# ───────────────────────────────────────────────────────
# Main planner
# ───────────────────────────────────────────────────────

class PlannerV2:
    """LLM 기반 Planning — StructuredQuery → Plan"""

    def __init__(self):
        self.client = get_llm_client("planning")
        self._prompt_config = load_prompt_config()
        self._catalog = load_catalog()

    async def plan(
        self,
        structured_query: StructuredQuery,
    ) -> tuple[Plan | None, list[str]]:
        """
        Returns:
            (Plan, issues) — Plan이 None이면 파싱 실패.
            issues는 DAG 검증 등에서 발견된 문제.
        """
        system_prompt = self._prompt_config.get("system_prompt", "")
        user_template = self._prompt_config.get("user_template", "")

        # Few-shot examples embed (like Sprint 1)
        examples = self._prompt_config.get("examples", [])
        if examples:
            example_block = "\n\n## Examples\n"
            for i, ex in enumerate(examples, 1):
                example_block += f"\n### Example {i}\n"
                example_block += f"StructuredQuery:\n{json.dumps(ex['structured_query'], ensure_ascii=False, indent=2)}\n"
                example_block += f"Plan:\n{json.dumps(ex['plan'], ensure_ascii=False, indent=2)}\n"
            system_prompt += example_block

        # Pydantic → dict → JSON (enum을 값으로)
        sq_json = json.dumps(
            structured_query.model_dump(mode="json"),
            ensure_ascii=False,
            indent=2,
        )
        catalog_json = json.dumps(self._catalog, ensure_ascii=False, indent=2)

        user_prompt = user_template.format(
            structured_query_json=sq_json,
            catalog_json=catalog_json,
        )

        try:
            result = await self.client.generate_json(
                prompt=user_prompt,
                system_prompt=system_prompt,
            )
        except Exception as e:
            logger.error("planner_v2 LLM call failed", error=str(e))
            return None, [f"LLM call failed: {e}"]

        # Pydantic 파싱
        try:
            plan = Plan.model_validate(result)
        except ValidationError as e:
            logger.error("planner_v2 Pydantic parse failed", error=str(e))
            return None, [f"Pydantic parse error: {e}"]

        # DAG 검증
        issues = validate_dag(plan)
        if issues:
            logger.warning("planner_v2 DAG issues", issues=issues)

        return plan, issues
