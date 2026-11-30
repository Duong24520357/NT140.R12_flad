# MIDTERM_PLAN – Kế Hoạch Báo Cáo Tiến Độ Giữa Kỳ (Sprint 4 Ngày)

**Mục tiêu:** Hoàn thiện nền tảng dữ liệu Non-IID, chạy thành công bản thử nghiệm (MVP) so sánh bước đầu giữa **FedAvg** và **FLAD**, hoàn thiện Slide báo cáo tiến độ giữa kỳ và Demo trực tiếp luồng dữ liệu.  
**Thời gian thực hiện:** 01/12/2026 – 04/12/2026 (4 ngày)  
**Deliverable cuối kỳ Sprint:**
1. GitHub Repo có lịch sử commit/PR rõ ràng của cả 3 thành viên (hoàn thành Stage S0, S1 và 50% S2/S3).
2. Bộ dữ liệu mẫu đã tiền xử lý theo chuẩn LUCID `(N, 10, 11)` và chia kịch bản Non-IID.
3. Demo chạy thực tế trên Terminal: huấn luyện 5–10 rounds đầu tiên của `FedAvg` vs `FLAD` trên dữ liệu thật (hoặc tập con).
4. Slide báo cáo tiến độ giữa kỳ.

---

## Bảng Phân Công & Tiến Độ 4 Ngày

| Ngày | Mốc chính | M1 (Nhóm trưởng – Core FLAD) | M2 (Data & LUCID) | M3 (Models & Baselines) | Trạng thái |
| :--- | :--- | :--- | :--- | :--- | :---: |
| **Ngày 1**<br>(01/12) | Khóa Contract & Dữ liệu mẫu | Viết `integration-contract.md` + sinh `dummy_data.h5` | Tải tập con CIC-DDoS2019 (3–4 loại tấn công) + cài LUCID | Viết kiến trúc mạng **1D-CNN / MLP** (`models/detector.py`) | ⬜ |
| **Ngày 2**<br>(02/12) | Dữ liệu Non-IID & Code lõi | Code xong vòng lặp chọn Client thích ứng của **FLAD** | Chạy LUCID xuất file `.h5` + chia dữ liệu **Non-IID** cho 4–6 Clients | Code xong **Centralized** & **FedAvg** chạy trên `dummy_data.h5` | ⬜ |
| **Ngày 3**<br>(03/12) | Chạy thực nghiệm MVP & Gom số liệu | Chạy **FLAD** trên dữ liệu thật (10 rounds) + xuất log `metrics.json` | Vẽ 2 biểu đồ sơ bộ (Phân phối dữ liệu Non-IID + F1-Score 10 rounds) | Chạy **FedAvg** trên dữ liệu thật (10 rounds) + xuất log | ⬜ |
| **Ngày 4**<br>(04/12) | Làm Slide & Tổng duyệt Demo | Làm Slide phần Tổng quan, Kiến trúc FLAD & Tổng duyệt Demo | Làm Slide phần Tiền xử lý LUCID, Kịch bản Non-IID & Biểu đồ | Làm Slide phần Mô hình & Kết quả Baseline; quay video dự phòng | ⬜ |

---

## Chi Tiết Công Việc Từng Ngày

### Ngày 1 (01/12/2026) – Khóa Chuẩn Giao Tiếp & Khung Code
* **M1 (Nhóm trưởng):**
  - [ ] Hoàn thiện `docs/integration-contract.md` (chốt input shape `(N, 10, 11)`, nhãn `0/1`, format `metrics.json`).
  - [ ] Viết và đẩy script `scripts/gen_dummy_data.py` lên `main` để M3 có dữ liệu test ngay trong ngày.
  - [ ] Mời M2, M3 vào repo, kiểm tra 100% thành viên đã clone repo và tạo nhánh riêng (`feat/m2-data`, `feat/m3-model`).
* **M2 (Data):**
  - [ ] Tải 3–4 file đặc trưng của **CIC-DDoS2019** (ví dụ: `Syn`, `UDP`, `DNS`, `Benign`) — *lưu ý: chỉ lấy tập con vừa đủ (~100k–200k flows) để kịp tiến độ giữa kỳ*.
  - [ ] Cài đặt thành công môi trường chạy parser của LUCID.
* **M3 (Model & Baseline):**
  - [ ] Cài đặt kiến trúc mạng nơ-ron **1D-CNN** và **MLP** trong `models/detector.py`.
  - [ ] Test huấn luyện thành công trên `dummy_data.h5` của M1.

### Ngày 2 (02/12/2026) – Xử Lý Dữ Liệu Thật & Hoàn Thiện Thuật Toán
* **M1 (Nhóm trưởng):**
  - [ ] Cài đặt hoàn chỉnh thuật toán chọn Client động và cấp phát epoch của **FLAD** (`flad/server.py`, `flad/client.py`).
  - [ ] Test chạy thử FLAD trên `dummy_data.h5` để đảm bảo không lỗi logic/shape.
* **M2 (Data):**
  - [ ] Xuất dữ liệu CIC-DDoS2019 đã qua LUCID thành tensor `(N, 10, 11)`.
  - [ ] Chia dữ liệu cho $K = 4$ (hoặc $6$) Clients theo kịch bản **Non-IID** (mỗi Client giữ `Benign` + 1 loại tấn công riêng biệt) và chia rõ `Train / Local Val / Global Test`.
  - [ ] Gửi link Google Drive chứa bộ dữ liệu `.h5` đã xử lý cho M1 và M3.
* **M3 (Model & Baseline):**
  - [ ] Hoàn thiện script chạy **Centralized Baseline** và **Standard FedAvg** (`baselines/fedavg.py`).

### Ngày 3 (03/12/2026) – Chạy Thực Nghiệm Sơ Bộ & Xuất Biểu Đồ
* **M1 (Nhóm trưởng):**
  - [ ] Chạy huấn luyện **FLAD** trên bộ dữ liệu Non-IID thật của M2 (chạy 10–15 communication rounds).
  - [ ] Lưu lại trọng số mô hình và log lịch sử chọn Client qua từng round.
* **M3 (Model & Baseline):**
  - [ ] Chạy **Centralized** và **FedAvg** trên cùng bộ dữ liệu Non-IID của M2 (10–15 rounds) để đối chiếu công bằng.
* **M2 (Data & Evaluation):**
  - [ ] Viết script vẽ **2 biểu đồ cốt lõi** đưa vào slide giữa kỳ:
    1. Biểu đồ cột thể hiện sự mất cân bằng dữ liệu (Non-IID) giữa các Client.
    2. Biểu đồ đường so sánh tốc độ tăng `F1-Score` qua 10 rounds đầu tiên giữa `FLAD` và `FedAvg`.

### Ngày 4 (04/12/2026) – Hoàn Thiện Slide & Tập Duyệt Báo Cáo
* **Cả nhóm cùng hoàn thiện bộ Slide (10–12 slides):**
  - **Slide 1–2 (M1):** Giới thiệu đề tài, bài toán DDoS trong mạng phân tán & hạn chế của FedAvg với dữ liệu Non-IID.
  - **Slide 3–4 (M1):** Kiến trúc tổng thể hệ thống FLAD & Cơ chế chấm điểm Validation / chọn Client thích ứng.
  - **Slide 5–6 (M2):** Quy trình trích xuất đặc trưng luồng mạng LUCID `(N, 10, 11)` & Thống kê kịch bản dữ liệu Non-IID đã chia.
  - **Slide 7–8 (M3):** Kiến trúc mô hình phân loại (1D-CNN/MLP) & Kết quả thực nghiệm bước đầu (`FLAD` vs `FedAvg` vs `Centralized`).
  - **Slide 9–10 (M1):** Tiến độ hiện tại đối chiếu với `BUILD_PLAN` (kèm ảnh chụp GitHub PR/Commits) & Kế hoạch triển khai giai đoạn cuối (Docker phân tán, Mitigation, Evasion test) đến 20/12.
* **Tổng duyệt (30 phút tối Ngày 4):**
  - [ ] Chạy thử kịch bản Demo trực tiếp (1 lệnh chạy script FLAD in log từng round trên Terminal).
  - [ ] Quay sẵn 1 clip ngắn 1 phút cảnh chạy Demo phòng trường hợp lỗi kỹ thuật lúc trình bày.

---

## Tiêu Chí Đạt Yêu Cầu Giữa Kỳ (Midterm DoD)
- [ ] Có minh chứng làm việc nhóm trên GitHub (ít nhất 2 PR từ M2 và M3 đã được M1 review và merge vào `main`).
- [ ] Giải thích rõ ràng được tại sao dùng input shape `(N, 10, 11)` và tại sao FLAD chọn Client có `val_f1` thấp để train tiếp.
- [ ] Trình chiếu được biểu đồ so sánh thực tế trên dữ liệu CIC-DDoS2019 (chưa cần tối ưu đạt 99.9%, chỉ cần thấy rõ đường cong hội tụ của FLAD vượt lên trên FedAvg).