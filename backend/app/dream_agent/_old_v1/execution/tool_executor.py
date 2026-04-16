"""Tool Executor — 개별 Tool 실행

책임:
  - ToolRegistry에서 Tool 클래스 로드 (import_tool)
  - Tool 인스턴스화
  - 파라미터 검증 (BaseTool.validate_params)
  - Tool 실행 (타임아웃 적용)
  - ExecutionResult 생성

Reference: docs/agent_specs/system_architecture_spec_v1.3.md §2.4
"""

import asyncio
import time
from datetime import datetime
from typing import Any

from app.core.logging import get_logger
from app.dream_agent.models import ExecutionContext, ExecutionResult, TodoItem
from app.dream_agent.states.agent_state import AgentState
from app.dream_agent.tools.registry import get_registry

logger = get_logger(__name__)


class ToolExecutor:
    """개별 Tool 실행기

    execution_node/orchestrator가 호출하여 단일 Todo를 실행.
    실패 시에도 예외를 던지지 않고 ExecutionResult(success=False)를 반환.
    """

    def __init__(self):
        self._registry = get_registry()

    async def execute(
        self,
        todo: TodoItem,
        state: AgentState,
    ) -> ExecutionResult:
        """Todo 1개를 실행하고 결과 반환.

        Args:
            todo: 실행할 Todo
            state: AgentState (ExecutionContext 구성용)

        Returns:
            ExecutionResult (success True/False)
        """
        started_at = datetime.utcnow()
        start = time.time()

        tool_spec: Any = None
        try:
            # 1. Tool 클래스 로드
            tool_cls = self._registry.import_tool(todo.tool)
            tool_spec = self._registry.get(todo.tool)

            if tool_spec is None:
                return self._failed(
                    todo, started_at, start,
                    error=f"Tool spec 없음: '{todo.tool}'",
                )

            # 2. 인스턴스화
            tool = tool_cls(spec=tool_spec)

            # 3. 파라미터 검증
            valid, errors = tool.validate_params(todo.tool_params)
            if not valid:
                return self._failed(
                    todo, started_at, start,
                    error=f"파라미터 검증 실패: {errors}",
                )

            # 4. ExecutionContext 생성
            plan_dict = state.get("plan") or {}
            context = ExecutionContext(
                session_id=state.get("session_id", ""),
                plan_id=plan_dict.get("plan_id", ""),
                client_id=state.get("client_id"),
                user_id=state.get("user_id"),
                language=state.get("language", "ko"),
                previous_results=state.get("execution_results", {}),
                session_memory=state.get("session_memory", {}),
            )

            # 5. Tool 실행 (타임아웃)
            merged_params = tool.merge_params(todo.tool_params)

            logger.info(
                "Tool execution start",
                todo_id=todo.id,
                tool=todo.tool,
                agent=todo.agent,
                timeout_sec=tool_spec.timeout_sec,
            )

            data = await asyncio.wait_for(
                tool.execute(merged_params, context),
                timeout=tool_spec.timeout_sec,
            )

            # 6. 결과 검증
            if not data:
                return self._failed(
                    todo, started_at, start,
                    error="Tool이 빈 결과 반환",
                )

            # 7. 성공
            completed_at = datetime.utcnow()
            duration_ms = (time.time() - start) * 1000

            logger.info(
                "Tool execution success",
                todo_id=todo.id,
                tool=todo.tool,
                duration_ms=duration_ms,
            )

            return ExecutionResult(
                success=True,
                data=data,
                todo_id=todo.id,
                tool=todo.tool,
                started_at=started_at,
                completed_at=completed_at,
                execution_time_ms=duration_ms,
            )

        except asyncio.TimeoutError:
            timeout = tool_spec.timeout_sec if tool_spec else 0
            return self._failed(
                todo, started_at, start,
                error=f"Tool 타임아웃 ({timeout}s 초과)",
            )
        except ImportError as e:
            return self._failed(
                todo, started_at, start,
                error=f"Tool 로드 실패: {e}",
            )
        except Exception as e:
            logger.exception("Tool execution error", todo_id=todo.id, tool=todo.tool)
            return self._failed(
                todo, started_at, start,
                error=f"Tool 실행 에러: {e}",
            )

    def _failed(
        self,
        todo: TodoItem,
        started_at: datetime,
        start: float,
        error: str,
    ) -> ExecutionResult:
        """실패 ExecutionResult 생성 헬퍼"""
        duration_ms = (time.time() - start) * 1000
        logger.warning(
            "Tool execution failed",
            todo_id=todo.id,
            tool=todo.tool,
            error=error,
            duration_ms=duration_ms,
        )
        return ExecutionResult(
            success=False,
            error=error,
            todo_id=todo.id,
            tool=todo.tool,
            started_at=started_at,
            completed_at=datetime.utcnow(),
            execution_time_ms=duration_ms,
        )
