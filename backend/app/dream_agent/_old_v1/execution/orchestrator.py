"""Orchestrator — 전략 결정 + 배치 실행

책임:
  - DAG 분석 기반 실행 전략 결정 (StrategyDecider)
  - 의존성 해결된 실행 가능 Todo 탐색
  - 전략별 실행 분기 (SINGLE/SEQUENTIAL/PARALLEL/FAN_OUT)
  - ToolExecutor 호출

spec §2.4: Execution이 전략 결정. Planning의 strategy_hint는 참고만.

Reference: docs/agent_specs/system_architecture_spec_v1.3.md §2.4
"""

import asyncio

from app.core.logging import get_logger
from app.dream_agent.execution.tool_executor import ToolExecutor
from app.dream_agent.models import ExecutionResult, ExecutionStrategy, Plan, TodoItem
from app.dream_agent.states.agent_state import AgentState

logger = get_logger(__name__)


class StrategyDecider:
    """DAG 분석 기반 전략 결정

    판단 순서:
      1. Todo 1개 → SINGLE
      2. 같은 tool + 독립 파라미터 N개 → FAN_OUT
      3. 의존성 없음 → PARALLEL
      4. 그 외 → SEQUENTIAL
    """

    def decide(self, plan: Plan) -> ExecutionStrategy:
        """실행 전략 결정"""
        todos = plan.todos

        if not todos:
            return ExecutionStrategy.SEQUENTIAL  # 안전 기본값

        if len(todos) == 1:
            return ExecutionStrategy.SINGLE

        if self._is_fan_out(todos):
            return ExecutionStrategy.FAN_OUT

        if not self._has_dependencies(todos):
            return ExecutionStrategy.PARALLEL

        return ExecutionStrategy.SEQUENTIAL

    def _is_fan_out(self, todos: list[TodoItem]) -> bool:
        """같은 tool + 모두 독립 파라미터 (의존성 없음)"""
        tools = {t.tool for t in todos}
        return len(tools) == 1 and not any(t.depends_on for t in todos)

    def _has_dependencies(self, todos: list[TodoItem]) -> bool:
        """Todo 중 의존성 있는 것이 하나라도 있는가"""
        return any(t.depends_on for t in todos)


class Orchestrator:
    """전략별 실행 분기 + 배치 처리"""

    def __init__(self):
        self.strategy_decider = StrategyDecider()
        self.tool_executor = ToolExecutor()

    async def execute_batch(
        self,
        plan: Plan,
        state: AgentState,
    ) -> list[ExecutionResult]:
        """한 번의 execution_node 호출에서 처리할 Todo 배치 실행

        Args:
            plan: Plan 모델
            state: AgentState

        Returns:
            실행된 Todo들의 ExecutionResult 리스트 (빈 리스트면 실행할 Todo 없음)
        """
        # 전략 결정
        strategy = self.strategy_decider.decide(plan)
        logger.info(
            "Strategy decided",
            strategy=strategy.value,
            total_todos=len(plan.todos),
        )

        # 실행 가능 Todo 탐색
        ready = self._get_ready_todos(plan, state)
        if not ready:
            logger.info("No ready todos for execution")
            return []

        logger.info(
            "Executing batch",
            strategy=strategy.value,
            ready_count=len(ready),
        )

        # 전략별 분기
        if strategy == ExecutionStrategy.SINGLE:
            return [await self.tool_executor.execute(ready[0], state)]

        if strategy == ExecutionStrategy.SEQUENTIAL:
            # 1개씩 실행, 나머지는 다음 루프 (execution_node 재진입)
            return [await self.tool_executor.execute(ready[0], state)]

        if strategy in (ExecutionStrategy.PARALLEL, ExecutionStrategy.FAN_OUT):
            # 독립 Todo 동시 실행 (asyncio.gather)
            # Phase 2+: LangGraph Send API로 전환
            tasks = [
                self.tool_executor.execute(todo, state)
                for todo in ready
            ]
            return await asyncio.gather(*tasks, return_exceptions=False)

        # CYCLIC / SWARM — 미지원
        logger.warning(
            "Strategy not supported, fallback to SEQUENTIAL",
            strategy=strategy.value,
        )
        return [await self.tool_executor.execute(ready[0], state)]

    def _get_ready_todos(self, plan: Plan, state: AgentState) -> list[TodoItem]:
        """의존성 해결된 실행 가능 Todo 탐색

        state["execution_results"]를 기준으로 완료된 Todo 파악.
        """
        completed_ids = set(state.get("execution_results", {}).keys())

        ready = [
            t for t in plan.todos
            if t.status == "pending"
            and all(dep in completed_ids for dep in t.depends_on)
        ]
        return sorted(ready, key=lambda t: t.priority)
