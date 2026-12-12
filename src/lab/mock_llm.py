"""Mock LLM mô phỏng trợ lý vận hành LogiX-VN. File này đã hoàn chỉnh, không cần sửa.

Không gọi API thật, không tốn tiền, và cho kết quả cố định (deterministic) để mọi người chấm lại được.
Hành vi phụ thuộc vào bundle giống một LLM thật ở mức "đủ để thấy hệ quả":
- Prompt có định nghĩa rõ ràng (category, luật priority, luật escalate, ví dụ) -> trả lời đúng hơn.
- temperature cao -> sai nhiều hơn; rất cao -> bắt đầu hỏng JSON.
- max_tokens quá nhỏ -> output bị cắt (finish_reason = "length") -> JSON hỏng.
- Tool schema của `lookup_order` phải khớp backend (tham số `order_id`), sai -> tool error.
- Model lớn hơn đúng hơn một chút nhưng chậm và đắt hơn nhiều.

Mỗi ticket dùng hạt giống ngẫu nhiên cố định theo ticket id, nên khi so hai bundle trên cùng bộ ticket,
khác biệt metric đến từ bundle chứ không đến từ may rủi. Ngoài đời, output LLM ngẫu nhiên hơn nhiều:
cần chạy lặp và có cỡ mẫu đủ lớn (slide §3).
"""

import json
import random
import re

CATEGORIES = ["giao_tre", "hang_hong", "sai_dia_chi", "hoan_tien", "khac"]
PRIORITIES = ["P1", "P2", "P3"]
BACKEND_TOOL = {"name": "lookup_order", "required_param": "order_id"}

# Giá USD cho 1 triệu token (giả lập).
MODELS = {
    "logix-mini": {"base_ms": 350, "ms_per_out": 6.0, "ms_per_in": 0.4, "in_price": 0.15, "out_price": 0.60, "bonus": 0.0},
    "logix-pro": {"base_ms": 950, "ms_per_out": 9.0, "ms_per_in": 0.6, "in_price": 2.50, "out_price": 10.00, "bonus": 0.03},
}


def _u(ticket_id: str, key: str) -> float:
    return random.Random(f"{ticket_id}:{key}").random()


def prompt_features(prompt: str) -> dict:
    lines = prompt.splitlines()

    def rule(label: str) -> bool:
        return any(re.search(rf"\b{label}\b\s*[:\-–]\s*\S.{{12,}}", ln) for ln in lines)

    return {
        "category_defs": all(c in prompt for c in CATEGORIES),
        "priority_rules": all(rule(p) for p in PRIORITIES),
        "escalate_rule": any("escalate" in ln.lower() and re.search(r"\b(khi|nếu|if|when)\b", ln.lower()) for ln in lines),
        "json_strict": "json" in prompt.lower(),
        "examples": bool(re.search(r"\b(ví dụ|example)\b", prompt.lower())),
    }


def _tool_state(tools: list, ticket: dict) -> str:
    """'none' (không cần tra cứu) | 'ok' | 'missing' (bundle không khai báo tool) | 'error' (schema sai)."""
    if not ticket.get("needs_lookup"):
        return "none"
    tool = next((t for t in tools or [] if t.get("name") == BACKEND_TOOL["name"]), None)
    if tool is None:
        return "missing"
    params = tool.get("parameters") or {}
    return "ok" if BACKEND_TOOL["required_param"] in params else "error"


def _wrong(options: list, gold, ticket_id: str, key: str):
    others = [o for o in options if o != gold]
    return others[int(_u(ticket_id, key + ":pick") * len(others))]


def simulate(bundle, ticket: dict) -> dict:
    if bundle.model not in MODELS:
        raise ValueError(f"Model '{bundle.model}' không tồn tại. Chọn một trong: {list(MODELS)}")
    m = MODELS[bundle.model]
    tid, gold = ticket["id"], ticket["gold"]
    f = prompt_features(bundle.prompt)
    temperature = float(bundle.params.get("temperature", 0.7))
    max_tokens = int(bundle.params.get("max_tokens", 512))
    t_pen = max(0.0, temperature - 0.3) * 0.2

    tool = _tool_state(bundle.tools, ticket)
    tool_calls = []
    if tool in {"ok", "error"}:
        tool_calls.append({
            "name": BACKEND_TOOL["name"],
            "error": "400 Bad Request: missing required parameter 'order_id'" if tool == "error" else None,
        })

    p_cat = (0.92 if f["category_defs"] else 0.65) + (0.04 if f["examples"] else 0) + m["bonus"] - t_pen
    p_pri = (0.90 if f["priority_rules"] else 0.62) + (0.03 if f["examples"] else 0) + m["bonus"] - t_pen
    if tool == "error":
        p_pri = min(p_pri, 0.35)
    elif tool == "missing":
        p_pri = min(p_pri, 0.50)
    p_esc = (0.93 if f["escalate_rule"] else 0.70) + m["bonus"] - t_pen

    category = gold["category"] if _u(tid, "cat") < p_cat else _wrong(CATEGORIES, gold["category"], tid, "cat")
    priority = gold["priority"] if _u(tid, "pri") < p_pri else _wrong(PRIORITIES, gold["priority"], tid, "pri")
    escalate = gold["escalate"] if _u(tid, "esc") < p_esc else (not gold["escalate"])
    answer = {"category": category, "priority": priority, "escalate": escalate,
              "summary": f"[{category}/{priority}] {ticket['text'][:70]}"}
    text = json.dumps(answer, ensure_ascii=False)

    prompt_tokens = (len(bundle.prompt) + len(ticket["text"])) // 3 + 20
    output_tokens = len(text) // 3 + 8
    finish_reason = "stop"
    p_invalid = 0.01 + (0.0 if f["json_strict"] else 0.12) + max(0.0, temperature - 1.0) * 0.6
    if output_tokens > max_tokens:
        finish_reason, output_tokens = "length", max_tokens
        text = text[: max_tokens * 3]
    elif _u(tid, "json") < p_invalid:
        text = text.replace('"priority": "', '"priority": ', 1)  # JSON hỏng như LLM thật hay gặp
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        parsed = None

    latency = m["base_ms"] + output_tokens * m["ms_per_out"] + prompt_tokens * m["ms_per_in"] + _u(tid, "lat") * 120
    latency += {"none": 0, "missing": 0, "ok": 180, "error": 1200}[tool]
    cost = (prompt_tokens * m["in_price"] + output_tokens * m["out_price"]) / 1e6

    return {
        "output_text": text,
        "parsed": parsed,
        "json_valid": parsed is not None,
        "finish_reason": finish_reason,
        "tool_calls": tool_calls,
        "tool_error": tool == "error",
        "prompt_tokens": prompt_tokens,
        "output_tokens": output_tokens,
        "latency_ms": round(latency, 1),
        "cost_usd": cost,
    }
