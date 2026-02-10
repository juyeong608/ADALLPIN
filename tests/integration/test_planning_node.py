"""Planning Node Integration Tests

실제 LLM 연동 테스트 (Cognitive 결과 기반)
"""

import pytest

from app.dream_agent.planning.planning_node import planning_node
from app.dream_agent.models import ExecutionStrategy, PlanStatus


class TestPlanningNodeIntegration:
    """Planning Node 통합 테스트"""

    @pytest.mark.asyncio
    async def test_plan_generation_with_cognitive_result(
        self, sample_state, cognitive_result_sample
    ):
        """Cognitive 결과 기반 Plan 생성"""
        state = {
            **sample_state,
            "cognitive_result": cognitive_result_sample,
        }

        result = await planning_node(state)

        # Command 구조 확인
        assert result.goto == "execution"
        assert "planning_result" in result.update
        assert "plan" in result.update
        assert "todos" in result.update

        # Plan 확인
        plan = result.update["plan"]
        assert plan["session_id"] == sample_state["session_id"]
        assert plan["status"] in [s.value for s in PlanStatus]

    @pytest.mark.asyncio
    async def test_todos_generated(self, sample_state, cognitive_result_sample):
        """Todo 목록 생성 확인"""
        state = {
            **sample_state,
            "cognitive_result": cognitive_result_sample,
        }

        result = await planning_node(state)

        todos = result.update["todos"]
        assert isinstance(todos, list)
        assert len(todos) >= 1

        # 각 Todo 구조 확인
        for todo in todos:
            assert "id" in todo
            assert "task" in todo
            assert "tool" in todo
            assert "status" in todo

    @pytest.mark.asyncio
    async def test_strategy_determined(self, sample_state, cognitive_result_sample):
        """실행 전략 결정 확인"""
        state = {
            **sample_state,
            "cognitive_result": cognitive_result_sample,
        }

        result = await planning_node(state)

        plan = result.update["plan"]
        assert "strategy" in plan
        assert plan["strategy"] in [s.value for s in ExecutionStrategy]

    @pytest.mark.asyncio
    async def test_dependency_graph_created(
        self, sample_state, cognitive_result_sample
    ):
        """의존성 그래프 생성 확인"""
        state = {
            **sample_state,
            "cognitive_result": cognitive_result_sample,
        }

        result = await planning_node(state)

        plan = result.update["plan"]
        assert "dependency_graph" in plan
        assert isinstance(plan["dependency_graph"], dict)

    @pytest.mark.asyncio
    async def test_fallback_on_empty_cognitive_result(self, sample_state):
        """빈 Cognitive 결과에 대한 폴백"""
        state = {
            **sample_state,
            "cognitive_result": {},
        }

        result = await planning_node(state)

        # 폴백 Plan 생성됨
        assert result.goto == "execution"
        assert "plan" in result.update
        assert len(result.update["todos"]) >= 1

    @pytest.mark.asyncio
    async def test_plan_approved_automatically(
        self, sample_state, cognitive_result_sample
    ):
        """Phase 2에서 Plan 자동 승인"""
        state = {
            **sample_state,
            "cognitive_result": cognitive_result_sample,
        }

        result = await planning_node(state)

        plan = result.update["plan"]
        # Phase 2에서는 자동 승인
        assert plan["status"] == PlanStatus.APPROVED.value

    @pytest.mark.asyncio
    async def test_intent_summary_preserved(
        self, sample_state, cognitive_result_sample
    ):
        """의도 요약 보존 확인"""
        state = {
            **sample_state,
            "cognitive_result": cognitive_result_sample,
        }

        result = await planning_node(state)

        plan = result.update["plan"]
        assert "intent_summary" in plan


class TestCognitivePlanningFlow:
    """Cognitive → Planning 연동 테스트"""

    @pytest.mark.asyncio
    async def test_cognitive_to_planning_flow(self, analysis_state):
        """Cognitive → Planning 전체 흐름"""
        from app.dream_agent.cognitive.cognitive_node import cognitive_node

        # Step 1: Cognitive
        cognitive_result = await cognitive_node(analysis_state)
        assert cognitive_result.goto == "planning"

        # Step 2: Planning (Cognitive 결과 연결)
        planning_state = {
            **analysis_state,
            **cognitive_result.update,
        }

        planning_result = await planning_node(planning_state)
        assert planning_result.goto == "execution"

        # 결과 검증
        plan = planning_result.update["plan"]
        todos = planning_result.update["todos"]

        assert plan["session_id"] == analysis_state["session_id"]
        assert len(todos) >= 1
