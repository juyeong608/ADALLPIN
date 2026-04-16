"""Full Pipeline Integration Tests

Cognitive → Planning → Execution → Response 전체 흐름 테스트
"""

import pytest

from app.dream_agent.cognitive.cognitive_node import cognitive_node
from app.dream_agent.planning.planning_node import planning_node
from app.dream_agent.execution.execution_node import execution_node
from app.dream_agent.response.response_node import response_node


class TestFullPipeline:
    """전체 파이프라인 통합 테스트"""

    @pytest.mark.asyncio
    async def test_simple_inquiry_flow(self, sample_state):
        """간단한 질문 처리 전체 흐름"""
        state = {
            **sample_state,
            "user_input": "너 뭐 할 수 있어?",
        }

        # Step 1: Cognitive
        cognitive_result = await cognitive_node(state)
        assert cognitive_result.goto == "planning"
        state.update(cognitive_result.update)

        # Step 2: Planning
        planning_result = await planning_node(state)
        assert planning_result.goto == "execution"
        state.update(planning_result.update)

        # Step 3: Execution (Todo 실행)
        # 실행 결과에 따라 execution 또는 response로 이동
        execution_result = await execution_node(state)
        state.update(execution_result.update)

        # 모든 Todo 완료될 때까지 반복 (최대 10회)
        max_iterations = 10
        iteration = 0
        while execution_result.goto == "execution" and iteration < max_iterations:
            execution_result = await execution_node(state)
            state.update(execution_result.update)
            iteration += 1

        # Step 4: Response
        assert execution_result.goto == "response"
        response_result = await response_node(state)

        # 최종 결과 확인
        assert "response_result" in response_result.update

    @pytest.mark.asyncio
    async def test_analysis_request_flow(self, analysis_state):
        """분석 요청 전체 흐름"""
        state = analysis_state.copy()

        # Step 1: Cognitive
        cognitive_result = await cognitive_node(state)
        state.update(cognitive_result.update)

        # 의도 확인
        intent = state["cognitive_result"]["intent"]
        assert intent["domain"] in ["analysis", "inquiry"]

        # Step 2: Planning
        planning_result = await planning_node(state)
        state.update(planning_result.update)

        # Plan 확인
        assert len(state["todos"]) >= 1

        # Step 3: Execution
        execution_result = await execution_node(state)
        state.update(execution_result.update)

        max_iterations = 10
        iteration = 0
        while execution_result.goto == "execution" and iteration < max_iterations:
            execution_result = await execution_node(state)
            state.update(execution_result.update)
            iteration += 1

        # Step 4: Response
        response_result = await response_node(state)

        # 최종 확인
        assert "response_result" in response_result.update
        response = response_result.update["response_result"]
        # response가 중첩 구조일 수 있음
        actual_response = response.get("response", response)
        assert "text" in actual_response or "format" in actual_response

    @pytest.mark.asyncio
    async def test_state_progression(self, sample_state):
        """상태 진행 추적"""
        state = sample_state.copy()
        state_history = []

        # Cognitive
        result = await cognitive_node(state)
        state.update(result.update)
        state_history.append(("cognitive", list(result.update.keys())))

        # Planning
        result = await planning_node(state)
        state.update(result.update)
        state_history.append(("planning", list(result.update.keys())))

        # Execution
        result = await execution_node(state)
        state.update(result.update)
        state_history.append(("execution", list(result.update.keys())))

        # 상태 업데이트 확인
        assert len(state_history) == 3
        assert state_history[0][0] == "cognitive"
        assert state_history[1][0] == "planning"
        assert state_history[2][0] == "execution"

    @pytest.mark.asyncio
    async def test_error_propagation(self, sample_state):
        """에러 전파 테스트"""
        state = {
            **sample_state,
            "user_input": "",  # 빈 입력으로 에러 유발
        }

        # Cognitive (에러 발생해도 계속 진행)
        result = await cognitive_node(state)
        state.update(result.update)
        assert result.goto == "planning"

        # Planning (폴백 Plan 생성)
        result = await planning_node(state)
        state.update(result.update)
        assert result.goto == "execution"

        # 에러가 있어도 파이프라인 완료
        assert "plan" in state


class TestCheckpointerIntegration:
    """Checkpointer 연동 테스트"""

    @pytest.mark.asyncio
    async def test_graph_with_checkpointer(self, sample_state):
        """Checkpointer와 그래프 연동"""
        from app.dream_agent.orchestrator.builder import build_graph
        from app.dream_agent.orchestrator.checkpointer import get_checkpointer

        graph_builder = build_graph()

        async with get_checkpointer() as checkpointer:
            graph = graph_builder.compile(checkpointer=checkpointer)

            # 그래프 실행 (thread_id 필수)
            config = {"configurable": {"thread_id": sample_state["session_id"]}}

            # 첫 번째 실행
            result = await graph.ainvoke(sample_state, config=config)

            assert result is not None
            assert "cognitive_result" in result or "error" in result

    @pytest.mark.asyncio
    async def test_session_resume(self, sample_state):
        """세션 재개 테스트"""
        from app.dream_agent.orchestrator.builder import build_graph
        from app.dream_agent.orchestrator.checkpointer import get_checkpointer

        graph_builder = build_graph()

        async with get_checkpointer() as checkpointer:
            graph = graph_builder.compile(checkpointer=checkpointer)
            config = {"configurable": {"thread_id": "resume-test-001"}}

            # 첫 번째 실행
            state1 = {**sample_state, "session_id": "resume-test-001"}
            result1 = await graph.ainvoke(state1, config=config)

            # 상태 확인
            saved_state = await graph.aget_state(config)
            assert saved_state is not None
