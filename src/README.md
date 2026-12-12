# Source code

- **File bắt đầu chạy:** `src/run.py` (CLI) và `src/part1_adk_tracing.py` (CP1).
- **Cách chạy:** từ thư mục gốc repo, `python src/run.py <lệnh>`. Xem bảng lệnh bên dưới hoặc `python src/run.py -h`.
- **Input:** `student.yaml` (MSSV), `.env` (key Langfuse; Gemini cho CP1), `data/*.jsonl`, `release/policy.yaml`, các bundle trong `release/bundles/`.
- **Output:** report JSON trong `submission/reports/`, `release/registry.json`, `release/audit_log.jsonl`, trace trên Langfuse.
- **File học viên được sửa:**
  - `src/part1_adk_tracing.py` (CP1, TODO 2–7)
  - `src/lab/bundle.py` (CP2)
  - `src/lab/gate.py` (CP3)
  - `src/lab/release.py` (CP4, chỉ hàm `decide_and_record`)
  - `src/lab/canary.py`, `src/lab/drift.py` (bonus)
  - Tạo mới `release/bundles/v2.yaml` (CP4)

  Mọi file khác **không được sửa**. Coach so hash với đề gốc khi chấm.

## Các lệnh

| Lệnh | Dùng ở | Việc nó làm |
|---|---|---|
| `python src/run.py init` | CP2 | Đăng ký `release/bundles/v1.yaml` thành v1 và gắn nhãn `production` |
| `python src/run.py status` | mọi lúc | Xem các version, nhãn production, 5 dòng audit gần nhất |
| `python src/run.py eval --label production` | CP2, CP5 | Chạy offline eval bundle đang production trên bộ ticket của bạn, gửi trace |
| `python src/run.py eval --bundle PATH [--limit N] [--judge-timeout F] [--dataset peak]` | CP3, CP4 | Eval một bundle bất kỳ |
| `python src/run.py gate --baseline R1 --candidate R2` | CP3 | Chạy gate trên hai report có sẵn. Exit code: 0 PASS, 1 FAIL, 2 INCONCLUSIVE |
| `python src/run.py ci --candidate PATH` | CP4, CP5 | Eval production + candidate rồi gate, **không** promote (GitHub Actions dùng lệnh này) |
| `python src/run.py release --candidate PATH` | CP4, CP5 | Eval → gate → promote/chặn/tạm dừng → ghi audit |
| `python src/run.py release --candidate PATH --override emergency-promotion-v1 --reason "<lý do>" --ticket INC-<số>` | CP5 | Promote khẩn cấp dù gate không PASS (phải có lý do + ticket) |
| `python src/run.py make-fault` | CP5 | Sinh hotfix của đồng nghiệp: `release/bundles/v3-hotfix.yaml` |
| `python src/run.py diff --a PATH --b PATH` | CP5 | So sánh hai bundle |
| `python src/run.py rollback --to-version N --reason "<lý do>" --ticket INC-<số>` | CP5 | Dời nhãn production về version N |
| `python src/run.py drift` | Bonus B2 | PSI giữa bộ ticket của bạn và dữ liệu mùa cao điểm |

Thêm `--no-trace` vào `eval`, `release`, `init`, `rollback` nếu muốn chạy nhanh mà không gửi lên Langfuse. Lần chạy dùng làm bằng chứng thì **bỏ** `--no-trace`.
