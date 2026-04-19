"""Executor — DAG 기반 Todo 병렬 실행 엔진

입력: Plan (Todo[] + DAG)
출력: ExecutionResult (todo_id → TodoResult)

Sprint 10 Phase 2: EventBus callback으로 todo_start/todo_complete/progress 실시간 전달.

Reference: docs/agent_specs/system_architecture_spec_v1.5.md §2.4
"""

from __future__ import annotations

import asyncio
import time
from datetime import datetime, timezone
from typing import Any

from app.core.logging import get_logger
from app.dream_agent.execution.agent_pool import get_agent_pool
from app.dream_agent.execution.mock_tools import mock_result
from app.dream_agent.models import ExecutionContext
from app.dream_agent.planning.planner import Plan, PlannedTodo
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
    todo_by_id: dict[str, PlannedTodo] = {t.id: t for t in plan.todos}
    remaining = set(todo_by_id.keys())
    completed: set[str] = set()
    phases: list[list[str]] = []

    while remaining:
        ready = [
            tid for tid in remaining
            if all(dep in completed for dep in todo_by_id[tid].depends_on)
        ]
        if not ready:
            logger.error("DAG stuck — unresolvable deps", remaining=list(remaining))
            break
        phases.append(sorted(ready))
        for tid in ready:
            completed.add(tid)
            remaining.discard(tid)

    return phases


# ────────────────────────────────────────────────────────
# Tool 결과 1줄 요약
# ────────────────────────────────────────────────────────

def _generate_summary(tool_name: str, data: dict, is_mock: bool, status: str) -> str:
    """Tool 결과에서 대시보드용 1줄 요약 생성."""
    if status == "failed":
        return "실패"
    if status == "skipped":
        return "건너뜀"

    mock_tag = " (mock)" if is_mock else ""

    if "collector" in tool_name:
        count = data.get("count") or len(data.get("raw_reviews", []))
        return f"{count}건 수집{mock_tag}"

    if tool_name == "format_normalizer":
        return f"{data.get('output', '?')}건 정규화"

    if tool_name == "text_preprocessor":
        before = data.get("before_count", 0)
        after = data.get("after_count", 0)
        dropped = before - after
        return f"{after}건 정제 ({dropped}건 제거)"

    if tool_name == "sentiment_analyzer":
        sd = data.get("sentiment_distribution", {})
        return f"긍정 {sd.get('positive', 0)}% / 중립 {sd.get('neutral', 0)}% / 부정 {sd.get('negative', 0)}%"

    if tool_name == "keyword_extractor":
        kws = data.get("top_keywords", [])
        if kws:
            names = [k.get("keyword", k) if isinstance(k, dict) else str(k) for k in kws[:3]]
            return f"상위: {', '.join(names)}"
        return f"{data.get('unique', '?')}개 키워드"

    if tool_name == "insight_extractor":
        count = len(data.get("insights", [])) or data.get("count", "?")
        return f"인사이트 {count}개"

    if tool_name == "report_writer":
        length = data.get("length") or len(data.get("report_text", ""))
        return f"보고서 {length}자"

    if tool_name == "summary_generator":
        length = data.get("length") or len(data.get("summary", ""))
        return f"요약 {length}자"

    if tool_name == "pdf_renderer":
        return f"PDF {data.get('pages', '?')}p{mock_tag}"

    if tool_name == "image_generator":
        count = len(data.get("image_paths", []))
        return f"이미지 {count}장{mock_tag}"

    if tool_name == "storyboard_creator":
        cuts = len((data.get("storyboard", {}) or {}).get("cuts", []))
        return f"스토리보드 {cuts}컷{mock_tag}"

    if tool_name == "slogan_writer":
        count = len(data.get("slogans", []))
        return f"슬로건 {count}개{mock_tag}"

    if tool_name == "copy_generator":
        return f"카피 생성{mock_tag}"

    if is_mock:
        return f"완료{mock_tag}"
    return "완료"


# ────────────────────────────────────────────────────────
# 단일 Todo 실행
# ────────────────────────────────────────────────────────

async def _run_single_todo(
    todo: PlannedTodo,
    context: ExecutionContext,
    previous_results: dict[str, TodoResult],
) -> TodoResult:
    pool = get_agent_pool()
    agent_name = todo.agent or ""
    tool_name = todo.tool or ""
    started = time.time()

    if not tool_name:
        return TodoResult(
            todo_id=todo.id, task_type=todo.task_type, tool=None,
            agent=agent_name or None, status=TodoStatus.SKIPPED,
            data={"reason": "no tool assigned"}, is_mock=False,
            started_at=started, ended_at=started, duration_ms=0.0,
        )

    is_stub = pool.is_tool_stub(agent_name, tool_name)
    is_implemented = pool.is_tool_implemented(agent_name, tool_name)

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
            tool_inst = pool.get_real_tool(tool_name)
            if tool_inst is None:
                raise RuntimeError(f"Real tool '{tool_name}' load failed")
            params = _inject_prev_outputs(todo.tool_params, previous_results)
            data = await tool_inst.execute(params, ctx)
            is_mock = False
        elif is_stub:
            data = mock_result(tool_name, todo.tool_params)
            is_mock = True
        else:
            raise RuntimeError(
                f"Tool '{tool_name}' under agent '{agent_name}' neither implemented nor stub"
            )

        ended = time.time()
        return TodoResult(
            todo_id=todo.id, task_type=todo.task_type, tool=tool_name,
            agent=agent_name, status=TodoStatus.COMPLETED,
            data=data if isinstance(data, dict) else {"result": data},
            is_mock=is_mock, started_at=started, ended_at=ended,
            duration_ms=(ended - started) * 1000,
        )

    except Exception as e:
        ended = time.time()
        logger.error("Todo execution failed", todo_id=todo.id, tool=tool_name, error=str(e))
        return TodoResult(
            todo_id=todo.id, task_type=todo.task_type, tool=tool_name,
            agent=agent_name, status=TodoStatus.FAILED, data={},
            error=f"{type(e).__name__}: {e}", is_mock=False,
            started_at=started, ended_at=ended,
            duration_ms=(ended - started) * 1000,
        )


def _inject_prev_outputs(
    params: dict[str, Any],
    previous_results: dict[str, TodoResult],
) -> dict[str, Any]:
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


def _iso_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


# ────────────────────────────────────────────────────────
# Phase 실행 (HITL PM 구조 — hitl_manager 지시용)
# ────────────────────────────────────────────────────────

async def execute_phase(
    todos: list[PlannedTodo],
    context: ExecutionContext,
    previous_results: dict[str, TodoResult] | None = None,
) -> list[TodoResult]:
    """Phase 단위 병렬 실행 — 결과만 반환.

    hitl_manager가 execution_stage 경유로 호출.
    상태 관리/이벤트 emit 없음 (그건 execution_stage + callback_manager의 역할).

    Args:
        todos: 이 Phase에서 실행할 Todo 리스트 (Pydantic PlannedTodo)
        context: ExecutionContext (session_id, plan_id)
        previous_results: 이전 Phase 결과 (Todo 간 데이터 체인용)

    Returns:
        list[TodoResult] — 실행 결과 (FAILED도 포함)
    """
    if not todos:
        return []

    previous_results = previous_results or {}
    results = await asyncio.gather(
        *[_run_single_todo(t, context, previous_results) for t in todos],
        return_exceptions=False,
    )
    return results


# ────────────────────────────────────────────────────────
# 메인 Executor (Sprint 10: EventBus callback)
# ────────────────────────────────────────────────────────

class Executor:
    """DAG 기반 Plan 실행 — EventBus로 실시간 이벤트 전달."""

    async def execute(
        self,
        plan: Plan,
        context: ExecutionContext | None = None,
    ) -> ExecutionResult:
        if context is None:
            context = ExecutionContext(session_id="eval", plan_id="eval")

        session_id = context.session_id

        # CallbackManager import (순환 방지 위해 런타임)
        try:
            from app.dream_agent.workflow_managers.callback_manager import get_callback_manager
            cb_manager = get_callback_manager()
        except ImportError:
            cb_manager = None

        result = ExecutionResult(plan_id=context.plan_id)
        phases = build_phases(plan)
        todo_by_id = {t.id: t for t in plan.todos}
        total_todos = len(plan.todos)

        total_start = time.time()
        halt = False
        completed_count = 0

        for phase_idx, phase in enumerate(phases, start=1):
            phase_start = time.time()
            todos_in_phase = [todo_by_id[tid] for tid in phase]

            # todo_start 이벤트 (Phase 내 모든 Todo)
            if cb_manager:
                for t in todos_in_phase:
                    await cb_manager.emit(session_id, {
                        "type": "todo_start",
                        "session_id": session_id,
                        "timestamp": _iso_now(),
                        "data": {
                            "todo_id": t.id,
                            "tool": t.tool or "",
                            "agent": t.agent or "",
                            "team": t.team or "",
                            "priority": t.priority,
                        },
                    })

            # 병렬 실행
            results = await asyncio.gather(
                *[_run_single_todo(t, context, result.todos) for t in todos_in_phase],
                return_exceptions=False,
            )

            for r in results:
                result.todos[r.todo_id] = r
                completed_count += 1

                # todo_complete 이벤트
                if cb_manager:
                    summary = _generate_summary(
                        r.tool or "", r.data if isinstance(r.data, dict) else {},
                        r.is_mock, r.status.value,
                    )
                    await cb_manager.emit(session_id, {
                        "type": "todo_complete",
                        "session_id": session_id,
                        "timestamp": _iso_now(),
                        "data": {
                            "todo_id": r.todo_id,
                            "tool": r.tool or "",
                            "status": r.status.value,
                            "duration_ms": round(r.duration_ms, 1),
                            "is_mock": r.is_mock,
                            "summary": summary,
                        },
                    })

            # progress 이벤트
            if cb_manager:
                pct = round(completed_count / total_todos * 100, 1) if total_todos else 0
                await cb_manager.emit(session_id, {
                    "type": "progress",
                    "session_id": session_id,
                    "timestamp": _iso_now(),
                    "data": {
                        "completed": completed_count,
                        "total": total_todos,
                        "percent": pct,
                        "phase": phase_idx,
                        "phases_total": len(phases),
                    },
                })

            phase_end = time.time()
            result.phase_timings.append({
                "phase": phase_idx,
                "todos": phase,
                "duration_ms": round((phase_end - phase_start) * 1000, 1),
            })

            # pause 체크 — Phase 완료 후 사용자 일시중단 요청 확인
            try:
                from app.dream_agent.workflow_managers.hitl_manager import get_pause_controller
                pc = get_pause_controller()
                if pc.is_paused(session_id):
                    logger.info("executor paused by user", session_id=session_id, phase=phase_idx)
                    if cb_manager:
                        await cb_manager.emit(session_id, {
                            "type": "paused",
                            "session_id": session_id,
                            "timestamp": _iso_now(),
                            "data": {
                                "completed": completed_count,
                                "total": total_todos,
                                "phase": phase_idx,
                            },
                        })
                    # pause 해제될 때까지 대기
                    while pc.is_paused(session_id):
                        await asyncio.sleep(0.5)
                    logger.info("executor resumed", session_id=session_id)
                    if cb_manager:
                        await cb_manager.emit(session_id, {
                            "type": "resumed",
                            "session_id": session_id,
                            "timestamp": _iso_now(),
                        })
            except ImportError:
                pass

            # halt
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
