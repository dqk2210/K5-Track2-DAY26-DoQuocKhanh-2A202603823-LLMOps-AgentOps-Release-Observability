# Day26 · LLMOps & AgentOps — Release gate cho trợ lý vận hành LogiX-VN

> **Bài cá nhân · K5 · Track 2 · Day26.** Hạn nộp: **23:59 GMT+7 ngày học Day26** theo lịch lớp/LMS. Cách đặt tên và nộp bài ở [SUBMISSION.md](SUBMISSION.md); cách chấm ở [RUBRIC.md](RUBRIC.md).

## Tình huống

LogiX-VN có một trợ lý AI phân loại ticket vận hành: loại sự cố (`category`), mức ưu tiên (`priority`) và có cần chuyển cấp hay không (`escalate`). Tháng trước, một đồng nghiệp đổi temperature và tool schema lúc 23h. Chất lượng tụt suốt hai ngày mà không ai biết production đang chạy bản nào, cũng không ai biết rollback về đâu (slide Day26, §1).

Bạn được giao xây quy trình phát hành để chuyện đó không lặp lại:

1. Đóng gói prompt + model + tham số + tool schema thành **release unit có version và digest**.
2. Viết **eval gate** so candidate với baseline, trả về PASS / FAIL / INCONCLUSIVE.
3. Viết bước **promote / chặn / tạm dừng / override** có **audit log**.
4. Gắn gate vào **GitHub Actions** để PR có bundle lỗi bị chặn merge.
5. Xử lý một **hotfix có lỗi** của đồng nghiệp: chặn, tìm nguyên nhân bằng trace, override khẩn cấp, rồi **rollback**.

Mọi lần chạy đều gửi **trace lên Langfuse** theo OTel GenAI. Mỗi trace mang version của bundle, nên lọc được regression theo đúng bundle.

## Lab này khác cookbook ở đâu

- **Mỗi học viên một bộ dữ liệu và một lỗi riêng**, chọn theo MSSV. Số liệu, trace và lỗi của bạn khác bạn bên cạnh.
- **Model là mock LLM deterministic**: không tốn tiền, không cần key LLM, và coach chạy lại được để đối chiếu số liệu bạn nộp. Report bị sửa tay sẽ bị phát hiện.
- **Code bạn viết được chấm bằng test ẩn**, gồm các trường hợp biên mà slide nhấn mạnh: thiếu bằng chứng không được PASS, tụt vài điểm nhưng vẫn trên ngưỡng vẫn phải FAIL, override phải có lý do và ticket.
- Được dùng AI (xem [RULES.md](RULES.md)), nhưng báo cáo phải giải thích bằng **số liệu và trace của chính bạn**.

## Mục tiêu học tập

Sau lab, bạn có thể:

1. Giải thích vì sao release unit là **config bundle có digest**, và vì sao version bất biến còn nhãn `production` thì di động.
2. Thiết kế và cài **eval gate so với baseline**, phân biệt FAIL với INCONCLUSIVE.
3. Vận hành quy trình **promote / block / pause / override / rollback** có audit trail.
4. Đọc **trace Langfuse** để tìm nguyên nhân regression và nối nó về đúng bundle.
5. (Bonus) Cài **canary giữ nguyên bundle theo session** và đo **drift** đầu vào.

## Thông tin chung

| Mục | Nội dung |
|---|---|
| Hình thức | Cá nhân |
| Thời lượng gợi ý | Khoảng 4 giờ (CP0–CP1: 45 phút, CP2–CP3: 75 phút, CP4: 45 phút, CP5: 45 phút, báo cáo: 30 phút) |
| Cần có | Python 3.10+ (khuyến nghị 3.11), tài khoản GitHub, tài khoản [Langfuse Cloud](https://cloud.langfuse.com) (free), [Gemini API key](https://aistudio.google.com/app/apikey) (free, chỉ cho CP1) |
| Không cần | Key OpenAI hay bất kỳ LLM trả phí nào |
| Hạn nộp | 23:59 GMT+7 ngày học Day26; thông báo gia hạn của coach trên LMS được ưu tiên |

## Thứ tự đọc

1. [RULES.md](RULES.md): quy định, dùng AI, file nào không được sửa.
2. [CHECKPOINTS.md](CHECKPOINTS.md): các bước phải làm và cách tự kiểm tra.
3. [src/README.md](src/README.md): các lệnh CLI và file bạn được sửa.
4. [RUBRIC.md](RUBRIC.md): cách chấm.
5. [SUBMISSION.md](SUBMISSION.md): tên repo, deadline, checklist nộp.

## Lab gắn với phần nào của bài giảng

| Phần bài giảng | Checkpoint | Bạn chứng minh điều gì |
|---|---|---|
| §4 OTel GenAI & Langfuse traces | CP1, CP2 | Trace agent/tool/LLM; mọi trace mang version bundle |
| §2 Registry & config bundle | CP2 | Digest đổi khi đổi bất kỳ trường pinned nào; version bất biến, nhãn di động |
| §3 Eval-gated CI/CD | CP3, CP4 | Gate so với baseline; INCONCLUSIVE không phải PASS; PR bị chặn trên GitHub Actions |
| §3 Promotion policy, override, audit | CP4, CP5 | Promote/block/pause/override có lý do, ticket và audit trail |
| §3 Rollback | CP5 | Rollback bằng dời nhãn, không deploy lại |
| §3 Canary sticky theo session | Bonus B1 | Tăng tỉ lệ canary không đổi bundle của ticket đang mở |
| §5 Drift | Bonus B2 | PSI giữa dữ liệu thường và mùa cao điểm |

## Cấu trúc repo

```text
.
├── README.md · RULES.md · CHECKPOINTS.md · RUBRIC.md · SUBMISSION.md
├── student.yaml                 # CP0: điền MSSV
├── .env.example                 # mẫu biến môi trường (Langfuse, Gemini)
├── .gitignore
├── requirements.txt
├── .github/workflows/eval-gate.yml   # CI: chạy test + eval gate cho mọi PR đổi bundle
├── data/                        # ticket LogiX-VN (KHÔNG sửa)
├── release/
│   ├── policy.yaml              # policy của gate (KHÔNG sửa)
│   ├── bundles/v1.yaml          # bundle production ban đầu (KHÔNG sửa)
│   ├── registry.json            # sinh ra khi chạy `init` — commit lại
│   └── audit_log.jsonl          # sinh ra khi release — commit lại
├── src/
│   ├── run.py                   # CLI
│   ├── part1_adk_tracing.py     # CP1 (TODO 2–7)
│   └── lab/                     # bundle.py, gate.py, release.py (TODO), canary.py, drift.py (bonus)
├── tests/                       # test công khai: `pytest -q`
├── report/individual/MSSV_HoTen.md   # mẫu báo cáo — đổi tên trước khi nộp
└── submission/
    ├── reports/                 # report JSON do CLI sinh ra — commit lại
    └── evidence/                # ảnh chụp Langfuse, GitHub Actions
```

## Cài đặt nhanh

**Windows PowerShell**

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

**macOS / Linux**

```bash
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Điền key vào `.env` và MSSV vào `student.yaml`, rồi làm theo [CHECKPOINTS.md](CHECKPOINTS.md) từ CP0.

## Báo cáo

Đổi tên `report/individual/MSSV_HoTen.md` thành MSSV và họ tên không dấu của bạn, ví dụ `report/individual/20241234_NguyenVanAn.md`, rồi điền theo hướng dẫn trong file.
