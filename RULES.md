# Quy định làm bài · Day26 — Release gate cho LogiX-VN

## Hình thức

- **Bài cá nhân.** Mỗi học viên tạo repo riêng từ repo đề bài, tự chạy lab và nộp bằng repo cá nhân.
- Không nộp chung repo nhóm; không cần `TEAM.md`.
- Được trao đổi cách cài đặt và debug. Code, `v2.yaml`, trace và phần giải thích phải là của chính bạn.

## Sử dụng AI

- **Được dùng** trợ lý AI (ChatGPT, Gemini, Claude, Copilot…) để tra cứu, giải thích lỗi và gợi ý code.
- Bạn chịu trách nhiệm với mọi dòng code nộp lên. Coach có thể hỏi trực tiếp: không giải thích được thì phần đó không được tính điểm.
- AI không có dữ liệu, trace và lỗi riêng của bạn. Mọi câu "Cần hiểu" và báo cáo sự cố phải dẫn số liệu, trace id, version của chính bạn. Câu trả lời chung chung, không dẫn bằng chứng, không được điểm.
- Ghi ngắn trong mục "Tài liệu tham khảo" của báo cáo: công cụ AI nào, dùng cho phần nào.

## Liêm chính và số liệu

- Mock LLM là deterministic: coach chạy lại mọi report của bạn bằng MSSV của bạn. **Không sửa tay** file trong `submission/reports/`, `release/registry.json`, `release/audit_log.jsonl`. Muốn làm lại thì chạy lại lệnh.
- Không dùng MSSV của người khác trong `student.yaml`, và không đổi MSSV giữa chừng.
- Không sao chép trace, ảnh chụp, `v2.yaml` hay báo cáo của người khác; không nhận bài làm thay.
- Ghi nguồn khi dùng code, dữ liệu hoặc tài liệu bên ngoài.

## File được sửa và không được sửa

- **Được sửa:**
  - `src/part1_adk_tracing.py`, `src/lab/bundle.py`, `src/lab/gate.py`, hàm `decide_and_record` trong `src/lab/release.py`
  - `src/lab/canary.py`, `src/lab/drift.py` (bonus)
  - `student.yaml`, bundle mới trong `release/bundles/` và `scratch/`
  - test của riêng bạn trong `tests/` (file mới)
- **Không được sửa:** mọi file khác, đặc biệt `src/lab/mock_llm.py`, `evaluate.py`, `data/`, `release/policy.yaml`, `release/bundles/v1.yaml`, `tests/test_public.py`, `tests/conftest.py`. Coach so hash với đề gốc.
- Không sửa một bundle đã được đăng ký trong registry. Cần thay đổi thì tạo bundle mới.

## Secret, API key và dữ liệu

- Không commit API key, password, file `.env` hay ảnh chụp lộ key. `.gitignore` đã chặn `.env`; vẫn phải tự kiểm tra trước khi push.
- Lỡ commit key: thu hồi (revoke) key ngay trên Langfuse/Google, tạo key mới, rồi báo coach. Xóa commit không đủ vì key vẫn còn trong lịch sử Git.
- Dữ liệu ticket trong lab là giả lập. Không đưa dữ liệu thật hoặc thông tin cá nhân (PII) vào bundle, trace hay báo cáo.

## Nộp muộn và sửa bài

- Hạn nộp: 23:59 GMT+7 ngày học Day26 theo lịch lớp/LMS. Coach có thể gia hạn tối đa 48 giờ; thông báo trên LMS được ưu tiên.
- Nộp muộn bị trừ điểm theo quy định chung của lớp do coach công bố.
- Bài được chấm theo commit cuối cùng trước deadline.

## Lỗi kỹ thuật

- CP2–CP5 và bonus chạy **offline** được (thêm `--no-trace`), không phụ thuộc quota LLM.
- Gemini báo `429`/`503` ở CP1, hoặc Langfuse không truy cập được: ghi trong báo cáo lỗi gặp phải, thời điểm, log (đã che key) và những gì đã thử. Coach xem xét riêng phần bị chặn có bằng chứng.
