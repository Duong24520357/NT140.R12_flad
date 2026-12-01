### Script này tạo ra bộ dữ liệu giả lập chuẩn shape `(N, 10, 11)` và có quy luật phân biệt rõ giữa `Benign` và `DDoS` (để khi M1/M3 chạy thử thuật toán FLAD và FedAvg, mô hình thực sự học được và tăng `F1-Score` qua từng round chứ không bị kẹt ở mức đoán ngẫu nhiên 50%):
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
    main()

