"""Graph Builder

LangGraph StateGraph 빌드
Reference: docs/specs/ARCHITECTURE.md#Graph
"""

from typing import Any

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.core.logging import get_logger
from app.dream_agent.cognitive.cognitive_node import cognitive_node
from app.dream_agent.execution.execution_node import execution_node
from app.dream_agent.orchestrator.checkpointer import get_checkpointer
from app.dream_agent.orchestrator.config import OrchestratorConfig, default_config
from app.dream_agent.orchestrator.router import (
    route_after_cognitive,
    route_after_execution,
    route_after_planning,
)
from app.dream_agent.planning.planning_node import planning_node
from app.dream_agent.response.response_node import response_node
from app.dream_agent.states.agent_state import AgentState

logger = get_logger(__name__)


def build_graph(config: OrchestratorConfig = default_config) -> StateGraph:
    """StateGraph 빌드

    Args:
        config: 오케스트레이터 설정

    Returns:
        빌드된 StateGraph (컴파일 전)
    """
    logger.info("Building StateGraph...")

    # Create graph
    graph = StateGraph(AgentState)

    # Add nodes
    graph.add_node(config.node_cognitive, cognitive_node)
    graph.add_node(config.node_planning, planning_node)
    graph.add_node(config.node_execution, execution_node)
    graph.add_node(config.node_response, response_node)

    # Entry point
    graph.add_edge(START, config.node_cognitive)

    # Conditional edges
    graph.add_conditional_edges(
        config.node_cognitive,
        route_after_cognitive,
        {
            "planning": config.node_planning,
            "response": config.node_response,  # clarification 케이스를 위한 직접 경로 추가
            "__end__": END,
        },
    )

    graph.add_conditional_edges(
        config.node_planning,
        route_after_planning,
        {
            "execution": config.node_execution,
            "__end__": END,
        },
    )

    graph.add_conditional_edges(
        config.node_execution,
        route_after_execution,
        {
            "execution": config.node_execution,
            "response": config.node_response,
            "__end__": END,
        },
    )

    # Response -> END
    graph.add_edge(config.node_response, END)

    logger.info("StateGraph built successfully")
    return graph


async def create_agent(
    config: OrchestratorConfig = default_config,
    checkpointer: Any = None,
) -> CompiledStateGraph:
    """컴파일된 에이전트 생성

    Args:
        config: 오케스트레이터 설정
        checkpointer: 외부에서 전달된 checkpointer (선택)

    Returns:
        컴파일된 LangGraph 에이전트

    Note:
        checkpointer 없이 호출하면 메모리 기반으로 동작 (테스트/개발용)
        프로덕션에서는 get_checkpointer() context manager와 함께 사용:

        async with get_checkpointer() as checkpointer:
            agent = await create_agent(checkpointer=checkpointer)
    """
    logger.info("Creating agent...")

    # Build and compile graph
    graph = build_graph(config)
    agent = graph.compile(
        checkpointer=checkpointer,
        interrupt_before=config.interrupt_before,
    )

    logger.info(
        "Agent created successfully",
        interrupt_before=config.interrupt_before,
        has_checkpointer=checkpointer is not None,
    )

    return agent


# Agent singleton with checkpointer
_agent: CompiledStateGraph | None = None
_checkpointer_context = None
_last_config_hash = None


async def get_agent() -> CompiledStateGraph:
    """Agent 싱글톤 반환 (checkpointer 포함)

    프로덕션 및 개발 모두에서 checkpointer를 사용합니다.
    """
    global _agent, _checkpointer_context, _last_config_hash

    # Config가 변경되었는지 확인
    current_config_hash = hash(str(default_config.interrupt_before))

    if _agent is None or _last_config_hash != current_config_hash:
        # 기존 checkpointer 정리
        if _checkpointer_context is not None:
            try:
                await _checkpointer_context.__aexit__(None, None, None)
            except:
                pass

        # Create checkpointer context
        _checkpointer_context = get_checkpointer()
        checkpointer = await _checkpointer_context.__aenter__()

        # Create agent with checkpointer
        _agent = await create_agent(checkpointer=checkpointer)
        _last_config_hash = current_config_hash
        logger.info("Agent created with checkpointer", interrupt_before=default_config.interrupt_before)

    return _agent
