"""TodoManager — HITL 대기 중 Todo 수정/삭제/추가 + DAG 재검증

Plan dict (model_dump된 상태)를 직접 조작.
"""

from __future__ import annotations

from typing import Any, Optional

from app.core.logging import get_logger

logger = get_logger(__name__)


class TodoManager:
    """Todo 수정/삭제/추가 + DAG 재검증."""

    def modify_todo(self, plan: dict, todo_id: str, changes: dict) -> dict:
        """Todo 파라미터 수정."""
        for todo in plan.get("todos", []):
            if todo.get("id") == todo_id:
                for key, value in changes.items():
                    if key == "tool_params" and isinstance(value, dict):
                        todo.setdefault("tool_params", {}).update(value)
                    else:
                        todo[key] = value
                logger.info("todo modified", todo_id=todo_id, keys=list(changes.keys()))
                break
        else:
            logger.warning("todo not found for modify", todo_id=todo_id)
        return self._rebuild_dag(plan)

    def delete_todo(self, plan: dict, todo_id: str) -> dict:
        """Todo 삭제 + 의존성 정리."""
        plan["todos"] = [t for t in plan.get("todos", []) if t.get("id") != todo_id]
        for todo in plan["todos"]:
            todo["depends_on"] = [d for d in todo.get("depends_on", []) if d != todo_id]
        logger.info("todo deleted", todo_id=todo_id, remaining=len(plan["todos"]))
        return self._rebuild_dag(plan)

    def add_todo(
        self,
        plan: dict,
        new_todo: dict,
        after_todo_id: Optional[str] = None,
    ) -> dict:
        """Todo 추가."""
        existing_ids = [t.get("id", "") for t in plan.get("todos", [])]
        nums = []
        for tid in existing_ids:
            parts = tid.split("_")
            if len(parts) >= 2 and parts[-1].isdigit():
                nums.append(int(parts[-1]))
        next_num = max(nums, default=0) + 1
        new_todo.setdefault("id", f"todo_{next_num:03d}")
        new_todo.setdefault("status", "pending")
        new_todo.setdefault("depends_on", [])
        new_todo.setdefault("tool_params", {})

        if after_todo_id and after_todo_id in existing_ids:
            new_todo["depends_on"] = [after_todo_id]

        plan.setdefault("todos", []).append(new_todo)
        logger.info("todo added", todo_id=new_todo["id"])
        return self._rebuild_dag(plan)

    def validate(self, plan: dict) -> list[str]:
        """DAG 검증 (순환, 유효 참조)."""
        issues: list[str] = []
        todo_ids = {t.get("id") for t in plan.get("todos", [])}

        for t in plan.get("todos", []):
            for dep in t.get("depends_on", []):
                if dep not in todo_ids:
                    issues.append(f"todo {t.get('id')} depends on unknown: {dep}")

        dag = plan.get("dag", plan.get("dependency_graph", {}))
        cycle = self._detect_cycle(dag)
        if cycle:
            issues.append(f"cycle detected: {cycle}")

        return issues

    def _rebuild_dag(self, plan: dict) -> dict:
        """todos의 depends_on으로 DAG 재구성."""
        dag = {}
        for t in plan.get("todos", []):
            dag[t.get("id", "")] = t.get("depends_on", [])
        plan["dag"] = dag
        plan["dependency_graph"] = dag
        return plan

    def _detect_cycle(self, dag: dict[str, list[str]]) -> Optional[str]:
        WHITE, GRAY, BLACK = 0, 1, 2
        color = {k: WHITE for k in dag}

        def dfs(u: str) -> bool:
            color[u] = GRAY
            for v in dag.get(u, []):
                if v not in color:
                    continue
                if color[v] == GRAY:
                    return True
                if color[v] == WHITE and dfs(v):
                    return True
            color[u] = BLACK
            return False

        for node in list(color.keys()):
            if color[node] == WHITE and dfs(node):
                return f"cycle at {node}"
        return None


_manager: Optional[TodoManager] = None


def get_todo_manager() -> TodoManager:
    global _manager
    if _manager is None:
        _manager = TodoManager()
    return _manager
