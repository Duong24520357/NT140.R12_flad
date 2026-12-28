# FLAD: Adaptive Federated Learning for DDoS Attack Detection

Đồ án môn học **NT140.R12** – Nhóm 4:

- **Đỗ Tiến Dương** (24520357) – Triển khai phân tán, Demo & Mitigation
- **Nguyễn Lâm Minh Khoa** (24520830) – Tiền xử lý CIC-DDoS2019 & Benchmark
- **Huỳnh Anh Khôi** (23520764) – Mô hình & Cải tiến Robust-FLAD (Research Gap)

## 1. Cài đặt môi trường (chạy 1 lần)

Yêu cầu: **Python 3.11**

```bash
git clone <link-repo-cua-nhom>
cd NT140.R12_flad-ddos-detection

# Tạo môi trường ảo
python -m venv venv

Kích hoạt môi trường ảo (mỗi lần mở terminal mới để chạy code):

Windows (PowerShell): .\venv\Scripts\Activate.ps1

Windows (CMD): venv\Scripts\activate.bat

Linux / macOS: source venv/bin/activate

Khi thấy (venv) hiện ở đầu dòng lệnh là đã kích hoạt thành công. (Lưu ý: dùng .venv hoặc conda cũng được, miễn là cài đúng file requirements.txt.)
Cài thư viện:
    pip install --upgrade pip
    pip install -r requirements.txt

2. Cấu trúc thư mục làm việc
preprocessing/ – Tiền xử lý dữ liệu CIC-DDoS2019 chuẩn LUCID (N, 10, 11) (M2)

baselines/ – Mô hình đối chứng Centralized & FedAvg (M2)

flad/ – Lõi FLAD gốc & cải tiến robust_server.py (M3)

deploy/ – Docker Compose, bắt gói real-time tshark, iptables & Dashboard (M1)

evaluation/ – Script vẽ biểu đồ & thư mục figures/

results/ – File log JSON đầu ra của các thực nghiệm

3. Lưu ý Git
Không commit file nặng (.pcap, .h5, .csv lớn) và thư mục venv/.

Mỗi thành viên làm trên nhánh riêng (feat/m1-..., feat/m2-..., feat/m3-...), xong tạo Pull Request merge vào main.
