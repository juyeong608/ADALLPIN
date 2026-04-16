"""API Response Schemas

Reference: docs/specs/API_SPEC.md
"""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class AgentRunResponse(BaseModel):
    """에이전트 실행 응답

    동기 실행 완료 후 반환되는 응답입니다.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "success": True,
                    "session_id": "sess_abc123",
                    "response": {
                        "format": "mixed",
                        "text": "라네즈 리뷰 분석 결과입니다...",
                        "summary": "전반적으로 긍정적 반응 (78%)",
                    },
                }
            ]
        }
    )

    success: bool = Field(..., description="성공 여부")
    session_id: str = Field(..., description="세션 ID")
    response: dict[str, Any] = Field(default_factory=dict, description="응답 데이터")
    error: Optional[dict[str, Any]] = Field(None, description="에러 정보")


class AgentRunAsyncResponse(BaseModel):
    """에이전트 비동기 실행 응답

    비동기 실행 시작 시 즉시 반환됩니다. WebSocket으로 진행 상황을 수신하세요.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "session_id": "sess_abc123",
                    "websocket_url": "ws://localhost:8000/ws/sess_abc123",
                    "status": "started",
                }
            ]
        }
    )

    session_id: str = Field(..., description="세션 ID")
    websocket_url: str = Field(..., description="WebSocket URL")
    status: str = Field("started", description="상태")


class SessionStatusResponse(BaseModel):
    """세션 상태 응답"""

    session_id: str
    status: str
    current_layer: Optional[str] = None
    progress: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime


class HealthResponse(BaseModel):
    """헬스체크 응답"""

    status: str = Field("ok", description="상태")
    version: str = Field(..., description="버전")
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class HealthDetailResponse(BaseModel):
    """상세 헬스체크 응답"""

    status: str = Field("ok", description="상태")
    version: str = Field(..., description="버전")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    checks: dict[str, dict[str, Any]] = Field(default_factory=dict)


class ErrorResponse(BaseModel):
    """에러 응답

    API 요청 실패 시 반환됩니다. ERROR_CODES.md 참조.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "success": False,
                    "error": {
                        "code": "SESSION_NOT_FOUND",
                        "message": "세션을 찾을 수 없습니다.",
                        "details": {"session_id": "sess_abc123"},
                        "recoverable": False,
                        "suggested_action": "create_new_session",
                    },
                }
            ]
        }
    )

    success: bool = False
    error: dict[str, Any] = Field(..., description="에러 정보")
