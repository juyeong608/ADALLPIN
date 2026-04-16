"""Sprint 1 — Cognitive 최소 구현 검증 (StructuredQuery 생성)

실행:
    cd backend
    uv run python -m _scratch.sprint1_cognitive_test

산출물:
    docs/.claude/4layer_system/sprint1_result_260416.json
    docs/.claude/4layer_system/sprint1_result_260416.md  (요약)

검증 가설 (5개):
    H1 targets.brand/source 정확 추출   (10개 중 8개+)
    H2 goal.depth 기대값 일치          (10개 중 7개+)
    H3 TaskType enum 안에서만 선택     (10개 중 10개, 위반 0)
    H4 복합 의도 2개+ task 분해         (복합 3개 중 2개+)
    H5 모호 쿼리에서 meta.missing 기록  (모호 3개 중 2개+)
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path
from time import perf_counter

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

import yaml  # noqa: E402

from app.dream_agent.llm_manager import get_llm_client  # noqa: E402
from app.dream_agent.schemas.structured_query import (  # noqa: E402
    StructuredQuery,
    TaskType,
)

PROMPT_PATH = (
    ROOT / "backend" / "app" / "dream_agent" / "llm_manager" / "prompts" / "structured_query.yaml"
)

VALID_TASK_TYPES = {t.value for t in TaskType}

# ─── 10 쿼리 + 기대값 (가설 검증용) ───

TEST_CASES: list[dict] = [
    # Brief / 단일 의도 / 완전한 대상
    {
        "id": "T01",
        "query": "블루밍글로우 리뷰 감성 어때?",
        "tag": "brief_single",
        "expected": {
            "brand": "블루밍글로우",
            "source": "naver",          # default 주입 기대
            "depth": "brief",
            "tasks_contains": ["sentiment_analysis"],
            "is_composite": False,
            "is_ambiguous": False,
        },
    },
    # Standard / 단일 / 완전
    {
        "id": "T02",
        "query": "블루밍글로우 리뷰 분석해줘",
        "tag": "standard_single",
        "expected": {
            "brand": "블루밍글로우",
            "depth": "standard",
            "tasks_min": 1,
            "is_composite": False,
            "is_ambiguous": False,
        },
    },
    # Detailed / 복합 의도 (분석+보고서) / PDF
    {
        "id": "T03",
        "query": "블루밍글로우 네이버 리뷰 감성 분석하고 상세 보고서 PDF로 만들어줘",
        "tag": "detailed_composite",
        "expected": {
            "brand": "블루밍글로우",
            "source": "naver",
            "depth": "detailed",
            "output_format": "pdf",
            "tasks_contains": ["sentiment_analysis", "report_generation"],
            "is_composite": True,
            "is_ambiguous": False,
        },
    },
    # Detailed / 복합 (분석+이미지) / mixed
    {
        "id": "T04",
        "query": "블루밍글로우 리뷰 분석하고 그 결과로 광고 이미지도 만들어줘",
        "tag": "detailed_composite",
        "expected": {
            "brand": "블루밍글로우",
            "tasks_contains_any": [
                ["sentiment_analysis", "image_generation"],
                ["insight_generation", "image_generation"],
            ],
            "is_composite": True,
            "is_ambiguous": False,
        },
    },
    # Creative / 단일 / image
    {
        "id": "T05",
        "query": "블루밍글로우 여름 광고 이미지 3종 만들어줘",
        "tag": "creative_fanout",
        "expected": {
            "brand": "블루밍글로우",
            "output_format": "image",
            "tasks_contains": ["image_generation"],
            "is_composite": False,
            "is_ambiguous": False,
        },
    },
    # Competitor / 경쟁사 비교
    {
        "id": "T06",
        "query": "블루밍글로우 vs 라네즈 리뷰 비교 분석",
        "tag": "competitor",
        "expected": {
            "brand": "블루밍글로우",
            "competitors_contains": "라네즈",
            "tasks_contains": ["competitor_comparison"],
            "is_composite": False,
            "is_ambiguous": False,
        },
    },
    # Brief / metric
    {
        "id": "T07",
        "query": "블루밍글로우 긍정 비율만 알려줘",
        "tag": "brief_metric",
        "expected": {
            "brand": "블루밍글로우",
            "depth": "brief",
            "tasks_contains": ["sentiment_analysis"],
            "is_composite": False,
            "is_ambiguous": False,
        },
    },
    # Inquiry / factual_lookup
    {
        "id": "T08",
        "query": "ROAS가 뭐야?",
        "tag": "factual",
        "expected": {
            "tasks_contains": ["factual_lookup"],
            "depth": "brief",
            "is_composite": False,
            "is_ambiguous": False,
        },
    },
    # 모호 — 대상 없음
    {
        "id": "T09",
        "query": "분석해줘",
        "tag": "ambiguous_no_target",
        "expected": {
            "brand_is_null": True,
            "is_ambiguous": True,
            "missing_non_empty": True,
        },
    },
    # 모호 — 대상 없음, 다른 표현
    {
        "id": "T10",
        "query": "보고서 만들어줘",
        "tag": "ambiguous_no_target",
        "expected": {
            "brand_is_null": True,
            "is_ambiguous": True,
            "missing_non_empty": True,
        },
    },
]


# ─── LLM 호출 ───

def load_prompt() -> dict:
    with open(PROMPT_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


async def call_llm(user_input: str, prompt_config: dict, language: str = "ko") -> dict:
    client = get_llm_client("cognitive")
    system_prompt = prompt_config.get("system_prompt", "")
    user_template = prompt_config.get("user_template", "")

    lang_instructions = prompt_config.get("language_instructions", {})
    if language in lang_instructions:
        system_prompt += f"\n\n{lang_instructions[language]}"

    # few-shot examples을 system_prompt 끝에 embed
    examples = prompt_config.get("examples", [])
    if examples:
        example_block = "\n\n## Examples\n"
        for i, ex in enumerate(examples, 1):
            example_block += f"\n### Example {i}\nInput: {ex['input']}\n"
            example_block += f"Output:\n{json.dumps(ex['output'], ensure_ascii=False, indent=2)}\n"
        system_prompt += example_block

    user_prompt = user_template.format(
        user_input=user_input,
        language=language,
        context_summary="",
    )

    return await client.generate_json(prompt=user_prompt, system_prompt=system_prompt)


# ─── 가설 검증 ───

def check_case(case: dict, result: dict, parse_error: str | None) -> dict:
    """한 케이스에 대한 가설 체크 반환 (각 체크 pass/fail)."""
    expected = case["expected"]
    checks: dict[str, bool | None] = {
        "H1_brand": None,      # targets.brand 기대값 일치
        "H1_source": None,     # targets.source 기대값 일치
        "H2_depth": None,      # goal.depth 기대값 일치
        "H3_enum_ok": None,    # task.id가 전부 enum 안
        "H4_composite": None,  # 복합 의도 분해
        "H5_missing": None,    # 모호 쿼리의 missing
    }
    reasons: list[str] = []

    if parse_error:
        reasons.append(f"parse_error: {parse_error}")
        return {"checks": checks, "reasons": reasons}

    targets = result.get("targets", {}) or {}
    goal = result.get("goal", {}) or {}
    tasks = result.get("tasks", []) or []
    meta = result.get("meta", {}) or {}

    # H1 brand
    if "brand" in expected:
        checks["H1_brand"] = (targets.get("brand") == expected["brand"])
        if not checks["H1_brand"]:
            reasons.append(f"brand mismatch: got={targets.get('brand')}, expected={expected['brand']}")
    if "brand_is_null" in expected and expected["brand_is_null"]:
        checks["H1_brand"] = (targets.get("brand") is None)
        if not checks["H1_brand"]:
            reasons.append(f"brand should be null but got={targets.get('brand')}")

    # H1 source (정확 일치 기대 있는 경우만)
    if "source" in expected:
        checks["H1_source"] = (targets.get("source") == expected["source"])
        if not checks["H1_source"]:
            reasons.append(f"source mismatch: got={targets.get('source')}, expected={expected['source']}")

    # competitors
    if "competitors_contains" in expected:
        comps = targets.get("competitors", []) or []
        ok = expected["competitors_contains"] in comps
        reasons.append("") if ok else reasons.append(f"competitors missing: {expected['competitors_contains']}")
        reasons = [r for r in reasons if r]
        checks["H1_brand"] = (checks["H1_brand"] in (True, None)) and ok

    # H2 depth
    if "depth" in expected:
        checks["H2_depth"] = (goal.get("depth") == expected["depth"])
        if not checks["H2_depth"]:
            reasons.append(f"depth mismatch: got={goal.get('depth')}, expected={expected['depth']}")

    # output_format (H2 보조)
    if "output_format" in expected:
        ok = (goal.get("output_format") == expected["output_format"])
        if not ok:
            reasons.append(f"output_format mismatch: got={goal.get('output_format')}, expected={expected['output_format']}")
            if checks["H2_depth"] is True:
                checks["H2_depth"] = False

    # H3 enum 위반
    task_ids = [t.get("id") for t in tasks if isinstance(t, dict)]
    invalid = [tid for tid in task_ids if tid and tid not in VALID_TASK_TYPES]
    checks["H3_enum_ok"] = (len(invalid) == 0)
    if invalid:
        reasons.append(f"invalid TaskType: {invalid}")

    # tasks_contains (H1/H4 기여)
    if "tasks_contains" in expected:
        missing = [t for t in expected["tasks_contains"] if t not in task_ids]
        if missing:
            reasons.append(f"tasks missing: {missing} (got {task_ids})")
        else:
            # 통과
            pass
        # H4 composite 에도 반영
        if expected.get("is_composite"):
            checks["H4_composite"] = (len(missing) == 0 and len(task_ids) >= 2)
    elif "tasks_contains_any" in expected:
        # 여러 정답 후보 중 하나 만족하면 OK
        satisfied = False
        for cand in expected["tasks_contains_any"]:
            if all(t in task_ids for t in cand):
                satisfied = True
                break
        if expected.get("is_composite"):
            checks["H4_composite"] = satisfied and len(task_ids) >= 2
        if not satisfied:
            reasons.append(f"no candidate task combo satisfied: got {task_ids}")
    elif "tasks_min" in expected:
        ok = len(task_ids) >= expected["tasks_min"]
        if not ok:
            reasons.append(f"tasks_min fail: got {len(task_ids)}")

    # H5 missing + ambiguity
    if "is_ambiguous" in expected:
        amb = meta.get("ambiguity", {}) or {}
        got_amb = bool(amb.get("is_ambiguous", False))
        if got_amb != expected["is_ambiguous"]:
            reasons.append(f"ambiguity mismatch: got={got_amb}, expected={expected['is_ambiguous']}")

    if "missing_non_empty" in expected and expected["missing_non_empty"]:
        missing_field = meta.get("missing", []) or []
        checks["H5_missing"] = (len(missing_field) > 0)
        if not checks["H5_missing"]:
            reasons.append("meta.missing empty, expected non-empty")

    return {"checks": checks, "reasons": reasons}


# ─── Pydantic 파싱 검증 ───

def try_pydantic(result: dict) -> tuple[StructuredQuery | None, str | None]:
    try:
        obj = StructuredQuery.model_validate(result)
        return obj, None
    except Exception as e:
        return None, f"{type(e).__name__}: {e}"


# ─── 메인 ───

async def run_one(case: dict, prompt_config: dict) -> dict:
    qid = case["id"]
    query = case["query"]
    print(f"[{qid}] {query}")
    t0 = perf_counter()
    err = None
    raw: dict = {}
    parse_err: str | None = None
    parsed: StructuredQuery | None = None
    try:
        raw = await call_llm(query, prompt_config)
        parsed, parse_err = try_pydantic(raw)
    except Exception as e:
        err = f"{type(e).__name__}: {e}"

    elapsed_ms = (perf_counter() - t0) * 1000
    check = check_case(case, raw, parse_err)

    # 콘솔 요약
    tgt = raw.get("targets", {}) if isinstance(raw, dict) else {}
    g = raw.get("goal", {}) if isinstance(raw, dict) else {}
    ts = [t.get("id") for t in (raw.get("tasks", []) or []) if isinstance(t, dict)]
    print(
        f"  → brand={tgt.get('brand')} source={tgt.get('source')} "
        f"depth={g.get('depth')} tasks={ts} ({elapsed_ms:.0f}ms)"
    )
    if check["reasons"]:
        for r in check["reasons"]:
            print(f"    ⚠ {r}")

    return {
        "id": qid,
        "query": query,
        "tag": case["tag"],
        "raw_result": raw,
        "parse_error": parse_err,
        "pydantic_ok": parsed is not None,
        "checks": check["checks"],
        "reasons": check["reasons"],
        "duration_ms": round(elapsed_ms, 1),
        "error": err,
    }


def aggregate(results: list[dict]) -> dict:
    """가설별 집계."""
    n = len(results)

    h1_brand_total = sum(1 for r in results if r["checks"]["H1_brand"] is not None)
    h1_brand_pass = sum(1 for r in results if r["checks"]["H1_brand"] is True)

    h1_source_total = sum(1 for r in results if r["checks"]["H1_source"] is not None)
    h1_source_pass = sum(1 for r in results if r["checks"]["H1_source"] is True)

    h2_total = sum(1 for r in results if r["checks"]["H2_depth"] is not None)
    h2_pass = sum(1 for r in results if r["checks"]["H2_depth"] is True)

    h3_pass = sum(1 for r in results if r["checks"]["H3_enum_ok"] is True)

    h4_total = sum(1 for r in results if r["checks"]["H4_composite"] is not None)
    h4_pass = sum(1 for r in results if r["checks"]["H4_composite"] is True)

    h5_total = sum(1 for r in results if r["checks"]["H5_missing"] is not None)
    h5_pass = sum(1 for r in results if r["checks"]["H5_missing"] is True)

    pydantic_pass = sum(1 for r in results if r["pydantic_ok"])

    return {
        "total": n,
        "pydantic_parse_pass": f"{pydantic_pass}/{n}",
        "H1_brand": f"{h1_brand_pass}/{h1_brand_total}",
        "H1_source": f"{h1_source_pass}/{h1_source_total}",
        "H2_depth": f"{h2_pass}/{h2_total}",
        "H3_enum_ok": f"{h3_pass}/{n}",
        "H4_composite": f"{h4_pass}/{h4_total}",
        "H5_missing": f"{h5_pass}/{h5_total}",
    }


async def main():
    print(f"Sprint 1 — Cognitive 검증: {len(TEST_CASES)}개 쿼리\n")
    prompt_config = load_prompt()

    # 동시 3개씩 (rate limit)
    SEM = asyncio.Semaphore(3)

    async def guarded(case):
        async with SEM:
            return await run_one(case, prompt_config)

    t_start = perf_counter()
    results = await asyncio.gather(*[guarded(c) for c in TEST_CASES])
    total_ms = (perf_counter() - t_start) * 1000

    summary = aggregate(results)

    # 저장
    out_dir = ROOT / "docs" / ".claude" / "4layer_system"
    json_path = out_dir / "sprint1_result_260416.json"
    md_path = out_dir / "sprint1_result_260416.md"

    json_path.write_text(
        json.dumps(
            {"summary": summary, "results": results, "total_ms": round(total_ms, 1)},
            ensure_ascii=False,
            indent=2,
            default=str,
        ),
        encoding="utf-8",
    )

    # Markdown 요약
    lines = [
        "# Sprint 1 결과 — Cognitive 최소 구현 검증",
        "",
        f"> 실행일: 2026-04-16  |  총 실행 시간: {total_ms/1000:.1f}초",
        "",
        "## 가설 검증 결과",
        "",
        "| 가설 | 기준 | 결과 | 합격? |",
        "|---|---|---|---|",
    ]
    criteria = {
        "H1_brand": ("targets.brand 정확", "10개 중 8개+"),
        "H1_source": ("targets.source 정확", "해당 케이스 전부"),
        "H2_depth": ("goal.depth 일치", "10개 중 7개+"),
        "H3_enum_ok": ("TaskType enum 위반 0", "10개 중 10개"),
        "H4_composite": ("복합 분해", "3개 중 2개+"),
        "H5_missing": ("missing 기록", "3개 중 2개+"),
    }
    for k, (label, crit) in criteria.items():
        val = summary[k]
        pass_num = int(val.split("/")[0]) if "/" in val else 0
        total_num = int(val.split("/")[1]) if "/" in val else 0
        ok = {
            "H1_brand": pass_num >= 8,
            "H1_source": pass_num == total_num,
            "H2_depth": pass_num >= 7,
            "H3_enum_ok": pass_num == 10,
            "H4_composite": pass_num >= 2,
            "H5_missing": pass_num >= 2,
        }[k]
        lines.append(f"| {k} | {label} | {val} | {'✅' if ok else '❌'} |")

    lines += [
        "",
        f"**Pydantic parse 성공**: {summary['pydantic_parse_pass']}",
        "",
        "## 케이스별 상세",
        "",
        "| ID | 쿼리 | 기대 | 결과 요약 | 경고 |",
        "|---|---|---|---|---|",
    ]
    for r in results:
        tgt = r["raw_result"].get("targets", {}) if isinstance(r["raw_result"], dict) else {}
        g = r["raw_result"].get("goal", {}) if isinstance(r["raw_result"], dict) else {}
        ts = [t.get("id") for t in (r["raw_result"].get("tasks") or []) if isinstance(t, dict)]
        summary_line = (
            f"brand={tgt.get('brand')}/depth={g.get('depth')}/tasks={ts}"
        )
        warn = "; ".join(r["reasons"]) if r["reasons"] else "—"
        lines.append(f"| {r['id']} | {r['query']} | {r['tag']} | {summary_line} | {warn} |")

    md_path.write_text("\n".join(lines), encoding="utf-8")

    # 콘솔 요약
    print("\n=== Summary ===")
    for k, v in summary.items():
        print(f"  {k}: {v}")
    print(f"\nJSON: {json_path}")
    print(f"MD:   {md_path}")


if __name__ == "__main__":
    import platform
    if platform.system() == "Windows":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())
