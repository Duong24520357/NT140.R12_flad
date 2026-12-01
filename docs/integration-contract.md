Tài liệu này khóa chặt các chuẩn giao tiếp giữa 3 thành viên và làm ngữ cảnh chuẩn cho AI khi vibe code:Markdown# Integration Contract – Hệ thống FLAD DDoS Detection (NT140.R12)

Tài liệu này khóa chặt các chuẩn giao tiếp về **Dữ liệu**, **Mô hình**, **Thuật toán FLAD** và **Định dạng Log**. Toàn bộ code của 3 thành viên (và code sinh bởi AI) bắt buộc phải tuân thủ 100% các quy ước dưới đây để ghép nối không xung đột.

---

## 1. Chuẩn Dữ Liệu Đầu Vào (Data Contract – M2)

Mọi file dữ liệu đã qua tiền xử lý LUCID đều phải lưu dưới định dạng **HDF5 (`.h5`)** và đặt trong thư mục `dataset/` (hoặc `dummy_data/` khi test).

### 1.1. Cấu trúc Dataset bên trong mỗi file `.h5`
Mỗi file `.h5` bắt buộc chứa 2 key chính:
* `X`: Mảng NumPy kiểu **`float32`**, kích thước **`(N, 10, 11)`**
  * `N`: Số lượng luồng mạng (flows).
  * `10`: Số gói tin tối đa xét trong mỗi flow (`max_packets = 10`, cửa sổ thời gian `time_window = 10s`).
  * `11`: Số đặc trưng header của mỗi gói tin theo chuẩn LUCID (đã chuẩn hóa về `[0, 1]` bằng `MinMaxScaler` fit trên tập Train).
* `y`: Mảng NumPy kiểu **`int32`**, kích thước **`(N,)`**
  * `0`: Lưu lượng lành tính (`Benign`).
  * `1`: Lưu lượng tấn công (`DDoS`).

### 1.2. Quy ước đặt tên file dữ liệu
* Dữ liệu từng Client: `client_{id}_train.h5`, `client_{id}_val.h5` (với `id` từ `0` đến `K-1`, ví dụ `client_0_train.h5`).
* Tập kiểm thử chung toàn cục (cân bằng mọi loại tấn công): `global_test.h5`.

---

## 2. Chuẩn Kiến Trúc Mô Hình (Model Contract – M3)

File `models/detector.py` bắt buộc cung cấp 2 hàm khởi tạo trả về đối tượng `tf.keras.Model` đã được `compile` sẵn:

```python
def build_cnn(input_shape: tuple = (10, 11), lr: float = 0.001) -> tf.keras.Model:
    """Kiến trúc 1D-CNN chuẩn của LUCID/FLAD."""
    pass

def build_mlp(input_shape: tuple = (10, 11), lr: float = 0.001) -> tf.keras.Model:
    """Kiến trúc MLP nhẹ (2 hidden layers x 32 neurons, ReLU)."""
    pass
Output Layer: Bắt buộc là Dense(1, activation='sigmoid') dự đoán xác suất tấn công DDoS trong khoảng [0.0, 1.0].Loss Function: binary_crossentropy.Ngưỡng phân loại mặc định (Threshold): 0.5 (khi đánh giá offline) và 0.85 (khi kích hoạt tự động chặn ở Demo).
3. Chuẩn Thuật Toán & Giao Tiếp FLAD (FLAD Contract – M1)Vòng lặp đánh giá (Validation Step):Đầu mỗi round $t$, Server gửi trọng số $W_t$ xuống tất cả $K$ Clients.Mỗi Client đánh giá $W_t$ trên tập client_{id}_val.h5 (chỉ chạy inference, không cập nhật trọng số) và tính chỉ số val_f1 (f1_score nhị phân từ scikit-learn).Cơ chế chọn Client thích ứng (Adaptive Selection):Server tính điểm trung bình: $\bar{s}_t = \frac{1}{K} \sum_{k=0}^{K-1} \text{val\_f1}_k$.Chỉ chọn những Client có $\text{val\_f1}_k \le \bar{s}_t$ để tham gia huấn luyện ở round $t$.Số epoch cục bộ cấp phát cho Client $k$ được tính động: $e_t^k = \max\left(1, \text{round}\left(E_{\max} \times (1 - \text{val\_f1}_k)\right)\right)$ với $E_{\max} = 5$.
4. Chuẩn Định Dạng Log Kết Quả (Evaluation Contract – Chung)
Mọi script thực nghiệm (centralized.py, fedavg.py, flad/server.py) sau khi chạy xong bắt buộc xuất kết quả ra thư mục results/ dưới dạng JSON (ví dụ: results/flad_extreme_non_iid.json) theo đúng schema sau để script vẽ biểu đồ của M2 đọc tự động:
{
  "algorithm": "FLAD",
  "model_type": "1D-CNN",
  "scenario": "extreme_non_iid",
  "seed": 42,
  "rounds": [
    {
      "round": 1,
      "selected_clients": [0, 2, 5],
      "client_val_f1": {
        "0": 0.42,
        "1": 0.89,
        "2": 0.35,
        "3": 0.91,
        "4": 0.88,
        "5": 0.50
      },
      "assigned_epochs": {
        "0": 3,
        "2": 3,
        "5": 3
      },
      "global_test_accuracy": 0.845,
      "global_test_precision": 0.860,
      "global_test_recall": 0.820,
      "global_test_f1": 0.839,
      "global_test_fpr": 0.032,
      "round_comm_bytes": 145200,
      "round_time_sec": 4.21
    }
  ]
}

5. Quy Ước Git & Thư Mục
Không bao giờ commit file dữ liệu (.h5, .pcap, .csv) hoặc trọng số lớn lên GitHub.
Script này tạo ra bộ dữ liệu giả lập chuẩn shape `(N, 10, 11)` và có quy luật phân biệt rõ giữa `Benign` và `DDoS` (để khi M1/M3 chạy thử thuật toán FLAD và FedAvg, mô hình thực sự học được và tăng `F1-Score` qua từng round chứ không bị kẹt ở mức đoán ngẫu nhiên 50%):

```python
import os
import h5py
import numpy as np


def generate_synthetic_flows(num_samples: int, attack_bias: float, seed: int) -> tuple[np.ndarray, np.ndarray]:
    """
    Sinh dữ liệu luồng mạng giả lập đúng chuẩn LUCID shape (N, 10, 11).
    Tạo tín hiệu đặc trưng nhẹ cho lớp DDoS (y=1) để mô hình học được khi test pipeline.
    """
    rng = np.random.default_rng(seed)
    num_ddos = int(num_samples * 0.5)
    num_benign = num_samples - num_ddos

    # Benign flows: giá trị đặc trưng phân bố ở vùng thấp [0.0, 0.55]
    X_benign = rng.uniform(0.0, 0.55, size=(num_benign, 10, 11)).astype(np.float32)
    y_benign = np.zeros(num_benign, dtype=np.int32)

    # DDoS flows: mang đặc trưng riêng biệt theo từng Client (mô phỏng Non-IID)
    X_ddos = rng.uniform(0.35 + attack_bias, 0.95, size=(num_ddos, 10, 11)).astype(np.float32)
    X_ddos = np.clip(X_ddos, 0.0, 1.0)
    y_ddos = np.ones(num_ddos, dtype=np.int32)

    X = np.concatenate([X_benign, X_ddos], axis=0)
    y = np.concatenate([y_benign, y_ddos], axis=0)

    # Trộn ngẫu nhiên dữ liệu
    indices = rng.permutation(num_samples)
    return X[indices], y[indices]


def save_h5(filepath: str, X: np.ndarray, y: np.ndarray) -> None:
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with h5py.File(filepath, "w") as f:
        f.create_dataset("X", data=X, dtype="float32")
        f.create_dataset("y", data=y, dtype="int32")
    print(f"[OK] Saved {filepath} | X shape: {X.shape} ({X.dtype}), y shape: {y.shape} ({y.dtype})")


def main():
    output_dir = "dummy_data"
    num_clients = 6
    train_samples_per_client = 400
    val_samples_per_client = 100
    global_test_samples = 600

    print("=== Generating Dummy Dataset (LUCID Contract: (N, 10, 11)) ===")
    test_X_list, test_y_list = [], []

    for cid in range(num_clients):
        # Mỗi Client có độ lệch đặc trưng khác nhau để mô phỏng Non-IID
        bias = (cid - 2.5) * 0.04

        X_train, y_train = generate_synthetic_flows(train_samples_per_client, bias, seed=100 + cid)
        save_h5(os.path.join(output_dir, f"client_{cid}_train.h5"), X_train, y_train)

        X_val, y_val = generate_synthetic_flows(val_samples_per_client, bias, seed=200 + cid)
        save_h5(os.path.join(output_dir, f"client_{cid}_val.h5"), X_val, y_val)

        # Trích một phần mẫu đại diện của từng Client gom vào Global Test Set
        X_test_part, y_test_part = generate_synthetic_flows(
            global_test_samples // num_clients, bias, seed=300 + cid
        )
        test_X_list.append(X_test_part)
        test_y_list.append(y_test_part)

    X_global_test = np.concatenate(test_X_list, axis=0)
    y_global_test = np.concatenate(test_y_list, axis=0)
    save_h5(os.path.join(output_dir, "global_test.h5"), X_global_test, y_global_test)
    print("=== Done! Ready for M1 (FLAD) & M3 (Models/Baselines) ===")


if __name__ == "__main__":
    main()
Luôn làm việc trên nhánh riêng (feat/m1-flad, feat/m2-data, feat/m3-models) và tạo Pull Request vào main.