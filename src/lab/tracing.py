"""Gửi trace của từng lần chạy eval lên Langfuse theo OTel GenAI (slide §4). File này đã hoàn chỉnh.

Mỗi ticket là một trace gồm một generation (model, token, cost) và một span tool nếu có tra cứu đơn.
Mọi trace mang `version` = phiên bản + digest của bundle, nên lọc được regression theo đúng bundle.
Nếu thiếu key Langfuse hoặc chạy với --no-trace, tracer tắt và lab vẫn chạy bình thường.
"""

import os
import warnings

PLACEHOLDERS = {"", "...", "pk-lf-...", "sk-lf-..."}


class Tracer:
    def __init__(self, client=None):
        self.client = client

    @property
    def enabled(self) -> bool:
        return self.client is not None

    def trace_item(self, *, bundle, version_label: str, ticket: dict, result: dict, correct, run_meta: dict):
        """Ghi một ticket thành một trace. Trả về trace_id (hoặc None nếu tracer tắt)."""
        if not self.enabled:
            return None
        from langfuse import propagate_attributes

        lf = self.client
        meta = {"bundle_digest": bundle.digest, "bundle_name": bundle.name, **run_meta}
        with propagate_attributes(
            trace_name=f"triage:{run_meta['run_label']}",
            user_id=run_meta["student_id"],
            session_id=run_meta["run_id"],
            version=version_label,
            tags=["day26", run_meta["run_label"], bundle.model],
            metadata={k: str(v) for k, v in meta.items()},
        ):
            with lf.start_as_current_observation(
                as_type="generation",
                name="triage",
                model=bundle.model,
                model_parameters={k: str(v) for k, v in bundle.params.items()},
                input={"ticket_id": ticket["id"], "ticket": ticket["text"]},
                metadata={"latency_ms_simulated": result["latency_ms"], "finish_reason": result["finish_reason"]},
                version=version_label,
            ) as gen:
                for call in result["tool_calls"]:
                    with lf.start_as_current_observation(as_type="tool", name=call["name"],
                                                         input={"order_id": ticket.get("order_id")}) as span:
                        if call["error"]:
                            span.update(level="ERROR", status_message=call["error"])
                        else:
                            span.update(output={"status": "ok"})
                gen.update(
                    output=result["output_text"],
                    usage_details={"input": result["prompt_tokens"], "output": result["output_tokens"]},
                    cost_details={"total": result["cost_usd"]},
                )
                if not result["json_valid"]:
                    gen.update(level="WARNING", status_message=f"JSON không hợp lệ (finish_reason={result['finish_reason']})")
                trace_id = lf.get_current_trace_id()
        if trace_id:
            lf.create_score(trace_id=trace_id, name="json_valid", value=1.0 if result["json_valid"] else 0.0)
            if correct is not None:
                lf.create_score(trace_id=trace_id, name="field_accuracy", value=sum(correct.values()) / len(correct))
        return trace_id

    def flush(self):
        if self.enabled:
            self.client.flush()


def make_tracer(no_trace: bool = False) -> Tracer:
    if no_trace:
        return Tracer()
    keys = [os.environ.get(k, "").strip() for k in ("LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY")]
    if any(k in PLACEHOLDERS for k in keys):
        print("[trace] Chưa có key Langfuse trong .env -> chạy không gửi trace.")
        return Tracer()
    try:
        from langfuse import get_client

        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            client = get_client()
        if not client.auth_check():
            print("[trace] Langfuse auth_check() thất bại -> chạy không gửi trace. Kiểm tra key và LANGFUSE_BASE_URL.")
            return Tracer()
        return Tracer(client)
    except Exception as exc:  # Langfuse là phần quan sát: lỗi ở đây không được làm hỏng release
        print(f"[trace] Không khởi tạo được Langfuse ({exc}) -> chạy không gửi trace.")
        return Tracer()
