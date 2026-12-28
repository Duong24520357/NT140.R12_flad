# BUILD_PLAN FINAL – Hệ thống Phát hiện DDoS Thích ứng dựa trên FLAD & Robust-FLAD

**Mục tiêu đồ án:**

* **Mốc 6.5đ (Tái hiện & Demo thực tế):** Triển khai ngữ cảnh tấn công DDoS phân tán, bắt gói real-time, tự động chặn IP (`iptables`), dashboard và video demo.
* **Mốc 8.0đ (Đóng góp cải tiến):** Trình bày 5 đóng góp kỹ thuật và hoàn thiện triển khai thực nghiệm cho 1 đóng góp cốt lõi (`Robust-FLAD`).
* **Mốc 10.0đ (Research Gap):** Giải quyết trực tiếp lỗ hổng *Validation-Spoofing & Model Poisoning* do tác giả bài báo FLAD gốc (Doriguzzi-Corin & Siracusa, 2023/2024) thừa nhận ở Section 4 & Section 9.

**Thời gian nước rút:** 20/12/2026 – 29/12/2026 (10 ngày)  
**Nhân sự (3 người chạy song song, tách biệt module):**

* **M1 – Đỗ Tiến Dương (24520357):** Demo ngữ cảnh tấn công (6.5đ), Video Backup, LaTeX Framework & Slide.
* **M2 – Nguyễn Lâm Minh Khoa (24520830):** Dữ liệu thật CIC-DDoS2019, Benchmark Baselines & Biểu đồ thực nghiệm.
* **M3 – Huỳnh Anh Khôi (23520764):** Triển khai Research Gap (`Robust-FLAD`), Đóng góp cải tiến (8đ–10đ) & Biểu đồ Poisoning.

---

## Bảng Tổng quan Tiến độ & Lịch Song song

| Stage | Nội dung chính | Owner | Thời gian | Trạng thái | Mục tiêu điểm |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **S0** | Repo, Integration Contract, Code khung & Midterm | Cả nhóm | Đã xong | ✅ | Nền tảng |
| **S1** | Data thật CIC-DDoS2019 (LUCID `(N, 10, 11)`) & 3 kịch bản Non-IID | **M2 (Khoa)** | 20/12 – 22/12 | 🟨 | Thực nghiệm |
| **S2** | Benchmark `Centralized`, `FedAvg`, `FLAD` trên dữ liệu thật | **M2 (Khoa)** | 22/12 – 24/12 | ⬜ | Thực nghiệm |
| **S3** | Tấn công Validation-Spoofing & Cải tiến `Robust-FLAD` | **M3 (Khôi)** | 20/12 – 24/12 | ⬜ | **8.0đ – 10.0đ** |
| **S4** | Ngữ cảnh tấn công Docker/VM (`hping3` + `live_sniffer.py`) | **M1 (Dương)** | 20/12 – 23/12 | 🟨 | **6.5đ** |
| **S5** | Auto-Mitigation (`iptables`) + Dashboard + **Quay Video Demo** | **M1 (Dương)** | 23/12 – 25/12 | ⬜ | **6.5đ** |
| **S6** | Tổng hợp bảng số liệu & Xuất 5 biểu đồ chuẩn khoa học | **M2 + M3** | 24/12 – 26/12 | ⬜ | **8.0đ – 10.0đ** |
| **S7** | Viết báo cáo **LaTeX** (song song theo chương) | **Cả nhóm** | 25/12 – 27/12 | ⬜ | Final |
| **S8** | Ghép báo cáo PDF, Làm Slide Final, Rehearsal & Tag `v1.0-final` | **Cả nhóm** | 28/12 – 29/12 | ⬜ | Final |

---

## Chi tiết từng Stage (Không giẫm chân nhau)

### S1 & S2 – Dữ liệu thật & Benchmark (M2 – Minh Khoa | Hạn: 24/12)

*Thư mục làm việc độc quyền:* `preprocessing/`, `baselines/`, `results/base_*.json`

* [ ] Tải subset đại diện **CIC-DDoS2019** (chọn 6 lớp: `Syn`, `UDP`, `DNS`, `NTP`, `LDAP`, `WebDDoS` + `Benign`).
* [ ] Chạy `preprocessing/pcap_to_flow.py` xuất Tensor `(N, 10, 11)` kiểu `float32`.
* [ ] Chạy `preprocessing/partition_data.py` chia 6 Clients theo 3 kịch bản: `Extreme Non-IID`, `Moderate Non-IID`, `IID`.
* [ ] Chạy benchmark `Centralized`, `FedAvg`, `FLAD` (MLP & 1D-CNN), lưu log JSON chuẩn hóa vào `results/`.

### S3 – Research Gap & Đóng góp Cải tiến (M3 – Anh Khôi | Hạn: 24/12)

*Thư mục làm việc độc quyền:* `flad/robust_server.py`, `flad/malicious_client.py`, `results/gap_*.json`

* [ ] Cài đặt `malicious_client.py`: giả lập **1 Client độc hại** cố tình đảo nhãn (label flipping) và báo giả `val_f1 = 0.01` ở mọi vòng để chiếm quyền huấn luyện (khai thác đúng lỗ hổng Section 9 bài báo gốc).
* [ ] Cài đặt `robust_server.py` (**Robust-FLAD**):
  * Tính **Cosine Similarity** giữa vector cập nhật trọng số của từng Client với trung vị/đa số để loại bỏ bản cập nhật dị thường.
  * Áp dụng **Coordinate-wise Median / Trimmed Mean Aggregation**.
* [ ] Chạy đối chiếu `FLAD gốc` vs `Robust-FLAD` (trên dữ liệu thật từ M2 hoặc chạy trước trên dữ liệu giả lập rồi re-run 1 lệnh khi M2 xong S1), chứng minh **FLAD gốc sụt F1 mạnh**, còn **Robust-FLAD giữ vững F1**.

### S4 & S5 – Ngữ cảnh tấn công, Demo 6.5đ & Video Backup (M1 – Tiến Dương | Hạn: 25/12)

*Thư mục làm việc độc quyền:* `deploy/`, `docs/demo_script.md`

* [ ] Hoàn thiện topology Docker/VM: `1 FL-Server`, `3 Clients` (`Client-A`, `B`, `C`), `1 Attacker-Node`.
* [ ] Kiểm chứng kịch bản tấn công chéo: `Attacker` bắn `hping3` SYN Flood vào `Client-A` $\rightarrow$ cập nhật mô hình $\rightarrow$ `Client-B` tự nhận diện ngay khi bị tấn công.
* [ ] Tích hợp `deploy/mitigator.py` tự động chặn IP (`iptables`, có `Allowlist` bảo vệ Server/Gateway) khi xác suất DDoS `> 0.85`.
* [ ] Chạy Dashboard (Streamlit) hiển thị cảnh báo real-time và danh sách IP bị chặn.
* [ ] **Quay 1 video Demo end-to-end (3–5 phút)** lưu dự phòng trước khi bảo vệ.

### S6 – Xuất 5 Biểu đồ Khoa học (M2 + M3 | Hạn: 26/12)

*Thư mục làm việc độc quyền:* `evaluation/figures/`

* [ ] **M2 xuất:**
  1. `fig1_f1_convergence.png`: Tốc độ hội tụ F1 (`Centralized` vs `FLAD` vs `FedAvg`).
  2. `fig2_comm_overhead.png`: Băng thông truyền tải & thời gian hội tụ.
  3. `fig3_adaptive_heatmap.png`: Lịch sử chọn Client & cấp epoch thích ứng.
  4. `fig4_per_attack_f1.png`: F1 chi tiết trên 6 loại tấn công (`Syn`, `UDP`, `DNS`, `NTP`, `LDAP`, `WebDDoS`).
* [ ] **M3 xuất:**
  5. `fig5_robust_flad_poisoning.png`: Hiệu năng `FLAD gốc` vs `Robust-FLAD` dưới tấn công Validation-Spoofing Poisoning.

### S7 – Viết Báo cáo LaTeX Song song (Cả nhóm | Hạn: 27/12)

*Thư mục làm việc độc quyền:* `report/` (dùng Overleaf hoặc VS Code LaTeX Workshop)

* [ ] **M1 (`report/ch1_intro.tex`, `report/ch5_conclusion.tex`, `report/main.tex`):** Dựng khung LaTeX chuẩn IEEE/UIT, viết Đặt vấn đề, Mục tiêu, **5 Đóng góp**, Demo triển khai thực tế và Kết luận.
* [ ] **M3 (`report/ch2_theory.tex`, `report/ch3_robust_flad.tex`):** Viết Lý thuyết LUCID/FLAD (Algorithms 1–3), phân tích **Research Gap** (Section 4 & 9 bài gốc), thiết kế thuật toán **Robust-FLAD** (công thức Cosine Similarity & Median).
* [ ] **M2 (`report/ch4_experiments.tex`):** Viết thiết lập dữ liệu CIC-DDoS2019 (bảng thống kê mẫu, JSD Non-IID), chèn 5 biểu đồ, bảng số liệu `Precision/Recall/F1/FPR` và phân tích kết quả.

### S8 – Slide, Đóng gói & Tổng duyệt (Cả nhóm | 28/12 – 29/12)

* [ ] **28/12:** Biên dịch PDF báo cáo LaTeX hoàn chỉnh, rà lỗi trích dẫn & bảng biểu. Cập nhật bộ **Slide bảo vệ (tông trắng–xám tối giản)** gồm đầy đủ số liệu thật + biểu đồ `Robust-FLAD`.

* [ ] **29/12:** Chạy thử thuyết trình toàn nhóm (tập trả lời câu hỏi phản biện về Research Gap), dọn sạch repo GitHub, gắn tag **`v1.0-final`** và nộp bài.
