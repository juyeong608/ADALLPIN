"""Agent Routes

Reference: docs/specs/API_SPEC.md#agent
"""

import asyncio
import uuid
from typing import Any

from fastapi import APIRouter, BackgroundTasks, HTTPException, WebSocket

from api.schemas.request import AgentRunRequest
from api.schemas.response import AgentRunAsyncResponse, AgentRunResponse
from api.websocket import get_connection_manager
from app.core.errors import AgentError
from app.core.logging import get_logger
from app.dream_agent.orchestrator import get_agent
from app.dream_agent.states.agent_state import create_initial_state
from app.dream_agent.workflow_managers.hitl_manager import get_pause_controller

router = APIRouter(prefix="/agent", tags=["Agent"])
logger = get_logger(__name__)

# 비동기 실행 상태 저장
_async_sessions: dict[str, dict[str, Any]] = {}


@router.post("/run", response_model=AgentRunResponse)
async def run_agent(request: AgentRunRequest) -> AgentRunResponse:
    """동기 에이전트 실행

    Args:
        request: 에이전트 실행 요청

    Returns:
        에이전트 실행 결과
    """
    # Generate session ID if not provided
    session_id = request.session_id or str(uuid.uuid4())

    logger.info(
        "Agent run started",
        session_id=session_id,
        message_length=len(request.message),
    )

    try:
        # Get agent
        agent = await get_agent()

        # Create initial state
        initial_state = create_initial_state(
            session_id=session_id,
            user_input=request.message,
            language=request.language,
        )

        # Run config
        config = {"configurable": {"thread_id": session_id}}

        # Execute agent
        result = await agent.ainvoke(initial_state, config=config)

        # Extract response
        response_result = result.get("response_result", {})
        response_data = response_result.get("response", {})

        logger.info(
            "Agent run completed",
            session_id=session_id,
        )

        return AgentRunResponse(
            success=True,
            session_id=session_id,
            response=response_data,
            error=None,
        )

    except AgentError as e:
        logger.error(
            "Agent error",
            session_id=session_id,
            error_code=e.code.value,
            error_message=e.message,
        )
        return AgentRunResponse(
            success=False,
            session_id=session_id,
            response={},
            error=e.to_detail().model_dump(),
        )

    except Exception as e:
        logger.exception(
            "Unexpected error",
            session_id=session_id,
        )
        raise HTTPException(
            status_code=500,
            detail={"code": "E5003", "message": str(e)},
        )


@router.get("/status/{session_id}")
async def get_agent_status(session_id: str) -> dict[str, Any]:
    """에이전트 세션 상태 조회

    Args:
        session_id: 세션 ID

    Returns:
        세션 상태
    """
    # TODO: 실제 상태 조회 구현
    return {
        "session_id": session_id,
        "status": "unknown",
        "message": "Status check not implemented yet",
    }


@router.post("/stop/{session_id}")
async def stop_agent(session_id: str) -> dict[str, Any]:
    """에이전트 실행 중지

    Args:
        session_id: 세션 ID

    Returns:
        중지 결과
    """
    pause_controller = get_pause_controller()
    success = pause_controller.pause(session_id, reason="user_stop")

    logger.info("Agent stop requested", session_id=session_id, success=success)

    return {
        "session_id": session_id,
        "status": "stopped" if success else "not_running",
        "message": "Agent stopped" if success else "Session not active",
    }


@router.post("/run-async", response_model=AgentRunAsyncResponse)
async def run_agent_async(
    request: AgentRunRequest,
    background_tasks: BackgroundTasks,
) -> AgentRunAsyncResponse:
    """비동기 에이전트 실행 (백그라운드)

    WebSocket으로 진행 상황 수신

    Args:
        request: 에이전트 실행 요청
        background_tasks: FastAPI BackgroundTasks

    Returns:
        세션 ID와 연결 정보
    """
    session_id = request.session_id or str(uuid.uuid4())

    logger.info(
        "Async agent run started",
        session_id=session_id,
        message_length=len(request.message),
    )

    # 세션 상태 초기화
    _async_sessions[session_id] = {
        "status": "pending",
        "message": request.message,
        "language": request.language,
    }

    # 백그라운드 태스크로 에이전트 실행
    background_tasks.add_task(
        _run_agent_background,
        session_id=session_id,
        message=request.message,
        language=request.language,
    )

    return AgentRunAsyncResponse(
        session_id=session_id,
        status="pending",
        websocket_url=f"/ws/{session_id}",
    )


async def _run_agent_background(
    session_id: str,
    message: str,
    language: str,
) -> None:
    """백그라운드 에이전트 실행"""
    connection_manager = get_connection_manager()

    try:
        _async_sessions[session_id]["status"] = "running"

        # Get agent
        agent = await get_agent()

        # Create initial state
        initial_state = create_initial_state(
            session_id=session_id,
            user_input=message,
            language=language,
        )

        config = {"configurable": {"thread_id": session_id}}

        # Execute with streaming
        response_result = {}
        final_state = {}

        async for chunk in agent.astream(initial_state, config=config):
            # 각 노드의 실행 결과를 처리
            for node_name, node_output in chunk.items():
                if node_name == "__end__":
                    continue

                # 노드 시작 알림
                layer_name = node_name.replace("_node", "").replace("node", "")
                await connection_manager.send_json(
                    session_id,
                    {
                        "type": "layer_start",
                        "layer": layer_name,
                        "session_id": session_id
                    }
                )

                # response_result 캡처
                if node_output and isinstance(node_output, dict):
                    if "response_result" in node_output:
                        response_result = node_output.get("response_result", {})

                    # 최종 상태 업데이트
                    final_state.update(node_output)

                # 노드 완료 알림
                await connection_manager.send_json(
                    session_id,
                    {
                        "type": "layer_complete",
                        "layer": layer_name,
                        "output": node_output,
                        "session_id": session_id
                    }
                )

        # response_result가 없으면 final_state에서 시도
        if not response_result and final_state:
            response_result = final_state.get("response_result", {})

        # 완료 메시지 전송
        await connection_manager.send_json(
            session_id,
            {
                "type": "complete",
                "result": response_result,
                "session_id": session_id
            }
        )

        _async_sessions[session_id]["status"] = "completed"
        _async_sessions[session_id]["result"] = response_result

        logger.info("Async agent run completed", session_id=session_id)

    except Exception as e:
        logger.exception("Async agent error", session_id=session_id)

        _async_sessions[session_id]["status"] = "failed"
        _async_sessions[session_id]["error"] = str(e)

        await connection_manager.send_json(
            session_id,
            {"type": "error", "error": str(e), "session_id": session_id}
        )


@router.websocket("/ws/{session_id}")
async def websocket_endpoint(
    websocket: WebSocket,
    session_id: str,
) -> None:
    """WebSocket 연결 엔드포인트

    Args:
        websocket: WebSocket 연결
        session_id: 세션 ID
    """
    connection_manager = get_connection_manager()
    await connection_manager.connect(websocket, session_id)

    try:
        # 연결 성공 메시지 전송
        await connection_manager.send_json(
            session_id,
            {
                "type": "connected",
                "session_id": session_id,
                "message": "WebSocket connected successfully"
            }
        )

        # 메시지 수신 대기 (주로 ping/pong용)
        while True:
            try:
                data = await websocket.receive_json()
                # 간단한 ping/pong 처리
                if data.get("type") == "ping":
                    await websocket.send_json({"type": "pong"})
            except Exception as e:
                logger.debug(f"WebSocket receive error: {e}")
                break

    except Exception as e:
        logger.error(f"WebSocket error for session {session_id}: {e}")
    finally:
        connection_manager.disconnect(session_id)
