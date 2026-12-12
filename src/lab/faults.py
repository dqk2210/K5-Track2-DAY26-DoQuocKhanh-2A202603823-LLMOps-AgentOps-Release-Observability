"""Sinh "hotfix" có lỗi cho CP5 — mô phỏng tình huống LogiX-VN ở slide §1. File này đã hoàn chỉnh.

Mỗi học viên nhận một thay đổi khác nhau (chọn theo mã học viên), kèm commit message nghe rất hợp lý.
Nhiệm vụ của bạn: để gate chặn nó, tìm ra trường nào gây lỗi bằng bằng chứng (diff, metric, trace),
rồi xử lý sự cố. Đừng đọc file này để "đoán đáp án": báo cáo phải dẫn bằng chứng từ chính lần chạy của bạn.
"""

import copy
import hashlib


def _f_temp_high(d):
    d["params"]["temperature"] = 1.3
    return "Tăng độ sáng tạo cho phần summary gửi khách"


def _f_tool_rename(d):
    for t in d.get("tools", []):
        if t.get("name") == "lookup_order" and "order_id" in (t.get("parameters") or {}):
            t["parameters"] = {"orderId" if k == "order_id" else k: v for k, v in t["parameters"].items()}
    return "Đồng bộ naming camelCase theo Order API v2"


def _f_temp_subtle(d):
    d["params"]["temperature"] = 1.0
    return "Câu trả lời tự nhiên, bớt máy móc cho đội CSKH"


def _f_max_tokens(d):
    d["params"]["max_tokens"] = 40
    return "Giảm chi phí output token theo yêu cầu tài chính"


def _f_model_pro(d):
    d["model"] = "logix-pro"
    return "Nâng model để tăng chất lượng phân loại"


FAULTS = [_f_temp_high, _f_tool_rename, _f_temp_subtle, _f_max_tokens, _f_model_pro]


def make_fault(production_data: dict, student_id: str) -> tuple[dict, str]:
    """Trả về (bundle mới, commit message). Bỏ qua lỗi không làm thay đổi bundle hiện tại."""
    start = int(hashlib.sha256(student_id.encode()).hexdigest(), 16) % len(FAULTS)
    for i in range(len(FAULTS)):
        data = copy.deepcopy(production_data)
        data.setdefault("params", {})
        message = FAULTS[(start + i) % len(FAULTS)](data)
        if data != production_data:
            data["name"] = production_data.get("name", "logix-ops-triage")
            data["commit_message"] = message
            data["description"] = "Hotfix do đồng nghiệp đẩy lên lúc 23h, nhờ bạn review và phát hành."
            return data, message
    raise RuntimeError("Không tạo được hotfix khác với production")
