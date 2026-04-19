"""AgentState — 14-노드 토폴로지 전역 상태

Dream Agent의 LangGraph 전역 상태. 각 레이어는 자기 필드만 쓰고 다음 레이어로 hand-off.

Reference: docs/.claude/4layer_system/system_architecture.md  AgentState
"""

from __future__ import annotations

from typing import Any, Optional

from typing_extensions import TypedDict


class AgentState(TypedDict, total=False):
    """LangGraph 전역 상태 (TypedDict)

    모든 필드가 optional (total=False) — reducer가 부분 업데이트 가능.
    """
    # ─── 입력 ───
    user_input: str
    language: str
    session_id: str

    # ─── Cognitive 산출 ───
    structured_query: dict[str, Any]     # StructuredQuery.model_dump()

    # ─── Planning 산출 ───
    plan: dict[str, Any]                  # Plan.model_dump()

    # ─── Execution 산출 ───
    execution_result: dict[str, Any]      # ExecutionResult.model_dump()

    # ─── Execution 진행 상태 (HITL pause/resume용, Checkpoint 저장) ───
    # 서버 재시작 시 싱글톤 초기화 → interrupt payload + 이 필드에서 복원
    # 사용 패턴: state.get("execution_progress") or {}
    execution_progress: dict[str, Any]
    # {
    #   "completed_todos": ["t1", "t2"],
    #   "completed_results": {"t1": {...}, "t2": {...}},
    #   "plan": {현재 Plan},
    #   "status": "paused",
    #   "current_phase": 2,
    # }

    # ─── Response 산출 ───
    response: dict[str, Any]              # ResponsePayload.model_dump()

    # ─── 횡단 ───
    error: Optional[str]
    trace: list[dict[str, Any]]
    hitl_pending: Optional[dict[str, Any]]
