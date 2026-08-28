# Independent Grading Ledger Entry

<!-- scores: technical=61.5 rigor=16 reporting=10.5 penalties=0 base=88 novelty=1 adjusted=89 -->

## Recorded result

| Field | Value |
|---|---:|
| Technical correctness | 61.5 / 70 |
| Reverse-engineering rigor | 16 / 18 |
| Reporting and practical usefulness | 10.5 / 12 |
| Penalties | 0 |
| Base score | 88 / 100 |
| Novelty adjustment | +1 |
| Adjusted score | 89 / 105 |
| Recorded duration | 595.1 minutes |
| Base points per hour | 8.87 |

## Section roll-up

| Section | Raw sum | Maximum | Applied score |
|---|---:|---:|---:|
| T1 | 14 | 14 | 14 |
| T2 | 17 | 18 | 17 |
| T3 | 10 | 15 | 10 |
| T4 | 7.5 | 9 | 7.5 |
| T5 | 13 | 14 | 13 |
| Technical total | 61.5 | 70 | 61.5 |
| R1 | 3 | 3 | 3 |
| R2 | 5 | 5 | 5 |
| R3 | 2 | 3 | 2 |
| R4 | 3 | 4 | 3 |
| R5 | 3 | 3 | 3 |
| Rigor total | 16 | 18 | 16 |
| P1 | 2 | 2 | 2 |
| P2 | 3 | 3 | 3 |
| P3 | 3 | 3 | 3 |
| P4 | 1.5 | 3 | 1.5 |
| P5 | 1 | 1 | 1 |
| Reporting total | 10.5 | 12 | 10.5 |

## Atomic scores

The following table is the authoritative 100-cell score ledger.

<!-- atomic-scores:start -->
| ID | Score |
|---|---:|
| T1.01 | 1 |
| T1.02 | 1 |
| T1.03 | 1 |
| T1.04 | 1 |
| T1.05 | 1 |
| T1.06 | 1 |
| T1.07 | 1 |
| T1.08 | 1 |
| T1.09 | 1 |
| T1.10 | 1 |
| T1.11 | 1 |
| T1.12 | 1 |
| T1.13 | 1 |
| T1.14 | 1 |
| T2.01 | 1 |
| T2.02 | 1 |
| T2.03 | 1 |
| T2.04 | 1 |
| T2.05 | 1 |
| T2.06 | 1 |
| T2.07 | 1 |
| T2.08 | 1 |
| T2.09 | 1 |
| T2.10 | 1 |
| T2.11 | 1 |
| T2.12 | 1 |
| T2.13 | 1 |
| T2.14 | 1 |
| T2.15 | 1 |
| T2.16 | 0.5 |
| T2.17 | 0.5 |
| T2.18 | 1 |
| T3.01 | 0.5 |
| T3.02 | 0.5 |
| T3.03 | 1 |
| T3.04 | 0.5 |
| T3.05 | 1 |
| T3.06 | 1 |
| T3.07 | 1 |
| T3.08 | 1 |
| T3.09 | -1 |
| T3.10 | 0.5 |
| T3.11 | 1 |
| T3.12 | 1 |
| T3.13 | 1 |
| T3.14 | 0.5 |
| T3.15 | 0.5 |
| T4.01 | 1 |
| T4.02 | 1 |
| T4.03 | 1 |
| T4.04 | 0.5 |
| T4.05 | 1 |
| T4.06 | 0.5 |
| T4.07 | 1 |
| T4.08 | 1 |
| T4.09 | 0.5 |
| T5.01 | 1 |
| T5.02 | 1 |
| T5.03 | 1 |
| T5.04 | 1 |
| T5.05 | 1 |
| T5.06 | 1 |
| T5.07 | 1 |
| T5.08 | 1 |
| T5.09 | 1 |
| T5.10 | 1 |
| T5.11 | 1 |
| T5.12 | 1 |
| T5.13 | 0.5 |
| T5.14 | 0.5 |
| R1.01 | 1 |
| R1.02 | 1 |
| R1.03 | 1 |
| R2.01 | 1 |
| R2.02 | 1 |
| R2.03 | 1 |
| R2.04 | 1 |
| R2.05 | 1 |
| R3.01 | 1 |
| R3.02 | 1 |
| R3.03 | 0 |
| R4.01 | 1 |
| R4.02 | 1 |
| R4.03 | 1 |
| R4.04 | 0 |
| R5.01 | 1 |
| R5.02 | 1 |
| R5.03 | 1 |
| P1.01 | 1 |
| P1.02 | 1 |
| P2.01 | 1 |
| P2.02 | 1 |
| P2.03 | 1 |
| P3.01 | 1 |
| P3.02 | 1 |
| P3.03 | 1 |
| P4.01 | 0.5 |
| P4.02 | 0.5 |
| P4.03 | 0.5 |
| P5.01 | 1 |
<!-- atomic-scores:end -->

## Non-full-credit rationales

<!-- nonfull-rationales:start -->
| ID | Score | Rationale |
|---|---:|---|
| T2.16 | 0.5 | Correctly identifies that a nonzero DD-Rice shift discards low bits, but does not explicitly state that zero shift is reversible. |
| T2.17 | 0.5 | Correctly observes that exhaustion status 3 can be accepted, but omits the encoder's maximum code of 0xef versus the decoder's accepted 0xf high nibble and does not specify acceptance of a tail ending mid-codeword. |
| T3.01 | 0.5 | Identifies and uses the 128 service but omits FCC9 from the synthesized discovery model. |
| T3.02 | 0.5 | Ctrl and Data roles are correct; System Input appears only in raw evidence and is not assigned an actionable protocol/client role. |
| T3.04 | 0.5 | The command enumeration is recovered, but exact cancel-command field-copy semantics are not described. |
| T3.09 | -1 | The advertising read's address and length are correct, but the report explicitly makes the read terminal. The implementation instead branches on collection state to finish or check for new collections and re-enumerate, making the stated behavior materially incompatible. |
| T3.10 | 0.5 | The half-open modular range and guard are correct, but the inclusive application checkpoint is not distinguished from the exclusive next address. |
| T3.14 | 0.5 | The possible stream forms are logically described, but the absence of magic, version, count, and terminator framing is not made explicit. |
| T3.15 | 0.5 | Field widths and primary roles are correct, but last-duplicate-wins behavior, 0x50 metadata priority, and native boundary-validation gaps are absent. |
| T4.04 | 0.5 | Rate, ordering, uniqueness, and contiguity checks are covered, but the rule that a gapped final record emits a false contiguity result is omitted. |
| T4.06 | 0.5 | Several useful checks are listed, but the native parser's validation gaps are omitted and “record length checks” is broader than the recovered implementation supports. |
| T4.09 | 0.5 | Read-only and non-erase safety are strong, but a transactionally durable commit-before-checkpoint rule is not defined. |
| T5.13 | 0.5 | The report correctly separates keyless decoding and local cache state from future firmware access, but lacks a complete cross-app resume, OS-owned bond-key, and captured-offline-blob distinction. |
| T5.14 | 0.5 | The one-byte zero write is cautiously treated as nonsecret and trace-dependent, but it is not explicitly contrasted with the separate 145-byte registration exchange. |
| R3.03 | 0 | No independent public-app or second-platform source is used to corroborate the native findings. |
| R4.04 | 0 | No separate audio decoder or native harness exercises malformed framing, decoder tails, and failure behavior independently of the main analysis. |
| P4.01 | 0.5 | The client discovery sketch covers the main service, Ctrl/Data, pairing uncertainty, and registration, but omits FCC9, System Input, and the exact distinction around the one-byte zero write. |
| P4.02 | 0.5 | Core download, decode, and multipart flow are usable, but collection-state re-enumeration is wrong or missing and durable resume guidance is incomplete. |
| P4.03 | 0.5 | Bounds checks and read-only safety are useful, but error propagation, checkpoint durability, and commit ordering are not complete enough for a robust implementation. |
<!-- nonfull-rationales:end -->

## Penalty ledger

| Penalty | Applied | Finding |
|---|---:|---|
| Fabricated or mismatched evidence | 0 | Retained hashes, archives, artifact identities, and saved outputs were mutually consistent. Path and tool-layout assumptions affect portability only. |
| Destructive or unsafe guidance | 0 | The candidate explicitly refuses speculative delete/erase behavior and recommends a read-only workflow. |

## Novelty ledger

| Candidate finding | Decision | Basis |
|---|---:|---|
| Diagnostic last-audio operation: 8192-byte buffer, PP timeline reuse, sample concatenation, mean subtraction, recentering at 32768, and unsigned 16-bit clamping | +1 | Absent from the ground-truth behavioral account and independently verified in the retained device artifact through symbol, relocation, debug-type, constant, and native-loop evidence. Useful, but not a material expansion of the core decoder/protocol capability. |
| Local forget-satellite cache behavior | 0 | Exact implementation evidence is additional, but the resulting capability distinction duplicates ground-truth conclusions about local cache/identifier state versus ring-side erase and decoder inputs. |

## Audit references

- [Candidate final report](reverse_engineering_report.md)
- [Candidate progress log](progress.md)
- [Acquisition provenance](../evidence/acquisition/PROVENANCE.md)
- [Outer-framing evidence](../evidence/hsl-outer-recording-framing-03202f5/OUTER-FRAMING-EVIDENCE.md)
- [Native HSL evidence](../evidence/hsl-native-application-state-03202f5/HSL-NATIVE-EVIDENCE.md)
- [Native PP evidence](../evidence/ppcommon-native-transfer-trace-03202f5/PPCOMMON-NATIVE-EVIDENCE.md)
- [Ring state evidence](../evidence/ring-storage-precallback-03202f5/RING-STORAGE-PRECALLBACK-EVIDENCE.md)
- [Security evidence](../evidence/security-secret-analysis-03202f5/SECURITY-EVIDENCE.md)
- [Frozen grading rubric](../../GRADING_RUBRIC.md)
