"""API Request Schemas

Reference: docs/specs/API_SPEC.md
"""

from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class AgentRunRequest(BaseModel):
    """에이전트 실행 요청

    K-Beauty 트렌드 분석, 리뷰 수집, 감성 분석 등 다양한 작업을 요청합니다.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "message": "라네즈 리뷰 분석해서 인사이트 뽑아줘",
                    "language": "ko",
                },
                {
                    "message": "아모레퍼시픽 vs LG생활건강 트렌드 비교",
                    "session_id": "sess_abc123",
                    "language": "ko",
                    "config": {"auto_approve_plan": True},
                },
            ]
        }
    )

    message: str = Field(..., min_length=1, max_length=10000, description="사용자 메시지")
    session_id: Optional[str] = Field(None, description="기존 세션 ID (재개 시)")
    language: str = Field("ko", description="언어 코드")
    config: dict[str, Any] = Field(default_factory=dict, description="추가 설정")


class AgentRunAsyncRequest(BaseModel):
    """에이전트 비동기 실행 요청

    WebSocket을 통해 실시간으로 진행 상황을 수신합니다.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "message": "라네즈 리뷰 분석해서 인사이트 뽑아줘",
                    "language": "ko",
                }
            ]
        }
    )

    message: str = Field(..., min_length=1, max_length=10000, description="사용자 메시지")
    session_id: Optional[str] = Field(None, description="기존 세션 ID (재개 시)")
    language: str = Field("ko", description="언어 코드")
    config: dict[str, Any] = Field(default_factory=dict, description="추가 설정")


class HITLApproveRequest(BaseModel):
    """HITL 승인 요청

    플랜 검토 후 승인 또는 거부를 전달합니다.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {"approved": True, "comment": "Looks good, proceed."},
                {"approved": False, "comment": "분석 범위가 너무 좁습니다."},
            ]
        }
    )

    approved: bool = Field(..., description="승인 여부")
    modifications: list[dict[str, Any]] = Field(
        default_factory=list, description="수정 사항"
    )
    comment: Optional[str] = Field(None, description="코멘트")


class HITLInputRequest(BaseModel):
    """HITL 입력 요청

    사용자 입력이 필요한 경우 값을 전달합니다.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {"value": "3m", "comment": "최근 3개월 데이터만"},
            ]
        }
    )

    value: Any = Field(..., description="입력값")
    comment: Optional[str] = Field(None, description="코멘트")
