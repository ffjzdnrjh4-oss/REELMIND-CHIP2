## Visibility proxies (mean over clips) per condition

| cond | Watson D mean | D p95 | SSIM p5 | PSNR_Y | supra frac | size ratio |
|---|---|---|---|---|---|---|
| std_a3 | 2.38 | 5.81 | 0.964 | 46.5 | 0.068 | 1.30 |
| std_a4.5 | 3.10 | 7.68 | 0.941 | 44.3 | 0.089 | 1.56 |
| std_a6 | 3.82 | 9.54 | 0.911 | 42.6 | 0.104 | 1.78 |
| std_a8 | 4.85 | 12.23 | 0.864 | 40.5 | 0.118 | 2.04 |
| w_k0.4 | 1.88 | 4.32 | 0.978 | 47.9 | 0.043 | 1.12 |
| w_k0.7 | 2.26 | 4.80 | 0.971 | 46.2 | 0.057 | 1.27 |
| w_k1.1 | 2.89 | 5.47 | 0.955 | 44.0 | 0.097 | 1.52 |
| w_k1.6 | 3.83 | 6.18 | 0.926 | 41.9 | 0.151 | 1.79 |

## Mean Watson D per source (H_W2: spread across sources)

| cond | user | cockatoo | bbb | bikes | max/min |
|---|---|---|---|---|---|
| std_a3 | 2.44 | 0.93 | 3.19 | 3.21 | 3.45 |
| std_a4.5 | 3.01 | 1.13 | 4.28 | 4.40 | 3.88 |
| std_a6 | 3.57 | 1.32 | 5.46 | 5.56 | 4.19 |
| std_a8 | 4.39 | 1.60 | 7.11 | 7.22 | 4.51 |
| w_k0.4 | 1.97 | 1.31 | 2.16 | 2.16 | 1.64 |
| w_k0.7 | 2.33 | 1.84 | 2.46 | 2.45 | 1.34 |
| w_k1.1 | 3.17 | 2.44 | 2.97 | 2.93 | 1.30 |
| w_k1.6 | 4.44 | 3.23 | 3.72 | 3.67 | 1.38 |

## Recovery by condition: blind exact (equal weighting) and closed-set hit (N=1000), per transform; n = 12 clips each

| cond | crf33 | crf36 | abr_x0.5_400k | scale75_crf28 | harsh (crf36+abr) closed-set |
|---|---|---|---|---|---|
| std_a3 | 2 / 9 | 1 / 5 | 5 / 9 | 4 / 11 | 14/24 |
| std_a4.5 | 7 / 12 | 3 / 10 | 8 / 12 | 9 / 12 | 22/24 |
| std_a6 | 10 / 12 | 6 / 12 | 11 / 12 | 12 / 12 | 24/24 |
| std_a8 | 12 / 12 | 9 / 12 | 12 / 12 | 12 / 12 | 24/24 |
| w_k0.4 | 1 / 3 | 0 / 1 | 1 / 5 | 2 / 3 | 6/24 |
| w_k0.7 | 3 / 10 | 3 / 7 | 8 / 11 | 3 / 11 | 18/24 |
| w_k1.1 | 7 / 12 | 4 / 11 | 11 / 12 | 11 / 12 | 23/24 |
| w_k1.6 | 12 / 12 | 8 / 12 | 12 / 12 | 12 / 12 | 24/24 |

(cell = blind exact / closed-set hit)

## H_W1 logistic model (closed-set hit on harsh cells; n=192)

logit P = 1.04 + 1.66*log(D) + -1.50*[watson]; cluster-bootstrap (clips) 95% CI for the Watson coefficient: [-2.88, 0.43]

## H_W3 detector weighting on Watson-embedded files (blind exact, harsh cells crf36+abr + crf33)

- none: 70/144
- mask:1: 66/144
- mask:-1: 47/144
- mask:1 vs none: only-mask:1 3, only-none 7, exact McNemar p = 0.344
- mask:-1 vs none: only-mask:-1 1, only-none 24, exact McNemar p = 1.55e-06

## H_W4 sanity on scale75_crf28, mildest conditions

- std_a3: blind exact 4/12, closed-set 11/12
- w_k0.4: blind exact 2/12, closed-set 3/12
