"""Execution Layer

Plan 받아 Tool을 오케스트레이션하여 실행.

컴포넌트:
  - execution_node: LangGraph 진입점 + 입력 검증 + 결과 집계
  - Orchestrator: 전략 결정(StrategyDecider) + 배치 실행 분기
  - ToolExecutor: 개별 Tool 실행 (ToolRegistry 연결)

Reference: docs/agent_specs/system_architecture_spec_v1.3.md §2.4
"""

from app.dream_agent.execution.execution_node import execution_node
from app.dream_agent.execution.orchestrator import Orchestrator, StrategyDecider
from app.dream_agent.execution.tool_executor import ToolExecutor

__all__ = [
    "execution_node",
    "Orchestrator",
    "StrategyDecider",
    "ToolExecutor",
]
