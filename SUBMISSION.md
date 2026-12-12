# Nộp bài · Day26 — Release gate cho LogiX-VN

## Loại bài và tên repo

**Bài cá nhân · K5 · Track 2 · Day26.** Tạo repo cá nhân từ repo đề bài (fork hoặc "Use this template") và đặt tên theo mẫu:

```text
K5-Track2-DAY26-HoVaTen-MSSV-LLMOps-AgentOps-Release-Observability
```

- Tên viết không dấu, không khoảng trắng; các phần cách nhau bằng `-`.
- Thay `HoVaTen` bằng họ tên viết liền, `MSSV` bằng mã học viên.
- Giữ nguyên `K5`, `Track2`, `DAY26` và phần chủ đề.

Ví dụ: `K5-Track2-DAY26-NguyenVanAn-20241234-LLMOps-AgentOps-Release-Observability`.

Repo phải bật **GitHub Actions**: vào tab Actions và bấm "I understand… enable" nếu GitHub hỏi. CP4 và CP5 cần ảnh check của workflow `eval-gate`.

## Deadline (GMT+7)

- Hạn nộp: **23:59 GMT+7 ngày học Day26** theo lịch lớp/LMS. Ngày học lấy từ lịch lớp, không lấy ngày clone repo.
- Coach có thể gia hạn tối đa 48 giờ; thông báo của coach trên LMS được ưu tiên.
- Bài được chấm theo commit cuối cùng trước deadline trên nhánh mặc định (`main`).

## Sản phẩm cần nộp

```text
<repo-cá-nhân>/
├── student.yaml                         # MSSV của bạn
├── src/part1_adk_tracing.py             # CP1 đã làm
├── src/lab/bundle.py · gate.py · release.py   # CP2–CP4 đã làm (canary.py, drift.py nếu làm bonus)
├── release/bundles/v2.yaml              # candidate bạn thiết kế
├── release/bundles/v3-hotfix.yaml       # do `make-fault` sinh, KHÔNG sửa
├── release/registry.json                # do CLI sinh, KHÔNG sửa tay
├── release/audit_log.jsonl              # do CLI sinh, KHÔNG sửa tay
├── scratch/*.yaml                       # bundle thử nghiệm mà report có dùng tới
├── submission/reports/*.json            # do CLI sinh, KHÔNG sửa tay
├── submission/evidence/                 # ảnh Langfuse, ảnh PR/Actions, log gate
└── report/individual/MSSV_HoTen.md      # đổi tên, ví dụ 20241234_NguyenVanAn.md
```

## Chia sẻ trace cho người chấm

Trace trên Langfuse Cloud mặc định chỉ người trong project của bạn xem được. Với mỗi trace dẫn trong báo cáo, chọn một trong hai cách:

1. **Bật chia sẻ công khai:** mở trace, bấm **Share** để chuyển sang public, rồi kiểm tra link bằng cửa sổ ẩn danh.
2. **Ảnh chụp:** chụp trace (cây span, version, score) và lưu vào `submission/evidence/`.

Luôn ghi kèm **trace id** trong báo cáo. Coach đối chiếu trace id với `trace_id` trong report JSON.

## Checklist trước khi nộp

- [ ] Repo đặt đúng tên. GitHub Actions đã bật.
- [ ] `student.yaml` đúng MSSV của bạn.
- [ ] `pytest -q` pass toàn bộ.
- [ ] `python src/run.py status`: production là v2; audit có `paused`, `promoted`, `blocked`, `override-promoted`, `rolled-back`.
- [ ] Đã commit `release/registry.json`, `release/audit_log.jsonl`, `submission/reports/`, `release/bundles/v2.yaml`, `release/bundles/v3-hotfix.yaml` (và `scratch/` nếu có).
- [ ] Không sửa tay file JSON nào; không sửa file trong danh sách "không được sửa" ở `RULES.md`.
- [ ] Có ảnh PR check xanh (v2) và PR check đỏ (v3-hotfix).
- [ ] Báo cáo đã đổi tên thành `report/individual/MSSV_HoTen.md`, điền đủ các mục, có trace id.
- [ ] `git status` không có `.env`; ảnh chụp không lộ key.
- [ ] Đã push và **tự nộp link repo trên LMS** trước deadline.
