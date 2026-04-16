"""Integration Test Fixtures

공유 픽스처 정의
"""

import asyncio
import platform
import sys
from typing import AsyncGenerator

import pytest

# Windows에서 SelectorEventLoop 사용
if platform.system() == "Windows":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

# Path 설정
sys.path.insert(0, "backend")


@pytest.fixture
def sample_state():
    """기본 AgentState 샘플"""
    return {
        "session_id": "test-session-001",
        "user_input": "라네즈 리뷰 분석해줘",
        "language": "ko",
        "cognitive_result": {},
        "planning_result": {},
        "plan": {},
        "todos": [],
        "execution_results": {},
        "response_result": {},
        "error": None,
        "metadata": {},
    }


@pytest.fixture
def analysis_state():
    """분석 요청 AgentState"""
    return {
        "session_id": "test-analysis-001",
        "user_input": "라네즈 크림 리뷰 100개 수집해서 감성 분석하고 보고서 만들어줘",
        "language": "ko",
        "cognitive_result": {},
        "planning_result": {},
        "plan": {},
        "todos": [],
        "execution_results": {},
        "response_result": {},
        "error": None,
        "metadata": {},
    }


@pytest.fixture
def content_state():
    """콘텐츠 생성 요청 AgentState"""
    return {
        "session_id": "test-content-001",
        "user_input": "지난 분석 결과로 마케팅 보고서 만들어줘",
        "language": "ko",
        "cognitive_result": {},
        "planning_result": {},
        "plan": {},
        "todos": [],
        "execution_results": {},
        "response_result": {},
        "error": None,
        "metadata": {},
    }


@pytest.fixture
def cognitive_result_sample():
    """Cognitive 레이어 결과 샘플"""
    return {
        "intent": {
            "domain": "analysis",
            "category": None,
            "subcategory": None,
            "confidence": 0.92,
            "entities": [
                {"type": "brand", "value": "라네즈", "confidence": 0.95},
                {"type": "product", "value": "크림", "confidence": 0.85},
            ],
            "summary": "라네즈 크림 리뷰 분석 요청",
            "plan_hint": "리뷰 수집 → 전처리 → 감성 분석 → 보고서",
            "raw_input": "라네즈 크림 리뷰 분석해줘",
            "language": "ko",
        },
        "requires_clarification": False,
        "clarification_question": None,
        "context_summary": "라네즈 크림 리뷰 분석 요청",
        "processing_time_ms": 150.0,
        "suggested_tools": ["collector", "preprocessor", "sentiment_analyzer"],
    }
