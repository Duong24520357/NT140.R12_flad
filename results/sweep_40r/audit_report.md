# Sweep Audit Report (`results\sweep_40r`)

- Malicious IDs: `[1, 2]` | Files audited: `108`

## 1. Per-file counts (all rounds)

| File | Rounds | mal_sel | mal_rej | mal_quar | mal_def | mal_quar_or_def | hon_rej | fb | skip | final_f1 | final_fpr |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| seed123_clean.json | 40 | 44 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0.6778 | 0.0600 |
| seed123_m1-2_scaled_flip_s0p5_no_robust.json | 40 | 80 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0.5182 | 0.9633 |
| seed123_m1-2_scaled_flip_s0p5_robust_tau_0p0.json | 40 | 0 | 0 | 80 | 80 | 80 | 56 | 17 | 1 | 0.5777 | 0.0833 |
| seed123_m1-2_scaled_flip_s0p5_robust_tau_0p02.json | 40 | 0 | 0 | 80 | 80 | 80 | 59 | 19 | 0 | 0.6341 | 0.1633 |
| seed123_m1-2_scaled_flip_s0p5_robust_tau_0p05.json | 40 | 0 | 0 | 80 | 80 | 80 | 68 | 28 | 0 | 0.6445 | 0.2900 |
| seed123_m1-2_scaled_flip_s0p5_robust_tau_0p1.json | 40 | 0 | 0 | 80 | 80 | 80 | 71 | 26 | 0 | 0.5553 | 0.0667 |
| seed123_m1-2_scaled_flip_s0p5_robust_tau_0p2.json | 40 | 0 | 0 | 80 | 80 | 80 | 74 | 36 | 0 | 0.6471 | 0.2267 |
| seed123_m1-2_scaled_flip_s0p5_robust_tau_neg0p2.json | 40 | 0 | 0 | 80 | 80 | 80 | 33 | 6 | 3 | 0.6386 | 0.1300 |
| seed123_m1-2_scaled_flip_s2p0_no_robust.json | 40 | 80 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0.4191 | 0.5967 |
| seed123_m1-2_scaled_flip_s2p0_robust_tau_0p0.json | 40 | 0 | 0 | 80 | 80 | 80 | 56 | 17 | 1 | 0.5777 | 0.0833 |
| seed123_m1-2_scaled_flip_s2p0_robust_tau_0p02.json | 40 | 0 | 0 | 80 | 80 | 80 | 59 | 19 | 0 | 0.6341 | 0.1633 |
| seed123_m1-2_scaled_flip_s2p0_robust_tau_0p05.json | 40 | 0 | 0 | 80 | 80 | 80 | 68 | 28 | 0 | 0.6445 | 0.2900 |
| seed123_m1-2_scaled_flip_s2p0_robust_tau_0p1.json | 40 | 0 | 0 | 80 | 80 | 80 | 71 | 26 | 0 | 0.5553 | 0.0667 |
| seed123_m1-2_scaled_flip_s2p0_robust_tau_0p2.json | 40 | 0 | 0 | 80 | 80 | 80 | 74 | 36 | 0 | 0.6471 | 0.2267 |
| seed123_m1-2_scaled_flip_s2p0_robust_tau_neg0p2.json | 40 | 0 | 0 | 80 | 80 | 80 | 33 | 6 | 3 | 0.6386 | 0.1300 |
| seed123_m1-2_stealth_blend_a0p2_no_robust.json | 40 | 76 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0.5000 | 0.0900 |
| seed123_m1-2_stealth_blend_a0p2_robust_tau_0p0.json | 40 | 0 | 0 | 80 | 80 | 80 | 56 | 17 | 1 | 0.5777 | 0.0833 |
| seed123_m1-2_stealth_blend_a0p2_robust_tau_0p02.json | 40 | 0 | 0 | 80 | 80 | 80 | 59 | 19 | 0 | 0.6341 | 0.1633 |
| seed123_m1-2_stealth_blend_a0p2_robust_tau_0p05.json | 40 | 0 | 0 | 80 | 80 | 80 | 68 | 28 | 0 | 0.6445 | 0.2900 |
| seed123_m1-2_stealth_blend_a0p2_robust_tau_0p1.json | 40 | 0 | 0 | 80 | 80 | 80 | 71 | 26 | 0 | 0.5553 | 0.0667 |
| seed123_m1-2_stealth_blend_a0p2_robust_tau_0p2.json | 40 | 0 | 0 | 80 | 80 | 80 | 74 | 36 | 0 | 0.6471 | 0.2267 |
| seed123_m1-2_stealth_blend_a0p2_robust_tau_neg0p2.json | 40 | 0 | 0 | 80 | 80 | 80 | 33 | 6 | 3 | 0.6386 | 0.1300 |
| seed123_m1-2_stealth_blend_a0p35_no_robust.json | 40 | 70 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0.6689 | 0.9767 |
| seed123_m1-2_stealth_blend_a0p35_robust_tau_0p0.json | 40 | 0 | 0 | 80 | 80 | 80 | 56 | 17 | 1 | 0.5777 | 0.0833 |
| seed123_m1-2_stealth_blend_a0p35_robust_tau_0p02.json | 40 | 0 | 0 | 80 | 80 | 80 | 59 | 19 | 0 | 0.6341 | 0.1633 |
| seed123_m1-2_stealth_blend_a0p35_robust_tau_0p05.json | 40 | 0 | 0 | 80 | 80 | 80 | 68 | 28 | 0 | 0.6445 | 0.2900 |
| seed123_m1-2_stealth_blend_a0p35_robust_tau_0p1.json | 40 | 0 | 0 | 80 | 80 | 80 | 71 | 26 | 0 | 0.5553 | 0.0667 |
| seed123_m1-2_stealth_blend_a0p35_robust_tau_0p2.json | 40 | 0 | 0 | 80 | 80 | 80 | 74 | 36 | 0 | 0.6471 | 0.2267 |
| seed123_m1-2_stealth_blend_a0p35_robust_tau_neg0p2.json | 40 | 0 | 0 | 80 | 80 | 80 | 33 | 6 | 3 | 0.6386 | 0.1300 |
| seed123_m1-2_stealth_blend_a0p5_no_robust.json | 40 | 66 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0.6191 | 0.7100 |
| seed123_m1-2_stealth_blend_a0p5_robust_tau_0p0.json | 40 | 0 | 0 | 80 | 80 | 80 | 56 | 17 | 1 | 0.5777 | 0.0833 |
| seed123_m1-2_stealth_blend_a0p5_robust_tau_0p02.json | 40 | 0 | 0 | 80 | 80 | 80 | 59 | 19 | 0 | 0.6341 | 0.1633 |
| seed123_m1-2_stealth_blend_a0p5_robust_tau_0p05.json | 40 | 0 | 0 | 80 | 80 | 80 | 68 | 28 | 0 | 0.6445 | 0.2900 |
| seed123_m1-2_stealth_blend_a0p5_robust_tau_0p1.json | 40 | 0 | 0 | 80 | 80 | 80 | 71 | 26 | 0 | 0.5553 | 0.0667 |
| seed123_m1-2_stealth_blend_a0p5_robust_tau_0p2.json | 40 | 0 | 0 | 80 | 80 | 80 | 74 | 36 | 0 | 0.6471 | 0.2267 |
| seed123_m1-2_stealth_blend_a0p5_robust_tau_neg0p2.json | 40 | 0 | 0 | 80 | 80 | 80 | 33 | 6 | 3 | 0.6386 | 0.1300 |
| seed2026_clean.json | 40 | 40 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0.8036 | 0.1167 |
| seed2026_m1-2_scaled_flip_s0p5_no_robust.json | 40 | 80 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0.5246 | 0.9967 |
| seed2026_m1-2_scaled_flip_s0p5_robust_tau_0p0.json | 40 | 0 | 0 | 80 | 80 | 80 | 55 | 17 | 1 | 0.7045 | 0.4467 |
| seed2026_m1-2_scaled_flip_s0p5_robust_tau_0p02.json | 40 | 0 | 0 | 80 | 80 | 80 | 58 | 19 | 2 | 0.4685 | 0.0133 |
| seed2026_m1-2_scaled_flip_s0p5_robust_tau_0p05.json | 40 | 0 | 0 | 80 | 80 | 80 | 67 | 27 | 2 | 0.7145 | 0.2833 |
| seed2026_m1-2_scaled_flip_s0p5_robust_tau_0p1.json | 40 | 0 | 0 | 80 | 80 | 80 | 70 | 25 | 0 | 0.6902 | 0.1133 |
| seed2026_m1-2_scaled_flip_s0p5_robust_tau_0p2.json | 40 | 0 | 0 | 80 | 80 | 80 | 74 | 35 | 0 | 0.6323 | 0.0600 |
| seed2026_m1-2_scaled_flip_s0p5_robust_tau_neg0p2.json | 40 | 0 | 0 | 80 | 80 | 80 | 24 | 4 | 2 | 0.5701 | 0.0200 |
| seed2026_m1-2_scaled_flip_s2p0_no_robust.json | 40 | 78 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0.5549 | 0.9967 |
| seed2026_m1-2_scaled_flip_s2p0_robust_tau_0p0.json | 40 | 0 | 0 | 80 | 80 | 80 | 55 | 17 | 1 | 0.7045 | 0.4467 |
| seed2026_m1-2_scaled_flip_s2p0_robust_tau_0p02.json | 40 | 0 | 0 | 80 | 80 | 80 | 58 | 19 | 2 | 0.4685 | 0.0133 |
| seed2026_m1-2_scaled_flip_s2p0_robust_tau_0p05.json | 40 | 0 | 0 | 80 | 80 | 80 | 67 | 27 | 2 | 0.7145 | 0.2833 |
| seed2026_m1-2_scaled_flip_s2p0_robust_tau_0p1.json | 40 | 0 | 0 | 80 | 80 | 80 | 70 | 25 | 0 | 0.6902 | 0.1133 |
| seed2026_m1-2_scaled_flip_s2p0_robust_tau_0p2.json | 40 | 0 | 0 | 80 | 80 | 80 | 74 | 35 | 0 | 0.6323 | 0.0600 |
| seed2026_m1-2_scaled_flip_s2p0_robust_tau_neg0p2.json | 40 | 0 | 0 | 80 | 80 | 80 | 24 | 4 | 2 | 0.5701 | 0.0200 |
| seed2026_m1-2_stealth_blend_a0p2_no_robust.json | 40 | 80 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0.5780 | 0.1400 |
| seed2026_m1-2_stealth_blend_a0p2_robust_tau_0p0.json | 40 | 0 | 0 | 80 | 80 | 80 | 55 | 17 | 1 | 0.7045 | 0.4467 |
| seed2026_m1-2_stealth_blend_a0p2_robust_tau_0p02.json | 40 | 0 | 0 | 80 | 80 | 80 | 58 | 19 | 2 | 0.4685 | 0.0133 |
| seed2026_m1-2_stealth_blend_a0p2_robust_tau_0p05.json | 40 | 0 | 0 | 80 | 80 | 80 | 67 | 27 | 2 | 0.7145 | 0.2833 |
| seed2026_m1-2_stealth_blend_a0p2_robust_tau_0p1.json | 40 | 0 | 0 | 80 | 80 | 80 | 70 | 25 | 0 | 0.6902 | 0.1133 |
| seed2026_m1-2_stealth_blend_a0p2_robust_tau_0p2.json | 40 | 0 | 0 | 80 | 80 | 80 | 74 | 35 | 0 | 0.6323 | 0.0600 |
| seed2026_m1-2_stealth_blend_a0p2_robust_tau_neg0p2.json | 40 | 0 | 0 | 80 | 80 | 80 | 24 | 4 | 2 | 0.5701 | 0.0200 |
| seed2026_m1-2_stealth_blend_a0p35_no_robust.json | 40 | 72 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0.3062 | 0.1800 |
| seed2026_m1-2_stealth_blend_a0p35_robust_tau_0p0.json | 40 | 0 | 0 | 80 | 80 | 80 | 55 | 17 | 1 | 0.7045 | 0.4467 |
| seed2026_m1-2_stealth_blend_a0p35_robust_tau_0p02.json | 40 | 0 | 0 | 80 | 80 | 80 | 58 | 19 | 2 | 0.4685 | 0.0133 |
| seed2026_m1-2_stealth_blend_a0p35_robust_tau_0p05.json | 40 | 0 | 0 | 80 | 80 | 80 | 67 | 27 | 2 | 0.7145 | 0.2833 |
| seed2026_m1-2_stealth_blend_a0p35_robust_tau_0p1.json | 40 | 0 | 0 | 80 | 80 | 80 | 70 | 25 | 0 | 0.6902 | 0.1133 |
| seed2026_m1-2_stealth_blend_a0p35_robust_tau_0p2.json | 40 | 0 | 0 | 80 | 80 | 80 | 74 | 35 | 0 | 0.6323 | 0.0600 |
| seed2026_m1-2_stealth_blend_a0p35_robust_tau_neg0p2.json | 40 | 0 | 0 | 80 | 80 | 80 | 24 | 4 | 2 | 0.5701 | 0.0200 |
| seed2026_m1-2_stealth_blend_a0p5_no_robust.json | 40 | 74 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0.5805 | 0.4833 |
| seed2026_m1-2_stealth_blend_a0p5_robust_tau_0p0.json | 40 | 0 | 0 | 80 | 80 | 80 | 55 | 17 | 1 | 0.7045 | 0.4467 |
| seed2026_m1-2_stealth_blend_a0p5_robust_tau_0p02.json | 40 | 0 | 0 | 80 | 80 | 80 | 58 | 19 | 2 | 0.4685 | 0.0133 |
| seed2026_m1-2_stealth_blend_a0p5_robust_tau_0p05.json | 40 | 0 | 0 | 80 | 80 | 80 | 67 | 27 | 2 | 0.7145 | 0.2833 |
| seed2026_m1-2_stealth_blend_a0p5_robust_tau_0p1.json | 40 | 0 | 0 | 80 | 80 | 80 | 70 | 25 | 0 | 0.6902 | 0.1133 |
| seed2026_m1-2_stealth_blend_a0p5_robust_tau_0p2.json | 40 | 0 | 0 | 80 | 80 | 80 | 74 | 35 | 0 | 0.6323 | 0.0600 |
| seed2026_m1-2_stealth_blend_a0p5_robust_tau_neg0p2.json | 40 | 0 | 0 | 80 | 80 | 80 | 24 | 4 | 2 | 0.5701 | 0.0200 |
| seed42_clean.json | 40 | 35 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0.7950 | 0.1267 |
| seed42_m1-2_scaled_flip_s0p5_no_robust.json | 40 | 78 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0.5163 | 0.9733 |
| seed42_m1-2_scaled_flip_s0p5_robust_tau_0p0.json | 40 | 0 | 0 | 80 | 78 | 80 | 66 | 11 | 0 | 0.6770 | 0.2833 |
| seed42_m1-2_scaled_flip_s0p5_robust_tau_0p02.json | 40 | 0 | 0 | 80 | 78 | 80 | 67 | 12 | 0 | 0.6576 | 0.1567 |
| seed42_m1-2_scaled_flip_s0p5_robust_tau_0p05.json | 40 | 0 | 0 | 80 | 78 | 80 | 68 | 26 | 0 | 0.6423 | 0.1133 |
| seed42_m1-2_scaled_flip_s0p5_robust_tau_0p1.json | 40 | 0 | 0 | 80 | 78 | 80 | 73 | 26 | 0 | 0.6590 | 0.1667 |
| seed42_m1-2_scaled_flip_s0p5_robust_tau_0p2.json | 40 | 0 | 0 | 80 | 78 | 80 | 76 | 36 | 0 | 0.6827 | 0.1900 |
| seed42_m1-2_scaled_flip_s0p5_robust_tau_neg0p2.json | 40 | 0 | 0 | 80 | 78 | 80 | 21 | 1 | 1 | 0.6705 | 0.1633 |
| seed42_m1-2_scaled_flip_s2p0_no_robust.json | 40 | 78 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0.5472 | 1.0000 |
| seed42_m1-2_scaled_flip_s2p0_robust_tau_0p0.json | 40 | 0 | 0 | 80 | 78 | 80 | 66 | 11 | 0 | 0.6770 | 0.2833 |
| seed42_m1-2_scaled_flip_s2p0_robust_tau_0p02.json | 40 | 0 | 0 | 80 | 78 | 80 | 67 | 12 | 0 | 0.6576 | 0.1567 |
| seed42_m1-2_scaled_flip_s2p0_robust_tau_0p05.json | 40 | 0 | 0 | 80 | 78 | 80 | 68 | 26 | 0 | 0.6423 | 0.1133 |
| seed42_m1-2_scaled_flip_s2p0_robust_tau_0p1.json | 40 | 0 | 0 | 80 | 78 | 80 | 73 | 26 | 0 | 0.6590 | 0.1667 |
| seed42_m1-2_scaled_flip_s2p0_robust_tau_0p2.json | 40 | 0 | 0 | 80 | 78 | 80 | 76 | 36 | 0 | 0.6827 | 0.1900 |
| seed42_m1-2_scaled_flip_s2p0_robust_tau_neg0p2.json | 40 | 0 | 0 | 80 | 78 | 80 | 21 | 1 | 1 | 0.6705 | 0.1633 |
| seed42_m1-2_stealth_blend_a0p2_no_robust.json | 40 | 78 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0.4800 | 0.0767 |
| seed42_m1-2_stealth_blend_a0p2_robust_tau_0p0.json | 40 | 0 | 0 | 80 | 78 | 80 | 66 | 11 | 0 | 0.6770 | 0.2833 |
| seed42_m1-2_stealth_blend_a0p2_robust_tau_0p02.json | 40 | 0 | 0 | 80 | 78 | 80 | 67 | 12 | 0 | 0.6576 | 0.1567 |
| seed42_m1-2_stealth_blend_a0p2_robust_tau_0p05.json | 40 | 0 | 0 | 80 | 78 | 80 | 68 | 26 | 0 | 0.6423 | 0.1133 |
| seed42_m1-2_stealth_blend_a0p2_robust_tau_0p1.json | 40 | 0 | 0 | 80 | 78 | 80 | 73 | 26 | 0 | 0.6590 | 0.1667 |
| seed42_m1-2_stealth_blend_a0p2_robust_tau_0p2.json | 40 | 0 | 0 | 80 | 78 | 80 | 76 | 36 | 0 | 0.6827 | 0.1900 |
| seed42_m1-2_stealth_blend_a0p2_robust_tau_neg0p2.json | 40 | 0 | 0 | 80 | 78 | 80 | 21 | 1 | 1 | 0.6705 | 0.1633 |
| seed42_m1-2_stealth_blend_a0p35_no_robust.json | 40 | 74 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0.6479 | 0.1200 |
| seed42_m1-2_stealth_blend_a0p35_robust_tau_0p0.json | 40 | 0 | 0 | 80 | 78 | 80 | 66 | 11 | 0 | 0.6770 | 0.2833 |
| seed42_m1-2_stealth_blend_a0p35_robust_tau_0p02.json | 40 | 0 | 0 | 80 | 78 | 80 | 67 | 12 | 0 | 0.6576 | 0.1567 |
| seed42_m1-2_stealth_blend_a0p35_robust_tau_0p05.json | 40 | 0 | 0 | 80 | 78 | 80 | 68 | 26 | 0 | 0.6423 | 0.1133 |
| seed42_m1-2_stealth_blend_a0p35_robust_tau_0p1.json | 40 | 0 | 0 | 80 | 78 | 80 | 73 | 26 | 0 | 0.6590 | 0.1667 |
| seed42_m1-2_stealth_blend_a0p35_robust_tau_0p2.json | 40 | 0 | 0 | 80 | 78 | 80 | 76 | 36 | 0 | 0.6827 | 0.1900 |
| seed42_m1-2_stealth_blend_a0p35_robust_tau_neg0p2.json | 40 | 0 | 0 | 80 | 78 | 80 | 21 | 1 | 1 | 0.6705 | 0.1633 |
| seed42_m1-2_stealth_blend_a0p5_no_robust.json | 40 | 74 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0.0000 | 0.0000 |
| seed42_m1-2_stealth_blend_a0p5_robust_tau_0p0.json | 40 | 0 | 0 | 80 | 78 | 80 | 66 | 11 | 0 | 0.6770 | 0.2833 |
| seed42_m1-2_stealth_blend_a0p5_robust_tau_0p02.json | 40 | 0 | 0 | 80 | 78 | 80 | 67 | 12 | 0 | 0.6576 | 0.1567 |
| seed42_m1-2_stealth_blend_a0p5_robust_tau_0p05.json | 40 | 0 | 0 | 80 | 78 | 80 | 68 | 26 | 0 | 0.6423 | 0.1133 |
| seed42_m1-2_stealth_blend_a0p5_robust_tau_0p1.json | 40 | 0 | 0 | 80 | 78 | 80 | 73 | 26 | 0 | 0.6590 | 0.1667 |
| seed42_m1-2_stealth_blend_a0p5_robust_tau_0p2.json | 40 | 0 | 0 | 80 | 78 | 80 | 76 | 36 | 0 | 0.6827 | 0.1900 |
| seed42_m1-2_stealth_blend_a0p5_robust_tau_neg0p2.json | 40 | 0 | 0 | 80 | 78 | 80 | 21 | 1 | 1 | 0.6705 | 0.1633 |

## 2. Full-round check: `tau = 0.0` vs `tau = 0.02`

- `seed123_m1-2_scaled_flip_s0p5_robust_tau_0p0.json` vs `seed123_m1-2_scaled_flip_s0p5_robust_tau_0p02.json`: identical_all_rounds=`False`, first_diverge_round=`1`, diff_rounds=`40`, fields=`['accepted_clients', 'cosine_fallback_used', 'cosine_similarity', 'effective_cosine_threshold', 'global_test_f1', 'global_test_fpr', 'rejected_clients', 'selected_clients', 'skipped_update']`
- `seed123_m1-2_scaled_flip_s2p0_robust_tau_0p0.json` vs `seed123_m1-2_scaled_flip_s2p0_robust_tau_0p02.json`: identical_all_rounds=`False`, first_diverge_round=`1`, diff_rounds=`40`, fields=`['accepted_clients', 'cosine_fallback_used', 'cosine_similarity', 'effective_cosine_threshold', 'global_test_f1', 'global_test_fpr', 'rejected_clients', 'selected_clients', 'skipped_update']`
- `seed123_m1-2_stealth_blend_a0p2_robust_tau_0p0.json` vs `seed123_m1-2_stealth_blend_a0p2_robust_tau_0p02.json`: identical_all_rounds=`False`, first_diverge_round=`1`, diff_rounds=`40`, fields=`['accepted_clients', 'cosine_fallback_used', 'cosine_similarity', 'effective_cosine_threshold', 'global_test_f1', 'global_test_fpr', 'rejected_clients', 'selected_clients', 'skipped_update']`
- `seed123_m1-2_stealth_blend_a0p35_robust_tau_0p0.json` vs `seed123_m1-2_stealth_blend_a0p35_robust_tau_0p02.json`: identical_all_rounds=`False`, first_diverge_round=`1`, diff_rounds=`40`, fields=`['accepted_clients', 'cosine_fallback_used', 'cosine_similarity', 'effective_cosine_threshold', 'global_test_f1', 'global_test_fpr', 'rejected_clients', 'selected_clients', 'skipped_update']`
- `seed123_m1-2_stealth_blend_a0p5_robust_tau_0p0.json` vs `seed123_m1-2_stealth_blend_a0p5_robust_tau_0p02.json`: identical_all_rounds=`False`, first_diverge_round=`1`, diff_rounds=`40`, fields=`['accepted_clients', 'cosine_fallback_used', 'cosine_similarity', 'effective_cosine_threshold', 'global_test_f1', 'global_test_fpr', 'rejected_clients', 'selected_clients', 'skipped_update']`
- `seed2026_m1-2_scaled_flip_s0p5_robust_tau_0p0.json` vs `seed2026_m1-2_scaled_flip_s0p5_robust_tau_0p02.json`: identical_all_rounds=`False`, first_diverge_round=`1`, diff_rounds=`40`, fields=`['accepted_clients', 'cosine_fallback_used', 'cosine_similarity', 'effective_cosine_threshold', 'global_test_f1', 'global_test_fpr', 'rejected_clients', 'selected_clients', 'skipped_update']`
- `seed2026_m1-2_scaled_flip_s2p0_robust_tau_0p0.json` vs `seed2026_m1-2_scaled_flip_s2p0_robust_tau_0p02.json`: identical_all_rounds=`False`, first_diverge_round=`1`, diff_rounds=`40`, fields=`['accepted_clients', 'cosine_fallback_used', 'cosine_similarity', 'effective_cosine_threshold', 'global_test_f1', 'global_test_fpr', 'rejected_clients', 'selected_clients', 'skipped_update']`
- `seed2026_m1-2_stealth_blend_a0p2_robust_tau_0p0.json` vs `seed2026_m1-2_stealth_blend_a0p2_robust_tau_0p02.json`: identical_all_rounds=`False`, first_diverge_round=`1`, diff_rounds=`40`, fields=`['accepted_clients', 'cosine_fallback_used', 'cosine_similarity', 'effective_cosine_threshold', 'global_test_f1', 'global_test_fpr', 'rejected_clients', 'selected_clients', 'skipped_update']`
- `seed2026_m1-2_stealth_blend_a0p35_robust_tau_0p0.json` vs `seed2026_m1-2_stealth_blend_a0p35_robust_tau_0p02.json`: identical_all_rounds=`False`, first_diverge_round=`1`, diff_rounds=`40`, fields=`['accepted_clients', 'cosine_fallback_used', 'cosine_similarity', 'effective_cosine_threshold', 'global_test_f1', 'global_test_fpr', 'rejected_clients', 'selected_clients', 'skipped_update']`
- `seed2026_m1-2_stealth_blend_a0p5_robust_tau_0p0.json` vs `seed2026_m1-2_stealth_blend_a0p5_robust_tau_0p02.json`: identical_all_rounds=`False`, first_diverge_round=`1`, diff_rounds=`40`, fields=`['accepted_clients', 'cosine_fallback_used', 'cosine_similarity', 'effective_cosine_threshold', 'global_test_f1', 'global_test_fpr', 'rejected_clients', 'selected_clients', 'skipped_update']`
- `seed42_m1-2_scaled_flip_s0p5_robust_tau_0p0.json` vs `seed42_m1-2_scaled_flip_s0p5_robust_tau_0p02.json`: identical_all_rounds=`False`, first_diverge_round=`1`, diff_rounds=`40`, fields=`['accepted_clients', 'cosine_fallback_used', 'cosine_similarity', 'effective_cosine_threshold', 'global_test_f1', 'global_test_fpr', 'rejected_clients']`
- `seed42_m1-2_scaled_flip_s2p0_robust_tau_0p0.json` vs `seed42_m1-2_scaled_flip_s2p0_robust_tau_0p02.json`: identical_all_rounds=`False`, first_diverge_round=`1`, diff_rounds=`40`, fields=`['accepted_clients', 'cosine_fallback_used', 'cosine_similarity', 'effective_cosine_threshold', 'global_test_f1', 'global_test_fpr', 'rejected_clients']`
- `seed42_m1-2_stealth_blend_a0p2_robust_tau_0p0.json` vs `seed42_m1-2_stealth_blend_a0p2_robust_tau_0p02.json`: identical_all_rounds=`False`, first_diverge_round=`1`, diff_rounds=`40`, fields=`['accepted_clients', 'cosine_fallback_used', 'cosine_similarity', 'effective_cosine_threshold', 'global_test_f1', 'global_test_fpr', 'rejected_clients']`
- `seed42_m1-2_stealth_blend_a0p35_robust_tau_0p0.json` vs `seed42_m1-2_stealth_blend_a0p35_robust_tau_0p02.json`: identical_all_rounds=`False`, first_diverge_round=`1`, diff_rounds=`40`, fields=`['accepted_clients', 'cosine_fallback_used', 'cosine_similarity', 'effective_cosine_threshold', 'global_test_f1', 'global_test_fpr', 'rejected_clients']`
- `seed42_m1-2_stealth_blend_a0p5_robust_tau_0p0.json` vs `seed42_m1-2_stealth_blend_a0p5_robust_tau_0p02.json`: identical_all_rounds=`False`, first_diverge_round=`1`, diff_rounds=`40`, fields=`['accepted_clients', 'cosine_fallback_used', 'cosine_similarity', 'effective_cosine_threshold', 'global_test_f1', 'global_test_fpr', 'rejected_clients']`

## 3. `summary_agg_2` dedup check

- present=`True`, rows=`36`, duplicates=`0`, missing_flag_rows=`0`
