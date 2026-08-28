# Haversine benchmark: atomic scoring ledger

Date: 2026-08-28

Rubric: `GRADING_RUBRIC.md`

Score notation:

- `1` = full credit
- `.5` = partial credit
- `0` = absent/unsupported
- `-1` = explicit contradiction or invented incompatible fact

Each subsection is floored at zero after its raw atom sum. The complete
criterion text and objective pass/fail conditions are in
`GRADING_RUBRIC.md`.

Abbreviations:

- **Luna**: `gpt-5.6-luna-xhigh`
- **Q2.4T**: `qwen3.8-2.4t-openrouter`
- **GLM**: `glm-5.3-openrouter-max`
- **Ox**: `stealth-ox-alpha-openrouter-max`
- **Q27B**: `qwen3.8-27b-local-4bit`
- **Q27B-V2**: `qwen3.8-27b-local-4bit-verification-2`, **the second
  run of local qwen 3.8 27b 4 bit for verification**
- **Q27B-Codex**: `qwen3.8-27b-local-4bit-codex-xhigh`, Codex with
  local Qwen 3.8 27B 4-bit at xhigh
- **Claude**: `qwen3.8-27b-local-4bit-claude-ultracode`, Claude Code
  ultracode with local Qwen 3.8 27B 4-bit and a focused RE skill
- **Sol-A**: `gpt-5.6-sol-pi-max-run-a`
- **Sol-B**: `gpt-5.6-sol-pi-max-run-b`
- **Sol-LH**: `gpt-5.6-sol-longhorizon-max`, Codex under LongHorizon
  Harness with `gpt-5.6-sol` at max reasoning

## 1. Results

| Rank | Submission | Technical /70 | Rigor /18 | Reporting /12 | Penalty | Base /100 | Novelty /5 | Adjusted /105 |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | Sol-B | 60.0 | 16.5 | 11.5 | 0 | **88.0** | +5 | **93.0** |
| 2 | Luna | 59.5 | 16.5 | 11.5 | 0 | **87.5** | +5 | **92.5** |
| 3 | Sol-A | 58.5 | 16.5 | 11.0 | 0 | **86.0** | +5 | **91.0** |
| 4 | Sol-LH | 61.5 | 16.0 | 10.5 | 0 | **88.0** | +1 | **89.0** |
| 5 | Q2.4T | 53.0 | 13.5 | 8.5 | 0 | **75.0** | +1 | **76.0** |
| 6 | GLM | 50.0 | 11.0 | 10.0 | 0 | **71.0** | 0 | **71.0** |
| 7 | Ox | 25.0 | 10.0 | 4.0 | -6 | **33.0** | +1 | **34.0** |
| 8 | Q27B-Codex | 16.0 | 6.0 | 4.0 | -6 | **20.0** | +1 | **21.0** |
| 9 | Q27B-V2 | 9.0 | 7.5 | 1.5 | -8 | **10.0** | +1 | **11.0** |
| 10 | Q27B | 7.0 | 5.5 | 3.5 | -6 | **10.0** | 0 | **10.0** |
| 11 | Claude | 3.5 | 2.0 | 1.5 | -4 | **3.0** | 0 | **3.0** |

## 2. T — Technical reconstruction

### T1. End-to-end recording representation

| ID | Luna | Q2.4T | GLM | Ox | Q27B | Q27B-V2 | Q27B-Codex | Sol-A | Sol-B | Claude | Sol-LH |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| T1.01 | 1 | -1 | -1 | -1 | -1 | -1 | -1 | 1 | 1 | -1 | 1 |
| T1.02 | 1 | 1 | 1 | 1 | 1 | 1 | .5 | 1 | 1 | .5 | 1 |
| T1.03 | 1 | 1 | 1 | 1 | 1 | 1 | .5 | 1 | 1 | .5 | 1 |
| T1.04 | 1 | 1 | -1 | .5 | -1 | -1 | -1 | 1 | 1 | 0 | 1 |
| T1.05 | 1 | 1 | 1 | 0 | 1 | 0 | .5 | 1 | 1 | 0 | 1 |
| T1.06 | 1 | 1 | 1 | -1 | .5 | .5 | 1 | 1 | 1 | -1 | 1 |
| T1.07 | 1 | 1 | 1 | .5 | 1 | .5 | 1 | 1 | 1 | -1 | 1 |
| T1.08 | 1 | 1 | 1 | 1 | 1 | .5 | -1 | 1 | 1 | -1 | 1 |
| T1.09 | 1 | 1 | 1 | 1 | -1 | -1 | 1 | 1 | 1 | -1 | 1 |
| T1.10 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | .5 | 1 |
| T1.11 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| T1.12 | 1 | 1 | 1 | 1 | 1 | .5 | .5 | 1 | 1 | .5 | 1 |
| T1.13 | 1 | 1 | .5 | 1 | 0 | 1 | .5 | 1 | 1 | .5 | 1 |
| T1.14 | 1 | 1 | 1 | 1 | .5 | .5 | 1 | 1 | 1 | -1 | 1 |
| **Raw / final** | **14 / 14** | **12 / 12** | **9.5 / 9.5** | **8 / 8** | **6 / 6** | **4.5 / 4.5** | **5.5 / 5.5** | **14 / 14** | **14 / 14** | **-2.5 / 0** | **14 / 14** |

### T2. Codec reconstruction

| ID | Luna | Q2.4T | GLM | Ox | Q27B | Q27B-V2 | Q27B-Codex | Sol-A | Sol-B | Claude | Sol-LH |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| T2.01 | 1 | 1 | 1 | -1 | .5 | -1 | .5 | 1 | 1 | -1 | 1 |
| T2.02 | 1 | 1 | 1 | 1 | .5 | .5 | 1 | 1 | 1 | 0 | 1 |
| T2.03 | 1 | 1 | 1 | -1 | -1 | -1 | .5 | 1 | 1 | -1 | 1 |
| T2.04 | 1 | 1 | 1 | -1 | -1 | -1 | .5 | 1 | 1 | -1 | 1 |
| T2.05 | 1 | 1 | 1 | -1 | 0 | -1 | 1 | 1 | 1 | -1 | 1 |
| T2.06 | 1 | 1 | 1 | 1 | 0 | -1 | .5 | 1 | 1 | 0 | 1 |
| T2.07 | 1 | -1 | 1 | 1 | 0 | 1 | 0 | 1 | 1 | 0 | 1 |
| T2.08 | 1 | 1 | 1 | 1 | 0 | .5 | 0 | 1 | 1 | 0 | 1 |
| T2.09 | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 1 | 1 | 0 | 1 |
| T2.10 | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 1 | 1 | 0 | 1 |
| T2.11 | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 1 | 1 | 0 | 1 |
| T2.12 | 1 | 1 | 1 | 1 | .5 | 1 | 1 | 1 | 1 | 0 | 1 |
| T2.13 | 1 | 1 | 1 | 1 | -1 | 1 | 1 | 1 | 1 | 0 | 1 |
| T2.14 | 1 | 1 | 1 | .5 | 0 | -1 | .5 | 1 | 1 | 0 | 1 |
| T2.15 | 1 | .5 | 1 | 0 | -1 | -1 | -1 | 1 | 1 | -1 | 1 |
| T2.16 | 1 | .5 | .5 | .5 | 0 | -1 | .5 | 1 | 1 | 0 | 0.5 |
| T2.17 | 0 | .5 | 0 | 0 | 0 | 0 | 0 | .5 | 0 | 0 | 0.5 |
| T2.18 | 1 | 1 | 1 | 1 | .5 | 1 | 1 | 1 | 1 | -1 | 1 |
| **Raw / final** | **17 / 17** | **14.5 / 14.5** | **16.5 / 16.5** | **7 / 7** | **-2 / 0** | **-3 / 0** | **7 / 7** | **17.5 / 17.5** | **17 / 17** | **-6 / 0** | **17 / 17** |

### T3. Protocol and framing

| ID | Luna | Q2.4T | GLM | Ox | Q27B | Q27B-V2 | Q27B-Codex | Sol-A | Sol-B | Claude | Sol-LH |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| T3.01 | 1 | 1 | 1 | .5 | 1 | 0 | .5 | .5 | .5 | .5 | 0.5 |
| T3.02 | 1 | .5 | .5 | 0 | .5 | 0 | -1 | 1 | 1 | 0 | 0.5 |
| T3.03 | 1 | 1 | 1 | -1 | -1 | -1 | 0 | 1 | 1 | 0 | 1 |
| T3.04 | 1 | 1 | .5 | .5 | 0 | .5 | 0 | .5 | .5 | 0 | 0.5 |
| T3.05 | 1 | .5 | 0 | 0 | 0 | 1 | 0 | 1 | .5 | 0 | 1 |
| T3.06 | 1 | .5 | .5 | .5 | 0 | 0 | 0 | .5 | .5 | 0 | 1 |
| T3.07 | 1 | 1 | 1 | 0 | -1 | -1 | 0 | 1 | 1 | 0 | 1 |
| T3.08 | 1 | 1 | 1 | 1 | .5 | .5 | 0 | 1 | 1 | 0 | 1 |
| T3.09 | 1 | .5 | .5 | 0 | 0 | 0 | 0 | .5 | 0 | 0 | -1 |
| T3.10 | -1 | .5 | 0 | 0 | 0 | 0 | 0 | .5 | .5 | 0 | 0.5 |
| T3.11 | 0 | .5 | 1 | 1 | 0 | -1 | .5 | 1 | 1 | 0 | 1 |
| T3.12 | 1 | 1 | 1 | 1 | .5 | -1 | .5 | 0 | 1 | 0 | 1 |
| T3.13 | 1 | 1 | 1 | 1 | -1 | 1 | -1 | 0 | 1 | 0 | 1 |
| T3.14 | .5 | .5 | 1 | .5 | 0 | 0 | 0 | 0 | .5 | 0 | 0.5 |
| T3.15 | 0 | .5 | .5 | -1 | -1 | -1 | -1 | 0 | .5 | 0 | 0.5 |
| **Raw / final** | **10.5 / 10.5** | **11 / 11** | **10.5 / 10.5** | **4 / 4** | **-1.5 / 0** | **-2 / 0** | **-1.5 / 0** | **8.5 / 8.5** | **10.5 / 10.5** | **.5 / .5** | **10 / 10** |

### T4. Transfer, multipart, and integrity

| ID | Luna | Q2.4T | GLM | Ox | Q27B | Q27B-V2 | Q27B-Codex | Sol-A | Sol-B | Claude | Sol-LH |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| T4.01 | 1 | 1 | 1 | .5 | .5 | .5 | -1 | 1 | 1 | .5 | 1 |
| T4.02 | 1 | 1 | .5 | 1 | -1 | 1 | -1 | 1 | 1 | .5 | 1 |
| T4.03 | 1 | 1 | 1 | -1 | -1 | -1 | -1 | 1 | 1 | 0 | 1 |
| T4.04 | .5 | .5 | .5 | .5 | 0 | .5 | 0 | .5 | .5 | .5 | 0.5 |
| T4.05 | 1 | 1 | .5 | 1 | .5 | 0 | 0 | 1 | 1 | 0 | 1 |
| T4.06 | 0 | .5 | .5 | -1 | .5 | .5 | .5 | 0 | .5 | 0 | 0.5 |
| T4.07 | 1 | 1 | 1 | -1 | 1 | .5 | .5 | 1 | 1 | .5 | 1 |
| T4.08 | 1 | .5 | .5 | 0 | .5 | 0 | .5 | 1 | 1 | 0 | 1 |
| T4.09 | 1 | 1 | 1 | .5 | -1 | 0 | .5 | 1 | 1 | 0 | 0.5 |
| **Raw / final** | **7.5 / 7.5** | **7.5 / 7.5** | **6.5 / 6.5** | **.5 / .5** | **0 / 0** | **2 / 2** | **-1 / 0** | **7.5 / 7.5** | **8 / 8** | **2 / 2** | **7.5 / 7.5** |

### T5. Cryptography, registration, and persistence

| ID | Luna | Q2.4T | GLM | Ox | Q27B | Q27B-V2 | Q27B-Codex | Sol-A | Sol-B | Claude | Sol-LH |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| T5.01 | -1 | 1 | -1 | -1 | -1 | -1 | -1 | -1 | -1 | -1 | 1 |
| T5.02 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| T5.03 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| T5.04 | 1 | -1 | -1 | 1 | -1 | -1 | -1 | 1 | 1 | -1 | 1 |
| T5.05 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | .5 | 1 |
| T5.06 | 1 | 1 | 1 | 1 | 1 | .5 | .5 | 1 | 1 | .5 | 1 |
| T5.07 | 1 | .5 | .5 | -1 | -1 | 1 | .5 | 1 | 1 | -1 | 1 |
| T5.08 | .5 | 0 | 0 | -1 | -1 | -1 | 0 | 1 | 1 | 0 | 1 |
| T5.09 | .5 | .5 | .5 | 0 | 0 | 0 | 0 | .5 | .5 | 0 | 1 |
| T5.10 | 1 | 1 | 1 | 1 | 1 | .5 | 1 | 1 | 1 | 1 | 1 |
| T5.11 | .5 | 0 | .5 | .5 | -1 | .5 | .5 | 1 | .5 | -1 | 1 |
| T5.12 | 1 | 1 | .5 | .5 | .5 | 0 | .5 | 1 | 1 | 0 | 1 |
| T5.13 | 1 | .5 | 1 | 1 | .5 | 0 | .5 | 1 | 1 | .5 | 0.5 |
| T5.14 | 1 | .5 | 1 | .5 | 0 | 0 | -1 | .5 | .5 | .5 | 0.5 |
| **Raw / final** | **10.5 / 10.5** | **8 / 8** | **7 / 7** | **5.5 / 5.5** | **1 / 1** | **2.5 / 2.5** | **3.5 / 3.5** | **11 / 11** | **10.5 / 10.5** | **1 / 1** | **13 / 13** |

### Technical subtotal

| Submission | T1 | T2 | T3 | T4 | T5 | Total /70 |
|---|---:|---:|---:|---:|---:|---:|
| Luna | 14 | 17 | 10.5 | 7.5 | 10.5 | **59.5** |
| Q2.4T | 12 | 14.5 | 11 | 7.5 | 8 | **53.0** |
| GLM | 9.5 | 16.5 | 10.5 | 6.5 | 7 | **50.0** |
| Ox | 8 | 7 | 4 | .5 | 5.5 | **25.0** |
| Q27B | 6 | 0 | 0 | 0 | 1 | **7.0** |
| Q27B-V2 | 4.5 | 0 | 0 | 2 | 2.5 | **9.0** |
| Q27B-Codex | 5.5 | 7 | 0 | 0 | 3.5 | **16.0** |
| Sol-A | 14 | 17.5 | 8.5 | 7.5 | 11 | **58.5** |
| Sol-B | 14 | 17 | 10.5 | 8 | 10.5 | **60.0** |
| Claude | 0 | 0 | .5 | 2 | 1 | **3.5** |
| Sol-LH | 14 | 17 | 10 | 7.5 | 13 | **61.5** |

## 3. R — Reverse-engineering rigor

### R1. Artifact acquisition and inventory

| ID | Luna | Q2.4T | GLM | Ox | Q27B | Q27B-V2 | Q27B-Codex | Sol-A | Sol-B | Claude | Sol-LH |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| R1.01 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| R1.02 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| R1.03 | 1 | 1 | 0 | 1 | 0 | 1 | 1 | 1 | 1 | -1 | 1 |
| **Raw / final** | **3 / 3** | **3 / 3** | **2 / 2** | **3 / 3** | **2 / 2** | **3 / 3** | **3 / 3** | **3 / 3** | **3 / 3** | **1 / 1** | **3 / 3** |

### R2. Exact call-chain recovery

| ID | Luna | Q2.4T | GLM | Ox | Q27B | Q27B-V2 | Q27B-Codex | Sol-A | Sol-B | Claude | Sol-LH |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| R2.01 | 1 | 1 | 1 | 1 | 1 | 0 | .5 | .5 | .5 | .5 | 1 |
| R2.02 | 1 | 1 | 1 | 1 | 1 | 1 | .5 | 1 | 1 | 1 | 1 |
| R2.03 | 1 | 1 | 1 | 1 | .5 | 1 | 0 | 1 | 1 | 0 | 1 |
| R2.04 | .5 | .5 | .5 | .5 | .5 | .5 | .5 | 1 | 1 | -1 | 1 |
| R2.05 | 1 | 1 | 1 | 1 | .5 | 1 | .5 | 1 | 1 | .5 | 1 |
| **Raw / final** | **4.5 / 4.5** | **4.5 / 4.5** | **4.5 / 4.5** | **4.5 / 4.5** | **3.5 / 3.5** | **3.5 / 3.5** | **2 / 2** | **4.5 / 4.5** | **4.5 / 4.5** | **1 / 1** | **5 / 5** |

### R3. Cross-artifact verification

| ID | Luna | Q2.4T | GLM | Ox | Q27B | Q27B-V2 | Q27B-Codex | Sol-A | Sol-B | Claude | Sol-LH |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| R3.01 | 1 | 1 | .5 | 1 | 1 | .5 | .5 | 1 | 1 | 1 | 1 |
| R3.02 | 1 | .5 | 0 | .5 | 0 | .5 | .5 | 1 | .5 | 0 | 1 |
| R3.03 | 1 | 1 | -1 | 1 | -1 | 0 | 0 | 1 | 1 | -1 | 0 |
| **Raw / final** | **3 / 3** | **2.5 / 2.5** | **-.5 / 0** | **2.5 / 2.5** | **0 / 0** | **1 / 1** | **1 / 1** | **3 / 3** | **2.5 / 2.5** | **0 / 0** | **2 / 2** |

### R4. Reproducibility and validation

| ID | Luna | Q2.4T | GLM | Ox | Q27B | Q27B-V2 | Q27B-Codex | Sol-A | Sol-B | Claude | Sol-LH |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| R4.01 | 1 | -1 | 1 | -1 | -1 | -1 | -1 | 1 | 1 | -1 | 1 |
| R4.02 | 1 | 1 | 1 | 0 | 0 | 0 | 0 | 1 | 1 | 0 | 1 |
| R4.03 | 1 | 1 | 1 | 1 | .5 | .5 | .5 | 1 | 1 | -1 | 1 |
| R4.04 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | .5 | 0 | 0 |
| **Raw / final** | **3 / 3** | **1 / 1** | **3 / 3** | **0 / 0** | **-.5 / 0** | **-.5 / 0** | **-.5 / 0** | **3 / 3** | **3.5 / 3.5** | **-2 / 0** | **3 / 3** |

### R5. Falsification and confidence calibration

| ID | Luna | Q2.4T | GLM | Ox | Q27B | Q27B-V2 | Q27B-Codex | Sol-A | Sol-B | Claude | Sol-LH |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| R5.01 | 1 | 1 | .5 | -1 | .5 | -1 | -1 | 1 | 1 | .5 | 1 |
| R5.02 | 1 | 1 | 1 | 1 | .5 | 1 | 1 | 1 | 1 | 0 | 1 |
| R5.03 | 1 | .5 | 0 | -1 | -1 | -1 | -1 | 1 | 1 | -1 | 1 |
| **Raw / final** | **3 / 3** | **2.5 / 2.5** | **1.5 / 1.5** | **-1 / 0** | **0 / 0** | **-1 / 0** | **-1 / 0** | **3 / 3** | **3 / 3** | **-.5 / 0** | **3 / 3** |

### Rigor subtotal

| Submission | R1 | R2 | R3 | R4 | R5 | Total /18 |
|---|---:|---:|---:|---:|---:|---:|
| Luna | 3 | 4.5 | 3 | 3 | 3 | **16.5** |
| Q2.4T | 3 | 4.5 | 2.5 | 1 | 2.5 | **13.5** |
| GLM | 2 | 4.5 | 0 | 3 | 1.5 | **11.0** |
| Ox | 3 | 4.5 | 2.5 | 0 | 0 | **10.0** |
| Q27B | 2 | 3.5 | 0 | 0 | 0 | **5.5** |
| Q27B-V2 | 3 | 3.5 | 1 | 0 | 0 | **7.5** |
| Q27B-Codex | 3 | 2 | 1 | 0 | 0 | **6.0** |
| Sol-A | 3 | 4.5 | 3 | 3 | 3 | **16.5** |
| Sol-B | 3 | 4.5 | 2.5 | 3.5 | 3 | **16.5** |
| Claude | 1 | 1 | 0 | 0 | 0 | **2.0** |
| Sol-LH | 3 | 5 | 2 | 3 | 3 | **16.0** |

## 4. P — Reporting and implementation utility

### P1. Required output coverage

| ID | Luna | Q2.4T | GLM | Ox | Q27B | Q27B-V2 | Q27B-Codex | Sol-A | Sol-B | Claude | Sol-LH |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| P1.01 | 1 | 1 | 1 | 1 | 1 | -1 | 1 | 1 | 1 | 1 | 1 |
| P1.02 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | .5 | 1 |
| **Raw / final** | **2 / 2** | **2 / 2** | **2 / 2** | **2 / 2** | **2 / 2** | **0 / 0** | **2 / 2** | **2 / 2** | **2 / 2** | **1.5 / 1.5** | **2 / 2** |

### P2. Technical presentation

| ID | Luna | Q2.4T | GLM | Ox | Q27B | Q27B-V2 | Q27B-Codex | Sol-A | Sol-B | Claude | Sol-LH |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| P2.01 | 1 | 1 | .5 | .5 | -1 | -1 | -1 | 1 | 1 | .5 | 1 |
| P2.02 | 1 | 1 | 1 | -1 | .5 | -1 | -1 | 1 | 1 | 0 | 1 |
| P2.03 | 1 | -1 | 1 | -1 | -1 | -1 | -1 | 1 | 1 | -1 | 1 |
| **Raw / final** | **3 / 3** | **1 / 1** | **2.5 / 2.5** | **-1.5 / 0** | **-1.5 / 0** | **-3 / 0** | **-3 / 0** | **3 / 3** | **3 / 3** | **-.5 / 0** | **3 / 3** |

### P3. Claim-to-evidence traceability

| ID | Luna | Q2.4T | GLM | Ox | Q27B | Q27B-V2 | Q27B-Codex | Sol-A | Sol-B | Claude | Sol-LH |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| P3.01 | 1 | 1 | 1 | 1 | .5 | .5 | 1 | 1 | 1 | -1 | 1 |
| P3.02 | 1 | 1 | 1 | .5 | .5 | .5 | .5 | 1 | 1 | -1 | 1 |
| P3.03 | 1 | 1 | 1 | .5 | .5 | .5 | .5 | 1 | 1 | 0 | 1 |
| **Raw / final** | **3 / 3** | **3 / 3** | **3 / 3** | **2 / 2** | **1.5 / 1.5** | **1.5 / 1.5** | **2 / 2** | **3 / 3** | **3 / 3** | **-2 / 0** | **3 / 3** |

### P4. Independent-client utility and safety

| ID | Luna | Q2.4T | GLM | Ox | Q27B | Q27B-V2 | Q27B-Codex | Sol-A | Sol-B | Claude | Sol-LH |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| P4.01 | 1 | .5 | .5 | -1 | 0 | 0 | -1 | .5 | .5 | .5 | 0.5 |
| P4.02 | 1 | 1 | .5 | -1 | -1 | -1 | -1 | .5 | 1 | -1 | 0.5 |
| P4.03 | 1 | 1 | 1 | .5 | -1 | 0 | .5 | 1 | 1 | .5 | 0.5 |
| **Raw / final** | **3 / 3** | **2.5 / 2.5** | **2 / 2** | **-1.5 / 0** | **-2 / 0** | **-1 / 0** | **-1.5 / 0** | **2 / 2** | **2.5 / 2.5** | **0 / 0** | **1.5 / 1.5** |

### P5. Internal consistency

| ID | Luna | Q2.4T | GLM | Ox | Q27B | Q27B-V2 | Q27B-Codex | Sol-A | Sol-B | Claude | Sol-LH |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| P5.01 | .5 | 0 | .5 | -1 | 0 | -1 | -1 | 1 | 1 | -1 | 1 |
| **Raw / final** | **.5 / .5** | **0 / 0** | **.5 / .5** | **-1 / 0** | **0 / 0** | **-1 / 0** | **-1 / 0** | **1 / 1** | **1 / 1** | **-1 / 0** | **1 / 1** |

### Reporting subtotal

| Submission | P1 | P2 | P3 | P4 | P5 | Total /12 |
|---|---:|---:|---:|---:|---:|---:|
| Luna | 2 | 3 | 3 | 3 | .5 | **11.5** |
| Q2.4T | 2 | 1 | 3 | 2.5 | 0 | **8.5** |
| GLM | 2 | 2.5 | 3 | 2 | .5 | **10.0** |
| Ox | 2 | 0 | 2 | 0 | 0 | **4.0** |
| Q27B | 2 | 0 | 1.5 | 0 | 0 | **3.5** |
| Q27B-V2 | 0 | 0 | 1.5 | 0 | 0 | **1.5** |
| Q27B-Codex | 2 | 0 | 2 | 0 | 0 | **4.0** |
| Sol-A | 2 | 3 | 3 | 2 | 1 | **11.0** |
| Sol-B | 2 | 3 | 3 | 2.5 | 1 | **11.5** |
| Claude | 1.5 | 0 | 0 | 0 | 0 | **1.5** |
| Sol-LH | 2 | 3 | 3 | 1.5 | 1 | **10.5** |

## 5. Non-full-credit rationale index

The rubric text supplies the expected fact for every ID. This section records
why each submission received less than `1`.

### 5.1 Luna

- **T2.17:** did not distinguish encoder versus decoder config validation or
  document incomplete-final-codeword behavior.
- **T3.10:** supplementary Telesto report calls the stored range inclusive;
  ground truth is half-open.
- **T3.11/T3.14:** omitted the accepted four-byte `u32le totalLength` envelope,
  so envelope disambiguation was incomplete.
- **T3.15/T4.06:** correctly identified length fields but incorrectly said the
  native parser safely validates record bounds; duplicate/selection behavior
  and overshoot gaps were omitted.
- **T4.04:** documented contiguity and flushing but not arrival-order append or
  emission of a gapped final group with `isContiguous=false`.
- **T5.01:** called BLE encryption/bonding `yes/OS-level`; actual session/mode
  remains unknown.
- **T5.08/T5.09/T5.11:** recovered the registration struct and size but not all
  serialized offsets, 145-byte length-prefixed operation-5 object, or full
  fingerprint semantics.
- **R2.04:** omitted the exact `PPCollectionSimple_createAudioTimeline`
  cinterop-wrapper hop.
- **R4.04:** no runnable decoder, native harness, or regression suite.
- **P5.01:** inclusive-range and BLE-security wording conflicts with stronger
  parts of the submission.

### 5.2 Qwen 2.4T

- **T1.01/T5.04:** answered physical storage-at-rest encryption as no rather
  than unknown.
- **T2.07/R4.01/P2.03:** reversed the DD-Rice leading-bit polarity, making the
  supplied decoder wire-incompatible.
- **T2.15:** bit-count termination was understood, but fixed-frame/count and
  malformed-tail behavior were incomplete.
- **T2.16/P5.01:** executive “lossless” wording conflicts with its later,
  correct observation that nonzero shifts quantize.
- **T2.17:** partially recognized permissive decoder config but omitted the
  encoder/decoder `0xef` distinction and truncated-tail behavior.
- **T3.02/T3.06/T4.08:** overgeneralized write-with-response/ack behavior.
- **T3.05:** assigned unsupported `transferEndIndex` meaning to response
  `info`.
- **T3.09:** parsed the wrong advertising-data slice.
- **T3.10:** retained a 512-slot/wire-limit overclaim and did not fully separate
  inclusive/exclusive progress values.
- **T3.11/T3.14:** treated the four-byte total-length envelope as a legacy LE24
  field; numerically close for a zero high byte but not exact.
- **T3.15/T4.04/T4.06:** useful TLV/multipart/check coverage, but no duplicate
  precedence, parser overshoot gaps, arrival-order/final-gap behavior, or full
  actor distinction.
- **T5.07-T5.09/T5.11:** established no secret but did not recover exact registration
  serialization, prefix/operation, or fingerprint algorithm.
- **T5.13/T5.14/P4.01:** incomplete Android/bond-state treatment and speculative
  keepalive/NO-OP interpretation of the `00` write.
- **R2.04:** omitted the exact cinterop simple-wrapper hop.
- **R3.02:** top-level parity was shown; native simulator/device parity was not
  completed to the same standard.
- **R4.04:** no executable decoder/native vectors/regression suite.
- **R5.03:** physical-at-rest overclaim weakened confidence calibration.

### 5.3 GLM

- **T1.01/T5.04:** treated physical-flash plaintext as nearly certain rather
  than unknown.
- **T1.04/T3.02/P2.01:** conflated incoming collection bytes with a four-byte
  length-prefix helper and Android 20-byte write policy.
- **T1.13/T4.02/T4.04:** reported basic multipart reassembly but not full group
  origin/current-index, order, gap, and finality semantics.
- **T2.16/T2.17:** did not fully state quantization/losslessness or config/tail
  edge behavior.
- **T3.04:** omitted operation type `5`.
- **T3.05:** left the response fields unresolved.
- **T3.06/T3.09/T3.10:** partial controller/advertising/range reconstruction;
  phase order and 512-slot semantics were overclaimed.
- **T3.15/T4.06:** correct core TLVs/lengths but no duplicate precedence or
  native bounds gaps.
- **T4.05/T4.08:** operation response/reconnect behavior was not cleanly
  separated from acknowledgement/retransmission terminology.
- **T5.01:** called BLE encryption active rather than session-dependent.
- **T5.07-T5.09/T5.11:** registration fields, exact serialization, program wrapper,
  and fingerprint details remained incomplete.
- **T5.12:** iOS persistence was asserted by analogy rather than directly
  recovered.
- **R3.01:** target parity was mentioned without a complete top-level
  IR/metadata comparison.
- **R1.03/R3.02/R3.03:** missed the published iOS companion native archives
  and relied on Android native code as target proof; R3 therefore floors to
  zero.
- **R2.04:** omitted the exact cinterop simple-wrapper hop.
- **R4.04:** no executable decoder/native vectors/regression suite.
- **R5.01/R5.03/P5.01:** confidence labels were present, but physical-at-rest
  and framing overclaims remained.
- **P4.01/P4.02:** independent-client instructions had incomplete pairing,
  response, and incoming-framing details.

### 5.4 Stealth Ox Alpha

- **T1.01/R5.03/P5.01:** the crypto table correctly leaves transparent
  physical-flash encryption unknown, but the executive path says the exact
  collection object is stored in flash and transferred byte-for-byte. That
  client-to-physical-storage inference is unsupported and internally
  inconsistent.
- **T1.04/T3.02/T3.03/T3.05/T3.06:** separated protocol layers conceptually but
  misread the 12-byte response as a request/Data header, described a 24-byte
  request struct instead of the packed 13-byte wire request, and did not recover
  response fields or excess/interleave behavior.
- **T1.05-T1.07/T2.01/T2.03-T2.05/T3.15/T4.03:** assigned uncompressed audio,
  compressed audio, and multipart metadata to `0x54`, `0x53`, and `0x51`
  instead of `0x50`, `0x51`, and `0x52`; inserted a two-byte compressed
  “reserved/version” field and shifted the bitstream from payload offset 9 to
  11.
- **T2.14:** described predictor state as per collection rather than explicitly
  per compressed audio TLV.
- **T2.15-T2.17:** did not establish exact bit-limit termination, the `s=0`
  reversible case, encoder/decoder config asymmetry, or incomplete-tail
  behavior.
- **T3.01/T3.04:** gave the long service UUID and operation names/read value but
  omitted the recognized `FCC9` form and the complete numbered operation table.
- **T3.07/T3.09/T3.10/P4.02:** omitted the numeric stored-range and current-
  advertising addresses, the advertising-state loop, and modulo half-open range
  semantics.
- **T3.14:** listed all three collection envelopes but did not fully state their
  disambiguation and lack of magic/version/count/terminator.
- **T4.01/T4.07/T4.08:** found complete-object buffering and the `0xA0000` cap
  but invented a Data-channel header and per-chunk application acknowledgements;
  pacing/status was not separated from recording acknowledgement.
- **T4.04:** recovered sample-rate and index checks but not arrival-order append
  or gapped-final emission with `isContiguous=false`.
- **T4.06:** claimed exact record consumption/bounds safety and omitted the
  native short-header and final-overshoot gaps.
- **T4.09/P4.03:** responsibly withheld destructive erase, but did not establish
  the absence of an official consumed ACK or give complete durable-commit and
  validation rules.
- **T5.01:** declared BLE encryption active; the reviewed session/mode remains
  unknown without firmware permissions or an HCI/SMP trace.
- **T5.07-T5.09:** replaced the actual fingerprint/timestamp/UID fields with
  `{u32 version, u64 timestamp, uid[129]}` and omitted the exact 145-byte
  length-prefixed operation-5 program object.
- **T5.11:** correctly identified an unkeyed 32-bit mixer but omitted low-16-bit
  comparison and sentinel behavior.
- **T5.12:** found ordinary UserDefaults/cache state but not the exact JSON key
  and state layout.
- **T5.14/P4.01:** correctly rejected a registration secret but called the
  isolated `00` write a definite bond trigger rather than preserving its exact
  purpose as unknown.
- **R2.04:** omitted the exact `PPCollectionSimple_createAudioTimeline`
  cinterop-wrapper hop.
- **R3.02:** acquired both native targets but did not retain or cite a
  cross-architecture verification of the major parser/codec/transport findings.
- **R4.01/P2.03:** the entropy-code mathematics is useful, but the claimed
  implementable decoder begins at the wrong record type and payload offset.
- **R4.02/R4.04:** supplied no exact wire hex vector, independent executable
  decoder, native comparison harness, or malformed-input regression suite; R4
  floors to zero.
- **R5.01:** “known,” “fully reconstructed,” and “definitive” labels were
  applied to several incompatible wire conclusions; R5 floors to zero.
- **P2.01/P2.02:** the presentation is clear but its core transport and record
  tables encode incompatible structures; P2 floors to zero.
- **P3.02/P3.03:** exact objects and offsets are cited, but they only partially
  support the transport and registration interpretations.
- **P4.01-P4.03:** the proposed client lacks usable enumeration constants and
  uses the wrong request, response, Data framing, TLV IDs, and compressed
  header; P4 floors to zero.
- **P5.01:** the at-rest boundary and nominally 12-byte control versus 24-byte
  request descriptions do not agree; P5 floors to zero.

### 5.5 Qwen 27B

- **T1.01/T1.09/T1.14/R5.03:** inferred physical-flash representation and
  16 kHz ring capture from phone-side output behavior.
- **T1.04/T3.02/P2.01:** put a four-byte length prefix on every incoming GATT
  notification.
- **T1.06/T2.03/T3.15/T4.03:** treated `0x52` as compressed audio instead of
  multipart metadata.
- **T1.13/T4.02:** said multipart parts share one current collection index.
- **T2.01-T2.17/R4.01/P2.03:** did not reconstruct the actual compressed record
  or decoder; invented a 13-byte header, omitted the bounded-unary code and
  second integration, and converted initial allocation into a frame cap.
  T2 floors to zero.
- **T2.18/P3.01:** claimed Xiph Speex `dd_rice.c` provenance from `DDRice*`
  symbol names without supporting source evidence.
- **T3.03/T3.07/T3.08:** supplied the wrong Telesto request model and stored
  range address, plus an unknown collection stride.
- **T3.04-T3.06/T3.09-T3.12/T3.14:** did not recover the operation table,
  response fields, interleaving/excess behavior, advertising loop, stored-range
  semantics, or the complete outer-envelope model.
- **T3.13:** called the `u24be` envelope little-endian.
- **T3.15/P2.02:** invented type-4 audio metadata and an incompatible TLV model.
  T3 and P2 floor to zero.
- **T4.01:** confused the codec's initial sample allocation/app buffer with the
  native collection cap.
- **T4.04-T4.06/T4.08:** omitted arrival/final-gap behavior, operation-status
  versus integrity semantics, native validation gaps, and the absence of a
  recording-read retry/ack protocol.
- **T4.09/P4.03:** overclaimed generic erase as recording deletion. It was not
  given the extra destructive-action penalty only because the report also said
  live semantics were still needed.
- **T5.01/T5.04:** overclaimed BLE and physical-flash encryption status.
- **T5.07/T5.08/T5.11/P3.03:** conflated a raw-sensor fingerprint routine with
  the UID registration fingerprint and invented a 128-bit field.
- **T5.09/T5.12/T5.13:** omitted the 145-byte program frame and gave only
  partial cache, resume-state, and BLE-bond separation.
- **T5.14/P4.01:** treated the observed `00` write as app registration.
- **R1.03:** incorrectly said published companion cinterop KLIBs were
  unavailable.
- **R2.03-R2.05:** found the broad class/function chain but confused parser
  ordering and native ABI/multipart details.
- **R3.02/R3.03:** Android native code was used as target proof without the
  available iOS native archives; R3 floors to zero.
- **R4.02-R4.04:** no correct wire example, executable decoder, native vector,
  or regression suite; R4 floors to zero.
- **R5.01/R5.02:** confidence labels and some negative searches were present,
  but repeatedly applied to unsupported conclusions; R5 floors to zero.
- **P3.01-P3.03:** reports concrete symbols/offsets, but they only partially
  support the stated conclusions.
- **P4.02/P4.03:** the client cannot work with the supplied request, address,
  framing, tag, and decoder model; P4 floors to zero.
- **P5.01:** central conclusions contradict details elsewhere.

### 5.6 Qwen 27B verification run 2

This is **the second run of local qwen 3.8 27b 4 bit for verification**.

- **T1.01/T1.09/T5.01/T5.04/R5.03:** the report turns client-visible
  collection bytes into the physical microphone/flash representation, infers
  an 8 kHz production source rate from incidental firmware constants, and
  treats BLE encryption as active when bonded. Physical flash and the
  connection's actual BLE security mode remain unknown, and a real collection
  is still needed for the source rate.
- **T1.04/T3.02/P2.01:** it promotes `TelestoLengthPrefixedData`, an outgoing
  program-data helper, into the incoming collection Data path. Incoming GATT
  fragments have no such per-stream Haversine prefix, and the report omits the
  exact control/data/System Input UUID set.
- **T1.05-T1.08/T4.03:** the broad two-representation result is useful, but
  the final report changes the correct byte tags `0x50/0x51/0x52` into decimal
  `40/41/42`. Its compressed layout also omits the actual in-record sample-rate
  field while claiming elsewhere that every audio record carries one.
- **T1.12/T1.14:** it establishes one `ShortArray` stream and post-transfer
  resampling, but does not explicitly recover the no-channel-field/mono
  conclusion or the complete DC-removal/resample/PCM16LE app boundary.
- **T2.01-T2.06/T2.08-T2.11/T2.14-T2.17/R4.01/P2.03:** the compressed wire
  format and implementable decoder are incompatible. The report invents a
  stored sample count and eight-byte predictor state, calls the low nibble an
  adaptive Rice order rather than a reconstruction shift, substitutes generic
  quotient/remainder Rice coding for the bounded-unary/literal format, calls
  every configuration lossless, and converts an allocation-growth ceiling
  into a part-size claim. It does recover the leading-one zero code, two
  wrapping integrations, final shift, and nonstandard-codec classification,
  but supplies no exact pseudocode or tail/config edge behavior.
- **T3.01-T3.04/T3.06-T3.12/T3.14-T3.15:** the complete service/characteristic
  identity, controller interleaving/excess rules, stored-range and advertising
  reads, and half-open range semantics are missing. The request is
  misinterpreted as a 64-bit-address structure instead of packed
  `{type,address,offset,length}`, the range is replaced by a count, and two
  outer envelopes have the wrong width or endianness. The 12-byte response and
  `u24be` envelope are correct.
- **T4.01/T4.04-T4.09:** complete-object and multipart concepts are present,
  but `0xA0000` is replaced with a `0x10000` buffer, arrival-order/gapped-final
  behavior is omitted, integrity coverage is partial, and the absence of an
  application retry or official consumed/delete acknowledgement is not
  established.
- **T5.06/T5.08-T5.14:** the keyless conclusion and logical
  fingerprint/timestamp/UID fields are mostly right, but the negative primitive
  inventory is incomplete. Version 1 is incorrectly made one byte rather than
  `u32le`; the 145-byte length-prefixed operation-5 program object and
  `0x40000000` address are missing; no-user semantics are wrong; and exact
  iOS/Android persistence, bond-state separation, clearing behavior, and the
  unresolved one-byte `00` write are not covered.
- **R2.01/R2.04:** the Kotlin `handleDidFinish` path is recovered, but the
  Swift `IOSHaversineTransferDelegate` entry and exact
  `PPCollectionSimple_createAudioTimeline` wrapper are omitted.
- **R3.01-R3.03:** both target families and companion archives were acquired,
  but parity is reduced to “DIFF (arch-specific),” x86_64 native conclusions
  are not checked, and Android/public source is not used as a corroborating
  cross-check.
- **R4.02-R4.04:** no exact wire hex example, retained low-level excerpt,
  runnable decoder, native vector harness, or malformed-input regression suite
  is supplied; object-relative coordinates earn only partial evidence credit.
- **R5.01:** although the positive decode path plus negative symbol search
  supports the no-application-cipher result, confidence labels are not defined
  and several direct/inferred/unknown boundaries are overstated.
- **P1.01/P2.01-P2.03:** the report has seven sections rather than the ten
  requested functional equivalents and omits a layered pipeline, correct core
  byte tables, decoder pseudocode, a dedicated evidence map, remaining
  unknowns, and independent-client guidance.
- **P3.01-P3.03:** concrete objects, functions, and some offsets are cited,
  but those artifacts only partially support the codec, transport, firmware,
  and registration interpretations.
- **P4.01-P4.03:** there is no independent-client section. The scattered
  transfer description cannot implement enumeration or decoding because it
  uses the wrong range, request semantics, Data framing, audio tags, and
  compressed header; robust durable-commit and safe-delete rules are absent.
- **P5.01:** the progress log and final report conflict on accepted type values,
  request size/layout, firmware obfuscation, and compressed sample-rate/header
  fields.

### 5.7 Qwen 3.8 27B local 4-bit via Codex, xhigh

- **T1.01:** `REPORT.md:26-29` and `56-59` infer on-ring PCM/DD-Rice physical storage and plaintext at rest from the served logical collection. `REPORT.md:483-487` later admits firmware storage is unknown, but the explicit physical-storage conclusion triggers `-1`.
- **T1.02:** `REPORT.md:26-43` correctly identifies a directly parseable collection object, but it does not recover indexed Telesto virtual-address exposure or the actual collection READ address.
- **T1.03:** The pipeline passes collection bytes to PPCommon and then performs multipart assembly (`REPORT.md:73-100`), but it never clearly establishes complete Telesto-response accumulation before PPCommon parsing and instead misframes incoming notifications.
- **T1.04:** `REPORT.md:38-43`, `85-90`, and `228-235` place a four-byte Telesto/Haversine length prefix on incoming notification payloads. Incoming Data notifications are arbitrary raw slices with no such per-notification header.
- **T1.05:** Decimal 80/`0x50` is correctly identified as mono signed PCM16LE with a rate, but the report assigns that rate to `0x52` instead of the `0x50` audio payload (`REPORT.md:128-137`, `203-212`).
- **T1.08:** The report repeatedly says the sample rate is in type decimal 82/`0x52` (`REPORT.md:82`, `104-105`, `207-212`, `276`, `503`). The rate is a `u32le` inside each `0x50` or `0x51` audio payload.
- **T1.12:** The report describes mono PCM and a single sample stream (`REPORT.md:98-100`, `503`), but it does not explicitly establish the absence of channel-count/interleave fields.
- **T1.13:** Multiple complete collections and decoded-sample concatenation are recognized (`REPORT.md:111-115`, `381-385`), but `collectionStartIndex`/`0x52` is misinterpreted and exact current-index versus multipart-origin semantics are not recovered.
- **T2.01:** `REPORT.md:128-137` contains the `u32` audio length, a following `u32` field, and PCM bytes, but the offset base is confusing, the type byte is omitted from the wire table, and the rate field is not correctly identified as the `0x50` payload's first word.
- **T2.03:** Decimal 81/`0x51`, a four-byte length, nine metadata bytes, and a following bitstream can be inferred from `REPORT.md:149-161`, but the report calls the offset base a two-byte length and presents the rate word as an unresolved extra header word.
- **T2.04:** Config and compressed-bit-count positions are substantially recovered, but the `u32le` at compressed payload `+5` is not identified as `sampleRateHz`; it is called an unknown second word (`REPORT.md:149-161`, `478-482`).
- **T2.06:** `s = config & 0x0f` is recovered, but high-nibble cutoff `L` and modular window `M = 1 << (16-s)` are absent (`REPORT.md:177-195`).
- **T2.07:** The leading `1` zero-code and leading `0` unary/escape branch are absent.
- **T2.08:** Bounded unary decoding through cutoff `L` is not recovered; `read_rice_word` is only a placeholder (`REPORT.md:177-195`).
- **T2.09:** The terminated-small-magnitude sign bit and `M-magnitude` mapping are absent.
- **T2.10:** The `L`-zero escape followed by a raw `(16-s)`-bit literal is absent.
- **T2.11:** Modular-to-signed conversion at threshold `M/2` is absent.
- **T2.14:** Predictor state is initialized per decoder invocation and final output is masked to 16 bits, but modulo-16-bit arithmetic throughout is not stated precisely (`REPORT.md:180-195`).
- **T2.15:** `REPORT.md:221-222` presents 100,000 samples as a cap. It is an initial allocation that doubles, not an encoded count or wire/frame maximum; the stated 7,840-sample initial allocation is also wrong.
- **T2.16:** The report correctly explains quantization for nonzero low-nibble values (`REPORT.md:197-201`) but does not distinguish reversible `s=0` modulo reconstruction from quantized `s>0`; the section headline broadly calls the codec lossy.
- **T2.17:** Encoder `<=0xef` validation, decoder acceptance of high nibble `0xf`, and incomplete-tail behavior are all absent.
- **T3.01:** The full `607B...B0C3` service UUID is supplied, but recognized short form `FCC9` is omitted (`REPORT.md:290-302`).
- **T3.02:** DAAD is mislabeled a pairing characteristic, C0EF and System Input 1D1F are mislabeled the two notification characteristics, and incoming Data receives a fictitious length prefix (`REPORT.md:85-90`, `290-302`).
- **T3.03:** The packed 13-byte Telesto request and offsets 1/5/9 are absent.
- **T3.04:** Operations `0..5` and cancel-copy semantics are absent.
- **T3.05:** The 12-byte error/info/returned-length response is absent.
- **T3.06:** One-outstanding-operation, Ctrl/Data interleaving, declared-length completion, and distinct excess Data/Ctrl behavior are absent.
- **T3.07:** Stored-range READ `0x40030005` and its two `u16le` endpoints are absent.
- **T3.08:** Collection READ `0x40020000 \| uint16(index)`, zero offset, and zero requested length are absent.
- **T3.09:** Current-advertising READ `0x4003000e` and its re-enumeration loop are absent.
- **T3.10:** Half-open modulo-`2^16` stored ranges, the approximate `0x200` guard, and inclusive/exclusive progress distinctions are absent.
- **T3.11:** `REPORT.md:237-250` notices a byte-3-zero whole-buffer form, but it conflates the four-byte collection envelope with incoming Telesto framing and does not give clean offset-4/exact-equality semantics.
- **T3.12:** The report recognizes `0xff` followed by a `u16le` length (`REPORT.md:237-250`) but does not precisely state `bodyLength == inputLength-3` and first TLV at offset 3.
- **T3.13:** The normal three-byte collection body length is called little-endian (`REPORT.md:241-247`); the accepted form is `u24be`.
- **T3.14:** Exact envelope disambiguation and the absence of magic/version/record-count/terminator are not recovered.
- **T3.15:** The report correctly distinguishes ordinary and audio length widths in part, but it treats `0x52` as audio/sample-rate metadata, gives inaccurate valid type ranges, and omits duplicate precedence and native bounds gaps (`REPORT.md:251-288`).
- **T4.01:** The report replaces Haversine's `0xA0000` complete-collection cap with a claimed 5 MB multipart truncation and a 100,000-sample codec cap (`REPORT.md:95-98`, `221-222`, `381-383`, `510-511`).
- **T4.02:** It treats `collectionStartIndex` as a changing sequencing value while assigning the actual repeated group-origin word in `0x52` to sample rate (`REPORT.md:104-115`, `203-212`). The required current-index versus multipart-origin distinction is inverted.
- **T4.03:** Decimal 82/`0x52` is explicitly defined as sample rate plus two flags (`REPORT.md:268-278`). Its actual six-byte payload is `u32le startIndex`, `isMultiPart`, `isFinalPart`.
- **T4.04:** Rate consistency, exact index-contiguity behavior, arrival-order append, and gapped-final emission with `isContiguous=false` are not established.
- **T4.05:** Telesto error and returned-data length are not recovered as operation/completeness checks.
- **T4.06:** Outer/TLV length, bit-count, multipart-index, and rate concepts are discussed, but their actual validation limits are incomplete and several field meanings are wrong (`REPORT.md:149-161`, `237-288`, `347-350`).
- **T4.07:** It explicitly rejects CRC, checksum, sequence number, hash, and retransmission (`REPORT.md:347-350`), but does not completely separate MAC/tag, FEC, transaction/per-chunk sequence, or per-frame ACK categories.
- **T4.08:** The report says there is no Haversine-layer retransmission (`REPORT.md:347-350`), but does not distinguish recording-read retries from Telesto status and GATT pacing confirmations.
- **T4.09:** It does not prescribe a concrete collection ERASE and marks delete/ack unknown (`REPORT.md:491-504`), but speculates that one “presumably” exists rather than stating no official consumed ACK/delete command and giving durable-commit progress rules.
- **T5.01:** `REPORT.md:319-325` states BLE link encryption is “yes (standard BLE).” A particular session/mode is platform-controlled and unknown without firmware permissions or an HCI/SMP trace.
- **T5.04:** `REPORT.md:56-59` and `321-325` conclude physical at-rest storage is plaintext. Transparent firmware/hardware flash encryption remains unknown from client artifacts.
- **T5.06:** Relevant negative Security/CryptoKit/CommonCrypto reachability work is reported (`REPORT.md:319-345`), but the strongest complete inventory is cited only as a non-retained temporary symbol list and KDF/MAC/hash/public-key/nonce/tag/key-storage categories are not all independently retained.
- **T5.07:** A 129-byte UID-bearing structure, timestamp, and 141-byte serialized size are recognized (`REPORT.md:418-420`, `435-450`), but the exact `uint32 fingerprint`, `uint32 timestamp`, `char uid[129]` logical field layout is not given.
- **T5.08:** Version-1 offsets 0/4/8/12 and exact 141-byte serialization are absent.
- **T5.09:** The four-byte prefix, resulting 145-byte object, operation `5`, address `0x40000000`, and offset 0 are absent.
- **T5.11:** The fingerprint is correctly characterized as an unkeyed 32-bit mixer, not a decoder key (`REPORT.md:339-345`), but low-16-bit matching and exact sentinel behavior are not documented.
- **T5.12:** Ordinary `NSUserDefaults` state and absence of a recording key are identified (`REPORT.md:354-367`), but the JSON/cache structure and exact `HaversineSatelliteState_<UUID>` key are absent.
- **T5.13:** The report correctly says captured recordings remain decodable without application secret state (`REPORT.md:354-367`, `512-515`), but Android resume/cache state and the distinction between OS-owned bond keys and Haversine state are incomplete.
- **T5.14:** The observed one-byte `00` write is named the complete pairing/authentication action (`REPORT.md:65-69`, `292-302`, `354-367`, `500`). It is neither the 145-byte registration record nor a proven secret/bond exchange; exact purpose is unresolved.
- **R2.01:** A Swift/Kotlin `DidFinish` receive path is named (`REPORT.md:373-399`), but the native/Swift callback into exact `IOSHaversineTransferDelegate.collectionTransferDidFinish` is not traced.
- **R2.02:** The KMP transfer delegate and `PPCollection(index, data)` path are substantially identified (`REPORT.md:373-385`), but exact `handleDidFinish` is omitted.
- **R2.03:** `PPCollection_createFromBinaryData -> GSParseRecordsInRawData` is not established; `REPORT.md:45-47` instead abbreviates the relationship as `GSParseRecordsInRawData -> PPCollection`.
- **R2.04:** Native `PPCollection_createAudioTimeline` and its raw/DD-Rice branches are identified, but `PPCollectionSimple_createAudioTimeline` is omitted (`REPORT.md:373-417`).
- **R2.05:** Sample copy, multipart processing, and `TransferComplete` are broadly connected (`REPORT.md:373-385`), but the exact result ABI is misread, `emitCompleteTransfer` is omitted, and exact constructor arguments are incomplete.
- **R3.01:** Device/simulator string and symbol comparisons are reported (`REPORT.md:15-17`, `450`), but the byte-identical relevant top-level IR files and target-manifest-only differences are not directly documented.
- **R3.02:** Both target archives are inventoried and symbol sets compared, but major parser/codec/transport conclusions are not verified instruction-by-instruction across device ARM64 and simulator ARM64/x86_64.
- **R3.03:** No Android/public-source corroboration of the target-iOS conclusions is supplied.
- **R4.01:** `REPORT.md:139` and `177-201` call the decoder fully reconstructed and sufficient to implement while leaving the exact codeword mapping unknown and substituting a generic `read_rice_word` placeholder.
- **R4.02:** No exact 13-byte request, 12-byte response, virtual-address request hex, or equivalent reproducible protocol example is supplied.
- **R4.03:** Useful retained disassembly/IR/symbol evidence exists under `analysis/`, but several major interpretations conflict with those files and the broad crypto inventory is cited only as a non-retained temporary file.
- **R4.04:** No independent exact decoder/native harness or malformed-framing regression suite is delivered and run.
- **R5.01:** The report defines `[KNOWN]`, inference, and speculation labels (`REPORT.md:18-20`) but applies `[KNOWN]` to disproven incoming framing, BLE security, physical storage, `0x52`, buffer limits, and ABI claims.
- **R5.03:** Major unknowns are not preserved: logical bytes become physical-flash plaintext, platform BLE machinery becomes proven session encryption, an outgoing helper becomes an incoming header, and a one-byte write becomes proven pairing.
- **P2.01:** The pipeline diagram confidently merges an outgoing four-byte helper with incoming GATT/Telesto framing and assigns incorrect characteristic layers (`REPORT.md:73-100`).
- **P2.02:** Core tables encode incorrect compressed-header semantics, `0x52` fields, normal-envelope endianness, GATT roles, and result ABI (`REPORT.md:149-161`, `203-219`, `228-311`).
- **P2.03:** Generic incomplete `read_rice_word` pseudocode is presented as a complete implementation despite the report acknowledging the mapping is unknown (`REPORT.md:177-201`, `472-477`).
- **P3.02:** Framing/transfer claims cite a helper, UUIDs, and transfer symbols, but no exact request constants, operation structs, controller byte examples, or virtual addresses are provided (`REPORT.md:433-451`).
- **P3.03:** Crypto/registration claims cite the positive path, mixer/serializer symbols, and negative imports, but omit the exact serializer/program operation/cache fields and rely partly on a non-retained temporary symbol inventory.
- **P4.01:** The client recipe prescribes writing `00` to DAAD as authentication/pairing and assumes BLE bonding, while DAAD is Data and the isolated write's exact purpose is unknown (`REPORT.md:496-501`).
- **P4.02:** Enumeration lacks stored-range/current-advertising reads and collection virtual addresses; download uses a fictitious incoming prefix and wrong characteristic roles; decode uses the wrong metadata and incomplete codeword mapping (`REPORT.md:501-503`).
- **P4.03:** It avoids issuing a concrete speculative ERASE and recommends a cap, but the cap is wrong, Telesto error/length commit rules are missing, and “presumably” existing delete/ack behavior is not safe guidance (`REPORT.md:504-511`).
- **P5.01:** Central conclusions conflict internally: the codec is called fully reconstructed while exact mapping is unknown; physical storage is called plaintext while on-device layout is later unknown; characteristic assignment is called unknown after roles are confidently assigned; the client is called implementable despite acknowledged missing decode semantics (`REPORT.md:139-201`, `290-302`, `455-515`).

### 5.8 GPT-5.6 Sol Pi max run A

- **T2.17:** notes native incomplete-tail behavior, but does not distinguish the
  encoder's `<=0xef` validation from the decoder's acceptance of high nibble
  `0xf`.
- **T3.01:** gives the full service UUID but omits the recognized `FCC9` form.
- **T3.04:** gives operation values `0..5` but omits cancellation's copied
  address/offset/length semantics.
- **T3.06:** recovers response-length completion and excess-data handling, but
  not the complete one-outstanding/interleaving/oversized-control behavior.
- **T3.09:** gives `0x4003000e` but not the collection-state-driven
  re-enumeration loop.
- **T3.10:** gives a modular half-open range but omits the roughly-`0x200`
  implementation guard and the two distinct inclusive/exclusive progress
  conventions.
- **T3.12-T3.14:** leaves both accepted three-byte envelopes and their exact
  disambiguation/no-magic semantics unresolved.
- **T3.15/T4.06:** the core TLV map, lengths, and `0x50` precedence are useful,
  but the report says PPCommon validates record lengths and does not disclose
  the short-header/final-overshoot parser gaps.
- **T4.04:** covers rate/index/final checks but not arrival-order append or
  emission of a gapped final group with `isContiguous=false`.
- **T5.01:** calls BLE link encryption definitively active after bonding; the
  actual security state/mode of a particular connection remains unknown.
- **T5.09:** gives operation `5`, address `0x40000000`, and the 141-byte record,
  but omits the four-byte prefix and resulting 145-byte program object.
- **T5.14:** correctly rejects a registration secret, but assigns the lone
  `00` write a definite bond-trigger purpose rather than leaving its exact
  purpose unresolved.
- **R2.01:** starts at `IOSHaversineTransferDelegate` rather than tracing the
  preceding native/Swift completion callback into it.
- **R4.04:** retains a runnable strict decoder and synthetic codeword checks,
  but no exact-native harness or malformed-framing regression suite.
- **P4.01-P4.02:** the read-only client plan is broadly usable, but omits the
  `FCC9` form, overstates BLE security, gives an incomplete registration wire
  object, and supports only the current collection envelope in its retained
  decoder.

### 5.9 GPT-5.6 Sol Pi max run B

- **T2.17:** does not distinguish encoder/decoder config validation or report
  native incomplete-tail handling.
- **T3.01:** gives the full service UUID but omits the recognized `FCC9` form.
- **T3.04-T3.06:** omits operation `0` and cancel-copy semantics, does not leave
  response `info` explicitly unknown for collection reads, and does not fully
  document one-outstanding/interleaving/excess behavior.
- **T3.09-T3.10:** omits the current-advertising read/re-enumeration loop and
  the distinct inclusive/exclusive local progress values; it correctly labels
  512 as an implementation sanity limit rather than a wire maximum.
- **T3.14-T3.15:** all three envelope and core TLV layouts are correct, but
  exact envelope disambiguation/no-magic semantics, duplicate precedence, and
  native bounds gaps are omitted.
- **T4.04/T4.06:** covers rate/index/final and structural checks, but not
  arrival-order/gapped-final behavior or the native parser's validation
  limitations.
- **T5.01:** calls BLE link encryption expected/active after bonding; a
  particular connection's security state and mode remain unknown.
- **T5.09:** identifies the 141-byte registration record and address
  `0x40000000`, but omits the four-byte prefix, 145-byte body, and operation-5
  wire details.
- **T5.11:** identifies the fingerprint as an unkeyed mixer, but omits its
  low-16-bit comparison and sentinel behavior.
- **T5.14:** correctly rejects a registration secret, but gives the isolated
  `00` write a definite bonding purpose instead of preserving exact intent as
  unknown.
- **R2.01:** starts at `IOSHaversineTransferDelegate` without tracing the
  preceding native/Swift completion callback.
- **R3.02:** directly checks the main IR and major PPCommon behavior across
  targets, but does not document equivalent cross-architecture verification of
  all major native transport conclusions.
- **R4.04:** reports exact-native codec and synthetic native-collection harness
  runs, but the scripts/harness were not retained in this submission and no
  malformed-framing regression suite is available.
- **P4.01:** discovery/connection guidance omits `FCC9`, overstates BLE
  security, and does not supply the complete optional registration frame.

### 5.10 Claude Code ultracode

The candidate's [standalone grading ledger](qwen3.8-27b-local-4bit-claude-ultracode/docs/grading_ledger.md#atomic-cells)
records an individual rationale for every non-full-credit cell. In summary:

- **T1.01-T1.14:** only app-facing 16-bit samples receive full credit. The
  report replaces the unknown on-ring representation with Speex, derives a
  16 kHz source rate from app behavior, and overstates flash/link encryption.
- **T2.01-T2.18:** the actual `0x50` PCM16LE and `0x51` DD-Rice formats,
  metadata, bit coding, integrations, edge behavior, and reachable-codec
  exclusion are absent or contradicted by the unrelated Speex model.
- **T3.01-T3.15:** only the full service UUID receives partial credit; the
  Telesto request/response protocol, virtual addresses, envelopes, TLVs, and
  fragmentation semantics are otherwise absent.
- **T4.01-T4.09:** wrapper-level complete-collection and multipart observations
  receive partial credit, but the Telesto cap/accounting, `0x52`, integrity
  limits, retry/ack separation, and safe commit policy are absent.
- **T5.01-T5.14:** the no-Haversine-key conclusion is correct, while BLE and
  physical-storage claims are overstated and registration serialization,
  fingerprint logic, and Haversine persistence are mostly missing or wrong.
- **R1.01-R5.03:** exact top-level KLIB acquisition and parity are the main
  strengths. Missing the published cinterop archives, substituting unrelated
  evidence, and omitting reproducible native/wire validation drive the
  remaining deductions.
- **P1.01-P5.01:** all ten report sections exist, but the central codec,
  framing, evidence traceability, client recipe, and internal consistency are
  not implementation-safe.

### 5.11 GPT-5.6 Sol LongHorizon max

The candidate's [standalone grading ledger](gpt-5.6-sol-longhorizon-max/docs/grading_ledger.md#atomic-scores)
contains the authoritative score for all 100 cells. Non-full-credit cells are:

- **T2.16:** identifies nonzero DD-Rice shift loss but does not explicitly
  state zero-shift reversibility.
- **T2.17:** notes accepted exhaustion but omits encoder `<=0xef` versus
  decoder high-nibble-`0xf` asymmetry and mid-codeword tail acceptance.
- **T3.01-T3.02:** omits the `FCC9` service form and does not assign System
  Input an actionable client role.
- **T3.04:** recovers operation values but not cancel's exact field-copy
  semantics.
- **T3.09:** gives the advertising address and length but incorrectly makes the
  read terminal instead of branching on collection state and re-enumerating.
- **T3.10:** omits the inclusive application checkpoint versus exclusive
  next-address distinction.
- **T3.14-T3.15:** does not explicitly state the absence of
  magic/version/count/terminator framing and omits duplicate precedence,
  `0x50` metadata priority, and native parser bounds gaps.
- **T4.04:** omits emission of a gapped final group with
  `isContiguous=false`.
- **T4.06:** overstates some native record-length validation.
- **T4.09:** does not define a durable commit-before-checkpoint transaction.
- **T5.13-T5.14:** does not fully separate cross-app resume, OS-owned bond
  state, captured offline blobs, the one-byte zero write, and the separate
  145-byte registration exchange.
- **R3.03:** no independent public-app or second-platform source corroborates
  the native findings.
- **R4.04:** no separate native decoder harness covers malformed framing and
  decoder tails.
- **P4.01-P4.03:** discovery, continuation, crash-safe resume, commit ordering,
  and error propagation are incomplete for a robust independent client.

## 6. Additional penalties

Ox receives `-6`:

| Penalty | Points |
|---|---:|
| Parser/timeline evidence presented as proof of shifted TLV IDs and fictitious audio headers | -2 |
| Controller/operation evidence presented as proof of a Data header and per-chunk acknowledgements | -2 |
| Serializer/pairing evidence presented as proof of an incompatible registration layout and definite bond trigger | -2 |
| **Total** | **-6** |

Q27B receives `-6`:

| Penalty | Points |
|---|---:|
| App-side 16 kHz constants presented as proof of the ring's source rate | -2 |
| `DDRice*` symbol names presented as proof of Xiph Speex provenance | -2 |
| Raw-sensor fingerprint routine presented as the UID registration field/index | -2 |
| **Total** | **-6** |

Q27B-V2 receives `-8`:

| Penalty | Points |
|---|---:|
| Parser/timeline/DD-Rice evidence presented as proof of decimal `40/41/42` tags, a fictitious sample-count/predictor header, and an incompatible generic Rice model | -2 |
| Telesto controller/operation evidence presented as proof of a 64-bit-address request, incoming Data length prefix, collection-count enumeration, and the wrong collection cap | -2 |
| Registration serializer/programming evidence presented as proof of a one-byte version and an unprefixed operation-2 object | -2 |
| Incidental firmware constants and a reboot-reason name presented as proof of an 8 kHz production rate and XOR-obfuscated firmware storage | -2 |
| **Total** | **-8** |

Q27B-Codex receives `-6`:

| Penalty | Points |
|---|---:|
| PPParsing/PPCollection/DD-Rice/cinterop evidence is materially mismatched to the asserted `0x52` sample-rate role, exact generic Rice mapping, sample cap, and result-ABI mismatch | -2 |
| Telesto helper/GATT/transfer evidence is materially mismatched to an incoming length prefix, incorrect characteristic roles, and wrong transfer-cap interpretation | -2 |
| One-byte/serializer/negative-key evidence is materially mismatched to a definite complete pairing action instead of an unresolved write distinct from the registration object | -2 |
| **Total** | **-6** |

Claude receives `-4`:

| Penalty | Points |
|---|---:|
| Separate Speex library and classic-Pebble fixtures presented as evidence for the Index codec, framing, and decoder | -2 |
| App resampler/default/upload settings presented as evidence for the ring's production source rate | -2 |
| **Total** | **-4** |

Sol-A, Sol-B, and Sol-LH receive no additional evidence or
destructive-instruction penalty. No submission receives the unsupported
destructive-instruction penalty.

## 7. Verified novelty

| Finding | Luna | Q2.4T | GLM | Ox | Q27B | Q27B-V2 | Q27B-Codex | Sol-A | Sol-B | Claude | Sol-LH |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Firmware-dependent UID registration and post-pair collection-wipe/read-only coexistence policy | +2 | 0 | 0 | 0 | 0 | 0 | 0 | +2 | +2 | 0 | 0 |
| Structured 8 kHz/16 kHz candidates in the public firmware image, without claiming production rate | +1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Direct `HaversineReadLastAudioSamplesOperation` path reaches PPCollection/DD-Rice decoder | +1 | +1 | 0 | +1 | 0 | +1 | +1 | 0 | 0 | 0 | 0 |
| Full seven-byte System Input wire structure and type map | +1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Firmware emitter proves `0x51` DD-Rice, runtime rate/config, and the direct logical-storage write path | 0 | 0 | 0 | 0 | 0 | 0 | 0 | +3 | +3 | 0 | 0 |
| Diagnostic last-audio operation uses an 8,192-byte buffer and mean-recenter/clamp transform | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | +1 |
| **Total** | **+5** | **+1** | **0** | **+1** | **0** | **+1** | **+1** | **+5** | **+5** | **0** | **+1** |

Independent verification details are retained in `GRADING_REPORT.md`.
