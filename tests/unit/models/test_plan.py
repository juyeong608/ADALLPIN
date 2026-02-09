"""Plan 모델 테스트

위치: app.dream_agent.models.plan
V2 스키마 기준 (layer='execution' only, tool 필수)
"""

import pytest
from datetime import datetime

from app.dream_agent.models.plan import Plan, PlanVersion, PlanChange
from app.dream_agent.models.todo import TodoItem


class TestPlan:
    """Plan 테스트"""

    def test_create_minimal(self):
        """최소 필수 필드로 생성"""
        plan = Plan(session_id="test-session")

        assert plan.session_id == "test-session"
        assert plan.status.value == "draft"
        assert plan.version == 1
        assert plan.todos == []
        assert plan.versions == []
        assert plan.changes == []

    def test_create_with_todos(self):
        """Todo와 함께 생성"""
        todos = [
            TodoItem(task="작업1", tool="collector"),
            TodoItem(task="작업2", tool="analyzer"),
        ]
        plan = Plan(session_id="test-session", todos=todos)

        assert len(plan.todos) == 2
        assert plan.todos[0].task == "작업1"
        assert plan.todos[1].task == "작업2"

    def test_status_values(self):
        """상태 값 검증"""
        from app.dream_agent.models.enums import PlanStatus

        for status in PlanStatus:
            plan = Plan(session_id="test", status=status)
            assert plan.status == status

    def test_get_todo_by_id(self):
        """ID로 Todo 조회"""
        todos = [
            TodoItem(task="작업1", tool="collector"),
            TodoItem(task="작업2", tool="analyzer"),
        ]
        plan = Plan(session_id="test", todos=todos)

        found = plan.get_todo_by_id(todos[0].id)
        assert found is not None
        assert found.task == "작업1"

        not_found = plan.get_todo_by_id("non-existent")
        assert not_found is None

    def test_get_todos_by_status(self):
        """상태별 Todo 조회"""
        t1 = TodoItem(task="작업1", tool="collector", status="pending")
        t2 = TodoItem(task="작업2", tool="analyzer", status="pending")
        # Note: frozen model이므로 completed 상태로 새로 생성
        t3 = t2.with_status("completed")

        plan = Plan(session_id="test", todos=[t1, t3])

        pending = plan.get_todos_by_status("pending")
        assert len(pending) == 1

        completed = plan.get_todos_by_status("completed")
        assert len(completed) == 1

    def test_get_todos_by_layer(self):
        """레이어별 Todo 조회"""
        todos = [
            TodoItem(task="작업1", tool="collector"),
            TodoItem(task="작업2", tool="analyzer"),
            TodoItem(task="작업3", tool="reporter"),
        ]
        plan = Plan(session_id="test", todos=todos)

        # V2에서는 모든 Todo가 'execution' 레이어
        exec_todos = plan.get_todos_by_layer("execution")
        assert len(exec_todos) == 3

    def test_get_todo_statistics(self):
        """Todo 통계"""
        t1 = TodoItem(task="작업1", tool="collector")
        t2 = TodoItem(task="작업2", tool="analyzer").with_status("completed")
        t3 = TodoItem(task="작업3", tool="reporter").with_status("failed")

        plan = Plan(session_id="test", todos=[t1, t2, t3])

        stats = plan.get_todo_statistics()
        assert stats["pending"] == 1
        assert stats["completed"] == 1
        assert stats["failed"] == 1
        assert stats["total"] == 3

    def test_get_progress_percentage(self):
        """진행률 계산"""
        t1 = TodoItem(task="작업1", tool="collector").with_status("completed")
        t2 = TodoItem(task="작업2", tool="analyzer").with_status("completed")
        t3 = TodoItem(task="작업3", tool="reporter")
        t4 = TodoItem(task="작업4", tool="exporter")

        plan = Plan(session_id="test", todos=[t1, t2, t3, t4])

        progress = plan.get_progress_percentage()
        assert progress == 50.0

    def test_empty_plan_progress(self):
        """빈 Plan 진행률"""
        plan = Plan(session_id="test", todos=[])
        assert plan.get_progress_percentage() == 0.0

    def test_topological_sort(self):
        """위상 정렬"""
        todos = [
            TodoItem(id="t1", task="수집", tool="collector"),
            TodoItem(id="t2", task="분석", tool="analyzer", depends_on=["t1"]),
            TodoItem(id="t3", task="보고", tool="reporter", depends_on=["t1", "t2"]),
        ]
        plan = Plan(session_id="test", todos=todos)

        sorted_todos = plan.topological_sort()
        sorted_ids = [t.id for t in sorted_todos]

        # t1이 가장 먼저, t3이 가장 나중에
        assert sorted_ids.index("t1") < sorted_ids.index("t2")
        assert sorted_ids.index("t2") < sorted_ids.index("t3")

    def test_get_ready_todos(self):
        """실행 가능한 Todo 목록"""
        todos = [
            TodoItem(id="t1", task="수집", tool="collector"),
            TodoItem(id="t2", task="분석", tool="analyzer", depends_on=["t1"]),
        ]
        plan = Plan(session_id="test", todos=todos)

        ready = plan.get_ready_todos()
        # t1만 실행 가능 (의존성 없음)
        assert len(ready) == 1
        assert ready[0].id == "t1"


class TestPlanChange:
    """PlanChange 테스트"""

    def test_create_change(self):
        """변경 이력 생성"""
        change = PlanChange(
            change_type="create",
            reason="Initial plan creation",
            actor="system"
        )

        assert change.change_type == "create"
        assert change.reason == "Initial plan creation"
        assert change.actor == "system"
        assert change.change_id is not None

    def test_change_types(self):
        """변경 타입 검증"""
        # V2 valid types
        valid_types = [
            "create", "add_todo", "remove_todo", "modify_todo",
            "reorder", "approve", "reject", "nl_edit"
        ]

        for change_type in valid_types:
            change = PlanChange(change_type=change_type, reason="test")
            assert change.change_type == change_type


class TestPlanVersion:
    """PlanVersion 테스트"""

    def test_create_version(self):
        """버전 생성"""
        todo = TodoItem(task="작업", tool="collector")
        todos_snapshot = [todo.model_dump()]

        version = PlanVersion(
            version=1,
            todos_snapshot=todos_snapshot,
            change_id="change-001",
            change_summary="Initial version"
        )

        assert version.version == 1
        assert len(version.todos_snapshot) == 1
        assert version.change_summary == "Initial version"


class TestPlanSerialization:
    """Plan 직렬화 테스트"""

    def test_to_dict(self):
        """딕셔너리 변환"""
        plan = Plan(session_id="test")
        data = plan.model_dump()

        assert isinstance(data, dict)
        assert data["session_id"] == "test"

    def test_to_json(self):
        """JSON 변환"""
        plan = Plan(session_id="test")
        json_str = plan.model_dump_json()

        assert isinstance(json_str, str)
        assert "test" in json_str
