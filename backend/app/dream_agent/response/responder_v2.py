"""Responder v2 — ExecutionResult → ResponsePayload

Sprint 4: 4-Layer의 마지막 변환 — "기계 언어 → 사용자 언어" 역번역.

Reference: docs/.claude/4layer_system/system_architecture.md  Response Layer
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from app.core.logging import get_logger
from app.dream_agent.llm_manager import get_llm_client
from app.dream_agent.schemas.execution_result import ExecutionResult, TodoStatus
from app.dream_agent.schemas.response_payload import ResponsePayload
from app.dream_agent.schemas.structured_query import StructuredQuery

logger = get_logger(__name__)

PROMPT_PATH = (
    Path(__file__).parent.parent
    / "llm_manager" / "prompts" / "response_v2.yaml"
)


def load_prompt_config() -> dict:
    with open(PROMPT_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


class ResponderV2:
    def __init__(self):
        self.client = get_llm_client("response")
        self._prompt_config = load_prompt_config()

    def _build_execution_summary(self, exec_result: ExecutionResult) -> dict[str, Any]:
        """LLM에 전달할 압축된 실행 결과 요약."""
        summary: dict[str, Any] = {}
        for tid, r in exec_result.todos.items():
            entry = {
                "tool": r.tool,
                "agent": r.agent,
                "status": r.status.value,
                "is_mock": r.is_mock,
            }
            if r.error:
                entry["error"] = r.error
            # 데이터에서 핵심 키만 추출 (너무 길면 생략)
            if isinstance(r.data, dict):
                for k, v in r.data.items():
                    if k.startswith("_"):
                        continue
                    # 리스트/dict는 크기만
                    if isinstance(v, list):
                        entry[k] = v if len(v) <= 5 else f"[{len(v)} items]"
                    elif isinstance(v, dict):
                        entry[k] = v if len(json.dumps(v)) < 300 else f"{{...{len(v)} keys}}"
                    else:
                        entry[k] = v
            summary[tid] = entry
        return summary

    async def respond(
        self,
        structured_query: StructuredQuery,
        exec_result: ExecutionResult,
    ) -> ResponsePayload:
        system_prompt = self._prompt_config.get("system_prompt", "")
        user_template = self._prompt_config.get("user_template", "")

        lang_instructions = self._prompt_config.get("language_instructions", {})
        lang = structured_query.meta.language
        if lang in lang_instructions:
            system_prompt += f"\n\n{lang_instructions[lang]}"

        # Few-shot embed
        examples = self._prompt_config.get("examples", [])
        if examples:
            example_block = "\n\n## Examples\n"
            for i, ex in enumerate(examples, 1):
                example_block += f"\n### Example {i}\n"
                example_block += f"StructuredQuery:\n{json.dumps(ex['structured_query'], ensure_ascii=False, indent=2)}\n"
                example_block += f"ExecutionSummary:\n{json.dumps(ex['execution_summary'], ensure_ascii=False, indent=2)}\n"
                example_block += f"halted={ex['halted']}, halt_reason={ex['halt_reason']}\n"
                example_block += f"Response:\n{json.dumps(ex['response'], ensure_ascii=False, indent=2)}\n"
            system_prompt += example_block

        sq_json = json.dumps(
            structured_query.model_dump(mode="json"), ensure_ascii=False, indent=2
        )
        exec_summary = self._build_execution_summary(exec_result)
        exec_json = json.dumps(exec_summary, ensure_ascii=False, indent=2, default=str)

        halted = exec_result.overall_status == TodoStatus.FAILED
        halt_reason = exec_result.halt_reason or ""

        user_prompt = user_template.format(
            structured_query_json=sq_json,
            execution_summary_json=exec_json,
            halted=str(halted).lower(),
            halt_reason=halt_reason,
        )

        try:
            result = await self.client.generate_json(
                prompt=user_prompt,
                system_prompt=system_prompt,
            )
        except Exception as e:
            logger.error("responder_v2 LLM call failed", error=str(e))
            return ResponsePayload(
                format="error",
                text=f"응답 생성 중 오류가 발생했습니다: {e}",
                error=str(e),
            )

        try:
            payload = ResponsePayload.model_validate(result)
        except ValidationError as e:
            logger.error("responder_v2 Pydantic parse failed", error=str(e))
            # LLM이 text만 뱉은 경우 등 fallback
            return ResponsePayload(
                format="error",
                text=f"응답 파싱 실패. LLM 원본: {str(result)[:500]}",
                error=f"Pydantic parse error: {e}",
            )

        # meta 보강 (LLM이 채우지 않은 경우)
        payload.meta.setdefault("completed_todos",
                                sum(1 for r in exec_result.todos.values()
                                    if r.status == TodoStatus.COMPLETED))
        payload.meta.setdefault("total_duration_ms", exec_result.total_duration_ms)

        return payload
