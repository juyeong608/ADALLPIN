"""Sprint 6 — 20 쿼리 회귀 테스트 (Cognitive 신뢰도 확장)

Sprint 1의 10 쿼리 + 신규 10 쿼리 = 20 케이스.
다양성 확보: 다른 브랜드, 제품 구체화, 기간, 다중 채널,
            영어, 업계 은어, 운영, 크리에이티브, 복합.

실행:
    cd backend
    uv run python -m _scratch.sprint6_regression_test

산출물: docs/.claude/4layer_system/sprint6_result_260416.{json,md}
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from time import perf_counter

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

import yaml  # noqa: E402

from app.dream_agent.llm_manager import get_llm_client  # noqa: E402
from app.dream_agent.schemas.structured_query import StructuredQuery, TaskType  # noqa: E402

PROMPT_PATH = (
    ROOT / "backend" / "app" / "dream_agent" / "llm_manager" / "prompts" / "cognitive.yaml"
)
VALID_TASK_TYPES = {t.value for t in TaskType}

OUT_DIR = ROOT / "docs" / ".claude" / "4layer_system"


# ─── 20 쿼리 (기존 10 + 신규 10) ───

TEST_CASES: list[dict] = [
    # === 기존 10 (Sprint 1) ===
    {"id": "T01", "query": "블루밍글로우 리뷰 감성 어때?", "tag": "brief_single",
     "expected": {"brand": "블루밍글로우", "depth": "brief", "tasks": ["sentiment_analysis"]}},
    {"id": "T02", "query": "블루밍글로우 리뷰 분석해줘", "tag": "standard_single",
     "expected": {"brand": "블루밍글로우", "depth": "standard"}},
    {"id": "T03", "query": "블루밍글로우 네이버 리뷰 감성 분석하고 상세 보고서 PDF로 만들어줘",
     "tag": "detailed_composite",
     "expected": {"brand": "블루밍글로우", "source": "naver", "depth": "detailed", "output_format": "pdf",
                  "tasks": ["sentiment_analysis", "report_generation"]}},
    {"id": "T04", "query": "블루밍글로우 리뷰 분석하고 그 결과로 광고 이미지도 만들어줘",
     "tag": "detailed_composite",
     "expected": {"brand": "블루밍글로우", "is_composite": True,
                  "tasks_any": [["sentiment_analysis", "image_generation"],
                                ["insight_generation", "image_generation"]]}},
    {"id": "T05", "query": "블루밍글로우 여름 광고 이미지 3종 만들어줘", "tag": "creative_fanout",
     "expected": {"brand": "블루밍글로우", "output_format": "image", "tasks": ["image_generation"]}},
    {"id": "T06", "query": "블루밍글로우 vs 라네즈 리뷰 비교 분석", "tag": "competitor",
     "expected": {"brand": "블루밍글로우", "competitors_has": "라네즈",
                  "tasks": ["competitor_comparison"]}},
    {"id": "T07", "query": "블루밍글로우 긍정 비율만 알려줘", "tag": "brief_metric",
     "expected": {"brand": "블루밍글로우", "depth": "brief", "tasks": ["sentiment_analysis"]}},
    {"id": "T08", "query": "ROAS가 뭐야?", "tag": "factual",
     "expected": {"tasks": ["factual_lookup"], "depth": "brief"}},
    {"id": "T09", "query": "분석해줘", "tag": "ambiguous_no_target",
     "expected": {"brand_null": True, "ambiguous": True}},
    {"id": "T10", "query": "보고서 만들어줘", "tag": "ambiguous_no_target",
     "expected": {"brand_null": True, "ambiguous": True}},

    # === 신규 10 (Sprint 6) ===
    {"id": "T11", "query": "라네즈 리뷰 감성 분석", "tag": "other_brand",
     "expected": {"brand": "라네즈", "tasks": ["sentiment_analysis"]}},
    {"id": "T12", "query": "라네즈 워터뱅크 크림 리뷰 상세 분석 리포트", "tag": "product_specified",
     "expected": {"brand": "라네즈", "product_has": "워터뱅크",
                  "depth": "detailed", "tasks": ["sentiment_analysis"]}},
    {"id": "T13", "query": "블루밍글로우 지난 3개월 리뷰 트렌드 분석", "tag": "period",
     "expected": {"brand": "블루밍글로우", "period_has": "3",
                  "tasks": ["trend_analysis"]}},
    {"id": "T14", "query": "블루밍글로우 네이버와 유튜브 리뷰 통합 분석", "tag": "multi_source",
     "expected": {"brand": "블루밍글로우",
                  "tasks": ["sentiment_analysis"]}},
    {"id": "T15", "query": "Analyze Blooming Glow reviews on Naver", "tag": "english",
     "expected": {"brand_has": "Blooming Glow", "language": "en",
                  "tasks": ["sentiment_analysis"]}},
    {"id": "T16", "query": "메타 소재 다 탔어. ROAS도 터졌고. 빨리 손 봐야해",
     "tag": "industry_slang",
     "expected": {"tasks_any": [["material_variation"], ["image_generation"],
                                ["causal_analysis"], ["keyword_extraction"]]}},
    {"id": "T17", "query": "네이버 예산 줄이고 메타로 돌려", "tag": "operation",
     "expected": {"tasks_any": [["budget_optimization"]]}},
    {"id": "T18", "query": "블루밍글로우 15초 광고 영상 스토리보드", "tag": "video_storyboard",
     "expected": {"brand": "블루밍글로우", "tasks": ["video_storyboard"]}},
    {"id": "T19", "query": "블루밍글로우 여름 캠페인 슬로건 5개", "tag": "copy",
     "expected": {"brand": "블루밍글로우", "tasks": ["copy_generation"]}},
    {"id": "T20", "query": "블루밍글로우 감성 분석하고 키워드 뽑고 종합 인사이트 + 광고 이미지",
     "tag": "multi_task_composite",
     "expected": {"brand": "블루밍글로우", "is_composite": True,
                  "tasks_min": 3}},
]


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

    examples = prompt_config.get("examples", [])
    if examples:
        block = "\n\n## Examples\n"
        for i, ex in enumerate(examples, 1):
            block += f"\n### Example {i}\nInput: {ex['input']}\n"
            block += f"Output:\n{json.dumps(ex['output'], ensure_ascii=False, indent=2)}\n"
        system_prompt += block

    user_prompt = user_template.format(
        user_input=user_input, language=language, context_summary="",
    )
    return await client.generate_json(prompt=user_prompt, system_prompt=system_prompt)


def check_case(case: dict, result: dict) -> dict:
    expected = case["expected"]
    reasons: list[str] = []
    passes: dict[str, bool] = {}

    if not isinstance(result, dict):
        return {"passes": {"parse": False}, "reasons": ["parse failed"]}

    targets = result.get("targets", {}) or {}
    goal = result.get("goal", {}) or {}
    tasks = result.get("tasks", []) or []
    meta = result.get("meta", {}) or {}
    task_ids = [t.get("id") for t in tasks if isinstance(t, dict)]

    # Pydantic parse
    try:
        StructuredQuery.model_validate(result)
        passes["pydantic"] = True
    except Exception as e:
        passes["pydantic"] = False
        reasons.append(f"pydantic: {e}")

    # enum 위반
    invalid = [t for t in task_ids if t and t not in VALID_TASK_TYPES]
    passes["enum"] = (len(invalid) == 0)
    if invalid:
        reasons.append(f"invalid TaskType: {invalid}")

    # brand
    if "brand" in expected:
        ok = (targets.get("brand") == expected["brand"])
        passes["brand"] = ok
        if not ok:
            reasons.append(f"brand: got {targets.get('brand')}, expected {expected['brand']}")
    elif "brand_has" in expected:
        ok = expected["brand_has"] in str(targets.get("brand") or "")
        passes["brand"] = ok
        if not ok:
            reasons.append(f"brand_has: got {targets.get('brand')}")
    elif "brand_null" in expected:
        ok = targets.get("brand") is None
        passes["brand"] = ok
        if not ok:
            reasons.append(f"brand should be null, got {targets.get('brand')}")

    # source
    if "source" in expected:
        ok = (targets.get("source") == expected["source"])
        passes["source"] = ok
        if not ok:
            reasons.append(f"source: got {targets.get('source')}, expected {expected['source']}")

    # product / competitors / period (soft contains)
    if "product_has" in expected:
        ok = expected["product_has"] in str(targets.get("product") or "")
        passes["product"] = ok
        if not ok:
            reasons.append(f"product missing: {expected['product_has']}")
    if "competitors_has" in expected:
        comps = targets.get("competitors", []) or []
        ok = expected["competitors_has"] in comps
        passes["competitors"] = ok
        if not ok:
            reasons.append(f"competitors missing: {expected['competitors_has']}")
    if "period_has" in expected:
        p = targets.get("period", {}) or {}
        raw = str(p.get("raw") or p.get("window") or "") if isinstance(p, dict) else ""
        ok = expected["period_has"] in raw
        passes["period"] = ok
        if not ok:
            reasons.append(f"period missing: {expected['period_has']}")

    # depth / output_format
    if "depth" in expected:
        ok = (goal.get("depth") == expected["depth"])
        passes["depth"] = ok
        if not ok:
            reasons.append(f"depth: got {goal.get('depth')}, expected {expected['depth']}")
    if "output_format" in expected:
        ok = (goal.get("output_format") == expected["output_format"])
        passes["output_format"] = ok
        if not ok:
            reasons.append(f"output_format: got {goal.get('output_format')}")

    # tasks
    if "tasks" in expected:
        miss = [t for t in expected["tasks"] if t not in task_ids]
        passes["tasks"] = (len(miss) == 0)
        if miss:
            reasons.append(f"tasks missing: {miss} (got {task_ids})")
    elif "tasks_any" in expected:
        ok = any(all(t in task_ids for t in cand) for cand in expected["tasks_any"])
        passes["tasks"] = ok
        if not ok:
            reasons.append(f"no tasks_any cand: got {task_ids}")
    elif "tasks_min" in expected:
        ok = len(task_ids) >= expected["tasks_min"]
        passes["tasks"] = ok
        if not ok:
            reasons.append(f"tasks_min {expected['tasks_min']}: got {len(task_ids)}")

    # composite
    if "is_composite" in expected and expected["is_composite"]:
        ok = len(task_ids) >= 2
        passes["composite"] = ok
        if not ok:
            reasons.append(f"not composite: {task_ids}")

    # ambiguous
    if "ambiguous" in expected:
        amb = meta.get("ambiguity", {}) or {}
        ok = bool(amb.get("is_ambiguous")) == expected["ambiguous"]
        passes["ambiguous"] = ok
        if not ok:
            reasons.append(f"ambiguous: got {amb.get('is_ambiguous')}")

    # language
    if "language" in expected:
        ok = meta.get("language") == expected["language"]
        passes["language"] = ok
        if not ok:
            reasons.append(f"language: got {meta.get('language')}")

    return {"passes": passes, "reasons": reasons}


async def run_one(case, prompt_config) -> dict:
    t0 = perf_counter()
    err = None
    raw = {}
    try:
        raw = await call_llm(case["query"], prompt_config)
    except Exception as e:
        err = f"{type(e).__name__}: {e}"

    elapsed = (perf_counter() - t0) * 1000
    check = check_case(case, raw) if not err else {"passes": {}, "reasons": [err]}

    tgt = raw.get("targets", {}) if isinstance(raw, dict) else {}
    g = raw.get("goal", {}) if isinstance(raw, dict) else {}
    ts = [t.get("id") for t in (raw.get("tasks", []) or []) if isinstance(t, dict)]

    all_pass = all(check["passes"].values()) if check["passes"] else False
    status = "✅" if all_pass else "❌"
    print(f"[{case['id']}] {status} {case['query'][:45]}")
    print(f"  brand={tgt.get('brand')} depth={g.get('depth')} tasks={ts} ({elapsed:.0f}ms)")
    for r in check["reasons"]:
        print(f"    ⚠ {r}")

    return {
        "id": case["id"],
        "query": case["query"],
        "tag": case["tag"],
        "raw": raw,
        "passes": check["passes"],
        "reasons": check["reasons"],
        "all_pass": all_pass,
        "duration_ms": round(elapsed, 1),
        "error": err,
    }


async def main():
    print(f"Sprint 6 — 20 쿼리 회귀 검증\n")
    prompt_config = load_prompt()
    SEM = asyncio.Semaphore(5)

    async def guarded(c):
        async with SEM:
            return await run_one(c, prompt_config)

    t0 = perf_counter()
    results = await asyncio.gather(*[guarded(c) for c in TEST_CASES])
    total_ms = (perf_counter() - t0) * 1000

    total = len(results)
    all_pass_n = sum(1 for r in results if r["all_pass"])

    # 검사 항목별 합격률
    check_keys = ["pydantic", "enum", "brand", "source", "depth", "output_format",
                  "tasks", "composite", "ambiguous", "language"]
    summary: dict = {"total": total, "all_pass": f"{all_pass_n}/{total}"}
    for k in check_keys:
        total_k = sum(1 for r in results if k in r["passes"])
        pass_k = sum(1 for r in results if r["passes"].get(k) is True)
        if total_k > 0:
            summary[k] = f"{pass_k}/{total_k}"

    # 저장
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "sprint6_result_260416.json").write_text(
        json.dumps({"summary": summary, "results": results, "total_ms": round(total_ms, 1)},
                   ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )

    lines = [
        "# Sprint 6 결과 — 20 쿼리 회귀 검증",
        "",
        f"> 실행일: 2026-04-16 | 총 시간: {total_ms/1000:.1f}초",
        "",
        "## 요약",
        "",
        "| 항목 | 결과 |",
        "|---|---|",
        f"| 전체 통과 | {all_pass_n}/{total} ({100*all_pass_n/total:.0f}%) |",
    ]
    for k in check_keys:
        if k in summary:
            lines.append(f"| {k} | {summary[k]} |")

    lines += ["", "## 케이스별", "", "| ID | 쿼리 | tag | 결과 | 경고 |", "|---|---|---|---|---|"]
    for r in results:
        warn = "; ".join(r["reasons"]) if r["reasons"] else "—"
        sign = "✅" if r["all_pass"] else "❌"
        lines.append(f"| {r['id']} | {r['query'][:30]} | {r['tag']} | {sign} | {warn[:80]} |")

    (OUT_DIR / "sprint6_result_260416.md").write_text("\n".join(lines), encoding="utf-8")

    print(f"\n=== Summary ===")
    for k, v in summary.items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    import platform
    if platform.system() == "Windows":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())
