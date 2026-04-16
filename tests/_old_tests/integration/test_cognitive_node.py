"""Cognitive Node Integration Tests

실제 LLM 연동 테스트
"""

import pytest

from app.dream_agent.cognitive.cognitive_node import cognitive_node
from app.dream_agent.models import IntentDomain


class TestCognitiveNodeIntegration:
    """Cognitive Node 통합 테스트"""

    @pytest.mark.asyncio
    async def test_analyze_request(self, sample_state):
        """분석 요청 의도 분류"""
        state = {
            **sample_state,
            "user_input": "라네즈 크림 리뷰 분석해줘",
        }

        result = await cognitive_node(state)

        # Command 구조 확인
        assert result.goto == "planning"
        assert "cognitive_result" in result.update

        # 결과 확인
        cognitive_result = result.update["cognitive_result"]
        assert "intent" in cognitive_result
        assert cognitive_result["intent"]["domain"] == "analysis"
        assert cognitive_result["intent"]["confidence"] > 0.5

    @pytest.mark.asyncio
    async def test_content_request(self, content_state):
        """콘텐츠 생성 요청 의도 분류"""
        result = await cognitive_node(content_state)

        assert result.goto == "planning"
        cognitive_result = result.update["cognitive_result"]

        # content 또는 inquiry 도메인
        assert cognitive_result["intent"]["domain"] in ["content", "inquiry", "analysis"]

    @pytest.mark.asyncio
    async def test_inquiry_request(self, sample_state):
        """질문 요청 의도 분류"""
        state = {
            **sample_state,
            "user_input": "너 뭐 할 수 있어?",
        }

        result = await cognitive_node(state)

        assert result.goto == "planning"
        cognitive_result = result.update["cognitive_result"]
        assert cognitive_result["intent"]["domain"] == "inquiry"

    @pytest.mark.asyncio
    async def test_entity_extraction(self, sample_state):
        """엔티티 추출 테스트"""
        state = {
            **sample_state,
            "user_input": "설화수 자음생크림 리뷰 분석해줘",
        }

        result = await cognitive_node(state)

        cognitive_result = result.update["cognitive_result"]
        entities = cognitive_result["intent"].get("entities", [])

        # 브랜드 엔티티 확인
        brand_entities = [e for e in entities if e["type"] == "brand"]
        assert len(brand_entities) >= 1

    @pytest.mark.asyncio
    async def test_suggested_tools(self, analysis_state):
        """도구 추천 테스트"""
        result = await cognitive_node(analysis_state)

        cognitive_result = result.update["cognitive_result"]
        suggested_tools = cognitive_result.get("suggested_tools", [])

        # 분석 도메인이면 관련 도구 추천
        if cognitive_result["intent"]["domain"] == "analysis":
            assert len(suggested_tools) > 0

    @pytest.mark.asyncio
    async def test_processing_time_recorded(self, sample_state):
        """처리 시간 기록 확인"""
        result = await cognitive_node(sample_state)

        cognitive_result = result.update["cognitive_result"]
        assert "processing_time_ms" in cognitive_result
        assert cognitive_result["processing_time_ms"] > 0

    @pytest.mark.asyncio
    async def test_error_handling(self, sample_state):
        """에러 처리 (빈 입력)"""
        state = {
            **sample_state,
            "user_input": "",
        }

        result = await cognitive_node(state)

        # 에러 발생해도 planning으로 이동
        assert result.goto == "planning"
        assert "cognitive_result" in result.update
