"""AI 服务：调用可配置的 OpenAI 风格接口，30s 超时，严格校验返回格式。

包含建议生成与智能出题。失败（未配置 / 超时 / 格式错误）时返回 None，由调用方降级处理。
"""
from __future__ import annotations

import json
import re

from config import ai_configured, get_ai_config
from prompts import (
    AI_QUESTION_SYSTEM_PROMPT,
    AI_SYSTEM_PROMPT,
    build_question_prompt,
    build_user_prompt,
)

AI_TIMEOUT_SECONDS = 30


def _extract_json(text: str) -> dict | None:
    """从模型输出中解析出 JSON 对象，兼容 ```json 代码块包裹。"""
    if not text:
        return None
    text = text.strip()
    # 去除可能的代码块围栏
    fence = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.DOTALL)
    if fence:
        text = fence.group(1)
    else:
        # 截取第一个 { 到最后一个 }
        start, end = text.find("{"), text.rfind("}")
        if start != -1 and end != -1 and end > start:
            text = text[start : end + 1]
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return None


def _validate(data: dict | None) -> list[str] | None:
    if not isinstance(data, dict):
        return None
    suggestions = data.get("suggestions")
    if not isinstance(suggestions, list):
        return None
    cleaned = [str(s).strip() for s in suggestions if str(s).strip()]
    if not (3 <= len(cleaned) <= 5):
        return None
    return cleaned


def generate_suggestions(category_name: str, scores: dict[str, float]) -> list[str] | None:
    """生成 AI 建议。成功返回 3-5 条字符串，失败返回 None。

    仅发送分类名称与五维分数，不发送任何个人信息。
    """
    if not ai_configured():
        return None

    cfg = get_ai_config()
    try:
        from openai import OpenAI

        client = OpenAI(
            api_key=cfg["api_key"],
            base_url=cfg["base_url"],
            timeout=AI_TIMEOUT_SECONDS,
            max_retries=0,
        )
        resp = client.chat.completions.create(
            model=cfg["model"],
            messages=[
                {"role": "system", "content": AI_SYSTEM_PROMPT},
                {"role": "user", "content": build_user_prompt(category_name, scores)},
            ],
            temperature=0.7,
        )
        content = resp.choices[0].message.content if resp.choices else None
        return _validate(_extract_json(content or ""))
    except Exception:
        # 超时、网络错误、鉴权失败等统一降级为 None
        return None


def _validate_questions(data: dict | None, count: int) -> list[str] | None:
    """校验出题结果：提取题目列表，最多取 count 道。"""
    if not isinstance(data, dict):
        return None
    questions = data.get("questions")
    if not isinstance(questions, list):
        return None
    cleaned = [str(q).strip() for q in questions if str(q).strip()]
    if not cleaned:
        return None
    return cleaned[:count]


def generate_questions(dimension: str, description: str, count: int) -> list[str] | None:
    """AI 智能出题。成功返回题目题干列表，失败返回 None。

    仅发送维度与管理员出题要求，不发送任何个人信息。
    """
    if not ai_configured():
        return None

    cfg = get_ai_config()
    try:
        from openai import OpenAI

        client = OpenAI(
            api_key=cfg["api_key"],
            base_url=cfg["base_url"],
            timeout=AI_TIMEOUT_SECONDS,
            max_retries=0,
        )
        resp = client.chat.completions.create(
            model=cfg["model"],
            messages=[
                {"role": "system", "content": AI_QUESTION_SYSTEM_PROMPT},
                {"role": "user", "content": build_question_prompt(dimension, description, count)},
            ],
            temperature=0.9,
        )
        content = resp.choices[0].message.content if resp.choices else None
        return _validate_questions(_extract_json(content or ""), count)
    except Exception:
        # 超时、网络错误、鉴权失败等统一降级为 None
        return None
