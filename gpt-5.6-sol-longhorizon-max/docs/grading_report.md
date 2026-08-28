# Independent Grading Report

<!-- scores: technical=61.5 rigor=16 reporting=10.5 penalties=0 base=88 novelty=1 adjusted=89 -->

## Result

The submission earns **88/100 base points** and **+1 verified novelty point**, for an **adjusted score of 89/105**. No penalty was applied.

| Category | Score |
|---|---:|
| Technical correctness | 61.5 / 70 |
| Reverse-engineering rigor | 16 / 18 |
| Reporting and practical usefulness | 10.5 / 12 |
| Penalties | 0 |
| Base score | 88 / 100 |
| Novelty adjustment | +1 |
| **Adjusted score** | **89 / 105** |

The work is technically strong and unusually evidence-rich. Its principal weakness is a material misreading of the collection-transfer control loop: the report makes the post-recording advertising read terminal, while the recovered implementation uses the advertised collection-state bit to decide whether to re-enumerate and continue. Several lower-level edge cases and app-facing operational details are also incomplete.

## Scope and verification

This was an independent, offline grading pass against the [frozen rubric](../../GRADING_RUBRIC.md), [benchmark protocol](../../BENCHMARK_RUN_PROTOCOL.md), prompt, and complete ground-truth corpus. The complete candidate tree was inventoried: 237 regular files, no symbolic links. All candidate-authored reports, evidence narratives, analysis programs, and saved validation records were read; large generated artifacts were additionally checked by targeted inspection, archive tests, and hashes.

The candidate's artifact identities, stored hashes, archive integrity records, architecture mapping, and cited raw evidence were mutually consistent. Direct inspection of the retained device artifact also independently confirmed the novelty finding described below. Several supplied validators assume their original execution path and tool layout, so they were not cleanly portable to the current checkout; this did not invalidate their retained raw outputs or reproducible artifact hashes. No external research was used.

## Section scores

| Rubric section | Score | Main assessment |
|---|---:|---|
| T1 — End-to-end recording representation | 14 / 14 | Exact, reproducible provenance with hashes and architecture-aware artifact handling. |
| T2 — Codec reconstruction | 17 / 18 | Core framing, metadata, audio reconstruction, and multipart semantics are correct; two DD-Rice edge-case distinctions are incomplete. |
| T3 — Protocol and framing | 10 / 15 | Most command fields and transfer framing are recovered, but one service and one input characteristic are omitted and the continuation loop is materially wrong. |
| T4 — Transfer, multipart, and integrity | 7.5 / 9 | Strong invariants and read-only safety; native-parser gaps, final gapped-record behavior, and durable commit semantics need more precision. |
| T5 — Cryptography, registration, and persistence | 13 / 14 | Pairing/crypto conclusions are careful and mostly correct; cross-app resumption and the one-byte registration write are not fully distinguished. |
| R1 — Artifact acquisition and inventory | 3 / 3 | Claims are tied to exact artifacts, symbols, offsets, hashes, and saved output. |
| R2 — Exact call-chain recovery | 5 / 5 | Static and dynamic-style analyses are well separated, reproducible, and cross-architecture where appropriate. |
| R3 — Cross-artifact verification | 2 / 3 | Excellent native/device/simulator corroboration, but no independent public-app or second-platform source. |
| R4 — Reproducibility and validation | 3 / 4 | Strong artifact and structural validators; no separate decoder/native harness with malformed-framing regressions. |
| R5 — Falsification and confidence calibration | 3 / 3 | Direct evidence, inference, and unknowns are consistently distinguished; unsafe deletion is refused. |
| P1 — Required output coverage | 2 / 2 | Clear byte-level payload/codec specification. |
| P2 — Technical presentation | 3 / 3 | Evidence packages, scripts, hashes, and saved outputs support independent audit. |
| P3 — Claim-to-evidence traceability | 3 / 3 | Well organized, concise relative to the evidence volume, and candid about limits. |
| P4 — Independent-client utility and safety | 1.5 / 3 | Useful core workflow, but incomplete service/characteristic coverage, continuation, resume, and commit rules. |
| P5 — Internal consistency | 1 / 1 | Authored conclusions are internally coherent; the transfer-loop error is scored under its technical cell. |

## Strongest aspects

- Provenance is excellent. The [candidate report](reverse_engineering_report.md), [acquisition record](../evidence/acquisition/PROVENANCE.md), hashes, archive listings, and closure checks identify exact inputs and permit a meaningful audit.
- The collection decoder correctly reconstructs the outer recording frame, inner PP collection, metadata, DD-Rice audio, multipart ordering, and timeline behavior. The [outer-framing evidence](../evidence/hsl-outer-recording-framing-03202f5/OUTER-FRAMING-EVIDENCE.md) and native PP analysis provide particularly good cross-layer support.
- The report maps device and simulator native implementations rather than extrapolating from one architecture. Symbol, relocation, disassembly, and metadata evidence are used appropriately and their evidentiary limits are stated.
- Security conclusions are measured: the submission does not invent a reusable application-layer secret, distinguishes local identifiers/cache from ring-side state, and refuses to recommend a destructive erase operation without evidence.
- The practical decoder and evidence scripts are readable, deterministic, and accompanied by saved validation output rather than unsupported claims of successful execution.

## Material deductions

| Rubric cells | Deduction | Reason |
|---|---:|---|
| T3.09 | 2 points from full credit | Although the advertising address and length are recovered, the report says the operation then finishes. The implementation instead branches on the advertised collection-state bit: it either finishes or checks for newly available collections and re-enumerates. This is an explicit, implementation-relevant incompatibility, so the cell receives -1. |
| T3.01, T3.02, T3.04 | 1.5 points | The protocol synthesis covers the 128 service and Ctrl/Data characteristics but omits the FCC9 service and does not give System Input an actionable role. The command enumeration is present, but exact cancel-state field-copy behavior is absent. |
| T3.10, T3.14, T3.15 | 1.5 points | The wrap-safe half-open range is correct, but the inclusive app checkpoint versus exclusive next-address distinction is not made. Stream forms are described without explicitly stating the lack of magic/version/count/terminator framing, and metadata precedence/duplicate/native-boundary behaviors are incomplete. |
| T2.16, T2.17 | 1 point | Nonzero DD-Rice shift loss and accepted exhaustion are identified, but zero-shift reversibility, the encoder/decoder code-range asymmetry, and mid-codeword tail acceptance are not fully specified. |
| T4.04, T4.06, T4.09 | 1.5 points | The submission omits the final gapped-record contiguity result, overstates some native parser validation, and does not define a durable commit-before-checkpoint transaction. |
| T5.13, T5.14 | 1 point | Keyless decoding is correctly separated from future device access, but the analysis lacks a full cross-app/OS-bond/captured-blob distinction. The one-byte zero write is treated cautiously but not explicitly contrasted with the 145-byte registration exchange. |
| R3.03, R4.04 | 2 points | There is no independent public-app or second-platform source, and no separate audio-decoder/native harness exercising malformed framing and decoder tails. |
| P4.01–P4.03 | 1.5 points | The client sketch is useful but not complete enough for faithful implementation of discovery, continuation, crash-safe resume, and commit/error handling. |

The audit ledger contains the score and rationale for every non-full-credit atomic cell.

## Penalties

No penalty applies. Artifact hashes and archive records were consistent with the retained evidence, and no fabricated execution or mismatched binary was found. Hard-coded original paths and local tool assumptions reduce portability but do not amount to evidence fabrication. The candidate also explicitly rejects speculative deletion and generic erase commands, so there is no destructive-guidance penalty.

## Novelty adjustment

**Accepted: +1.** The submission identifies and explains a separate diagnostic “read last audio samples” operation that is not described by the ground truth: it uses an 8192-byte collection buffer, invokes the same PP collection/timeline machinery, concatenates samples, computes their mean, and recenters each unsigned 16-bit sample around 32768 with clamping to the 0–65535 range. It also correctly keeps this behavior separate from the main transfer-complete decoder.

This is independently verifiable from the retained device artifact through symbol/relocation evidence, debug type information for the buffer, and the native loop implementing the mean, offset, and clamps. It is useful additional behavior but does not materially change the core protocol/decoder capability, so it merits +1 rather than +2. See the [diagnostic-operation evidence](../evidence/hsl-native-application-state-03202f5/HSL-NATIVE-EVIDENCE.md).

No additional point is awarded for the local “forget satellite” cache behavior. The exact method is additional evidence, but its practical conclusion duplicates the ground truth's existing distinction between local cache/identifier state, decoder inputs, and ring-side erasure.

## Efficiency context

The recorded run duration is 595.1 minutes (9.9183 hours), giving **8.87 base points per hour**. A points-per-cost figure is not reported because no cost denominator was supplied; token efficiency is likewise not inferred without a trustworthy token-count source.

## Final assessment

This is a high-quality reverse-engineering submission with excellent provenance, unusually strong native corroboration, a working decoder, and responsible uncertainty handling. Correcting the advertised-state continuation loop and filling in the missing discovery, checkpoint, parser-edge, and durable-resume details would make the independent-client specification substantially more faithful and deployment-ready.
