# BUILD_PLAN – Hệ thống Phát hiện DDoS Thích ứng dựa trên FLAD (Federated Learning)

**Mục tiêu:** Xây dựng và đánh giá hệ thống phát hiện tấn công DDoS phân tán áp dụng thuật toán **FLAD (Adaptive Federated Learning)** trên kiến trúc trích xuất luồng mạng **LUCID**, chứng minh hiệu quả vượt trội so với **FedAvg** trong môi trường dữ liệu lệch phân phối (**Non-IID**) và đề xuất cơ chế **Robust-FLAD** chống đầu độc mô hình.  
**Thời gian thực hiện:** 30/11/2026 – 24/12/2026 (Hoàn tất trước 25/12/2026)  
**Nhân sự (3 thành viên):**
* **Đỗ Tiến Dương – 24520357 (M1 – Nhóm trưởng, Core FLAD & Integration):** Phụ trách thuật toán thích ứng FLAD (Server/Client), triển khai phân tán Docker/Mitigation và tổng hợp báo cáo.
* **Nguyễn Lâm Minh Khoa – 24520830 (M2 – Data, Demo & Evaluation Lead):** Phụ trách tiền xử lý dữ liệu CIC-DDoS2019 (LUCID), chia kịch bản Non-IID, Dashboard Streamlit và xuất biểu đồ đánh giá.
* **Huỳnh Anh Khôi – 23520764 (M3 – Models, Baselines & Research Gap Lead):** Phụ trách kiến trúc mạng nơ-ron (MLP/1D-CNN), chạy Baselines (Centralized, FedAvg) và phát triển cải tiến Robust-FLAD.

> **Quy ước trạng thái:** `⬜` chưa bắt đầu · `🟨` đang làm · `✅` hoàn thành · `⛔` bị chặn  
> **Cập nhật:** Tick checkbox `[x]` trong từng stage, sau đó cập nhật bảng Tổng quan tiến độ và Changelog ở cuối file.

---

## Tổng quan tiến độ

| Stage | Tên Stage | Ưu tiên | Owner | Deadline | Trạng thái | % |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: |
| **S0** | Repo & Data/Model Integration Contract | Core | Cả nhóm (Lead: Dương) | 02/12/2026 | ✅ | 100 |
| **S1** | Data Pipeline & Non-IID Partitioning (CIC-DDoS2019) | Core | Minh Khoa | 16/12/2026 | 🟨 | 25 |
| **S2** | Neural Network Models & Baselines (Centralized, FedAvg) | Core | Anh Khôi | 16/12/2026 | 🟨 | 70 |
| **S3** | Core FLAD Engine & Robust-FLAD (Research Gap) | Core / 10đ | Dương + Anh Khôi | 19/12/2026 | 🟨 | 60 |
| **S4** | Distributed Deployment & Real-time Inference | Core / 6.5đ | Dương + Minh Khoa | 21/12/2026 | ⬜ | 0 |
| **S5** | Automated Mitigation & Demo Dashboard | Sau-S4 | Minh Khoa + Dương | 22/12/2026 | ⬜ | 0 |
| **S6** | Benchmarking & Non-IID / Poisoning Evaluation | Core | Cả nhóm | 23/12/2026 | 🟨 | 20 |
| **S7** | Báo cáo, Slide Final, Video Backup & Đóng gói Repo | Final | Cả nhóm | 24/12/2026 | ⬜ | 0 |

---

## S0 – Repo & Data/Model Integration Contract (Hạn: 02/12/2026) — ✅ HOÀN THÀNH
- [x] Khởi tạo monorepo GitHub `NT140.R12_flad-ddos-detection`, cấu hình `.gitignore`.
- [x] Viết `docs/integration-contract.md` khóa chuẩn Tensor `(N, 10, 11)` (`float32`), nhãn `0/1` và schema log JSON.
- [x] Chốt tech stack trong `requirements.txt` và thiết lập môi trường ảo `venv` Python 3.11.
- [x] Tạo cấu trúc thư mục: `preprocessing/`, `models/`, `baselines/`, `flad/`, `deploy/`, `evaluation/`.
- [x] Viết `scripts/gen_dummy_data.py` sinh dữ liệu Non-IID giả lập có nhiễu chồng lấn phục vụ test pipeline.

---

## S1 – Data Pipeline & Non-IID Partitioning (Hạn: 16/12/2026)
**Mục tiêu:** Tiền xử lý bộ dữ liệu thật **CIC-DDoS2019** theo chuẩn LUCID và chia thành các kịch bản Non-IID sạch.
- [ ] Tải subset đại diện bộ **CIC-DDoS2019** (6 lớp tấn công: `SYN`, `UDP`, `DNS`, `LDAP`, `NTP`, `WebDDoS/HTTP` + `Benign`).
- [ ] Viết `preprocessing/pcap_to_flow.py` (LUCID Parser) trích xuất 11 đặc trưng Header, cửa sổ 10s, tối đa 10 gói/flow thành Tensor `(N, 10, 11)`.
- [ ] Viết `preprocessing/partition_data.py` chia dữ liệu cho $K = 6$ Clients theo 3 kịch bản:
  - **Extreme Non-IID:** Mỗi Client chỉ có `Benign` + **1 loại tấn công độc nhất**.
  - **Moderate Non-IID:** Mỗi Client có `Benign` + 2–3 loại tấn công.
  - **IID:** Chia đều tất cả loại tấn công cho 6 Clients.
- [ ] Tách chặt `Train (70%)`, `Local Val (15%)` và `Global Test Set (15%)` cân bằng; fit `MinMaxScaler` duy nhất trên `Train`.
- [ ] Xuất thống kê phân phối mẫu ra `docs/dataset-stats.md`.

---

## S2 – Neural Network Models & Baselines (Hạn: 16/12/2026)
**Mục tiêu:** Hoàn thiện mô hình phân loại và 2 đường cơ sở đối chứng trên dữ liệu thật CIC-DDoS2019.
- [x] Cài đặt `build_cnn` (1D-CNN) và `build_mlp` trong `models/detector.py`.
- [x] Cài đặt `baselines/fedavg.py` và chạy thử nghiệm đối chứng trên `dummy_data`.
- [ ] Viết `baselines/centralized.py` (gom toàn bộ tập Train về 1 chỗ làm mốc trần lý tưởng).
- [ ] Chạy lại `Centralized` và `FedAvg` trên dữ liệu thật CIC-DDoS2019 từ S1, xuất log JSON vào `results/`.

---

## S3 – Core FLAD Engine & Robust-FLAD Research Gap (Hạn: 19/12/2026)
**Mục tiêu:** Hoàn thiện lõi FLAD gốc và cài đặt đóng góp cải tiến giải quyết **Research Gap** (mốc 8đ – 10đ).
- [x] Cài đặt `flad/client.py` và `flad/server.py` (chấm điểm `val_f1` cục bộ, lọc Client yếu `val_f1 <= mean`, cấp epoch động).
- [ ] Chạy FLAD gốc trên dữ liệu thật CIC-DDoS2019 từ S1, lưu lịch sử chọn Client.
- [ ] **Đóng góp & Research Gap (`flad/robust_server.py`):**
  - Dựng kịch bản tấn công **Validation-Spoofing Model Poisoning**: giả lập 1 Client độc hại cố tình báo giả `val_f1 = 0.01` để chiếm quyền huấn luyện và đảo nhãn gây sập mô hình.
  - Cài đặt bộ lọc **Cosine Similarity + Coordinate-wise Median Aggregation** trên Server để phát hiện và loại bỏ bản cập nhật trọng số độc hại.
  - Xuất log so sánh `FLAD gốc` vs `Robust-FLAD` khi bị tấn công đầu độc.

---

## S4 – Distributed Deployment & Real-time Inference (Hạn: 21/12/2026)
**Mục tiêu:** Triển khai hệ thống phân tán qua mạng nội bộ và bắt gói tin thời gian thực.
- [ ] Dựng topology bằng **Docker Compose** (hoặc các VM nhẹ): `1 FL-Server`, `3 FL-Clients` (`Client-A`, `Client-B`, `Client-C`), `1 Attacker-Node`.
- [ ] Kết nối Server–Client qua giao thức mạng thực tế (Socket/gRPC hoặc Flower `flwr`).
- [ ] Viết `deploy/live_sniffer.py` dùng `tshark`/`pyshark` bắt gói tin real-time, gom luồng 10s và dự đoán bằng mô hình FLAD.
- [ ] Chạy kịch bản tấn công chéo: `Attacker` bắn SYN Flood vào `Client-A` $\rightarrow$ `Client-A` cập nhật lên Server $\rightarrow$ Server đẩy Global Model xuống `Client-B` $\rightarrow$ `Client-B` phát hiện ngay khi bị tấn công.

---

## S5 – Automated Mitigation & Demo Dashboard (Hạn: 22/12/2026)
**Mục tiêu:** Tự động ngăn chặn IP tấn công và trực quan hóa trên Web Dashboard.
- [ ] Viết `deploy/mitigator.py`: khi xác suất DDoS `> 0.85`, tự động thêm rule `iptables`/`nftables` chặn IP nguồn trong `300s` (có `Allowlist` bảo vệ IP Server/Gateway).
- [ ] Xây dựng Dashboard bằng **Streamlit** (`deploy/dashboard.py`): hiển thị biểu đồ F1 theo Round, trạng thái chọn Client của FLAD, cảnh báo real-time và danh sách IP bị chặn.

---

## S6 – Benchmarking & Evaluation (Hạn: 23/12/2026)
**Mục tiêu:** Tổng hợp bộ số liệu thực nghiệm đầy đủ và xuất biểu đồ khoa học.
- [x] Viết `evaluation/plot_midterm.py` xuất 2 biểu đồ báo cáo giữa kỳ.
- [ ] Chạy benchmark đa kịch bản (`IID`, `Moderate Non-IID`, `Extreme Non-IID`) trên dữ liệu CIC-DDoS2019.
- [ ] Viết `evaluation/plot_final.py` xuất bộ 5 biểu đồ cuối kỳ vào `evaluation/figures/`:
  1. `fig1_f1_convergence.png`: Tốc độ hội tụ F1-Score (`Centralized` vs `FLAD` vs `FedAvg`).
  2. `fig2_comm_overhead.png`: Tổng băng thông truyền tải (MB).
  3. `fig3_adaptive_heatmap.png`: Lịch sử chọn Client & cấp phát Epoch của FLAD.
  4. `fig4_per_attack_f1.png`: F1-Score chi tiết trên 6 loại tấn công DDoS.
  5. `fig5_robust_flad_poisoning.png`: Hiệu năng `FLAD gốc` vs `Robust-FLAD` dưới tấn công Model Poisoning (chứng minh giải quyết Research Gap).

---

## S7 – Báo cáo, Slide Final, Video Backup & Đóng gói Repo (Hạn: 24/12/2026)
- [ ] Hoàn thiện báo cáo cuối kỳ (Word/PDF) đầy đủ 4 chương: Đặt vấn đề & Lý thuyết FLAD/LUCID $\rightarrow$ Kiến trúc hệ thống & Cải tiến Robust-FLAD $\rightarrow$ Thực nghiệm & Đánh giá $\rightarrow$ Kết luận & Hướng phát triển.
- [ ] Hoàn thiện Slide bảo vệ cuối kỳ (15–18 slides, tông trắng xám tối giản đồng bộ).
- [ ] **Quay sẵn 1 video Demo end-to-end** (từ lúc train FLAD, tấn công `hping3`, tự động chặn IP đến Dashboard) để dự phòng sự cố lúc bảo vệ.
- [ ] Làm sạch repo GitHub và gắn tag `v1.0-final` trước 23:59 ngày **24/12/2026**.

---

## Changelog Tiến Độ

| Ngày | Stage | Người thực hiện | Ghi chú |
| :---: | :---: | :---: | :--- |
| 30/11/2026 | S0 | Dương | Khởi tạo `BUILD_PLAN.md` và cấu trúc phân chia công việc cho nhóm 3 người. |
| 02/12/2026 | S0, S2, S3 | Dương | Hoàn thành `integration-contract.md`, `gen_dummy_data.py`, `detector.py`, `fedavg.py`, `flad/server.py` và biểu đồ giữa kỳ. |
| 14/12/2026 | All | Dương | Cập nhật lộ trình cuối kỳ (14/12 – 24/12/2026), bổ sung hạng mục Robust-FLAD giải quyết Research Gap (mốc 8đ–10đ). |