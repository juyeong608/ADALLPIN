"""TodoItem Model

Reference: docs/specs/DATA_MODELS.md#Todo-Models
"""

import uuid
from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


# Valid status transitions
# spec §2.4: failed는 final (재시도 없음, 디버깅 우선)
VALID_TRANSITIONS: dict[str, list[str]] = {
    "pending": ["in_progress", "blocked", "needs_approval", "cancelled", "skipped"],
    "blocked": ["pending", "cancelled"],
    "needs_approval": ["pending", "cancelled", "skipped"],
    "in_progress": ["completed", "failed"],
    "completed": [],      # final
    "failed": [],         # final — spec §2.4 준수 (재시도 없음)
    "skipped": [],        # final
    "cancelled": [],      # final
}


def validate_transition(current: str, target: str) -> bool:
    """상태 전환 유효성 검사"""
    return target in VALID_TRANSITIONS.get(current, [])


class TodoItem(BaseModel):
    """Todo 아이템 V3 (Immutable)

    V3 Changes (2026-04-13):
    - agent 필드 추가 (7개 실행 에이전트 중 하나)
    - layer 필드 제거 (V1 잔재)
    - retry_count/max_retries 제거 (spec §2.4 재시도 없음)
    """

    model_config = ConfigDict(frozen=True)

    # === Identity ===
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    plan_id: Optional[str] = None

    # === Basic Info ===
    task: str  # 작업 설명
    description: Optional[str] = None

    # === Execution ===
    tool: str  # 실행할 도구명
    tool_params: dict[str, Any] = Field(default_factory=dict)
    agent: str = ""  # 실행 에이전트 (collection_agent/preprocessing_agent/...)

    # === Status ===
    status: Literal[
        "pending", "in_progress", "completed", "failed",
        "blocked", "skipped", "needs_approval", "cancelled"
    ] = "pending"
    priority: int = Field(default=5, ge=0, le=10)

    # === Dependencies ===
    depends_on: list[str] = Field(default_factory=list)

    # === Execution Config ===
    timeout_sec: int = 300

    # === Approval ===
    requires_approval: bool = False

    # === Result ===
    result: Optional[dict[str, Any]] = None
    error_message: Optional[str] = None

    # === Timestamps ===
    created_at: datetime = Field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    # === Version ===
    version: int = 1

    @field_validator("priority")
    @classmethod
    def validate_priority(cls, v: int) -> int:
        if not 0 <= v <= 10:
            raise ValueError("Priority must be between 0 and 10")
        return v

    @field_validator("tool")
    @classmethod
    def validate_tool(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Tool name cannot be empty")
        return v.strip().lower()

    def with_status(self, new_status: str, **kwargs: Any) -> "TodoItem":
        """상태 변경된 새 인스턴스 반환"""
        return self.model_copy(
            update={"status": new_status, "version": self.version + 1, **kwargs}
        )

    def with_result(self, result: dict[str, Any]) -> "TodoItem":
        """결과가 포함된 새 인스턴스 반환"""
        return self.model_copy(
            update={
                "status": "completed",
                "result": result,
                "completed_at": datetime.utcnow(),
                "version": self.version + 1,
            }
        )

    def with_error(self, error_message: str) -> "TodoItem":
        """에러가 포함된 새 인스턴스 반환 (spec §2.4: final 상태, 재시도 없음)"""
        return self.model_copy(
            update={
                "status": "failed",
                "error_message": error_message,
                "completed_at": datetime.utcnow(),
                "version": self.version + 1,
            }
        )
