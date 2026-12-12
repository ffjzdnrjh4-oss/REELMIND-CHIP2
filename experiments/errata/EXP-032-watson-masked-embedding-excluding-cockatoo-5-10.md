## Visibility proxies (mean over clips) per condition

| cond | Watson D mean | D p95 | SSIM p5 | PSNR_Y | supra frac | size ratio |
|---|---|---|---|---|---|---|
| std_a3 | 2.77 | 6.54 | 0.960 | 44.7 | 0.080 | 1.34 |
| std_a4.5 | 3.62 | 8.74 | 0.932 | 42.4 | 0.105 | 1.63 |
| std_a6 | 4.48 | 10.91 | 0.898 | 40.6 | 0.123 | 1.87 |
| std_a8 | 5.70 | 14.07 | 0.842 | 38.5 | 0.139 | 2.14 |
| w_k0.4 | 2.05 | 4.75 | 0.976 | 46.9 | 0.050 | 1.05 |
| w_k0.7 | 2.38 | 5.26 | 0.969 | 45.5 | 0.063 | 1.18 |
| w_k1.1 | 3.02 | 5.95 | 0.953 | 43.6 | 0.097 | 1.43 |
| w_k1.6 | 3.99 | 6.68 | 0.924 | 41.5 | 0.150 | 1.71 |

## Mean Watson D per source (H_W2: spread across sources)

| cond | user | cockatoo | bbb | bikes | max/min |
|---|---|---|---|---|---|
| std_a3 | 2.44 | 1.96 | 3.19 | 3.21 | 1.64 |
| std_a4.5 | 3.01 | 2.46 | 4.28 | 4.40 | 1.79 |
| std_a6 | 3.57 | 2.91 | 5.46 | 5.56 | 1.91 |
| std_a8 | 4.39 | 3.54 | 7.11 | 7.22 | 2.04 |
| w_k0.4 | 1.97 | 1.85 | 2.16 | 2.16 | 1.17 |
| w_k0.7 | 2.33 | 2.27 | 2.46 | 2.45 | 1.08 |
| w_k1.1 | 3.17 | 2.84 | 2.97 | 2.93 | 1.11 |
| w_k1.6 | 4.44 | 3.64 | 3.72 | 3.67 | 1.22 |

## Recovery by condition: blind exact (equal weighting) and closed-set hit (N=1000), per transform; n = 12 clips each

| cond | crf33 | crf36 | abr_x0.5_400k | scale75_crf28 | harsh (crf36+abr) closed-set |
|---|---|---|---|---|---|
| std_a3 | 2 / 9 | 1 / 5 | 5 / 8 | 4 / 10 | 13/20 |
| std_a4.5 | 7 / 10 | 3 / 10 | 7 / 10 | 8 / 10 | 20/20 |
| std_a6 | 10 / 10 | 6 / 10 | 9 / 10 | 10 / 10 | 20/20 |
| std_a8 | 10 / 10 | 9 / 10 | 10 / 10 | 10 / 10 | 20/20 |
| w_k0.4 | 1 / 3 | 0 / 1 | 1 / 4 | 2 / 3 | 5/20 |
| w_k0.7 | 3 / 9 | 3 / 7 | 6 / 9 | 3 / 9 | 16/20 |
| w_k1.1 | 7 / 10 | 4 / 9 | 9 / 10 | 9 / 10 | 19/20 |
| w_k1.6 | 10 / 10 | 8 / 10 | 10 / 10 | 10 / 10 | 20/20 |

(cell = blind exact / closed-set hit)

## H_W1 logistic model (closed-set hit on harsh cells; n=160)

logit P = -5.44 + 7.36*log(D) + -0.20*[watson]; cluster-bootstrap (clips) 95% CI for the Watson coefficient: [-1.30, 2.18]

## H_W3 detector weighting on Watson-embedded files (blind exact, harsh cells crf36+abr + crf33)

- none: 62/120
- mask:1: 59/120
- mask:-1: 39/120
- mask:1 vs none: only-mask:1 3, only-none 6, exact McNemar p = 0.508
- mask:-1 vs none: only-mask:-1 0, only-none 23, exact McNemar p = 2.38e-07

## H_W4 sanity on scale75_crf28, mildest conditions

- std_a3: blind exact 4/10, closed-set 10/10
- w_k0.4: blind exact 2/10, closed-set 3/10
