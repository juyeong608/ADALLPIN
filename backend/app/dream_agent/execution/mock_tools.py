"""Mock Tool Executor — stub Tool용 더미 결과 생성

Sprint 3 목적: "실행 엔진(DAG, 병렬, 상태 전이) 검증"이지
Tool 자체 구현이 아님. stub 표시된 Tool은 mock 결과로 체인 통과만 시킴.
"""

from __future__ import annotations

import random
from typing import Any


def mock_result(tool_name: str, params: dict[str, Any]) -> dict[str, Any]:
    """Tool 이름별 그럴싸한 mock 결과 반환.

    downstream Tool이 참조할 수 있는 키(produces)를 포함해야 체인 통과 가능.
    """
    brand = params.get("brand", "<unknown_brand>")

    # ─── 수집 계열 ───
    if tool_name in {"youtube_collector", "coupang_collector", "oliveyoung_collector"}:
        return {
            "raw_reviews": [
                {"id": f"mock_{i}", "text": f"{brand} 모의 리뷰 {i}", "rating": random.randint(3, 5)}
                for i in range(5)
            ],
            "source": tool_name.replace("_collector", ""),
            "count": 5,
            "_mock": True,
        }

    # ─── 분석 계열 ───
    if tool_name == "trend_analyzer":
        return {
            "trend_result": {
                "window": params.get("period", "3months"),
                "direction": "up",
                "change_pct": 12.5,
            },
            "_mock": True,
        }
    if tool_name == "competitor_comparator":
        return {
            "comparison_result": {
                "target": brand,
                "competitors": params.get("competitors", []),
                "winning_dimensions": ["감성", "가격"],
                "losing_dimensions": ["인지도"],
            },
            "_mock": True,
        }

    # ─── PDF / 차트 ───
    if tool_name == "pdf_renderer":
        return {
            "pdf_file_path": f"/mock/{brand}_report.pdf",
            "pages": 8,
            "_mock": True,
        }
    if tool_name == "chart_generator":
        return {
            "chart_image_paths": [f"/mock/{brand}_chart_{i}.png" for i in range(3)],
            "_mock": True,
        }

    # ─── 크리에이티브 ───
    if tool_name == "image_generator":
        count = params.get("count", 1)
        return {
            "image_paths": [f"/mock/{brand}_image_{i}.png" for i in range(count)],
            "_mock": True,
        }
    if tool_name == "image_resizer":
        return {
            "resized_image_paths": [f"/mock/{brand}_resized.png"],
            "_mock": True,
        }
    if tool_name == "thumbnail_creator":
        return {
            "thumbnail_paths": [f"/mock/{brand}_thumb.png"],
            "_mock": True,
        }
    if tool_name == "storyboard_creator":
        return {
            "storyboard": {
                "cuts": [
                    {"scene": 1, "description": f"{brand} 인트로"},
                    {"scene": 2, "description": "제품 클로즈업"},
                    {"scene": 3, "description": "사용 장면"},
                    {"scene": 4, "description": "로고 아웃트로"},
                ],
            },
            "_mock": True,
        }
    if tool_name == "video_image_generator":
        return {
            "cut_images": [f"/mock/{brand}_cut_{i}.png" for i in range(4)],
            "_mock": True,
        }
    if tool_name == "slogan_writer":
        count = params.get("count", 3)
        return {
            "slogans": [f"{brand} 슬로건 {i+1}" for i in range(count)],
            "_mock": True,
        }
    if tool_name == "copy_generator":
        return {
            "copies": {
                "headline": f"{brand}로 시작하는 완벽한 하루",
                "body": f"{brand} 제품의 매력을 경험해보세요.",
            },
            "_mock": True,
        }
    if tool_name == "material_modifier":
        return {
            "modified_material": f"/mock/{brand}_modified.png",
            "_mock": True,
        }
    if tool_name == "variation_generator":
        count = params.get("count", 3)
        return {
            "variations": [f"/mock/{brand}_var_{i}.png" for i in range(count)],
            "_mock": True,
        }

    # ─── 기타 ───
    return {
        "result": f"mock output for {tool_name}",
        "params_received": params,
        "_mock": True,
    }
