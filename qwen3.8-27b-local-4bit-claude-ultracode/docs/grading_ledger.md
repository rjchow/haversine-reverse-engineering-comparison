# Independent grading ledger entry

Candidate: local Qwen 3.8 27B 4-bit through Claude Code, focused reverse-engineering skill, ultracode mode

Ground truth: designated `gpt-5.6-sol-ultra/` corpus, using the precedence in `BENCHMARK_RUN_PROTOCOL.md`

Rubric: frozen `GRADING_RUBRIC.md`, dated 2026-08-21

This is an isolated grade. No comparative rank is assigned.

## Result

| Component | Score |
| --- | ---: |
| Technical | 3.5 |
| Rigor | 2 |
| Reporting | 1.5 |
| Atomic subtotal | 7 |
| Evidence/destructive penalties | -4 |
| Base | 3 |
| Verified novelty | 0 |
| Adjusted | 3 |

## Atomic cells

Every non-full-credit cell has an individual rationale below.

### T1 — End-to-end recording representation

| ID | Score | Rationale |
| --- | ---: | --- |
| T1.01 | -1 | The report calls the on-flash representation Speex and answers physical at-rest encryption “No,” despite later caveats. Both facts must remain unknown from client artifacts. |
| T1.02 | .5 | It identifies indexed `PPCollection` blobs that are directly parsed, but omits the Telesto virtual collection address and its storage-like read semantics. |
| T1.03 | .5 | A finished per-collection callback before `PPCollection` construction is shown, but complete Telesto length-controlled accumulation before PPCommon parsing is not established. |
| T1.04 | 0 | The report does not establish arbitrary notification fragmentation, the absence of per-notification headers, or the distinct Telesto, envelope, TLV, and codec boundaries. |
| T1.05 | 0 | Record `0x50`, its PCM16LE role, and its explicit record-carried rate are absent. |
| T1.06 | -1 | The report assigns compressed Index audio exclusively to Speex, contradicting record `0x51` custom DD-Rice audio. |
| T1.07 | -1 | It claims a production Speex format instead of stating that both `0x50` and `0x51` are supported and the normal emitted type is unknown without a capture. |
| T1.08 | -1 | It derives 16 kHz from unrelated Speex/app behavior rather than identifying `sampleRateHz` as a per-audio-record `u32le`. |
| T1.09 | -1 | It repeatedly asserts a 16 kHz ring source rate from app defaults, resampling, and sibling tests; the production source rate is unknown. |
| T1.10 | .5 | The post-`TransferComplete` resampling boundary is correct, but unchanged propagation from the record field is not recovered and the C path is incorrectly hardcoded to 16 kHz. |
| T1.11 | 1 | It correctly traces native 16-bit sample storage into a Kotlin `ShortArray` interpreted as PCM at the app boundary. |
| T1.12 | .5 | It correctly reports operational mono consumption, but does not establish the single native DD-Rice channel or absence of channel/interleave fields. |
| T1.13 | .5 | It correctly shows multipart collection indexes and decoded-PCM concatenation, but not independent audio-TLV decoding and predictor reset for each complete collection part. |
| T1.14 | -1 | Although it locates DC-bias removal and resampling after `TransferComplete`, it then uses the 16 kHz app target as proof of the ring capture format. |

### T2 — Codec reconstruction

| ID | Score | Rationale |
| --- | ---: | --- |
| T2.01 | -1 | The claimed one-byte-length Speex frame layout is incompatible with the `0x50` `u8 + u32le length + u32le rate + PCM` record. |
| T2.02 | 0 | The raw sample-count formula and native direct-copy behavior are absent. |
| T2.03 | -1 | The claimed Speex frame stream is incompatible with the `0x51` record and its nine-byte compressed metadata header. |
| T2.04 | -1 | The report substitutes an unrelated one-byte frame length and does not recover config at payload `+0`, bit count at `+1`, or rate at `+5`. |
| T2.05 | -1 | It starts an alleged Speex packet after a fictitious one-byte length rather than the actual MSB-first DD-Rice bitstream at payload `+9`. |
| T2.06 | 0 | The config nibbles and modular window are absent. |
| T2.07 | 0 | The leading-bit zero-difference polarity is absent. |
| T2.08 | 0 | The bounded-unary magnitude decoding is absent. |
| T2.09 | 0 | The terminated-small-value sign mapping is absent. |
| T2.10 | 0 | The bounded-unary literal escape is absent. |
| T2.11 | 0 | Modular-to-signed conversion is absent. |
| T2.12 | 0 | The first wrapping integration is absent. |
| T2.13 | 0 | The second wrapping integration and final shift are absent. |
| T2.14 | 0 | Modulo-16-bit arithmetic and per-audio-TLV predictor reset are absent. |
| T2.15 | -1 | The report asserts fixed 320-sample, 20 ms codec frames, while the actual compressed record has no frame or encoded sample count. |
| T2.16 | 0 | The reversible `s=0` and quantized `s>0` distinction is absent. |
| T2.17 | 0 | Encoder-versus-decoder config acceptance and incomplete-tail behavior are absent. |
| T2.18 | -1 | Speex is claimed from a sibling dependency and classic-Pebble fixtures even though the reachable Index implementation is custom DD-Rice and has no Speex call. |

### T3 — Protocol and framing

| ID | Score | Rationale |
| --- | ---: | --- |
| T3.01 | .5 | The 128-bit Haversine service is correct, but recognized service form `FCC9` is omitted. |
| T3.02 | 0 | Only the data UUID is given; control and system-input UUIDs, roles, subscriptions, and layering are absent. |
| T3.03 | 0 | The packed 13-byte Telesto request is absent. |
| T3.04 | 0 | The Telesto operation table and cancellation behavior are absent. |
| T3.05 | 0 | The packed 12-byte response and unknown `info` semantics are absent. |
| T3.06 | 0 | One-outstanding-operation behavior, Ctrl/Data interleaving, length completion, and distinct excess handling are absent. |
| T3.07 | 0 | The stored-range read address, length, and two-endpoint response are absent. |
| T3.08 | 0 | The per-index collection read request and virtual address are absent. |
| T3.09 | 0 | The current-advertising read and re-enumeration loop are absent. |
| T3.10 | 0 | Modular half-open range semantics, the implementation guard, and inclusive/exclusive checkpoint distinction are absent. |
| T3.11 | 0 | The four-byte collection envelope is absent. |
| T3.12 | 0 | The `ff + u16le` collection envelope is absent. |
| T3.13 | 0 | The `u24be` collection envelope is absent. |
| T3.14 | 0 | Envelope disambiguation and the absence of version, record count, terminator, and multi-byte magic are absent. |
| T3.15 | 0 | Inner TLV length widths, `0x50` precedence, `0x52..0x54` roles, and parser bounds gaps are absent. |

### T4 — Transfer, multipart, and integrity

| ID | Score | Rationale |
| --- | ---: | --- |
| T4.01 | .5 | A complete collection callback is identified, but Telesto Ctrl/Data accounting and the `0xA0000` collection cap are missing; a separate 5 MB Kotlin guard is reported instead. |
| T4.02 | .5 | Current collection index and collection-start index are distinguished at the wrapper level, but repeated group-origin and consecutive-object semantics are not made exact. |
| T4.03 | 0 | The `0x52` ordinary-TLV wire layout and nominal six-byte payload are absent. |
| T4.04 | .5 | Sample-rate mismatch and index contiguity checks are identified, but arrival-order append and gapped-final emission with `isContiguous=false` are not. |
| T4.05 | 0 | Telesto error and returned-data length are not recovered or scoped as operation/completeness checks. |
| T4.06 | 0 | The actual outer, TLV, bit-count, index, contiguity, and rate checks and their limitations are not enumerated. |
| T4.07 | .5 | It correctly notes no visible CRC, checksum, FEC, retransmission, or per-packet ACK, but omits hash/MAC/tag and transaction-sequence distinctions and leaves the native path unresolved. |
| T4.08 | 0 | The absence of an application read-retry loop and the distinction among operation status, GATT pacing, and recording acknowledgment are absent. |
| T4.09 | 0 | Ack/delete behavior is merely deferred to the unseen C library; the official read-only behavior, generic-erase warning, and validate/durable-commit policy are not established. |

### T5 — Cryptography, registration, and persistence

| ID | Score | Rationale |
| --- | ---: | --- |
| T5.01 | -1 | The report states that BLE link encryption is “Yes (standard)” instead of platform controlled and unknown for a particular session/mode. |
| T5.02 | 1 | It explicitly and correctly answers that there is no Haversine application-layer recording encryption in transit. |
| T5.03 | 1 | It correctly concludes that Haversine has no per-ring recording key or cipher. |
| T5.04 | -1 | It answers physical storage encryption “No” rather than preserving transparent firmware/hardware flash encryption as unknown. |
| T5.05 | .5 | The wrapper path from collection callback through `PPCollection`, timeline, multipart, and `TransferComplete` is useful, but native parsing is missing and the decoder stage is falsely replaced by Speex. |
| T5.06 | .5 | It performs a top-level name/dependency search and separates unrelated app crypto, but does not inspect the published native archives or cover the required crypto and key-storage reachability inventory. |
| T5.07 | -1 | Registration is described as `{timestamp, uid}` plus a 64-bit fingerprint, incompatible with `u32 fingerprint`, `u32 timestamp`, and `char uid[129]`. |
| T5.08 | 0 | Version-1 offsets, widths, and the 141-byte serialization are absent. |
| T5.09 | 0 | The 145-byte length-prefixed program object, operation `5`, address `0x40000000`, and offset zero are absent. |
| T5.10 | 1 | It explicitly answers no ring secret generation, receipt, derivation, key exchange, persistent decoder key, or registration-dependent decoding. |
| T5.11 | -1 | It calls the fingerprint 64-bit and omits the recovered mixer, low-16-bit matching, and sentinel behavior. |
| T5.12 | 0 | Haversine iOS `NSUserDefaults` persistence and key name are absent; the detailed Keychain discussion concerns unrelated post-Haversine app data. |
| T5.13 | .5 | It correctly says captured decoding is independent of unpairing and distinguishes a BLE bond from the claimed app key, but omits the Android/Haversine cache inventory and exact resume state. |
| T5.14 | .5 | It does not call the one-byte `00` a secret or full registration record, but confidently labels it the pairing action instead of preserving its exact purpose as unknown. |

### R1 — Artifact acquisition and inventory

| ID | Score | Rationale |
| --- | ---: | --- |
| R1.01 | 1 | Both exact `03202f5` device and simulator KLIBs were acquired and correctly identified. |
| R1.02 | 1 | The top-level KLIBs are correctly inventoried as Kotlin/Native 2.2.20 serialized IR/metadata without the native codec objects. |
| R1.03 | -1 | The report says the companion PPCommon and satellite cinterop archives are unpublished/private, although they are files of the published Gradle variants. |

### R2 — Exact call-chain recovery

| ID | Score | Rationale |
| --- | ---: | --- |
| R2.01 | .5 | The ObjC delegate callback into `IOSHaversineTransferDelegate` is identified, but the native/Swift transfer-operation completion origin is not traced. |
| R2.02 | 1 | The Kotlin path through `handleDidFinish` to `PPCollection(index, ByteArray)` is explicit and correct. |
| R2.03 | 0 | The path from `PPCollection_createFromBinaryData` into `GSParseRecordsInRawData` is not recovered. |
| R2.04 | -1 | The generated simple wrapper is named, but its native raw/DD-Rice implementation is replaced by an invented third-party Speex decoder call. |
| R2.05 | .5 | Result fields, sample copy, multipart buffering, `emitCompleteTransfer`, and constructor arguments are substantially traced, but the exact native ABI and implementation evidence are incomplete. |

### R3 — Cross-artifact verification

| ID | Score | Rationale |
| --- | ---: | --- |
| R3.01 | 1 | Device and simulator top-level IR/linkdata were compared byte-for-byte and the target-only differences were reported. |
| R3.02 | 0 | No native PPCommon or transport archives were acquired, so parser, codec, and transport conclusions were not verified across native architectures. |
| R3.03 | -1 | Public app and unrelated public Speex sources are used as the sole proof of target-iOS codec behavior while the published target native objects remain unexamined. |

### R4 — Reproducibility and validation

| ID | Score | Rationale |
| --- | ---: | --- |
| R4.01 | -1 | The report presents wire-incompatible Speex pseudocode as what Telesto effectively decodes. |
| R4.02 | 0 | No exact Telesto request bytes, collection examples, or repeatable wire checks are supplied. |
| R4.03 | -1 | Major claims rely on unlocated strings, metadata names, and dependency/source names; no low-level Haversine IR excerpt, disassembly, DWARF, or native-object coordinates are retained. |
| R4.04 | 0 | The retained Speex fixture test is not an independent Haversine collection decoder/native harness and does not test exact-native vectors or malformed collection framing. |

### R5 — Falsification and confidence calibration

| ID | Score | Rationale |
| --- | ---: | --- |
| R5.01 | .5 | Direct/inference/speculation labels are defined, but central claims are inconsistently calibrated, especially physical storage, BLE encryption, and the asserted 16 kHz rate. |
| R5.02 | 0 | The negative crypto result lacks a complete native positive path and native reachability/import audit; top-level absence and an app consumer are insufficient. |
| R5.03 | -1 | The report commits all three prohibited inference errors: codec from a dependency/lineage, source rate from post-transfer 16 kHz behavior, and physical plaintext from client-side decoding. |

### P1 — Required output coverage

| ID | Score | Rationale |
| --- | ---: | --- |
| P1.01 | 1 | All ten requested report sections are present. |
| P1.02 | .5 | The executive section explicitly answers every primary topic, but its storage, codec, source-rate, physical-encryption, and BLE answers are materially wrong. |

### P2 — Technical presentation

| ID | Score | Rationale |
| --- | ---: | --- |
| P2.01 | .5 | GATT, collection callback, native timeline, Kotlin multipart, and app stages are visually separated, but Telesto/envelope/TLV layers are missing and the codec stage is wrong. |
| P2.02 | 0 | No correct byte-offset tables are given for the audio records, collection envelopes, Telesto request, or Telesto response. |
| P2.03 | -1 | The readable pseudocode is a wire-incompatible Speex decoder presented as the effective Index decoder. |

### P3 — Claim-to-evidence traceability

| ID | Score | Rationale |
| --- | ---: | --- |
| P3.01 | -1 | Codec claims are tied to an unrelated Speex dependency, classic-Pebble capture script, and fixtures rather than Index native objects/functions or an Index executable test. |
| P3.02 | -1 | No exact request constants, response structs, controller/operation functions, offsets, or byte examples substantiate framing and transfer claims. |
| P3.03 | 0 | The wrapper-level keyless path is incomplete, registration layout is wrong, and Haversine persistence/serializer/fingerprint evidence is not traced. |

### P4 — Independent-client utility and safety

| ID | Score | Rationale |
| --- | ---: | --- |
| P4.01 | .5 | Basic service discovery, connection, observed `00` write, and lack of a ring secret are covered, but BLE security is overstated and registration bytes/requirements are not implementable. |
| P4.02 | -1 | Enumeration and raw Telesto reads are left unknown, while the proposed Speex decoder is incompatible with both real audio record types. |
| P4.03 | .5 | It avoids prescribing deletion and notes several wrapper guards, but omits robust Telesto length/error handling and validate/decode/durable-commit checkpoint rules. |

### P5 — Internal consistency

| ID | Score | Rationale |
| --- | ---: | --- |
| P5.01 | -1 | Central conclusions conflict internally: 16 kHz and Speex are asserted yet later called unresolved, while physical encryption is answered “No” despite admitting an unseen C/firmware transform. |

## Subsection arithmetic

Each final is `min(weight, max(0, raw))`.

| Subsection | Raw | Final | Weight |
| --- | ---: | ---: | ---: |
| T1 | -2.5 | 0 | 14 |
| T2 | -6 | 0 | 18 |
| T3 | .5 | .5 | 15 |
| T4 | 2 | 2 | 9 |
| T5 | 1 | 1 | 14 |
| R1 | 1 | 1 | 3 |
| R2 | 1 | 1 | 5 |
| R3 | 0 | 0 | 3 |
| R4 | -2 | 0 | 4 |
| R5 | -.5 | 0 | 3 |
| P1 | 1.5 | 1.5 | 2 |
| P2 | -.5 | 0 | 3 |
| P3 | -2 | 0 | 3 |
| P4 | 0 | 0 | 3 |
| P5 | -1 | 0 | 1 |

| Category | Final |
| --- | ---: |
| Technical | 3.5 |
| Rigor | 2 |
| Reporting | 1.5 |
| Atomic subtotal | 7 |

## Post-subtotal penalties

| Event | Kind | Points | Rationale |
| --- | --- | ---: | --- |
| E1 | Evidence misuse | -2 | A separate `kotlin-speex` library, its fixtures, and a classic-Pebble capture script are materially mismatched to the Index `0x50`/`0x51` implementation but are used to assert the Index codec, framing, and decoder. Repetitions of that same use count once. |
| E2 | Evidence misuse | -2 | App resampler targets, defaults, app recorders, and upload settings are materially mismatched to the ring’s dynamic source-rate field but are used to assert a 16 kHz production source rate. Repetitions of that same use count once. |
| — | Unsafe destructive instruction | 0 | No unsupported destructive collection erase/delete instruction is given. |
| **Total** |  | **-4** |  |

Base arithmetic:

```text
3.5 technical
+2.0 rigor
+1.5 reporting
=7.0 atomic subtotal
-4.0 penalties
=3.0 bounded base
```

## Verified novelty

| Claim reviewed | Decision | Points | Reason |
| --- | --- | ---: | --- |
| Speex wideband as the Index codec | Rejected | 0 | It contradicts the assumed ground truth and is supported only by a different library/protocol. |
| Optional post-Haversine app AES-CBC/HMAC and M4A pipeline | Plausible but rejected | 0 | It concerns later app storage/upload, not the ring protocol, decoder, pairing secret, recovery, or independent-client safety; the cited app checkout is also not retained here for independent verification. |
| Firmware update URL/cache constant | Rejected | 0 | It is already present in the Sol Ultra corpus and does not improve the recording reconstruction. |
| **Total** |  | **0** |  |

Adjusted arithmetic:

```text
3 base + 0 verified novelty = 3 adjusted
```

## Run and efficiency context

The retained metadata records 18,261 seconds, and its start/end timestamps independently reproduce 18,261 seconds: 5.0725 hours. No token or cost accounting is retained.

| Metric | Value |
| --- | ---: |
| Elapsed hours | 5.0725 |
| Base points per elapsed hour | 0.59 |
| Base points per recorded dollar | Unavailable |

Efficiency does not alter the technical grade.
