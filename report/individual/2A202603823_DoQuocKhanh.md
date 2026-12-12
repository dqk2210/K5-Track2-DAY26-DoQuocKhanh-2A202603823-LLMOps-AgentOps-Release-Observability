# Báo cáo cá nhân · Day26 Release gate — DoQuocKhanh-2A202603823

## 1. Thông tin

- Họ tên: Đỗ Quốc Khánh
- MSSV (trùng `student.yaml`): `2A202603823`
- Email: `dqk2210@gmail.com`
- Link repository: https://github.com/dqk2210/K5-Track2-DAY26-DoQuocKhanh-2A202603823-LLMOps-AgentOps-Release-Observability
- Dataset version (in ra khi chạy `eval`): `ds-9813a8738c` (bộ chính 20 ticket); `ds-0a458328ef` (bộ mùa cao điểm `peak`)
- Hệ điều hành / Python: Windows / Python 3.11.9

## 2. CP1 — Trace agent ADK

- Kết quả chạy `python src/part1_adk_tracing.py`:
  - Example 1 (span tool `say_hello`, trace id `1c371ba9560f0d70633322baf971cebc`): lọc theo `user_id = 2A202603823`, thấy span gọi tool `say_hello` trả về `{"greeting": "Hello Langfuse 👋"}` (ảnh: `submission/evidence/cp1-trace-example1.png`).
  - Example 2 (trace `hello-agent-request`, trace id `cc204813c1c76744b386d43411ff5b71`, có tags `google-adk`, `cookbook` và metadata `example: named-trace`): ảnh `submission/evidence/cp1-trace-named.png`.
  - Example 3 (`research-pipeline`, trace id `88b81fb959f4263586678fbcaf2a770a`, chạy tuần tự `researcher` → `writer` qua `output_key="research_notes"`): thấy tách riêng span của từng agent (`16.35s` và `26.57s`) và token usage (`1k tokens`) trên Langfuse (ảnh: `submission/evidence/cp1-trace-pipeline.png`).
  - Example 4 (`adk-request` có score `user-feedback = 1`, `NUMERIC`, comment `"The answer was helpful."`): `Scored trace_id: 7c7c6305ff1eed8d9eec69ceacb55344` (ảnh: `submission/evidence/cp1-trace-score.png`).
- Vì sao Example 2 phải dùng `run_async()`:
  - `propagate_attributes(...)` gắn tên trace, tags và metadata vào OpenTelemetry `contextvars` của thread/coroutine hiện tại.
  - Hàm đồng bộ `runner.run()` của Google ADK tạo một thread/event loop riêng bên dưới để chạy async runner, nên OTel context không tự truyền sang thread đó được → trace vẫn lên Langfuse nhưng bị mất `trace_name`, `tags` và `metadata`.
  - Dùng `async for event in runner.run_async(...)` chạy trực tiếp trong cùng coroutine/context với block `with propagate_attributes(...)`, nên mọi span sinh ra đều kế thừa đầy đủ thuộc tính.

## 3. CP2 — Release unit và baseline

- Digest của `v1`: `sha256:417e8368e80dc27a` (đăng ký trong `release/registry.json` với nhãn `production`).
- Trường nào nằm trong digest, trường nào không, vì sao:
  - **Nằm trong digest (`PINNED_FIELDS`):** `model`, `params`, `prompt`, `tools`. Đây là các thành phần trực tiếp quyết định đầu ra, độ trễ và chi phí của trợ lý. Thay đổi dù nhỏ (như `temperature` từ `0.2` lên `0.3` hay đổi tên tham số tool) đều phải ra digest mới.
  - **Không nằm trong digest:** `name`, `description`, `commit_message` và các trường mô tả khác, vì chúng chỉ phục vụ đọc hiểu/quản lý, không làm thay đổi hành vi runtime của model.
- Metric baseline `v1` (report `submission/reports/eval-v1-417e8368.json`, version trên Langfuse `v1-417e8368`):
  - `n = 20` (chấm 20, `judge_coverage = 100.0%`)
  - `score = 70.0%` (`category_acc = 95.0%`, `priority_acc = 55.0%`, `escalate_acc = 60.0%`)
  - `json_valid_rate = 100.0%`, `tool_error_rate = 0.0%`
  - `p95_latency_ms = 1074 ms`, `cost_per_item_usd = $0.000064`
- Field yếu nhất và 2 trace minh họa:
  - Field yếu nhất là **`priority` (55.0%)**, kế đến là `escalate` (60.0%), do prompt `v1` chỉ liệt kê tên `P1, P2, P3` mà không có tiêu chí phân mức cụ thể.
  - Trace 1 — Ticket `T014` (trace id `f13c9d18115c2607ad36647644717aaf`): khách báo hủy đơn `LX951340` từ tuần trước chưa được hoàn 1.200.000đ, nhưng `v1` trả về `category: "khac"`, `priority: "P3"`, `escalate: true` (sai cả 3 field, trong đó `priority` đúng là `P2`).
  - Trace 2 — Ticket `T016` (trace id `6221063d22c69fc9178ff03c01239355`): đơn `LX304038` ghi sai số nhà bị giữ ở kho, `v1` gán `priority: "P3"`, `escalate: true` (sai `priority` — đáng lẽ `P2`, và sai `escalate`).
  - Ảnh lọc Langfuse theo version `v1-417e8368`: `submission/evidence/cp2-langfuse-filter-v1.png`.
- Điều gì xảy ra khi sửa `v1.yaml` sau khi đã đăng ký, và vì sao như vậy là đúng:
  - Khi sửa trực tiếp file `release/bundles/v1.yaml` rồi chạy `eval --label production`, CLI báo lỗi digest thực tế của file không khớp với digest `sha256:417e8368e80dc27a` đã lưu trong `registry.json` và dừng ngay.
  - Cơ chế này bắt buộc version trong registry phải bất biến (immutable): nếu cho phép sửa tại chỗ thì không còn đảm bảo `v1` hôm nay giống `v1` đã chạy tuần trước, khiến việc truy vết và rollback mất tác dụng.

## 4. CP3 — Eval gate

- Lần **INCONCLUSIVE**:
  - Lệnh: `python src/run.py eval --bundle release/bundles/v1.yaml --limit 10 --out submission/reports/eval-v1-limit10.json` rồi `python src/run.py gate --baseline submission/reports/eval-v1-417e8368.json --candidate submission/reports/eval-v1-limit10.json`
  - Kết quả: `GATE (gate-v1): INCONCLUSIVE` (exit code `2`), lý do: `candidate có n=10 < min_samples=15`.
  - Log lưu tại `submission/evidence/cp3-gate-inconclusive.txt`.
- Lần thử với bundle `scratch/v1-temp.yaml` (tăng `temperature` từ `0.2` lên `1.2`, digest `sha256:b33975849fe06000`):
  - Lệnh: `python src/run.py eval --bundle scratch/v1-temp.yaml` rồi `python src/run.py gate --baseline submission/reports/eval-v1-417e8368.json --candidate submission/reports/eval-v1-temp-b3397584.json`
  - Kết quả: `GATE (gate-v1): FAIL` (exit code `1`).
  - 4/5 check đạt (`json_valid_rate = 1.0`, `tool_error_rate = 0.0`, `p95_latency_ratio = 1.0087`, `cost_ratio = 1.0`), riêng `score_drop = 0.1667` vượt ngưỡng `<= 0.02` (score tụt từ `70.0%` xuống `53.3%`).
  - Log lưu tại `submission/evidence/cp3-gate-scratch.txt`.
- `INCONCLUSIVE` khác `FAIL` thế nào, vì sao không được coi là `PASS`:
  - `FAIL` nghĩa là đã có đủ bằng chứng (đủ mẫu, đủ tỉ lệ chấm) và chứng minh được candidate vi phạm policy.
  - `INCONCLUSIVE` nghĩa là chưa đủ dữ liệu để kết luận (mẫu quá ít hoặc judge timeout/chấm thiếu). Nếu coi `INCONCLUSIVE` là `PASS` thì một sự cố hạ tầng ở bước eval sẽ vô tình mở đường cho bản lỗi lọt thẳng lên production.
- Vì sao `score_drop` so với baseline:
  - Ngưỡng tuyệt đối cố định không bắt được tình huống bản mới bị tụt chất lượng so với bản đang chạy nhưng vẫn nằm trên mức tối thiểu (ví dụ production đang đạt 95%, bản mới tụt xuống 86.7% — tụt 8.3 điểm % nhưng nếu chỉ đặt ngưỡng cứng 80% thì vẫn lọt). So trực tiếp với baseline đảm bảo mỗi lần phát hành không gây regression.

## 5. CP4 — Candidate và phát hành

- Thay đổi trong `release/bundles/v2.yaml` (digest `sha256:6e303fa20bec225f`, giữ nguyên model `logix-mini`):
  - Giảm nhẹ `temperature` từ `0.2` xuống `0.1`.
  - Bổ sung định nghĩa rõ từng mức `P1`, `P2`, `P3` trong prompt để xử lý điểm yếu `priority` ở CP2.
  - Bổ sung điều kiện cụ thể khi nào `escalate = true/false` để cải thiện `escalate`.
  - Thêm 1 ví dụ JSON mẫu để model bám sát cấu trúc và cách phân loại.
- So sánh metric `v1` → `v2` (từ report `rel-1a5cb7bc5f`):

| Metric | v1 (`sha256:417e8368`) | v2 (`sha256:6e303fa2`) |
|---|---|---|
| score | 70.0% | 95.0% (+25.0%) |
| category / priority / escalate | 95.0% / 55.0% / 60.0% | 100.0% / 90.0% / 95.0% |
| p95 latency | 1074 ms | 1129 ms (ratio 1.0518) |
| cost / item | $0.000064 | $0.000085 (ratio 1.3281) |

- Đánh đổi cost/latency so với policy:
  - Prompt dài hơn làm `p95_latency` tăng thêm 55 ms (`1.0518x`, còn rất xa trần `1.3x`) và chi phí tăng thêm `$0.000021/ticket` (`1.3281x`, nằm gọn dưới trần `2.0x`). Đánh đổi này hoàn toàn chấp nhận được để đổi lấy +25 điểm % chất lượng (đặc biệt `priority` tăng từ 55% lên 90%).
- Release `paused` và `promoted`:
  - Lần chạy `--judge-timeout 0.3`: `PAUSED` (`release_id = rel-9ee196904d`), do `judge_coverage = 0.75 < 0.9`. Production giữ nguyên `v1`. Evidence: `submission/reports/rel-9ee196904d-{baseline,candidate,gate}.json`.
  - Lần chạy đầy đủ: `PROMOTED` (`release_id = rel-1a5cb7bc5f`), tất cả 5 check đều đạt. Production chuyển sang `v2`. Evidence: `submission/reports/rel-1a5cb7bc5f-{baseline,candidate,gate}.json`.
- Link PR có check `eval-gate` xanh: https://github.com/dqk2210/K5-Track2-DAY26-DoQuocKhanh-2A202603823-LLMOps-AgentOps-Release-Observability/pull/1 (đã merge; ảnh check xanh: `submission/evidence/cp4-pr-green.png`).
- So sánh trace `v1` và `v2` trên cùng ticket `T014` (đơn `LX951340` chưa được hoàn tiền):
  - `v1` (trace `f13c9d18115c2607ad36647644717aaf`): trả `category: "khac"`, `priority: "P3"`, `escalate: true` (sai cả 3 trường).
  - `v2` (trace `983a178fc691b7c54d4dbcaad60eab40`): trả `category: "hoan_tien"`, `priority: "P2"`, `escalate: false` (đúng cả 3 trường).
  - Ảnh so sánh trên Langfuse: `submission/evidence/cp4-trace-v1-vs-v2.png`.

## 6. CP5 — Báo cáo sự cố hotfix

- **Timeline** (UTC, theo `release/audit_log.jsonl`):
  1. `2026-12-12T11:21:00Z` — Sinh hotfix `release/bundles/v3-hotfix.yaml` (`sha256:49af8813dcdcd43f`, commit message: *"Đồng bộ naming camelCase theo Order API v2"*).
  2. `2026-12-12T11:21:09Z` (`rel-f5bf9f0aa7`) — Chạy gate & release thường → **FAIL / BLOCKED**, production giữ nguyên `v2`.
  3. `2026-12-12T11:21:16Z` (`rel-1ecffe9101`) — Sales ép phát hành khẩn, chạy `release` với `--override emergency-promotion-v1 --ticket INC-2026-001` → **OVERRIDE-PROMOTED**, production lên `v3`.
  4. `2026-12-12T11:21:18Z` — Chạy `eval --label production` (`eval-v3-hotfix-49af8813.json`) xác nhận regression trực tiếp trên production (`tool_error_rate = 100%`, `p95 = 2149 ms`, `priority_acc` tụt còn `65%`).
  5. `2026-12-12T11:21:21Z` (`rel-eb3c9c12e5`) — Chạy `rollback --to-version 2 --ticket INC-2026-001` → **ROLLED-BACK**, production quay lại `v2`.
- **Thay đổi trong hotfix** (`diff` giữa `v2.yaml` và `v3-hotfix.yaml`):
  - Trường pinned duy nhất bị đổi là `tools`: tham số của tool `lookup_order` bị đổi từ `order_id` thành `orderId`.
- **Nguyên nhân gốc và chuỗi bằng chứng:**
  - Backend của `lookup_order` yêu cầu tham số bắt buộc là `order_id`. Việc đổi sang `orderId` khiến 100% lệnh gọi tool bị trả lỗi `400 Bad Request: missing required parameter 'order_id'`, làm latency cộng thêm thời gian lỗi/retry và model mất dữ liệu trạng thái đơn để gán đúng `priority`.
  - Bằng chứng trên trace Langfuse (`cand-49af8813`):
    - Ticket `T010` (trace `d60a13ddd38411d315658b6cc9187eb2`): span `lookup_order` báo `ERROR` (`400 Bad Request: missing required parameter 'order_id'`), latency tăng vọt lên `2160.1 ms`, `priority` và `escalate` đều sai (`field_accuracy = 0.33`, ảnh: `submission/evidence/cp5-trace-hotfix-1.png`).
    - Ticket `T016` (trace `7d3835941b99afdaa7596887bba82830`): span `lookup_order` báo `ERROR` (`400 Bad Request: missing required parameter 'order_id'`), latency `2149.1 ms`, `priority` tụt sai về `P3` trong khi `v2` làm đúng `P2` (`field_accuracy = 0.67`, ảnh: `submission/evidence/cp5-trace-hotfix-2.png`).
  - Gate report (`rel-f5bf9f0aa7-gate.json`) hỏng 3/5 check:
    - `tool_error_rate = 1.0000` (ngưỡng `<= 0.05`)
    - `score_drop = 0.0833` (tụt từ `95.0%` xuống `86.7%`, ngưỡng `<= 0.02`)
    - `p95_latency_ratio = 1.9034` (`2149 ms / 1129 ms`, ngưỡng `<= 1.3`)
- **Nếu policy chỉ có ngưỡng tuyệt đối**, lỗi này có bị bắt không?
  - Nếu chỉ đặt ngưỡng tuyệt đối cho `score` (ví dụ `score >= 0.80` hoặc `0.85`), bản `v3-hotfix` đạt `86.7%` nên **sẽ lọt qua** kiểm tra chất lượng tổng, dù `priority_acc` đã tụt 25 điểm % (từ 90% xuống 65%). Trong thực tế ở bài này, `tool_error_rate` (ngưỡng tuyệt đối `<= 0.05`) vẫn bắt được lỗi, nhưng nhờ có thêm `score_drop` và `p95_latency_ratio` so với baseline, ta thấy rõ toàn bộ tác động regression thay vì chỉ dựa vào một ngưỡng cứng.
- **Override:**
  - Đã dùng `emergency-promotion-v1`, `reason: "Sales yeu cau phat hanh khan trong dem"`, `ticket: "INC-2026-001"`.
  - Cách kiểm soát override: chỉ cho phép các tên override nằm trong whitelist của policy, bắt buộc có `reason` + mã `ticket` sự cố, ghi đầy đủ vào audit log append-only, đồng thời nên giới hạn quyền (chỉ on-call/lead được duyệt) và tự động đặt thời hạn review/rollback sau vài giờ.
- **Rollback:**
  - Lệnh: `python src/run.py rollback --to-version 2 --reason "Phat hien regression nghiem trong sau override hotfix v3" --ticket INC-2026-001`
  - Thời gian thực hiện: dưới 1 giây, chỉ cần `to-version`, `reason`, `ticket`.
  - Nhanh hơn rollback code vì không cần build lại image, không chạy lại CI/deploy pipeline; hệ thống chỉ dời con trỏ nhãn `production` trong registry về `v2` (vốn bất biến và đã lưu sẵn digest).
- **Phòng ngừa:**
  - Bắt buộc chạy schema contract test cho `tools` khớp với spec của backend trước khi mở PR.
  - Không cho phép merge PR khi check `eval-gate` đỏ trên GitHub Actions (bật branch protection).
  - Nếu bắt buộc override khẩn, chỉ đẩy qua canary 5–10% có auto-abort khi `tool_error_rate > 5%` thay vì đẩy 100% traffic.
- Link PR có check `eval-gate` đỏ (không merge): https://github.com/dqk2210/K5-Track2-DAY26-DoQuocKhanh-2A202603823-LLMOps-AgentOps-Release-Observability/pull/2 (ảnh check đỏ: `submission/evidence/cp5-pr-red.png`).

## 7. Bonus

- **B1 — Canary (`src/lab/canary.py`, `tests/test_my_canary.py`):**
  - Đã cài `assign` và `abort` cho `StickyRouter`, và viết 3 unit test trong `tests/test_my_canary.py`:
    1. `test_sticky_assignment_survives_percent_ramp_up`: chọn session có bucket trong `[5, 25)`, gán ở 5% (`stable`), sau đó tăng lên 25% và 50% để đảm bảo session đang mở không bị đổi cohort (nếu `assign` bốc thăm lại ở mỗi lượt thì test này sẽ fail ngay).
    2. `test_abort_routes_new_sessions_to_stable_and_returns_sorted_canary_drain_list`: kiểm tra khi `abort()`, `canary_percent` về 0, session mới vào `stable`, session canary cũ vẫn giữ nguyên để drain và trả về danh sách sắp xếp tăng dần.
    3. `test_end_session_releases_sticky_assignment`: kiểm tra giải phóng session sau khi đóng ticket.
  - Vì sao hash ổn định theo `session_id` vẫn chưa đủ nếu mỗi lượt lại đánh giá theo tỉ lệ hiện tại: vì `bucket(session_id)` cố định (ví dụ = 12), nhưng ngưỡng `canary_percent` thay đổi khi ramp-up (5% → 25%). Lượt 1 (`12 < 5` sai → `stable`), lượt 2 (`12 < 25` đúng → nhảy sang `canary`), khiến cùng một hội thoại bị đổi model/prompt giữa chừng.
- **B2 — Drift (`src/lab/drift.py`):**
  - Chạy `python src/run.py drift` (log lưu tại `submission/evidence/b2-drift.txt`):
    - Phân phối `giao_tre` tăng mạnh từ `40.0%` lên `57.5%`, còn `hang_hong` giảm từ `20.0%` xuống `5.0%`.
    - **`PSI = 0.2956` → mức `drift`** (> 0.2).
  - Chạy `python src/run.py eval --label production --dataset peak` (`submission/reports/eval-v2-6e303fa2.json`):
    - Dù bundle `v2` không hề thay đổi, `score` tụt từ **95.0%** xuống **83.3%** (`category_acc` tụt mạnh từ `100.0%` xuống `75.0%`, `json_valid_rate` tụt từ `100.0%` xuống `90.0%`).
  - Đề xuất cảnh báo tránh báo động giả: kết hợp ngưỡng PSI (cảnh báo mức `watch` khi PSI `0.1–0.2`, mức `drift` khi `> 0.2`) với điều kiện **cỡ mẫu tối thiểu** (ví dụ ≥ 200 ticket) và **duy trì liên tiếp trong 2–3 cửa sổ thời gian** (như 2–3 giờ liên tục), đồng thời đối chiếu thêm với chỉ số chất lượng online (`json_valid_rate`, tỉ lệ escalate) trước khi gọi on-call.

## 8. Khó khăn và cách xử lý

- Khi chạy `src/part1_adk_tracing.py` ở CP1, phản hồi từ Gemini API mất thời gian chờ lâu hơn dự kiến do free tier latency và Python buffer output khi chạy nền; đã kiểm tra lại bằng chạy unbuffered (`python -u`) để theo dõi tiến trình từng Example và xác nhận `Workflow(edges=[("START", researcher), (researcher, writer)])` đúng chuẩn `google-adk` v2.
- Ở CP3, cần lưu ý đặt các bundle thử nghiệm vào thư mục `scratch/` thay vì `release/bundles/` để không ảnh hưởng workflow CI `eval-gate` vốn quét mọi file trong `release/bundles/*.yaml`.

## 9. Tự đánh giá

- Tự chấm theo `RUBRIC.md`:
  - C1 (CP1): 10/10 (đủ code TODO 2–7, chạy ra đủ 4 trace trên Langfuse, giải thích đúng `run_async`).
  - C2 (CP2): 15/15 (`compute_digest` pass test, có registry + baseline report + 2 trace minh họa `priority`).
  - C3 (CP3): 25/25 (`decide` pass test, đủ 2 log gate `INCONCLUSIVE` và `FAIL`).
  - C4 (CP4): 20/20 (`decide_and_record` pass test, `v2` tăng score từ 70% lên 95%, có audit `paused` + `promoted`).
  - C5 (CP5): 20/20 (đủ quy trình `blocked` → `override-promoted` → `eval` → `rolled-back`, tìm đúng lỗi `order_id -> orderId` kèm trace).
  - C6 (Báo cáo & nộp bài): 10/10 (đủ file JSON, đúng quy ước đặt tên, không lộ key).
  - Bonus: B1 (5/5) + B2 (5/5).
- Điều học được nhiều nhất: việc gắn `version + digest` vào từng trace Langfuse và tách bạch `INCONCLUSIVE` khỏi `PASS`/`FAIL` giúp việc điều tra sự cố thực tế nhanh hơn rất nhiều — thay vì đoán mò xem production đang chạy gì, chỉ cần đối chiếu `diff` bundle, gate report và lọc trace theo version là khoanh vùng được ngay nguyên nhân.

## 10. Tài liệu tham khảo

- Tài liệu đã dùng: Slide bài giảng Day26 (LLMOps & AgentOps), tài liệu [Langfuse Google ADK Integration](https://langfuse.com/docs/integrations/google-adk), tài liệu [Google ADK Python](https://google.github.io/adk-docs/).
- Công cụ AI đã dùng: Trợ lý AI hỗ trợ tra cứu cú pháp `google-adk` / `langfuse` SDK và rà soát các trường hợp biên khi viết unit test.
