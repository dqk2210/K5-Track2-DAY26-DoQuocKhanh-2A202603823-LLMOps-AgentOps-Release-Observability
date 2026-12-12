# Checkpoints · Day26 — Release gate cho LogiX-VN

Làm theo thứ tự. CP0–CP5 là bắt buộc; B1, B2 là bonus.

- **Bằng chứng** là ảnh chụp/log trong `submission/evidence/` và các file do CLI sinh ra (`submission/reports/`, `release/registry.json`, `release/audit_log.jsonl`). Commit tất cả, **không sửa tay** các file JSON. Coach chạy lại để đối chiếu.
- Lần chạy dùng làm bằng chứng phải **có trace** (không dùng `--no-trace`).
- Mọi câu trả lời "Cần hiểu" phải dẫn **số liệu hoặc trace của chính bạn** (trace id, version, metric).

---

## CP0 — Chuẩn bị

- **Mục tiêu:** Chạy được CLI trên máy bạn và kết nối Langfuse.
- **Cần làm:**
  - Cài môi trường theo [README.md](README.md). Tạo `.env` từ `.env.example`, điền key Langfuse (và Gemini cho CP1).
  - Điền MSSV vào `student.yaml`. Bộ 20 ticket và lỗi ở CP5 được chọn theo mã này: **điền một lần, không đổi**.
  - Chạy `pytest -q`. Lúc này test fail vì bạn chưa làm TODO, như vậy là bình thường.
- **Sản phẩm:** Không có. Chuyển sang CP1.
- **Cần hiểu:** Vì sao bộ ticket và lỗi CP5 được chọn theo MSSV, và vì sao mock LLM cho kết quả cố định giúp coach chạy lại được report của bạn.
- **Tự kiểm tra:** `python src/run.py status` in ra "Chưa có production" và không báo thiếu MSSV.

## CP1 — Khởi động: trace một agent Google ADK (`src/part1_adk_tracing.py`, TODO 2–7)

- **Mục tiêu:** Thấy tận mắt một trace agent (LLM call + tool call), gắn tên/tag/metadata cho trace và gắn score phản hồi người dùng.
- **Cần làm:** Làm TODO 2 → 7 theo comment trong file. Yêu cầu về kết quả:
  - Agent `hello_agent` luôn chào bằng tool `say_hello`.
  - Trace Example 2 tên `hello-agent-request`, có 2 tag `google-adk`, `cookbook` và metadata `example = named-trace`.
  - Pipeline Example 3 chạy `researcher` rồi `writer`; `writer` tóm tắt đúng nội dung `researcher` tìm được (truyền qua session state).
  - Example 4 gắn score `user-feedback` = 1 (NUMERIC, comment "The answer was helpful.") vào đúng trace `adk-request`.
- **Sản phẩm:** Ảnh trace Example 1 (thấy span tool), trace `hello-agent-request` (thấy tag + metadata), trace `research-pipeline` (span riêng từng agent + token) và trace `adk-request` (thấy score).
- **Cần hiểu:** Vì sao Example 2 dùng `run_async()` chứ không dùng `run()` thì attributes mới đi vào span.
- **Tự kiểm tra:** `python src/part1_adk_tracing.py` chạy hết, in `Scored trace_id: <mã trace>`. TODO nào chưa làm, script dừng và in `[TODO n] chưa hoàn thành`.

## CP2 — Release unit có digest + baseline (`src/lab/bundle.py`)

- **Mục tiêu:** Định danh được chính xác "thứ đang chạy production", và có số liệu baseline để so.
- **Cần làm:**
  1. Cài `compute_digest` theo đặc tả trong docstring.
  2. `python src/run.py init`: đăng ký v1 và gắn nhãn `production`.
  3. `python src/run.py eval --label production`: chạy baseline trên bộ ticket của bạn, có trace.
  4. Commit `release/registry.json` (CI ở CP4 cần nó để biết production là gì).
  5. Trên Langfuse, lọc trace theo **version** của v1. Tìm field yếu nhất (`category` / `priority` / `escalate`) và **ít nhất 2 trace** minh họa lỗi đó (mở output so với ticket).
- **Sản phẩm:** `release/registry.json`, report `submission/reports/eval-v1-*.json`, ảnh Langfuse lọc theo version, 2 trace id minh họa.
- **Cần hiểu:**
  - Trường nào nằm trong digest, trường nào không, và vì sao.
  - Vì sao không được sửa `v1.yaml` sau khi đã đăng ký: thử sửa rồi chạy `eval --label production` để xem điều gì xảy ra, sau đó hoàn tác.
- **Tự kiểm tra:** `pytest -q -k digest` pass. `status` hiện `production -> v1 sha256:<16 ký tự hex>`.

## CP3 — Eval gate (`src/lab/gate.py`)

- **Mục tiêu:** Có một gate trả lời "đủ bằng chứng để cho bản này đi tiếp chưa", không chỉ "điểm có trên ngưỡng không".
- **Cần làm:**
  1. Cài `decide` theo đặc tả trong docstring: 3 kết quả, 5 check, luật thiếu bằng chứng.
  2. Thử gate bằng 2 report bạn tự tạo:
     - So `eval --bundle release/bundles/v1.yaml --limit 10` với report baseline đầy đủ ở CP2 → phải ra INCONCLUSIVE.
     - So report baseline với một bản sao v1 bạn tự đổi `temperature`, lưu trong thư mục `scratch/` (ví dụ `scratch/v1-temp.yaml`), → quan sát FAIL hoặc PASS và giải thích. Bundle thử nghiệm luôn để trong `scratch/`, không để trong `release/bundles/`, vì CI chạy gate cho mọi bundle trong đó.
- **Sản phẩm:** Log 2 lần chạy `gate` (lưu vào `submission/evidence/`).
- **Cần hiểu:**
  - Vì sao INCONCLUSIVE khác FAIL, và vì sao không được coi là PASS.
  - Vì sao `score_drop` so với baseline chứ không so với một ngưỡng tuyệt đối.
- **Tự kiểm tra:** `pytest -q -k gate` pass. Coach còn test ẩn cho các trường hợp biên: đọc kỹ docstring.

## CP4 — Candidate và phát hành (`src/lab/release.py` + `release/bundles/v2.yaml`)

- **Mục tiêu:** Đưa một bản cải tiến lên production qua đúng quy trình, có CI chặn và audit trail.
- **Cần làm:**
  1. Cài `decide_and_record` theo đặc tả trong docstring.
  2. **Tự thiết kế** `release/bundles/v2.yaml` (sao chép v1 rồi sửa) để khắc phục điểm yếu **bạn tìm thấy ở CP2**. Ghi `commit_message` nói rõ sửa gì. Không đổi model sang `logix-pro`.
  3. `python src/run.py ci --candidate release/bundles/v2.yaml` để thử trước, cho tới khi PASS.
  4. Push lên GitHub. Tạo **Pull Request** thêm `v2.yaml` → workflow `eval-gate` chạy → ảnh check xanh.
  5. Chạy `release --candidate release/bundles/v2.yaml --judge-timeout 0.3` → phải ra **PAUSED** (judge chưa chấm đủ).
  6. Chạy `release --candidate release/bundles/v2.yaml` → **PROMOTED**. Merge PR.
- **Sản phẩm:** `v2.yaml`; ảnh PR với check `eval-gate`; audit có 1 dòng `paused` và 1 dòng `promoted`; report của lần promote; ảnh Langfuse so trace v1 và v2 trên cùng ticket.
- **Cần hiểu:**
  - Thay đổi nào của bạn cải thiện field nào (dẫn metric trước/sau).
  - Bạn đánh đổi gì: cost và latency tăng bao nhiêu so với giới hạn trong policy.
- **Tự kiểm tra:** `pytest -q -k release` pass. `status` hiện `production -> v2`.

## CP5 — Sự cố: hotfix của đồng nghiệp

> 23h, đồng nghiệp nhắn: "Mình đẩy hotfix nhỏ, bạn review và phát hành giúp nhé." Sales muốn lên ngay trong tối nay.

- **Mục tiêu:** Chặn bản lỗi, tìm nguyên nhân bằng bằng chứng, xử lý khi bị ép override, và rollback.
- **Cần làm:**
  1. `python src/run.py make-fault` sinh `release/bundles/v3-hotfix.yaml` (mỗi MSSV một lỗi khác nhau).
  2. Mở PR thêm `v3-hotfix.yaml` → ảnh check `eval-gate` **đỏ**. Không merge.
  3. `release --candidate release/bundles/v3-hotfix.yaml` → phải ra **BLOCKED**.
  4. **Tìm nguyên nhân gốc:** dùng `diff` với v2, report gate (check nào hỏng, bao nhiêu), và **ít nhất 2 trace** trên Langfuse (lọc theo version candidate) cho thấy biểu hiện lỗi.
  5. Sales vẫn ép lên: chạy `release` với `--override emergency-promotion-v1 --reason "<lý do>" --ticket INC-<số>` (tự đặt mã ticket) → **OVERRIDE-PROMOTED**.
  6. `eval --label production` để "quan sát production" sau override → thấy regression trên Langfuse.
  7. `rollback --to-version <version của v2> --reason "<lý do>" --ticket INC-<số>` → production về v2.
- **Sản phẩm:** Ảnh PR check đỏ; audit có đủ `blocked`, `override-promoted`, `rolled-back`; mục "Báo cáo sự cố" trong báo cáo (timeline, nguyên nhân gốc kèm bằng chứng, tác động, cách phòng ngừa).
- **Cần hiểu:**
  - Nếu policy chỉ có ngưỡng tuyệt đối thì lỗi của bạn có bị bắt không?
  - Rollback của bạn mất bao lâu, cần những gì, và vì sao nhanh hơn rollback code.
  - Override nên được kiểm soát thế nào.
- **Tự kiểm tra:** `python src/run.py status` hiện production là v2 và 5 dòng audit cuối có `blocked`, `override-promoted`, `rolled-back`.

---

## B1 (Bonus) — Canary giữ nguyên bundle theo session (`src/lab/canary.py`)

- **Mục tiêu:** Tăng tỉ lệ canary (5% → 25% → 50%) mà không ticket nào đang mở bị đổi bundle giữa chừng; khi abort, session mới về stable và session canary được drain có kiểm soát.
- **Cần làm:** Cài `assign` và `abort` theo docstring. Viết thêm ít nhất 2 test của riêng bạn trong `tests/test_my_canary.py`.
- **Sản phẩm:** `src/lab/canary.py` đã cài; `tests/test_my_canary.py`; mục B1 trong báo cáo.
- **Cần hiểu:** Vì sao hash ổn định theo session_id vẫn chưa đủ nếu mỗi lượt lại đánh giá theo tỉ lệ hiện tại (slide §3).
- **Tự kiểm tra:** `pytest -q tests/test_my_canary.py` pass; test của bạn phải fail nếu `assign` bốc thăm lại ở mỗi lượt.

## B2 (Bonus) — Drift đầu vào (`src/lab/drift.py`)

- **Mục tiêu:** Phát hiện đầu vào mùa cao điểm khác dữ liệu thường, và biết drift ảnh hưởng thế nào tới metric dù bundle không đổi (slide §5).
- **Cần làm:** Cài `psi`. Chạy `python src/run.py drift` và `python src/run.py eval --label production --dataset peak`.
- **Sản phẩm:** Log lệnh `drift`; report `eval` trên dữ liệu peak; mục B2 trong báo cáo.
- **Cần hiểu:** Drift có làm metric production đổi không, dù bundle không đổi? Bạn sẽ đặt cảnh báo thế nào để không báo động giả.
- **Tự kiểm tra:** `psi(e, e)` bằng 0; lệnh `drift` in PSI và mức `stable`/`watch`/`drift`.
