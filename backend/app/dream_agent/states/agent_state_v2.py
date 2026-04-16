"""AgentState v2 — 14-노드 토폴로지 전역 상태

v2 아키텍처의 핵심 계약. 각 레이어는 자기 필드만 쓰고 다음 레이어로 hand-off.

Reference: docs/.claude/4layer_system/system_architecture.md  AgentState 재정의
"""

from __future__ import annotations

from typing import Any, Optional

from typing_extensions import TypedDict


class AgentStateV2(TypedDict, total=False):
    """v2 전역 상태 (TypedDict)

    모든 필드가 optional (total=False) — LangGraph reducer가 부분 업데이트 가능.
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

    # ─── Response 산출 ───
    response: dict[str, Any]              # ResponsePayload.model_dump()

    # ─── 횡단 ───
    error: Optional[str]
    trace: list[dict[str, Any]]
    hitl_pending: Optional[dict[str, Any]]
