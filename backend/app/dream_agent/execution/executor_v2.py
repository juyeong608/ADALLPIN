"""Executor v2 — DAG 기반 Todo 병렬 실행 엔진

입력: Plan (Todo[] + DAG)
출력: ExecutionResult (todo_id → TodoResult)

실행 전략:
  1. DAG에서 depends_on 전부 완료된 todo들을 "phase"로 그룹핑
  2. 각 phase 내부는 asyncio.gather로 병렬 실행
  3. 실패 시 즉시 halt (POC 방침, spec §2.4)

Tool 실행:
  - implemented → ToolRegistry로 실제 Tool 인스턴스 호출
  - stub        → mock_tools.mock_result() 반환

Reference: docs/.claude/4layer_system/system_architecture.md  Execution Layer
"""

from __future__ import annotations

import asyncio
import time
from typing import Any

from app.core.logging import get_logger
from app.dream_agent.execution.agent_pool import get_agent_pool
from app.dream_agent.execution.mock_tools import mock_result
from app.dream_agent.models import ExecutionContext
from app.dream_agent.planning.planner_v2 import Plan, PlannedTodo
from app.dream_agent.schemas.execution_result import (
    ExecutionResult,
    TodoResult,
    TodoStatus,
)

logger = get_logger(__name__)


# ────────────────────────────────────────────────────────
# DAG → Phase 변환
# ────────────────────────────────────────────────────────

def build_phases(plan: Plan) -> list[list[str]]:
    """Plan의 DAG로부터 실행 phase 리스트 생성.

    각 phase는 병렬 실행 가능한 todo_id 그룹.
    """
    todo_by_id: dict[str, PlannedTodo] = {t.id: t for t in plan.todos}
    remaining = set(todo_by_id.keys())
    completed: set[str] = set()
    phases: list[list[str]] = []

    while remaining:
        # depends_on이 전부 completed에 들어간 todo들
        ready = [
            tid for tid in remaining
            if all(dep in completed for dep in todo_by_id[tid].depends_on)
        ]
        if not ready:
            # cycle or dangling dependency
            logger.error("DAG stuck — unresolvable deps", remaining=list(remaining))
            break
        phases.append(sorted(ready))
        for tid in ready:
            completed.add(tid)
            remaining.discard(tid)

    return phases


# ────────────────────────────────────────────────────────
# 단일 Todo 실행
# ────────────────────────────────────────────────────────

async def _run_single_todo(
    todo: PlannedTodo,
    context: ExecutionContext,
    previous_results: dict[str, TodoResult],
) -> TodoResult:
    """단일 Todo 실행 — real or mock"""
    pool = get_agent_pool()
    agent_name = todo.agent or ""
    tool_name = todo.tool or ""
    started = time.time()

    # factual_lookup 등 tool 없는 todo → SKIPPED
    if not tool_name:
        return TodoResult(
            todo_id=todo.id,
            task_type=todo.task_type,
            tool=None,
            agent=agent_name or None,
            status=TodoStatus.SKIPPED,
            data={"reason": "no tool assigned"},
            is_mock=False,
            started_at=started,
            ended_at=started,
            duration_ms=0.0,
        )

    is_stub = pool.is_tool_stub(agent_name, tool_name)
    is_implemented = pool.is_tool_implemented(agent_name, tool_name)

    # 선행 결과를 context에 실어주기 (Tool이 참조 가능)
    ctx = context.model_copy(
        update={
            "previous_results": {
                **(context.previous_results or {}),
                **{tid: r.data for tid, r in previous_results.items()},
            }
        }
    )

    try:
        if is_implemented:
            # 실재 Tool
            tool_inst = pool.get_real_tool(tool_name)
            if tool_inst is None:
                raise RuntimeError(f"Real tool '{tool_name}' load failed")
            # 선행 결과에서 필요한 입력 주입 (best-effort)
            params = _inject_prev_outputs(todo.tool_params, previous_results)
            data = await tool_inst.execute(params, ctx)
            is_mock = False
        elif is_stub:
            # Mock
            data = mock_result(tool_name, todo.tool_params)
            is_mock = True
        else:
            raise RuntimeError(
                f"Tool '{tool_name}' under agent '{agent_name}' neither implemented nor stub"
            )

        ended = time.time()
        return TodoResult(
            todo_id=todo.id,
            task_type=todo.task_type,
            tool=tool_name,
            agent=agent_name,
            status=TodoStatus.COMPLETED,
            data=data if isinstance(data, dict) else {"result": data},
            is_mock=is_mock,
            started_at=started,
            ended_at=ended,
            duration_ms=(ended - started) * 1000,
        )

    except Exception as e:
        ended = time.time()
        logger.error("Todo execution failed", todo_id=todo.id, tool=tool_name, error=str(e))
        return TodoResult(
            todo_id=todo.id,
            task_type=todo.task_type,
            tool=tool_name,
            agent=agent_name,
            status=TodoStatus.FAILED,
            data={},
            error=f"{type(e).__name__}: {e}",
            is_mock=False,
            started_at=started,
            ended_at=ended,
            duration_ms=(ended - started) * 1000,
        )


def _inject_prev_outputs(
    params: dict[str, Any],
    previous_results: dict[str, TodoResult],
) -> dict[str, Any]:
    """선행 Todo의 produces 출력을 현재 Tool params에 주입 (key match).

    예: text_preprocessor가 normalized_data를 요구하면
        format_normalizer의 result['normalized_data']를 찾아서 주입.
    """
    merged = dict(params)
    for r in previous_results.values():
        if r.status != TodoStatus.COMPLETED:
            continue
        if not isinstance(r.data, dict):
            continue
        for k, v in r.data.items():
            if k.startswith("_"):
                continue
            merged.setdefault(k, v)
    return merged


# ────────────────────────────────────────────────────────
# 메인 Executor
# ────────────────────────────────────────────────────────

class ExecutorV2:
    """DAG 기반 Plan 실행"""

    async def execute(
        self,
        plan: Plan,
        context: ExecutionContext | None = None,
    ) -> ExecutionResult:
        if context is None:
            context = ExecutionContext(
                session_id="sprint3_eval",
                plan_id="plan_eval",
            )

        result = ExecutionResult(plan_id=context.plan_id)
        phases = build_phases(plan)
        todo_by_id = {t.id: t for t in plan.todos}

        total_start = time.time()
        halt = False

        for phase_idx, phase in enumerate(phases, start=1):
            phase_start = time.time()
            # 병렬 실행
            todos_in_phase = [todo_by_id[tid] for tid in phase]
            results = await asyncio.gather(
                *[_run_single_todo(t, context, result.todos) for t in todos_in_phase],
                return_exceptions=False,
            )
            for r in results:
                result.todos[r.todo_id] = r

            phase_end = time.time()
            result.phase_timings.append({
                "phase": phase_idx,
                "todos": phase,
                "duration_ms": round((phase_end - phase_start) * 1000, 1),
            })

            # halt 조건
            for r in results:
                if r.status == TodoStatus.FAILED:
                    result.overall_status = TodoStatus.FAILED
                    result.halted_at = r.todo_id
                    result.halt_reason = r.error
                    halt = True
                    break
            if halt:
                break

        result.total_duration_ms = round((time.time() - total_start) * 1000, 1)
        return result
