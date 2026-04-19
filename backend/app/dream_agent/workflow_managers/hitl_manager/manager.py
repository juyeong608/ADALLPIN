"""HITL Manager

Human-in-the-Loop 요청/응답 관리

Reference: docs/specs/HITL_SPEC.md
"""

import asyncio
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional

from app.core.logging import get_logger
from app.dream_agent.models import HITLRequest, HITLRequestType, HITLResponse

logger = get_logger(__name__)


@dataclass
class ExecutionProgress:
    """Execution 진행 상태 — hitl_manager(PM)가 관리.

    Phase 루프 실행 중 어디까지 완료됐는지, 어떤 결과가 있는지 추적.
    Pause 시 interrupt payload에 snapshot으로 전달되어 Checkpoint에 저장됨.
    """
    session_id: str
    plan: dict                                          # 현재 Plan (수정 가능)
    phases: list[list[str]]                             # build_phases 결과
    current_phase: int = 0                              # 진행한 Phase 수
    completed_todos: dict[str, dict] = field(default_factory=dict)  # todo_id → result
    status: str = "running"                             # running | paused | completed | cancelled
    paused_at_phase: Optional[int] = None


class HITLManager:
    """HITL 관리자

    interrupt 요청을 관리하고 사용자 응답을 처리
    """

    def __init__(self):
        # ── 기존: HITL 요청/응답 ──
        # session_id → HITLRequest
        self._pending_requests: dict[str, HITLRequest] = {}
        # request_id → asyncio.Event
        self._response_events: dict[str, asyncio.Event] = {}
        # request_id → HITLResponse
        self._responses: dict[str, HITLResponse] = {}

        # ── 신규: PM 역할 (Execution 진행 추적 + Pause 제어) ──
        # session_id → ExecutionProgress
        self._progress: dict[str, ExecutionProgress] = {}
        # Pause 요청된 세션 ID
        self._paused: set[str] = set()

    def create_request(
        self,
        session_id: str,
        request_type: HITLRequestType,
        message: str,
        data: Optional[dict[str, Any]] = None,
        options: Optional[list[str]] = None,
        timeout_sec: int = 300,
    ) -> HITLRequest:
        """HITL 요청 생성

        Args:
            session_id: 세션 ID
            request_type: 요청 타입
            message: 사용자에게 표시할 메시지
            data: 추가 데이터 (Plan 등)
            options: 선택지
            timeout_sec: 타임아웃 (초)

        Returns:
            생성된 HITLRequest
        """
        request = HITLRequest(
            session_id=session_id,
            type=request_type,
            message=message,
            data=data or {},
            options=options or [],
            timeout_sec=timeout_sec,
        )

        self._pending_requests[session_id] = request
        self._response_events[request.request_id] = asyncio.Event()

        logger.info(
            "HITL request created",
            request_id=request.request_id,
            session_id=session_id,
            type=request_type.value,
        )

        return request

    async def wait_for_response(
        self,
        request_id: str,
        timeout: Optional[float] = None,
    ) -> Optional[HITLResponse]:
        """응답 대기

        Args:
            request_id: 요청 ID
            timeout: 타임아웃 (초)

        Returns:
            HITLResponse 또는 None (타임아웃)
        """
        event = self._response_events.get(request_id)
        if not event:
            return None

        try:
            await asyncio.wait_for(event.wait(), timeout=timeout)
            return self._responses.get(request_id)
        except asyncio.TimeoutError:
            logger.warning("HITL response timeout", request_id=request_id)
            return None

    def submit_response(
        self,
        request_id: str,
        action: str,
        value: Optional[Any] = None,
        comment: Optional[str] = None,
    ) -> bool:
        """응답 제출

        Args:
            request_id: 요청 ID
            action: 액션 (approve, reject, skip, modify 등)
            value: 입력값
            comment: 코멘트

        Returns:
            성공 여부
        """
        event = self._response_events.get(request_id)
        if not event:
            logger.warning("HITL request not found", request_id=request_id)
            return False

        response = HITLResponse(
            request_id=request_id,
            action=action,
            value=value,
            comment=comment,
            responded_at=datetime.utcnow(),
        )

        self._responses[request_id] = response
        event.set()

        logger.info(
            "HITL response submitted",
            request_id=request_id,
            action=action,
        )

        return True

    def get_pending_request(self, session_id: str) -> Optional[HITLRequest]:
        """세션의 대기 중인 요청 조회"""
        return self._pending_requests.get(session_id)

    def cancel_request(self, request_id: str) -> bool:
        """요청 취소"""
        event = self._response_events.get(request_id)
        if not event:
            return False

        # 취소 응답 생성
        response = HITLResponse(
            request_id=request_id,
            action="cancelled",
            value=None,
            comment="Request cancelled",
        )

        self._responses[request_id] = response
        event.set()

        logger.info("HITL request cancelled", request_id=request_id)
        return True

    def cleanup(self, session_id: str) -> None:
        """세션 정리"""
        request = self._pending_requests.pop(session_id, None)
        if request:
            self._response_events.pop(request.request_id, None)
            self._responses.pop(request.request_id, None)

    # ══════════════════════════════════════════
    # PM 역할: Execution 진행 상태 관리
    # ══════════════════════════════════════════

    def create_progress(self, session_id: str, plan: dict) -> ExecutionProgress:
        """Execution 시작 시 — 진행 상태 생성.

        중복 호출 시 덮어쓰기 (경고 로그).
        """
        # 런타임 import (순환 방지)
        from app.dream_agent.workflow_managers.todo_manager import get_todo_manager
        tm = get_todo_manager()

        if session_id in self._progress:
            logger.warning("progress already exists, overwriting", session_id=session_id)

        progress = ExecutionProgress(
            session_id=session_id,
            plan=plan,
            phases=tm._build_phases_from_plan(plan),
        )
        self._progress[session_id] = progress
        logger.info(
            "progress created",
            session_id=session_id,
            todos=len(plan.get("todos", [])),
            phases=len(progress.phases),
        )
        return progress

    def restore_progress(self, session_id: str, saved: dict) -> ExecutionProgress:
        """Checkpoint snapshot에서 복원 (서버 재시작 시).

        ws_agent가 interrupt payload에서 읽은 progress를 전달.
        """
        from app.dream_agent.workflow_managers.todo_manager import get_todo_manager
        tm = get_todo_manager()

        plan = saved.get("plan", {})
        progress = ExecutionProgress(
            session_id=session_id,
            plan=plan,
            phases=tm._build_phases_from_plan(plan),
            current_phase=saved.get("current_phase", 0),
            completed_todos=dict(saved.get("completed_results", {})),
            status=saved.get("status", "running"),
        )
        self._progress[session_id] = progress
        logger.info(
            "progress restored",
            session_id=session_id,
            completed=len(progress.completed_todos),
        )
        return progress

    def get_progress(self, session_id: str) -> Optional[ExecutionProgress]:
        """현재 진행 상태 조회. 없으면 None."""
        return self._progress.get(session_id)

    def get_completed(self, session_id: str) -> set[str]:
        """완료된 Todo ID 집합. progress 없으면 빈 set."""
        p = self._progress.get(session_id)
        return set(p.completed_todos.keys()) if p else set()

    def report_phase_complete(
        self,
        session_id: str,
        results: list[dict],
    ) -> None:
        """Phase 완료 보고 — 결과를 completed_todos에 누적.

        results는 executor.execute_phase()의 반환값 — list[TodoResult(dict)].
        """
        p = self._progress.get(session_id)
        if not p:
            logger.warning("progress not found for report", session_id=session_id)
            return
        for r in results:
            tid = r.get("todo_id") if isinstance(r, dict) else getattr(r, "todo_id", None)
            if not tid:
                continue
            # TodoResult가 Pydantic이면 dict로 변환
            if hasattr(r, "model_dump"):
                r = r.model_dump(mode="json")
            p.completed_todos[tid] = r
        p.current_phase += 1

    def get_execution_result(self, session_id: str) -> dict:
        """최종 결과 조합. progress.status 반영."""
        p = self._progress.get(session_id)
        if not p:
            return {"todos": {}, "status": "completed"}
        # status가 여전히 running이면 completed로 전환
        if p.status == "running":
            p.status = "completed"
        return {
            "todos": dict(p.completed_todos),
            "status": p.status,
        }

    def get_progress_snapshot(self, session_id: str) -> dict:
        """Checkpoint 저장용 스냅샷 (JSON 직렬화 가능한 dict).

        interrupt payload에 포함되어 Checkpoint에 저장됨.
        """
        p = self._progress.get(session_id)
        if not p:
            return {}
        return {
            "completed_todos": list(p.completed_todos.keys()),
            "completed_results": {k: v for k, v in p.completed_todos.items()},
            "plan": p.plan,
            "status": p.status,
            "current_phase": p.current_phase,
        }

    # ══════════════════════════════════════════
    # PM 역할: 실행 제어 (Pause/Resume/Continue)
    # ══════════════════════════════════════════

    def should_continue(self, session_id: str) -> dict:
        """execution_stage가 매 Phase 전에 질문 — "다음 뭐 해?"

        반환:
            {"action": "continue"} — 다음 Phase 실행
            {"action": "pause"}    — Pause 요청됨, interrupt() 필요
            {"action": "cancel"}   — 취소 요청됨 (추후 확장)
        """
        p = self._progress.get(session_id)
        if p and p.status == "cancelled":
            return {"action": "cancel"}
        if session_id in self._paused:
            return {"action": "pause"}
        return {"action": "continue"}

    def request_pause(self, session_id: str, reason: str = "user_request") -> None:
        """Pause 플래그 세팅 — 다음 Phase 전에 execution_stage가 감지해 interrupt()."""
        self._paused.add(session_id)
        p = self._progress.get(session_id)
        if p:
            p.status = "paused"
            p.paused_at_phase = p.current_phase
        logger.info("pause requested", session_id=session_id, reason=reason)

    def request_resume(self, session_id: str) -> None:
        """Resume — Pause 해제."""
        self._paused.discard(session_id)
        p = self._progress.get(session_id)
        if p:
            p.status = "running"
            p.paused_at_phase = None
        logger.info("resume requested", session_id=session_id)

    def request_cancel(self, session_id: str) -> None:
        """Cancel — 실행 취소. should_continue가 "cancel" 반환."""
        self._paused.discard(session_id)  # pause 해제 (cancel이 우선)
        p = self._progress.get(session_id)
        if p:
            p.status = "cancelled"
        logger.info("cancel requested", session_id=session_id)

    def is_paused(self, session_id: str) -> bool:
        """Pause 상태 조회."""
        return session_id in self._paused

    def get_remaining_phases(self, session_id: str) -> list[list[str]]:
        """미완료 Todo만 남은 Phase 목록.

        execution_stage가 while 루프 재진입 시 사용.
        Plan 수정 후 phases가 재구성되면 자동 반영.
        """
        p = self._progress.get(session_id)
        if not p:
            return []
        completed = self.get_completed(session_id)
        remaining = []
        for phase in p.phases:
            phase_remaining = [tid for tid in phase if tid not in completed]
            if phase_remaining:
                remaining.append(phase_remaining)
        return remaining

    # ══════════════════════════════════════════
    # PM 역할: Todo 수정 조율 (todo_manager 위임)
    # ══════════════════════════════════════════

    def handle_todo_edit(
        self,
        session_id: str,
        todo_id: str,
        changes: dict,
    ) -> dict:
        """Todo 수정 조율 — pause 상태에서만 허용.

        흐름:
          1. Pause 상태 확인
          2. todo_manager.modify_todo → Plan 수정 (progress.plan 직접 mutate)
          3. todo_manager.calculate_cascade → 연쇄 무효화 계산
          4. progress.completed_todos에서 무효화된 결과 제거
          5. phases 재구성
          6. validate → issues 반환

        Returns:
            {"invalidated": [...], "restart_from": "...", "preserved": [...], "issues": [...]}
            또는 {"error": "..."}
        """
        p = self._progress.get(session_id)
        if not p:
            return {"error": f"progress not found: {session_id}"}
        if p.status != "paused":
            return {"error": f"not paused (status={p.status})"}

        from app.dream_agent.workflow_managers.todo_manager import get_todo_manager
        tm = get_todo_manager()

        # 1) 수정 적용 (progress.plan mutate)
        p.plan = tm.modify_todo(p.plan, todo_id, changes)

        # 2) 연쇄 무효화 계산 (read-only)
        cascade = tm.calculate_cascade(todo_id, p.completed_todos, p.plan)

        # 3) 무효화된 결과 제거
        for tid in cascade.invalidated_todos:
            p.completed_todos.pop(tid, None)

        # 4) phases 재구성
        p.phases = tm._build_phases_from_plan(p.plan)

        # 5) 검증
        issues = tm.validate(p.plan)

        logger.info(
            "todo edited via HITL",
            session_id=session_id, todo_id=todo_id,
            invalidated=cascade.invalidated_todos,
            issues=len(issues),
        )
        return {
            "invalidated": cascade.invalidated_todos,
            "restart_from": cascade.restart_from,
            "preserved": list(cascade.preserved_results.keys()),
            "issues": issues,
        }

    def handle_todo_delete(self, session_id: str, todo_id: str) -> dict:
        """Todo 삭제 조율 — pause 상태에서만 허용."""
        p = self._progress.get(session_id)
        if not p:
            return {"error": f"progress not found: {session_id}"}
        if p.status != "paused":
            return {"error": f"not paused (status={p.status})"}

        from app.dream_agent.workflow_managers.todo_manager import get_todo_manager
        tm = get_todo_manager()

        # cascade 먼저 계산 (삭제 전 의존성 기준)
        cascade = tm.calculate_cascade(todo_id, p.completed_todos, p.plan)
        p.plan = tm.delete_todo(p.plan, todo_id)

        for tid in cascade.invalidated_todos:
            p.completed_todos.pop(tid, None)

        p.phases = tm._build_phases_from_plan(p.plan)
        issues = tm.validate(p.plan)

        logger.info(
            "todo deleted via HITL",
            session_id=session_id, todo_id=todo_id,
            invalidated=cascade.invalidated_todos,
            issues=len(issues),
        )
        return {
            "invalidated": cascade.invalidated_todos,
            "preserved": list(cascade.preserved_results.keys()),
            "issues": issues,
        }

    def handle_todo_add(
        self,
        session_id: str,
        new_todo: dict,
        after_todo_id: Optional[str] = None,
    ) -> dict:
        """Todo 추가 조율 — pause 상태에서만 허용.

        추가된 Todo는 미완료이므로 무효화 없음.
        phases만 재구성.
        """
        p = self._progress.get(session_id)
        if not p:
            return {"error": f"progress not found: {session_id}"}
        if p.status != "paused":
            return {"error": f"not paused (status={p.status})"}

        from app.dream_agent.workflow_managers.todo_manager import get_todo_manager
        tm = get_todo_manager()

        p.plan = tm.add_todo(p.plan, new_todo, after_todo_id=after_todo_id)
        added_id = new_todo.get("id", "")

        p.phases = tm._build_phases_from_plan(p.plan)
        issues = tm.validate(p.plan)

        logger.info(
            "todo added via HITL",
            session_id=session_id, todo_id=added_id,
            issues=len(issues),
        )
        return {"added_id": added_id, "issues": issues}


# 싱글톤
_hitl_manager: Optional[HITLManager] = None


def get_hitl_manager() -> HITLManager:
    """HITL Manager 싱글톤 반환"""
    global _hitl_manager
    if _hitl_manager is None:
        _hitl_manager = HITLManager()
    return _hitl_manager
