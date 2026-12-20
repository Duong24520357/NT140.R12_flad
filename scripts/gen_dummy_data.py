import os
import h5py
import numpy as np


def generate_synthetic_flows(num_samples: int, client_id: int, num_clients: int, seed: int) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    num_ddos = int(num_samples * 0.5)
    num_benign = num_samples - num_ddos

    # Benign: nhiễu nền trải rộng [0.15, 0.75] để không quá dễ phân biệt
    X_benign = rng.normal(loc=0.42, scale=0.16, size=(num_benign, 10, 11)).astype(np.float32)
    X_benign = np.clip(X_benign, 0.0, 1.0)
    y_benign = np.zeros(num_benign, dtype=np.int32)

    # DDoS Non-IID: Mỗi Client có một dấu hiệu tấn công đặc trưng ở 2 cột feature riêng biệt
    X_ddos = rng.normal(loc=0.45, scale=0.16, size=(num_ddos, 10, 11)).astype(np.float32)
    f1 = (client_id * 2) % 11
    f2 = (client_id * 2 + 1) % 11
    X_ddos[:, :5, f1] += 0.28
    X_ddos[:, 5:, f2] -= 0.25
    X_ddos = np.clip(X_ddos, 0.0, 1.0)
    y_ddos = np.ones(num_ddos, dtype=np.int32)

    X = np.concatenate([X_benign, X_ddos], axis=0)
    y = np.concatenate([y_benign, y_ddos], axis=0)
    indices = rng.permutation(num_samples)
    return X[indices], y[indices]


def save_h5(filepath: str, X: np.ndarray, y: np.ndarray) -> None:
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with h5py.File(filepath, "w") as f:
        f.create_dataset("X", data=X, dtype="float32")
        f.create_dataset("y", data=y, dtype="int32")


def main():
    output_dir = "dummy_data"
    num_clients = 6
    test_X_list, test_y_list = [], []

    for cid in range(num_clients):
        X_train, y_train = generate_synthetic_flows(300, cid, num_clients, seed=100 + cid)
        save_h5(os.path.join(output_dir, f"client_{cid}_train.h5"), X_train, y_train)

        X_val, y_val = generate_synthetic_flows(100, cid, num_clients, seed=200 + cid)
        save_h5(os.path.join(output_dir, f"client_{cid}_val.h5"), X_val, y_val)

        X_test_part, y_test_part = generate_synthetic_flows(100, cid, num_clients, seed=300 + cid)
        test_X_list.append(X_test_part)
        test_y_list.append(y_test_part)

    save_h5(os.path.join(output_dir, "global_test.h5"),
            np.concatenate(test_X_list, axis=0),
            np.concatenate(test_y_list, axis=0))
    print("[OK] Generated realistic Non-IID dummy dataset!")


if __name__ == "__main__":
    main()
