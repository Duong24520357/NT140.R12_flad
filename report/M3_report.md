# Báo cáo công việc M3 – Robust-FLAD và nghiên cứu lỗ hổng chống đầu độc

**Chủ trì:** Huỳnh Anh Khôi (23520764)  
**Phạm vi:** Nghiên cứu Gap/Robust-FLAD, mô phỏng Validation-Spoofing kết hợp Label Flipping, triển khai cơ chế phòng thủ và đối sánh thực nghiệm.

## 1. Mục tiêu và phạm vi

Công việc M3 hướng đến lỗ hổng của FLAD trong kịch bản server tin tưởng quá nhiều báo cáo đánh giá validation của client: một client có thể báo điểm validation thấp để được cơ chế adaptive scheduling ưu tiên hoặc duy trì ảnh hưởng huấn luyện, đồng thời gửi cập nhật mô hình độc hại. Kế hoạch M3 yêu cầu:

1. Mô phỏng ít nhất một malicious client;
2. Cài đặt cơ chế phát hiện/loại bỏ update bất thường;
3. Áp dụng Robust-FLAD bằng cosine similarity, MAD và median aggregation;
4. Chạy baseline FLAD gốc và Robust-FLAD trên cùng dữ liệu/cấu hình;
5. So sánh hiệu năng, false positive rate và hành vi lọc update;
6. Ghi lại giới hạn và hướng tái triển khai/kiểm chứng tiếp theo.

Báo cáo này tập trung vào hai lớp bằng chứng có trong repository:

- Retest có chủ đích 50 vòng với seed 42;
- Sweep lớn hơn 40 vòng với 3 seed (`42`, `123`, `2026`) và nhiều ngưỡng cosine.

## 2. Mô hình đe dọa

### 2.1 Validation-Spoofing

Lớp `MaliciousFLADClient` ghi đè `evaluate_local()` để trả `val_f1 = spoofed_val_f1` thay cho F1 thật. Giá trị mặc định trong `poisoning_experiment.py` là `0.01`.

Client độc hại cũng được đánh dấu `validation_spoofed=True`, cho phép phía robust server nhận diện tình huống báo cáo giả thay vì dùng điểm này để tính mean F1.

### 2.2 Label Flipping

Khi `label_flip=True`, `MaliciousFLADClient.train_local()` đảo nhãn training:

\[
y' = 1-y
\]

rồi huấn luyện một update độc hại trên nhãn đảo. Sau khi huấn luyện, nhãn gốc được khôi phục trong `finally`, tránh làm thay đổi trạng thái dữ liệu của client.

Hai hành vi có thể được kích hoạt riêng biệt:

- Chỉ spoof validation;
- Spoof validation + label flipping.

## 3. Triển khai hiện có

### 3.1 Mô-đun malicious

`flad/malicious_client.py` hiện có các chức năng:

- Xác thực `spoofed_val_f1` trong khoảng `[0,1]`;
- Trả validation score giả;
- Đánh dấu `validation_spoofed`;
- Thực hiện label flipping cục bộ;
- Gắn metadata `poisoned=True` và `attack="label_flipping"`.

Đây là mô phỏng có kiểm soát, không phải công cụ tấn công production.

### 3.2 Cơ chế Robust-FLAD

`flad/robust_server.py` triển khai các thành phần:

1. FLAD adaptive selection;
2. Tách cập nhật được đánh dấu spoof khỏi mean F1 honest;
3. Minimum quorum và bổ sung client;
4. Warm-up;
5. L2-normalized leave-one-out cosine similarity;
6. MAD-based outlier threshold;
7. Fallback/stall recovery;
8. Coordinate-wise median aggregation.

#### 3.2.1 Flatten update

Từ trọng số global và local, server tính delta:

\[
\Delta_i = W_i^{local}-W^{global}
\]

rồi flatten toàn bộ tensor thành vector `delta_vector`.

#### 3.2.2 Leave-one-out cosine similarity

Vector được chuẩn hóa L2. Với mỗi client \(i\), server loại `i`, lấy coordinate-wise median của các vector peer còn lại, rồi tính cosine giữa vector \(i\) và peer median:

\[
sim_i = \cos(u_i, median(u_{-i}))
\]

Các tham số chính:

- `cosine_threshold`: ngưỡng cosine cơ bản;
- `mad_k`: hệ số MAD;
- `min_fallback_sim`: ngưỡng tối thiểu cho fallback;
- `min_quorum`: số update tối thiểu mong muốn;
- `warmup_rounds`: số vòng chưa áp dụng filter đầy đủ;
- `consecutive_skip_limit`: số vòng skip liên tiếp trước stall recovery.

MAD floor được tính theo:

\[
floor_{MAD}=median(sim)-k \times MAD(sim)
\]

với một ngưỡng hiệu dụng:

\[
\tau_{eff}=max(\tau_{cosine}, floor_{MAD})
\]

Update bị loại nếu cosine thấp hơn threshold, MAD floor hoặc client nằm trong quarantine.

#### 3.2.3 Median aggregation

Sau khi lọc, trọng số được tổng hợp theo từng tọa độ:

\[
W^{(t+1)}_j =
W^{(t)}_j +
median_i(\Delta_{i,j})
\]

Đây không phải trimmed mean; trimmed mean chỉ được mô tả trong kế hoạch ban đầu và cần được xem như hướng mở rộng nếu repository bổ sung triển khai riêng.

#### 3.2.4 Fallback và stall recovery

Nếu không còn update được chấp nhận, server có thể giữ update có cosine tốt nhất hoặc skip vòng cập nhật nếu chưa đạt điều kiện fallback. Cơ chế này được thiết kế để tránh server bị kẹt khi toàn bộ candidate bị loại. Tuy nhiên, nếu fallback/skip được kích hoạt quá nhiều thì hiệu năng có thể giảm do không cập nhật hoặc chỉ dùng một update.

## 4. Cấu hình thí nghiệm

### 4.1 Dữ liệu và mô hình

Các file thí nghiệm trong repository sử dụng dataset HDF5 dưới `dummy_data/`, gồm 6 client và global test:

- `client_0_train.h5`, `client_0_val.h5`, ...;
- `client_5_train.h5`, `client_5_val.h5`;
- `global_test.h5`.

Các file root retest được chạy với mô hình `1D-CNN`, seed `42`, 50 round và batch size mặc định của `poisoning_experiment.py`. Đây là kết quả hiện có trên dữ liệu mô phỏng/dummy; chưa phải kết luận trực tiếp trên CIC-DDoS2019 nếu dữ liệu thật chưa được tích hợp và tái chạy trong cùng pipeline.

### 4.2 Mã độc trong root retest

Root retest sử dụng:

- FLAD gốc;
- Robust-FLAD;
- Một malicious client;
- 50 round;
- Seed `42`;
- Scenario `validation_spoofing_label_flipping`.

Các file liên quan:

- `results/gap_flad_poisoning_v3_1_3_retest.json`;
- `results/gap_robust_flad_poisoning_v3_1_3_retest.json`;
- `results/gap_flad_clean_v3_1_3.json`.

### 4.3 Sweep 40 vòng

Kết quả sweep trong `results/sweep_40r/` gồm 108 file log 40 vòng. Audit báo cáo:

- 3 seed;
- nhiều kịch bản attack;
- nhiều ngưỡng cosine;
- 36 dòng trong bảng tổng hợp `summary_agg_2`;
- không có duplicate key;
- không có dòng thiếu cờ dedup.

Các attack mode xuất hiện gồm scaled flip và stealth blend, với malicious IDs `1,2` trong audit sweep.

## 5. Hướng dẫn triển khai lại

### 5.1 Chuẩn bị môi trường

```powershell
cd C:\Users\huynh\OneDrive\Desktop\UIT-learning\NT140\Project\NT140.R12_flad

python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Yêu cầu Python trong README là 3.11.

### 5.2 Kiểm tra dữ liệu

Đảm bảo thư mục `dummy_data/` có đủ 6 cặp train/val và `global_test.h5`.

### 5.3 Chạy root retest

FLAD gốc:

```powershell
python flad\poisoning_experiment.py `
  --defense none `
  --data-dir dummy_data `
  --model 1D-CNN `
  --rounds 50 `
  --seed 42 `
  --malicious-client-id 1 `
  --spoofed-val-f1 0.01 `
  --output results\gap_flad_poisoning_v3_1_3_retest.json
```

Robust-FLAD:

```powershell
python flad\poisoning_experiment.py `
  --defense robust `
  --data-dir dummy_data `
  --model 1D-CNN `
  --rounds 50 `
  --seed 42 `
  --malicious-client-id 1 `
  --spoofed-val-f1 0.01 `
  --cosine-threshold 0.05 `
  --min-quorum 3 `
  --mad-k 2.0 `
  --min-fallback-sim -0.25 `
  --warmup-rounds 2 `
  --output results\gap_robust_flad_poisoning_v3_1_3_retest.json
```

Lưu ý: các tên file cấu hình có thể cần điều chỉnh nếu command được chạy trên phiên bản dữ liệu khác. Câu lệnh trên tối thiểu hóa sai khác cấu hình so với file retest hiện có.

### 5.4 Chạy sweep

Ví dụ sweep tương thích với script hiện có:

```powershell
python scripts\sweep_thresholds.py `
  --data-dir dummy_data `
  --rounds 40 `
  --seeds 42 123 2026 `
  --malicious-client-ids 1,2 `
  --attack-modes scaled_flip stealth_blend `
  --scale-factors 0.5 2.0 `
  --stealth-alphas 0.2 0.35 0.5 `
  --thresholds -0.2 0.0 0.02 0.05 0.1 0.2 `
  --max-procs 2 `
  --out-dir results\sweep_40r
```

Sau sweep, chạy audit:

```powershell
python scripts\audit_sweep_logs.py `
  --log-dir results\sweep_40r `
  --malicious-ids 1,2 `
  --out-json results\sweep_40r\audit_report.json `
  --out-md results\sweep_40r\audit_report.md
```

### 5.5 Kiểm tra kết quả

Khi kiểm tra một JSON, cần đối chiếu ít nhất:

- `global_test_f1`;
- `global_test_fpr`;
- `accepted_clients`;
- `rejected_clients`;
- `quarantined_clients`;
- `spoof_deferred_clients`;
- `cosine_similarity`;
- `skipped_update`;
- `cosine_fallback_used`.

Không nên chỉ nhìn F1 cuối; false positive rate và recall phản ánh trade-off của bộ lọc, đặc biệt khi update bị skip hoặc fallback.

## 6. Kết quả retest 50 vòng

Bảng dưới lấy metric vòng cuối trong các file retest hiện có.

| Thí nghiệm | Accuracy | Precision | Recall | F1 | FPR |
| --- | ---: | ---: | ---: | ---: | ---: |
| FLAD sạch (clean) | 0.7533 | 0.8551 | 0.6100 | 0.7121 | 0.1033 |
| FLAD gốc dưới poisoning | 0.4217 | 0.4572 | 0.8367 | 0.5913 | 0.9933 |
| Robust-FLAD dưới poisoning | 0.6317 | 0.9877 | 0.2667 | 0.4199 | 0.0033 |

### 6.1 Nhận xét

- FLAD gốc dưới poison vẫn đạt recall cao và F1 vòng cuối `0.5913`, nhưng FPR tăng gần tuyệt đối (`0.9933`). Đây là dấu hiệu mô hình dự đoán/đặt nhãn sai rất mạnh trên tập test.
- Robust-FLAD giảm FPR xuống `0.0033` và precision tăng `0.9877`, nhưng recall chỉ `0.2667` và F1 vòng cuối `0.4199`.
- Vì vậy, trong retest root này, Robust-FLAD **không** đạt mục tiêu duy trì F1 tốt hơn baseline poison đồng thời kiểm soát FPR. Defense làm mô hình trở nên quá thận trọng và bỏ sót phần lớn tấn công (recall thấp).
- Cấu hình robust cuối round có selected clients `[0,2,3]`, nhưng `accepted_clients=[]`, `rejected_clients=[0,2,3]`; vòng cập nhật có khả năng bị skip hoặc không aggregate update được chấp nhận. Đây là dấu hiệu over-filtering/cần tinh chỉnh threshold và cơ chế fallback.
- Kết quả clean vẫn là upper reference rõ ràng hơn so với cả hai kịch bản poison.

Cần tránh diễn giải “Robust-FLAD đã thành công” dựa riêng trên FPR. Cần báo cáo cả precision/recall/F1.

## 7. Kết quả sweep 40 vòng

Audit sweep cho thấy 108 file JSON đều có 40 round. Một số nhóm kết quả cuối có thể dùng để minh họa hành vi robust:

| Ví dụ (seed 123) | Kịch bản | F1 cuối FLAD gốc | F1 cuối Robust-FLAD |
| --- | --- | ---: | ---: |
| Scaled flip, scale 0.5 | Poison baseline / tau 0.05 | 0.5182 | 0.6445 |
| Scaled flip, scale 2.0 | Poison baseline / tau 0.05 | 0.4191 | 0.6445 |
| Stealth blend, alpha 0.35 | Poison baseline / tau 0.05 | 0.6689 | 0.6445 |

Các giá trị robust ở bảng là ví dụ cho seed 123 và ngưỡng `0.05`; không phải mean across seeds.

### 7.1 Xu hướng và cảnh báo

- Sweep 108 file cho thấy Robust-FLAD thường quarantine/defer malicious client ở các run robust.
- Tuy nhiên, các file robust với cùng seed và ngưỡng có thể cho F1 cuối giống nhau dù attack mode khác trong một số nhóm. Điều này xảy ra do malware được quarantine sớm và follow-up robust trajectory bị giống nhau; cần kiểm tra log để xác nhận tính tái lập thay vì coi đây là bằng chứng độc lập.
- Audit `tau=0.0` vs `tau=0.02` cho thấy 40/40 vòng phân kỳ ở các cặp được kiểm tra, do threshold, accepted/rejected và metrics thay đổi ngay từ round 1.
- Không tìm thấy duplicate key trong `summary_agg_2` và 36 dòng đều có cờ dedup.

## 8. So sánh kịch bản

### 8.1 FLAD gốc

Ưu điểm:

- Adaptive scheduling linh hoạt;
- Đơn giản;
- Trong một số poison mode có thể vẫn duy trì F1 tương đối.

Nhược điểm:

- Tin validation score độc hại;
- Malicious client có thể được chọn lặp lại;
- Không kiểm tra update tại server;
- FPR có thể tăng mạnh.

### 8.2 Robust-FLAD

Ưu điểm:

- Có thêm defense-in-depth;
- Không thay toàn bộ update bằng mean;
- Có cơ chế quarantine/defer và median;
- Có thể giảm FPR hoặc loại update bất thường trong nhiều sweep.

Nhược điểm/điểm cần cải thiện:

- Có thể over-filter honest client;
- Có thể skip toàn bộ round;
- Root retest cho recall/F1 thấp;
- Threshold và fallback chưa được tối ưu thống nhất;
- MAD và cosine phụ thuộc phân phối update, số client và warm-up;
- Coordinate-wise median có thể bền hơn mean nhưng không loại trend poisoning một cách tuyệt đối.

## 9. Hướng đánh giá lại

Để kết luận chắc chắn hơn, cần bổ sung:

1. Mean ± standard deviation trên nhiều seed;
2. Confidence interval;
3. Paired comparison giữa FLAD và Robust-FLAD;
4. Tách metric:
   - final F1;
   - tail mean F1;
   - AUC/PR nếu có;
   - recall, FPR.
5. Sweep attack ratio (1/6, 2/6 client);
6. Sweep cosine từ âm đến dương và báo cáo over-filter;
7. Replay trên CIC-DDoS2019 thật thay vì chỉ dummy data;
8. Kiểm tra coordinate-wise median và trimmed mean trên cùng threat model;
9. Ghi nhận communication cost và round time;
10. Kiểm tra duplicate trajectory và seed independence.

Một tiêu chí acceptance hợp lý cho phiên bản tiếp theo:

- Không cho malicious update ảnh hưởng aggregation;
- Không tăng FPR đáng kể so với clean;
- Giữ recall và F1 ở mức chấp nhận được;
- Tỷ lệ skip/fallback có giới hạn;
- Không loại số lượng lớn honest client.

## 10. Hạn chế của bằng chứng hiện tại

- Root retest chỉ report một seed và 50 vòng;
- Sweep trải nhiều seed/kịch bản nhưng một số robust trajectory trùng nhau, có thể giảm giá trị độc lập;
- `dummy_data/` là dữ liệu mô phỏng/dummy, chưa thay thế validation trên CIC-DDoS2019 thật;
- Không có mean ± độ lệch chuẩn đầy đủ trong báo cáo chính;
- Root Robust-FLAD hiện tại có recall/F1 thấp ở cuối round;
- Không đủ cơ sở để tuyên bố Robust-FLAD đã giải quyết toàn bộ validation-spoofing/model poisoning;
- Repository có nhiều tên file/kết quả retest/sweep cần đồng bộ để tránh nhầm version.

## 11. Kết luận M3

Công việc M3 đã thực hiện được:

- Mô phỏng malicious client với validation-spoofing và label flipping;
- Thiết kế và triển khai Robust-FLAD với cosine/MAD filter, quarantine, fallback và coordinate-wise median;
- Tạo bộ thí nghiệm root retest và sweep nhiều ngưỡng;
- Tạo audit log để kiểm tra accepted/rejected/quarantine/fallback;
- So sánh FLAD gốc và Robust-FLAD bằng F1, FPR, precision và recall.

Những kết quả hiện có **hỗ trợ vai trò tiềm năng** của Robust-FLAD trong việc loại update bất thường và giảm FPR, nhưng **chưa đủ để kết luận defense đã thắng FLAD gốc trên mọi tiêu chí**. Trong root retest, Robust-FLAD giảm FPR mạnh nhưng recall và F1 cuối thấp do over-filtering/skip. Sweep cho thấy một số cấu hình robust cải thiện F1 so với baseline độc hại, nhưng cần aggregate nhiều seed và kiểm tra tính độc lập của trajectory.

Vì vậy, M3 nên được trình bày là: đã giải quyết phần khung nghiên cứu lỗ hổng và triển khai defense-in-depth, đồng thời đang ở giai đoạn calibration/validation tiếp theo. Không nên đưa kết quả retest 50 vòng hiện tại thành tuyên bố thành công tuyệt đối nếu chưa tinh chỉnh threshold/fallback và tái kiểm chứng dữ liệu thật.

## 12. Danh mục file liên quan

- `flad/malicious_client.py`;
- `flad/robust_server.py`;
- `flad/poisoning_experiment.py`;
- `scripts/sweep_thresholds.py`;
- `scripts/audit_sweep_logs.py`;
- `results/gap_flad_poisoning_v3_1_3_retest.json`;
- `results/gap_robust_flad_poisoning_v3_1_3_retest.json`;
- `results/gap_flad_clean_v3_1_3.json`;
- `results/sweep_40r/`;
- `results/sweep_40r/audit_report.md`.
