# Rubric · Day26 — Release gate cho LogiX-VN

Điểm chính tối đa **100**. Bonus ghi riêng, tối đa **10**, không gộp vào bảng điểm chính. Bonus ở đây là điểm cộng cho **bài lab** (B1, B2), không phải điểm giơ tay, phát biểu hay pitching.

Coach chấm theo hai phần:
- **Tự động:** chạy test công khai + **test ẩn** trên code của bạn; **chạy lại** từng report trong `submission/reports/` bằng MSSV của bạn rồi đối chiếu số liệu; kiểm tra `audit_log.jsonl`, `registry.json` và các file không được sửa.
- **Thủ công:** báo cáo, ảnh trace Langfuse, ảnh GitHub Actions, phân tích nguyên nhân.

## Điểm chính

| Tiêu chí | Điểm | Bằng chứng | Điều kiện đạt / bị trừ |
|---|---:|---|---|
| **C1 — Trace agent ADK** (CP1) | 10 | 4 ảnh trace CP1; code TODO 2–7; câu trả lời về `run_async` | 6: đủ 4 trace đúng yêu cầu (span tool, tên/tag/metadata, span từng agent, score đúng trace). 4: giải thích đúng vì sao cần `run_async`, dẫn trace của mình. |
| **C2 — Release unit và baseline** (CP2) | 15 | `compute_digest` (test công khai + ẩn); `registry.json`; report v1; ảnh Langfuse lọc theo version; 2 trace id | 7: test digest (công khai + ẩn) đạt hết, trừ theo tỉ lệ test hỏng. 4: report v1 chạy lại khớp, trace có version. 4: xác định đúng field yếu nhất, có 2 trace minh họa, giải thích vì sao version bất biến. |
| **C3 — Eval gate** (CP3) | 25 | `decide` (test công khai + ẩn); log 2 lần `gate`; câu trả lời "Cần hiểu" | 17: test gate (công khai + ẩn) đạt hết, trừ theo tỉ lệ test hỏng. 4: có lần INCONCLUSIVE và lần FAIL/PASS tự tạo, log khớp report. 4: giải thích đúng INCONCLUSIVE ≠ PASS và vì sao so với baseline. |
| **C4 — Candidate và phát hành** (CP4) | 20 | `decide_and_record` (test công khai + ẩn); `v2.yaml`; audit `paused` + `promoted`; ảnh PR check xanh; ảnh so trace v1/v2 | 8: test release đạt hết. 6: v2 PASS gate, nhắm đúng điểm yếu tìm thấy ở CP2, có số liệu trước/sau; nêu được đánh đổi cost/latency. 3: audit có `paused` rồi `promoted`, khớp report. 3: ảnh PR có check `eval-gate` xanh. |
| **C5 — Sự cố hotfix** (CP5) | 20 | Audit `blocked`, `override-promoted` (có reason + ticket), `rolled-back`; ảnh PR check đỏ; mục "Báo cáo sự cố" | 5: hotfix đúng là bản `make-fault` sinh cho MSSV của bạn và bị BLOCKED; PR đỏ. 8: nguyên nhân gốc đúng, dẫn diff + check hỏng + ≥ 2 trace. 4: override và rollback đúng quy trình, production cuối cùng là v2. 3: trả lời đúng câu "chỉ có ngưỡng tuyệt đối thì có bắt được không" bằng số liệu của bạn. |
| **C6 — Báo cáo và nộp bài** | 10 | Repo đúng tên; báo cáo đúng tên file, điền đủ; mọi file JSON được commit | 4: đặt tên đúng quy ước, nộp link LMS, đủ file theo SUBMISSION. 3: link/ảnh trace mở được. 3: phần tự đánh giá và khó khăn cụ thể, không chung chung. |
| **Tổng điểm chính** | **100** | | |

## Bonus (tối đa 10, ghi riêng)

| Tiêu chí | Điểm | Bằng chứng | Điều kiện |
|---|---:|---|---|
| **B1 — Canary sticky** | 5 | `canary.py` (test ẩn); `tests/test_my_canary.py` | 3: test ẩn đạt hết. 2: tự viết ≥ 2 test có ý nghĩa và trả lời câu hỏi "Cần hiểu". |
| **B2 — Drift** | 5 | `drift.py` (test ẩn); log `drift`; report `eval --dataset peak` | 2: test ẩn đạt. 3: diễn giải đúng PSI và ảnh hưởng tới metric, đề xuất ngưỡng cảnh báo hợp lý. |

## Trừ điểm và trường hợp đặc biệt

- **Report bị sửa tay hoặc không chạy lại được** (số liệu lệch khi coach chạy lại): tiêu chí dùng report đó = 0.
- **Sửa file không được sửa** (`src/lab/mock_llm.py`, `evaluate.py`, `data/`, `release/policy.yaml`, `release/bundles/v1.yaml`, test công khai…): tiêu chí liên quan = 0 và xử lý theo `RULES.md`.
- **Sửa bundle sau khi đã đăng ký** (digest trong registry không khớp file): trừ 5 điểm ở C2.
- **Lộ API key** hoặc commit `.env`: C6 = 0. Phải thu hồi key và báo coach.
- **Bài giống bài khác** (trace, giải thích, `v2.yaml` gần như trùng): xử lý theo quy định liêm chính.
- **Quota hoặc lỗi dịch vụ** (Gemini, Langfuse): chấm theo mục "Lỗi kỹ thuật" trong `RULES.md`, cần log lỗi. Phần CP2–CP5 vẫn chạy được không cần mạng (`--no-trace`), nên không được miễn.
- **Nộp muộn:** trừ theo quy định chung của lớp do coach công bố.
