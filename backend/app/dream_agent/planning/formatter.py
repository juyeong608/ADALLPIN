"""Planning Output Formatter

Planning 산출물을 3종으로 포맷:
  1. Execution용 — state["todos"] (Plan 모델 그대로)
  2. 시각화용 — state["plan"]["visualization"] (사용자/UI 소비)
  3. 문서용 — state["planning_result"]["generation_trace"] (감사/학습)

Reference: docs/agent_specs/main_graph_state_spec_v1.2.md §2.1
"""

from typing import Any

from app.core.logging import get_logger
from app.dream_agent.models import Plan

logger = get_logger(__name__)

# agent → 한국어 표시명 (UI용)
AGENT_DISPLAY_NAMES: dict[str, str] = {
    "collection_agent": "수집 에이전트",
    "preprocessing_agent": "전처리 에이전트",
    "analysis_agent": "분석 에이전트",
    "report_agent": "리포트 에이전트",
    "pdf_agent": "PDF 에이전트",
    "image_creation_agent": "이미지 에이전트",
    "video_creation_agent": "스토리보드 에이전트",
}


class PlanFormatter:
    """Planning 산출물 포맷터"""

    def to_visualization(
        self,
        plan: Plan,
        step2_raw: dict[str, Any],
    ) -> dict[str, Any]:
        """시각화용 Plan 요약 생성

        채팅/UI에서 사용자가 "이 계획으로 진행할까요?"를 판단하는 데 사용.

        Args:
            plan: 파싱된 Plan 모델
            step2_raw: Step 2 LLM 원본 (agent 필드 참조)

        Returns:
            시각화용 dict (state["plan"]["visualization"]에 저장)
        """
        raw_todos = step2_raw.get("todos", [])

        # todo_id → step 번호 매핑 (1-based)
        id_to_step: dict[str, int] = {}
        for idx, todo in enumerate(plan.todos):
            id_to_step[todo.id] = idx + 1

        steps = []
        for idx, todo in enumerate(plan.todos):
            raw_agent = raw_todos[idx].get("agent", "") if idx < len(raw_todos) else ""
            display_agent = AGENT_DISPLAY_NAMES.get(raw_agent, raw_agent)

            # depends_on UUID → step 번호 변환
            dep_steps = [
                id_to_step[dep_id]
                for dep_id in todo.depends_on
                if dep_id in id_to_step
            ]

            steps.append({
                "step": idx + 1,
                "label": todo.task,
                "description": todo.description or "",
                "agent": display_agent,
                "agent_id": raw_agent,
                "tool": todo.tool,
                "depends_on_steps": dep_steps,
                "requires_approval": todo.requires_approval,
            })

        return {
            "summary": plan.intent_summary or "",
            "total_steps": len(steps),
            "estimated_duration_sec": plan.estimated_duration_sec,
            "strategy": plan.strategy.value if plan.strategy else "sequential",
            "steps": steps,
            "mermaid_diagram": self.to_mermaid(plan, step2_raw),
        }

    def to_document(
        self,
        plan: Plan,
        step1_result: dict[str, Any],
        step2_result: dict[str, Any],
        validation_result: tuple[bool, list[str]],
        retries: int = 0,
    ) -> dict[str, Any]:
        """문서/감사용 Plan 상세 기록 생성

        3단계 생성 과정을 모두 기록하여 추후 분석/학습에 사용.

        Args:
            plan: 파싱된 Plan 모델
            step1_result: Step 1 LLM 응답 (macro plan)
            step2_result: Step 2 LLM 응답 (todos)
            validation_result: Step 3 검증 결과 (is_valid, errors)
            retries: 재생성 횟수

        Returns:
            문서용 dict (state["planning_result"]에 저장)
        """
        is_valid, errors = validation_result

        # Tool 선택 근거 구성
        raw_todos = step2_result.get("todos", [])
        tool_selection_reason: dict[str, str] = {}
        for td in raw_todos:
            tool_name = td.get("tool", "")
            description = td.get("description", td.get("task", ""))
            if tool_name:
                tool_selection_reason[tool_name] = description

        return {
            "plan_id": plan.id if hasattr(plan, "id") else "",
            "version": 1,
            "requires_approval": any(
                td.get("requires_approval", False) for td in raw_todos
            ),
            "approved_by": None,
            "approved_at": None,

            "generation_trace": {
                "step1_macro_plan": {
                    "input": plan.intent_summary or "",
                    "output": [
                        s.get("label", "") for s in step1_result.get("macro_steps", [])
                    ],
                    "complexity": step1_result.get("complexity", "unknown"),
                    "duration_ms": step1_result.get("_duration_ms", 0),
                },
                "step2_todo_decomposition": {
                    "input": f"{len(step1_result.get('macro_steps', []))}개 큰 단위 + ToolRegistry 카탈로그",
                    "output": f"TodoItem {len(raw_todos)}개",
                    "strategy_hint": step2_result.get("strategy_hint", ""),
                    "duration_ms": step2_result.get("_duration_ms", 0),
                },
                "step3_validation": {
                    "structural": is_valid,
                    "dag": is_valid,
                    "logical": is_valid,
                    "retries": retries,
                    "errors": errors if not is_valid else [],
                    "duration_ms": 0,  # 코드 검증이라 거의 0
                },
            },

            "tool_selection_reason": tool_selection_reason,
        }

    def to_mermaid(
        self,
        plan: Plan,
        step2_raw: dict[str, Any],
    ) -> str:
        """Mermaid 다이어그램 생성

        Args:
            plan: Plan 모델
            step2_raw: Step 2 원본 (agent 필드 참조)

        Returns:
            Mermaid 다이어그램 문자열
        """
        raw_todos = step2_raw.get("todos", [])
        lines = ["graph TD"]

        # 노드 정의
        for idx, todo in enumerate(plan.todos):
            node_id = f"T{idx}"
            raw_agent = raw_todos[idx].get("agent", "") if idx < len(raw_todos) else ""
            short_agent = raw_agent.replace("_agent", "") if raw_agent else "?"
            label = f"{todo.task}\\n[{short_agent}]"
            lines.append(f"  {node_id}[\"{label}\"]")

        # 엣지 정의
        id_to_idx: dict[str, int] = {
            todo.id: idx for idx, todo in enumerate(plan.todos)
        }

        for idx, todo in enumerate(plan.todos):
            for dep_id in todo.depends_on:
                dep_idx = id_to_idx.get(dep_id)
                if dep_idx is not None:
                    lines.append(f"  T{dep_idx} --> T{idx}")

        # 스타일 (agent별 색상)
        agent_colors: dict[str, str] = {
            "collection_agent": "#4CAF50",
            "preprocessing_agent": "#2196F3",
            "analysis_agent": "#FF9800",
            "report_agent": "#9C27B0",
            "pdf_agent": "#E91E63",
            "image_creation_agent": "#00BCD4",
            "video_creation_agent": "#795548",
        }

        for idx, todo in enumerate(plan.todos):
            raw_agent = raw_todos[idx].get("agent", "") if idx < len(raw_todos) else ""
            color = agent_colors.get(raw_agent, "#607D8B")
            lines.append(f"  style T{idx} fill:{color},color:white")

        return "\n".join(lines)
