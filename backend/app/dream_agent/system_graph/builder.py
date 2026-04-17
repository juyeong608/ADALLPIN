"""System Graph — 4-Layer LangGraph 조립

Cognitive → Planning → Execution → Response, Command hand-off 기반.

각 stage 함수는 해당 레이어 폴더의 `{layer}_stage.py`에 정의되어 있으며,
본 파일은 그것들을 StateGraph로 조립하는 역할만 담당.

POC: in-memory 실행 (checkpointer 없이). 향후 AsyncPostgresSaver 연결 예정.

Reference:
- docs/agent_specs/system_architecture_spec_v1.5.md §3
- docs/.claude/4layer_system/system_architecture.md
"""

from __future__ import annotations

from langgraph.graph import START, StateGraph

from app.dream_agent.cognitive.cognitive_stage import cognitive_stage
from app.dream_agent.execution.execution_stage import execution_stage
from app.dream_agent.planning.planning_stage import planning_stage
from app.dream_agent.response.response_stage import response_stage
from app.dream_agent.states.agent_state import AgentState


def build_graph():
    """4-Layer LangGraph 조립. POC는 in-memory (checkpointer 없음).

    노드 이름 문자열("cognitive" 등)은 WebSocket layer_start/layer_complete
    이벤트에서 대시보드가 참조하므로 유지.
    Cognitive ~ Response 간 엣지는 Command(goto=...)로 라우팅되므로
    add_edge는 START → cognitive 하나만 필요.
    """
    g = StateGraph(AgentState)
    g.add_node("cognitive", cognitive_stage)
    g.add_node("planning", planning_stage)
    g.add_node("execution", execution_stage)
    g.add_node("response", response_stage)

    g.add_edge(START, "cognitive")

    return g.compile()
