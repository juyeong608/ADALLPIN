"""Agent Routes

Reference: docs/specs/API_SPEC.md#agent
"""

import asyncio
import uuid
from typing import Any
from datetime import datetime, date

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
# 실행 중인 태스크 저장
_running_tasks: dict[str, asyncio.Task] = {}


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
    # 기존 실행 중인 태스크가 있으면 취소
    if session_id in _running_tasks:
        old_task = _running_tasks[session_id]
        if not old_task.done():
            old_task.cancel()
            logger.info(f"Cancelled existing task for session {session_id}")

    # 백그라운드 태스크로 실행
    import asyncio
    task = asyncio.create_task(
        _run_agent_background(
            session_id=session_id,
            message=request.message,
            language=request.language,
        )
    )
    _running_tasks[session_id] = task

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
            # 일시정지 상태 확인
            pause_controller = get_pause_controller()
            if pause_controller.is_paused(session_id):
                logger.info(f"Agent execution paused for session {session_id}")
                _async_sessions[session_id]["status"] = "paused"
                await connection_manager.send_json(
                    session_id,
                    {
                        "type": "paused",
                        "session_id": session_id,
                        "message": "Agent execution paused. Send a new message to continue."
                    }
                )
                return  # 실행 일시정지

            # 각 노드의 실행 결과를 처리
            for node_name, node_output in chunk.items():
                if node_name == "__end__":
                    continue

                # 노드 처리 전에도 일시정지 상태 확인
                if pause_controller.is_paused(session_id):
                    logger.info(f"Agent execution paused (during node processing) for session {session_id}")
                    _async_sessions[session_id]["status"] = "paused"
                    await connection_manager.send_json(
                        session_id,
                        {
                            "type": "paused",
                            "session_id": session_id,
                            "message": "에이전트가 일시정지되었습니다."
                        }
                    )
                    return  # 즉시 중단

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

                # 노드 완료 전에 다시 일시정지 확인
                if pause_controller.is_paused(session_id):
                    logger.info(f"Agent execution paused (before node complete) for session {session_id}")
                    _async_sessions[session_id]["status"] = "paused"
                    return  # 즉시 중단, 완료 메시지 보내지 않음

                # 노드 완료 알림 - datetime 객체 처리
                # node_output을 안전하게 직렬화 가능한 형태로 변환
                def make_json_safe(obj):
                    """재귀적으로 JSON 직렬화 가능한 객체로 변환"""
                    if hasattr(obj, 'isoformat'):  # datetime 객체
                        return obj.isoformat()
                    elif isinstance(obj, dict):
                        return {k: make_json_safe(v) for k, v in obj.items()}
                    elif isinstance(obj, list):
                        return [make_json_safe(item) for item in obj]
                    elif isinstance(obj, (str, int, float, bool, type(None))):
                        return obj
                    else:
                        return str(obj)

                safe_output = make_json_safe(node_output) if node_output else {}

                await connection_manager.send_json(
                    session_id,
                    {
                        "type": "layer_complete",
                        "layer": layer_name,
                        "output": safe_output,
                        "session_id": session_id
                    }
                )

        # response_result가 없으면 final_state에서 시도
        if not response_result and final_state:
            response_result = final_state.get("response_result", {})

        # 완료 전 최종 일시정지 확인
        if not pause_controller.is_paused(session_id):
            # 일시정지되지 않은 경우에만 완료 메시지 전송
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
        else:
            # 일시정지된 경우
            logger.info("Agent execution was paused, skipping completion message", session_id=session_id)

    except asyncio.CancelledError:
        # 태스크가 취소된 경우 (일시정지)
        logger.info(f"Agent task cancelled for session {session_id}")
        _async_sessions[session_id]["status"] = "paused"
        # CancelledError는 다시 raise해야 함
        raise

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

        # 메시지 수신 대기
        while True:
            try:
                # 텍스트 또는 JSON 메시지 수신
                raw_data = await websocket.receive()

                # JSON 메시지 처리
                if "text" in raw_data:
                    text_data = raw_data["text"]

                    # JSON 파싱 시도
                    try:
                        import json
                        data = json.loads(text_data)

                        # ping/pong 처리
                        if data.get("type") == "ping":
                            await websocket.send_json({"type": "pong"})

                        # 일시정지 명령 처리
                        elif data.get("type") == "pause" or data.get("type") == "stop":
                            logger.info(f"Pause command received for session {session_id}")

                            # pause controller를 사용하여 에이전트 일시정지
                            pause_controller = get_pause_controller()
                            success = pause_controller.pause(session_id, reason="user_pause")

                            # 실행 중인 태스크 취소
                            if session_id in _running_tasks:
                                task = _running_tasks[session_id]
                                if not task.done():
                                    task.cancel()
                                    logger.info(f"Cancelled running task for session {session_id}")
                                    del _running_tasks[session_id]

                            # 세션 상태 업데이트
                            if session_id in _async_sessions:
                                _async_sessions[session_id]["status"] = "paused"

                            # 일시정지 확인 메시지 전송 (에이전트 응답은 보내지 않음)
                            await websocket.send_json({
                                "type": "paused",
                                "session_id": session_id,
                                "success": success,
                                "message": "에이전트가 일시정지되었습니다."
                            })

                    except json.JSONDecodeError:
                        # JSON이 아닌 일반 텍스트 메시지 (사용자 질문)
                        message = text_data
                        logger.info(f"User message received for session {session_id}: {message[:100]}...")

                        # 세션이 일시정지 상태였다면 재개
                        pause_controller = get_pause_controller()
                        if pause_controller.is_paused(session_id):
                            pause_controller.resume(session_id)
                            logger.info(f"Resuming paused session {session_id}")

                        # 백그라운드에서 에이전트 실행
                        import asyncio

                        # 기존 실행 중인 태스크가 있으면 취소
                        if session_id in _running_tasks:
                            old_task = _running_tasks[session_id]
                            if not old_task.done():
                                old_task.cancel()
                                logger.info(f"Cancelled existing task for session {session_id}")

                        # 새 태스크 생성 및 저장
                        task = asyncio.create_task(
                            _run_agent_background(
                                session_id=session_id,
                                message=message,
                                language="ko"
                            )
                        )
                        _running_tasks[session_id] = task

            except Exception as e:
                logger.debug(f"WebSocket receive error: {e}")
                break

    except Exception as e:
        logger.error(f"WebSocket error for session {session_id}: {e}")
    finally:
        # 연결 해제 시 실행 중인 태스크 정리
        if session_id in _running_tasks:
            task = _running_tasks[session_id]
            if not task.done():
                task.cancel()
                logger.info(f"Cancelled task on disconnect for session {session_id}")
            del _running_tasks[session_id]

        connection_manager.disconnect(session_id)
