# BUILD_PLAN – Hệ thống Phát hiện DDoS Thích ứng dựa trên FLAD (Federated Learning)

**Mục tiêu:** Xây dựng và đánh giá hệ thống phát hiện tấn công DDoS phân tán áp dụng thuật toán **FLAD (Adaptive Federated Learning)** trên kiến trúc trích xuất luồng mạng **LUCID**, chứng minh hiệu quả vượt trội so với **FedAvg** trong môi trường dữ liệu lệch phân phối (**Non-IID**).  
**Thời gian thực hiện:** 30/11/2026 – 20/12/2026 (3 tuần)  
**Nhân sự (3 thành viên):**
* **M1 (Nhóm trưởng – Core FLAD & Integration):** Phụ trách thuật toán thích ứng FLAD (Server/Client), ghép nối hệ thống và báo cáo tổng hợp.
* **M2 (Data & Evaluation Lead):** Phụ trách tiền xử lý dữ liệu CIC-DDoS2019 (LUCID), chia kịch bản Non-IID và xuất biểu đồ đánh giá.
* **M3 (Models, Baselines & Demo Lead):** Phụ trách kiến trúc mạng nơ-ron (MLP/1D-CNN), chạy Baselines (Centralized, FedAvg) và dựng kịch bản Demo thực tế.

> **Quy ước trạng thái:** `⬜` chưa bắt đầu · `🟨` đang làm · `✅` hoàn thành · `⛔` bị chặn  
> **Ưu tiên:** `Core` = bắt buộc hoàn thành để bảo vệ · `Sau-S4` = làm khi thuật toán FLAD ổn định · `Mở rộng` = làm cuối nếu còn thời gian  
> **Cập nhật:** Tick checkbox `[x]` trong từng stage, sau đó cập nhật bảng Tổng quan tiến độ và Changelog ở cuối file.

---

## Tổng quan tiến độ

| Stage | Tên Stage | Ưu tiên | Owner | Deadline | Trạng thái | % |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: |
| **S0** | Repo & Data/Model Integration Contract | Core | Cả nhóm (Lead: M1) | 02/12/2026 | ⬜ | 0 |
| **S1** | Data Pipeline & Non-IID Partitioning (LUCID) | Core | M2 | 05/12/2026 | ⬜ | 0 |
| **S2** | Neural Network Models & Baselines (Centralized, FedAvg) | Core | M3 | 07/12/2026 | ⬜ | 0 |
| **S3** | Core FLAD Engine (Adaptive Selection & Training) | Core | M1 | 09/12/2026 | ⬜ | 0 |
| **S4** | Distributed Deployment & Real-time Inference | Core | M3 + M1 | 13/12/2026 | ⬜ | 0 |
| **S5** | Automated Mitigation & Demo Dashboard | Sau-S4 | M3 | 15/12/2026 | ⬜ | 0 |
| **S6** | Benchmarking & Non-IID Evaluation | Core | M2 + M1 | 17/12/2026 | ⬜ | 0 |
| **S7** | Evasion Test, Báo cáo, Slide & Đóng gói Repo | Mở rộng/Final | Cả nhóm | 20/12/2026 | ⬜ | 0 |

**Phụ thuộc:** `S0 → S1 → S2/S3 → S4 → S6 → S7`. `S5` làm song song khi `S3/S4` ổn định. Nhờ **Integration Contract** ở `S0` và dữ liệu giả lập (`dummy_data`), `S1`, `S2` và `S3` có thể phát triển song song ngay từ ngày đầu.

---

## S0 – Repo & Data/Model Integration Contract (Hạn: 02/12/2026)
**Mục tiêu:** Khóa chặt cấu trúc repo, môi trường chạy và hợp đồng giao tiếp (Tensor shape, format log) để 3 người code song song không xung đột.  
**Phụ thuộc:** Không.

- [ ] Khởi tạo monorepo GitHub, cấu hình `.gitignore` (chặn tuyệt đối `.pcap`, `.h5`, `.npz`, `.csv` nặng, `venv/`, `__pycache__/`).
- [ ] Bật quy tắc nhánh `main` (yêu cầu Pull Request + 1 review chéo trước khi merge); tạo template PR.
- [ ] Viết `docs/integration-contract.md`:
  - Khóa tham số trích xuất LUCID: `time_window = 10s`, `max_packets = 10`, `num_features = 11`.
  - Khóa chuẩn Tensor đầu vào: `(N, 10, 11)` kiểu `float32` (cho 1D-CNN) hoặc `(N, 110)` (cho MLP); nhãn `0` (Benign) / `1` (DDoS).
  - Khóa schema file log huấn luyện (`metrics.json`: `algorithm`, `scenario`, `round`, `client_id`, `val_f1`, `val_loss`, `assigned_epochs`, `comm_bytes`, `test_f1`, `test_fpr`).
- [ ] Chốt tech stack đồng nhất trong `requirements.txt` (Python 3.10+, TensorFlow/Keras, `flwr` hoặc Socket/gRPC, `pyshark`, `tshark`, `scikit-learn`, `h5py`).
- [ ] Tạo thư mục riêng cho từng thành viên/module: `preprocessing/`, `models/`, `baselines/`, `flad/`, `deploy/`, `evaluation/`.
- [ ] M1 viết script `scripts/gen_dummy_data.py` sinh file `dummy_data.h5` (1.000 mẫu ngẫu nhiên đúng chuẩn Contract) để M2/M3 test code ngay.
- [ ] Thay M1–M3 bằng tên thật trong `BUILD_PLAN.md`; mỗi thành viên merge 1 PR khởi tạo đầu tiên để kiểm chứng quy trình Git.

**DoD:** Cả nhóm clone repo, chạy được môi trường mẫu với `dummy_data.h5`, merge xong PR đầu tiên.  
**Deliverable:** `README.md`, `BUILD_PLAN.md`, `docs/integration-contract.md`, `requirements.txt`, `scripts/gen_dummy_data.py`.

---

## S1 – Data Pipeline & Non-IID Partitioning (Hạn: 05/12/2026)
**Mục tiêu:** Tiền xử lý bộ dữ liệu CIC-DDoS2019 theo chuẩn LUCID và chia dữ liệu thành các kịch bản Non-IID sạch, không rò rỉ dữ liệu.  
**Phụ thuộc:** S0.

- [ ] Tải bộ dữ liệu **CIC-DDoS2019** (chọn lọc 6 loại tấn công tiêu biểu: `SYN`, `UDP`, `DNS`, `LDAP`, `NTP`, `WebDDoS/HTTP`).
- [ ] Xây dựng/tích hợp **LUCID Parser** (`preprocessing/pcap_to_flow.py`) chuyển lưu lượng thành flow tensor `(N, 10, 11)` và lưu thành các file `.h5` theo từng lớp tấn công.
- [ ] Viết script chia dữ liệu `preprocessing/partition_data.py` cho $K = 6$ Clients theo 3 kịch bản:
  - **Extreme Non-IID (Trọng tâm):** Mỗi Client chỉ có dữ liệu `Benign` + **đúng 1 loại tấn công độc nhất**.
  - **Moderate Non-IID:** Mỗi Client có `Benign` + 2–3 loại tấn công.
  - **IID (Đối chứng):** Chia đều tất cả loại tấn công cho 6 Clients.
- [ ] Tách chặt 3 tập cho mỗi Client: `Train (70%)`, `Local Validation (15% - dùng cho FLAD chấm điểm)`, và 1 tập `Global Test Set (15%)` cân bằng mọi loại tấn công dùng chung để đánh giá.
- [ ] Chuẩn hóa dữ liệu (`MinMaxScaler` fit duy nhất trên tập `Train` để tránh data leakage).
- [ ] Xuất báo cáo thống kê phân phối mẫu của từng Client ra `docs/dataset-stats.md`.

**DoD:** Chạy script tự động sinh ra đủ 3 bộ dữ liệu `.h5` cho 6 Clients; kiểm tra xác nhận không trùng lặp mẫu giữa Train/Val/Test.  
**Deliverable:** `preprocessing/**`, `docs/dataset-stats.md`.

---

## S2 – Neural Network Models & Baselines (Hạn: 07/12/2026)
**Mục tiêu:** Xây dựng kiến trúc mô hình phân loại và hoàn thành 2 đường cơ sở (Centralized và FedAvg) để làm chuẩn so sánh.  
**Phụ thuộc:** S0 (dev trên `dummy_data`, chạy thật ngay khi có S1).

- [ ] Cài đặt kiến trúc mô hình trong `models/detector.py` theo chuẩn bài báo gốc:
  - **1D-CNN (LUCID architecture):** Conv1D + GlobalMaxPooling + Dense + Sigmoid.
  - **MLP (Lightweight baseline):** 2 Hidden Layers × 32 neurons (ReLU) + Sigmoid.
- [ ] Viết script huấn luyện **Centralized Baseline** (`baselines/centralized.py`): gom toàn bộ tập Train của 6 Clients về 1 chỗ để train (mốc trần lý tưởng).
- [ ] Viết script thuật toán **Standard FedAvg** (`baselines/fedavg.py`): mỗi round chọn ngẫu nhiên/toàn bộ Clients, huấn luyện cố định $E$ epochs, tổng hợp trọng số theo tỷ lệ số mẫu.
- [ ] Chạy thử nghiệm FedAvg trên dữ liệu **Extreme Non-IID** từ S1, ghi nhận hiện tượng hội tụ chậm hoặc bỏ sót tấn công hiếm.
- [ ] Xuất toàn bộ kết quả ra chuẩn `metrics.json` đã ký ở S0.

**DoD:** Có file trọng số `.h5` và log `metrics.json` hoàn chỉnh của Centralized và FedAvg trên cả 3 kịch bản dữ liệu.  
**Deliverable:** `models/**`, `baselines/**`.

---

## S3 – Core FLAD Engine (Hạn: 09/12/2026)
**Mục tiêu:** Hiện thực hóa trọn vẹn cơ chế thích ứng lõi của thuật toán FLAD (Doriguzzi-Corin & Siracusa, 2024).  
**Phụ thuộc:** S0, S1.

- [ ] Cài đặt vòng lặp đánh giá cục bộ trên Client (`flad/client.py`):
  - Nhận trọng số toàn cục $W_t$ từ Server.
  - Đánh giá $W_t$ trên tập `Local Validation Set` (chỉ inference, không cập nhật trọng số) và gửi `val_f1` / `val_loss` về Server (tuyệt đối không gửi dữ liệu mạng thô).
- [ ] Cài đặt bộ điều phối thích ứng trên Server (`flad/server.py` - Algorithm 1):
  - Tính điểm hiệu năng trung bình của toàn mạng $\bar{s}_t = \frac{1}{K}\sum_{k=1}^K s_t^k$.
  - Lọc chọn tập Client yếu ($s_t^k \le \bar{s}_t$) — những tổ chức đang gặp loại tấn công mà Global Model chưa nhận diện tốt.
  - Cấp phát động số epoch huấn luyện cục bộ ($e_t^k$) và learning rate tỷ lệ nghịch với điểm số $s_t^k$.
  - Chỉ nhận trọng số cập nhật từ các Client được chọn và tính trung bình trọng số tạo $W_{t+1}$.
- [ ] Cài đặt cơ chế dừng sớm (**Adaptive Early Stopping**) khi điểm trung bình toàn cục hội tụ để tiết kiệm băng thông truyền tải.
- [ ] Lưu lại ma trận lịch sử chọn Client theo từng Round (`selection_history.json`) để vẽ biểu đồ Heatmap ở S6.

**DoD:** Mô hình FLAD chạy thông suốt trên dữ liệu Extreme Non-IID, đạt F1-Score cao hơn và số Round ít hơn FedAvg.  
**Deliverable:** `flad/**`.

---

## S4 – Distributed Deployment & Real-time Inference (Hạn: 13/12/2026)
**Mục tiêu:** Đưa hệ thống từ môi trường giả lập lên mô hình Client–Server phân tán qua mạng và bắt gói tin thời gian thực.  
**Phụ thuộc:** S3.

- [ ] Dựng topology mạng thử nghiệm bằng **Docker Compose** (hoặc các VM nhẹ): `1 FL-Server`, `3 FL-Clients` (`Client-A`, `Client-B`, `Client-C`), `1 Attacker-Node`.
- [ ] Bọc giao tiếp Server–Client qua giao thức mạng thực tế (sử dụng **Flower `flwr`** hoặc **gRPC/REST API**).
- [ ] Viết module bắt gói tin thời gian thực (`deploy/live_sniffer.py`) dùng `tshark`/`pyshark` lắng nghe card mạng của từng Client, gom luồng 10s và nạp vào mô hình FLAD để phân loại real-time.
- [ ] Chạy kịch bản tấn công chéo: `Attacker-Node` bắn SYN Flood vào `Client-A` (Client-A train và cập nhật lên Server) $\rightarrow$ Server đẩy Global Model mới xuống `Client-B` $\rightarrow$ `Attacker-Node` bắn SYN Flood vào `Client-B` và kiểm chứng `Client-B` phát hiện ngay lập tức dù chưa từng gặp kiểu tấn công này.
- [ ] Đo độ trễ suy luận (Inference latency/flow) và dung lượng băng thông trao đổi trọng số thực tế.

**DoD:** Hệ thống chạy phân tán qua mạng nội bộ, bắt được gói tin từ `hping3` và chia sẻ tri thức thành công giữa các Client.  
**Deliverable:** `deploy/**` (`docker-compose.yml`, `Dockerfile`, `live_sniffer.py`, `attack_sim.sh`).

---

## S5 – Automated Mitigation & Demo Dashboard (Hạn: 15/12/2026)
**Mục tiêu:** Đóng vòng khép kín IDPS (tự động chặn tấn công) và xây dựng giao diện trực quan phục vụ buổi bảo vệ.  
**Phụ thuộc:** S3, S4.

- [ ] Viết **Mitigation Agent** trên Client (`deploy/mitigator.py`): khi mô hình dự đoán xác suất DDoS vượt ngưỡng (`prob > 0.85`), tự động thêm rule `iptables` / `nftables` chặn IP nguồn trong `300s` (có `Allowlist` cứng bảo vệ IP của FL-Server và Gateway).
- [ ] Xây dựng **Web Dashboard bằng Streamlit** (`deploy/dashboard.py`):
  - Biểu đồ đường cập nhật theo Round: so sánh `F1-Score` và `Loss` của FLAD vs FedAvg.
  - Bảng trạng thái các Client: điểm Validation từng vòng, Client nào đang được chọn để train.
  - Bảng log cảnh báo real-time và danh sách IP đang bị tường lửa chặn tại từng Client.
- [ ] Fallback nếu thiếu thời gian: hiển thị dashboard từ file log chạy sẵn + demo script chặn IP trực tiếp trên terminal.

**DoD:** Bắn DDoS giả lập, hệ thống tự động chặn IP tấn công và hiển thị cảnh báo lên Dashboard.  
**Deliverable:** `deploy/mitigator.py`, `deploy/dashboard.py`.

---

## S6 – Benchmarking & Non-IID Evaluation (Hạn: 17/12/2026)
**Mục tiêu:** Tổng hợp bộ số liệu thực nghiệm đầy đủ, khách quan và xuất toàn bộ biểu đồ chất lượng cao cho báo cáo.  
**Phụ thuộc:** S2, S3, S4.

- [ ] Chạy benchmark lặp lại với tối thiểu **3 random seeds** trên cả 3 kịch bản (`IID`, `Moderate Non-IID`, `Extreme Non-IID`) cho 3 phương pháp (`Centralized`, `FedAvg`, `FLAD`).
- [ ] Viết script tổng hợp bảng số liệu (`evaluation/summarize_results.py`) tính trung bình và độ lệch chuẩn của các chỉ số:
  - **Chất lượng phát hiện:** `Accuracy`, `Precision`, `Recall`, `F1-Score`, `FPR` (False Positive Rate).
  - **Hiệu quả tài nguyên:** Số Round đạt hội tụ, Tổng dung lượng mạng truyền tải (MB), Thời gian huấn luyện (giây), Độ trễ suy luận (ms/flow).
- [ ] Viết script vẽ biểu đồ (`evaluation/plot_figures.py`) xuất ra `evaluation/figures/*.png`:
  - `fig1_f1_convergence.png`: Tốc độ hội tụ F1-Score qua từng Round (`FLAD` vs `FedAvg`).
  - `fig2_comm_overhead.png`: So sánh tổng lượng băng thông tiêu thụ (MB).
  - `fig3_adaptive_heatmap.png`: Bản đồ nhiệt thể hiện tần suất Server chọn các Client yếu qua các Round.
  - `fig4_per_attack_f1.png`: F1-Score chi tiết trên từng loại tấn công (`SYN`, `UDP`, `DNS`, `LDAP`, `NTP`, `WebDDoS`).

**DoD:** Đầy đủ bảng số liệu CSV/Markdown và 4 biểu đồ chuẩn khoa học lưu trong `evaluation/`.  
**Deliverable:** `evaluation/**`.

---

## S7 – Evasion Test, Báo cáo, Slide & Đóng gói Repo (Hạn: 20/12/2026)
**Mục tiêu:** Kiểm thử giới hạn mô hình, hoàn thiện báo cáo, slide thuyết trình và quay video dự phòng.  
**Phụ thuộc:** S6.

- [ ] *(Mở rộng)* Chạy bài test **Adversarial Evasion**: giảm tốc độ gửi gói (Low-rate DDoS) hoặc thêm nhiễu kích thước gói (Packet padding) để đánh giá mức độ suy giảm Recall của mô hình.
- [ ] Viết tài liệu phân tích hạn chế & hướng phát triển (`docs/limitations.md`: chi phí inference validation mỗi round trên toàn bộ Client, rủi ro đầu độc mô hình *Model Poisoning* nếu Client gian lận điểm số).
- [ ] Hoàn thiện báo cáo đồ án (Word/LaTeX) theo phân công:
  - *Chương 1 & 2 (M1):* Đặt vấn đề, lý thuyết Federated Learning, LUCID và thuật toán FLAD.
  - *Chương 3 (M1 + M3):* Kiến trúc hệ thống, thiết kế luồng xử lý và mô hình phân loại.
  - *Chương 4 (M2 + M3):* Thực nghiệm, phân tích biểu đồ so sánh và đánh giá hiệu năng.
- [ ] Thiết kế Slide bảo vệ (15–18 slides, tập trung vào trực quan hóa thuật toán và biểu đồ kết quả).
- [ ] **Quay sẵn 1 video Demo end-to-end** (dự phòng sự cố mạng/máy tính lúc bảo vệ trực tiếp) và chạy thử thuyết trình toàn nhóm.
- [ ] Kiểm tra sạch repo (không còn file rác, credential, file dữ liệu lớn), gắn tag `v1.0-final`.

**DoD:** Repo sạch sẽ, báo cáo và slide hoàn chỉnh, video backup sẵn sàng trước 23:59 ngày 20/12/2026.  
**Deliverable:** Báo cáo PDF, Slide thuyết trình, Video Demo, `docs/limitations.md`, tag `v1.0-final`.

---

## Quản trị Rủi ro

| Rủi ro | Mức độ | Giải pháp giảm thiểu |
| :--- | :---: | :--- |
| **Thời gian chỉ có 3 tuần, tải/parse PCAP CIC-DDoS2019 quá lâu** | Cao | Trích xuất sẵn tập con đại diện (khoảng 300k–500k flows cân bằng các lớp) ra `.h5` ngay tại S1 để chạy nhanh; dùng `dummy_data.h5` trong 2 ngày đầu để không chặn tiến độ M1/M3. |
| **Lệch chuẩn dữ liệu giữa M2 (Data) và M1/M3 (Model)** | Cao | Khóa cứng Tensor shape `(N, 10, 11)` và viết unit test kiểm tra shape trong `docs/integration-contract.md` ngay tại S0. |
| **Máy tính cá nhân thiếu RAM/CPU khi chạy nhiều node Docker** | Trung bình | Giới hạn số lượng node demo thực tế ở mức `1 Server + 3 Clients + 1 Attacker` bằng Alpine/Slim Python image; phần benchmark 6–10 Clients ở S6 chạy bằng chế độ mô phỏng đa luồng trên 1 tiến trình. |
| **Mitigation chặn nhầm kết nối giữa FL-Server và Client** | Trung bình | Bắt buộc hardcode `Allowlist` chứa dải IP mạng nội bộ Docker/Server trong script `mitigator.py` trước khi bật `iptables`. |
| **Sự cố mạng hoặc treo máy lúc Demo trực tiếp trước hội đồng** | Trung bình | Quay sẵn video full luồng Demo (từ lúc train FLAD, bắn tấn công `hping3` đến lúc Dashboard báo động và chặn IP) ở S7. |

---

## Changelog Tiến Độ

| Ngày | Stage | Người thực hiện | Ghi chú |
| :---: | :---: | :---: | :--- |
| 30/11/2026 | S0 | M1 | Khởi tạo `BUILD_PLAN.md` và cấu trúc phân chia công việc cho nhóm 3 người. |