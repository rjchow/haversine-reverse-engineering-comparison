# Phase 2 KLIB evidence: collection/audio backward trace

Version: `03202f5`
Evidence carrier: `./evidence/phase2-collection-trace-03202f5/`
Starting anchor: audited `HaversineTransferDelegate.emitCompleteTransfer`, body 93
Classification rule: every substantive statement below is explicitly **Verified**, **Inferred**, or **Unresolved**. “Verified” means directly decoded from the two canonical KLIBs and asserted by the saved method; it does not mean behavior hidden behind an external call was recovered.

## 1. Reproduction method and authoritative inputs

Run:

```sh
python3 -B ./evidence/phase2-collection-trace-03202f5/decode_phase2.py
```

**Verified:** `decode_phase2.py` uses only Python’s standard library plus the audited Phase 1 decoder at `./evidence/phase1-transfercomplete-03202f5/decode_phase1.py`. It performs no writes, subprocess calls, or network access. Phase 2 decoder SHA-256: `f3ac774163499bdc504c8816bc06799974225f46b4bcbe83de3891f9f93ee60e`.

**Verified:** before decoding, the method requires the Phase 1 decoder SHA-256 `b01360b225460ab65d1011976981b19788e510ad084d72733aa265bf8af78198`, then validates both canonical archives and manifest targets:

| Target | Canonical archive SHA-256 | `native_targets` |
|---|---|---|
| iOS ARM64 | `4f14675b857cff246dbc8ad607c3003972cc04506823e5ab40a42055eb7ec576` | `ios_arm64` |
| iOS Simulator ARM64 | `9ba0534f81762d59c2e73b24f053933836fe10cbdf7497d578f8e950f53e46a7` | `ios_simulator_arm64` |

**Verified:** the six IR entries used by Phase 2 are byte-identical between targets, and the complete decoded Phase 2 semantic summary compares equal. Their common identities are:

| KLIB-relative entry | Bytes | SHA-256 |
|---|---:|---|
| `ir/fileEntries.knf` | 6,725 | `e3fd608497deb8a2e9050341b3204bc9b69a79f5f4196d4dd64a3f1cc59a7492` |
| `ir/strings.knt` | 43,969 | `22aa21d375229618e52c5cbbb485b5a825acd2d2f117f49bd3b4ab1c435a5cfa` |
| `ir/debugInfo.knd` | 43,779 | `3120a9356ed31e3c33193482ddd25561d2ccca8c4a4f43dfb44f84fdd186658e` |
| `ir/signatures.knt` | 60,250 | `57bf932f808ec128b9d21e45499db57ae5314c9133c504ff9980b478ef8889a1` |
| `ir/irDeclarations.knd` | 40,668 | `651eff0de63b70664ef55aef3b3a37ab03c5d0b321470f6eae0223d61276619a` |
| `ir/bodies.knb` | 141,926 | `e27eb1b9ee91a07718f11c4104de6a7d3260d7ee2162df29a1b011976b1b9fdf` |

## 2. Source, declaration, and body anchors

**Verified:** `ir/fileEntries.knf` maps the connected sources as follows (record byte ranges are in that file):

| File index | Record bytes | Serialized source path |
|---:|---:|---|
| 2 | `[414,1032)` | `.../commonMain/kotlin/coredevices/haversine/HaversineTransferDelegate.kt` |
| 10 | `[2321,2592)` | `.../commonMain/kotlin/coredevices/haversine/MultipartCollection.kt` |
| 26 | `[6091,6264)` | `.../iosMain/kotlin/coredevices/haversine/ppcommon/PPAudioTimeline.ios.kt` |
| 27 | `[6272,6593)` | `.../iosMain/kotlin/coredevices/haversine/ppcommon/PPCollection.ios.kt` |

**Verified:** the corresponding `IrClass` records in `ir/irDeclarations.knd` are `MultipartCollection` `[14143,15339)`, `PPAudioTimeline` `[39517,40090)`, and `PPCollection` `[40109,40615)`.

Key declaration/body links are:

| Classification | Declaration/member byte | Body ID and `ir/bodies.knb` bytes |
|---|---:|---|
| **Verified** `handleDidFinish` | 4,577 | 85, `[15775,20720)` |
| **Verified** `processMultiPartAudio` | 4,646 | 88, `[20981,22619)` |
| **Verified** `processSinglePartAudio` | 4,735 | 89, `[22619,23108)` |
| **Verified** `emitCompleteTransfer` | 4,824 | 93, `[23514,24730)` |
| **Verified** `MultipartCollection.addPart` | 15,175 | 25, `[58544,60012)` |
| **Verified** `MultipartCollection.flushBuffer` | 15,294 | 27, `[60060,60969)` |
| **Verified** `MultipartCollection.sampleRate` getter | 14,890 | 16, `[56918,57204)` |
| **Verified** `PPAudioTimeline.sampleRateHz` backing field | 39,613 | initializer 1, `[135960,135995)` |
| **Verified** `PPAudioTimeline.sampleCount` backing field | 39,692 | initializer 3, `[136056,136091)` |
| **Verified** `PPAudioTimeline.samples` backing field | 40,012 | initializer 11, `[136440,136516)` |
| **Verified** `PPAudioTimeline` anonymous initializer | 40,074 | 14, `[136845,137141)` |
| **Verified** `PPCollection` anonymous initializer | 40,598 | 13, `[140109,141713)` |

## 3. Backward call trace from `emitCompleteTransfer`

**Verified:** the audited body 93 still anchors both values: `flushBuffer` is called at byte 23,554; `MultipartCollection.sampleRate` is called at 24,263 and immediately converted by `UInt.toLong` at 24,249 before the `TransferComplete` constructor consumes it.

**Verified:** `processMultiPartAudio` body 88 obtains `PPCollection.audioTimeline` at 21,038, reads `currentCollection` at 21,160, constructs a `MultipartCollection` from `timeline.collectionStartIndex.toInt()` at 21,311 when needed, and checks the timeline start index at 21,655. A sequence mismatch emits the accumulated collection at 21,889 and replaces it with a new `MultipartCollection` at 21,988. It calls `addPart` at 22,179 and emits the final part at 22,456.

**Verified:** the multipart `addPart` call has the exact argument flow:

```text
multipart.addPart(
    collection.index,
    collection.buttonPressSequence,
    collection.unixTime,
    timeline
)
```

**Verified:** `processSinglePartAudio` body 89 constructs `MultipartCollection(collection.index)` at 22,757, calls the same `addPart` path at 22,831, and calls `emitCompleteTransfer` at 23,029.

**Verified:** one step farther backward, `handleDidFinish` body 85 constructs `PPCollection(index, data)` at 16,462 from the transfer event’s `ByteArray` and index, reads `audioTimeline` at 17,644, and dispatches to the multipart or single-part processor at 20,499 or 20,624.

## 4. `samples` producer and ownership transformation

**Verified:** `PPAudioTimeline.samples` initializer body 11 creates:

```text
ShortArray(wrap.sampleCount.toInt())
```

The constructor expression begins at byte 136,440 and the `PPResultAudioTimeline_t.sampleCount` read is at 136,469. `sampleCount` itself is captured from the wrapped C value in initializer body 3 `[136056,136091)`.

**Verified:** the `PPAudioTimeline` anonymous initializer tests `wrap.sampleCount != 0` beginning at byte 136,881 and invokes `samples.usePinned` at 137,004. Its serialized function expression at 137,069 selects copy-lambda body 13 `[136577,136845)`.

**Verified:** the copy lambda calls `platform.posix.memcpy` at byte 136,607 with this decoded argument flow:

```text
memcpy(
    pinnedSamples.addressOf(0),
    wrap.samples,
    this.samples.size.toULong() * 2
)
```

The destination `addressOf` call is at 136,623, the external `PPResultAudioTimeline_t.samples` pointer read is at 136,676, and the byte-count multiply is at 136,716.

**Verified:** `PPCollection` audio-result lambda body 12 `[139371,140109)` first constructs `PPAudioTimeline(result.audioTimeline)` at 139,722. It later calls `PPCollection_freeAudioTimeline` at 139,972. Thus the Kotlin `ShortArray` copy is made during wrapper construction before the external timeline allocation is released.

**Inferred:** `PPResultAudioTimeline_t.samples` points to a contiguous native array with one two-byte element per logical sample. This is strongly supported by `ShortArray(sampleCount)` and the exact `samples.size * 2` copy, but the C producer’s implementation is absent, so its allocation and upstream decode cannot be directly verified.

## 5. Multipart buffer and part aggregation

**Verified:** each `MultipartCollection` owns one `kotlinx.io.Buffer`, initialized in field body 3 `[56325,56343)` with `Buffer.<init>` at byte 56,325. Its `_indices` field is a `mutableSetOf()` initialized at 56,606. `addPart` calls `_indices.add(index)` at 58,576, enforcing one addition per index through a serialized `check`.

**Verified:** `addPart` body 25 obtains `timeline.samples` and calls `ShortArray.forEach` at 59,881. The function-reference expression at `[59938,60005)` resolves to `kotlinx.io.writeShortLe` and binds `this.buffer` as its receiver at 59,952. In equivalent pseudocode:

```text
timeline.samples.forEach(buffer::writeShortLe)
```

This appends every part’s `Short` samples to the same collection buffer in collection-processing order.

**Verified:** `flushBuffer` body 27 checks `buffer.size % 2 == 0` (`rem` at 60,113), allocates `ShortArray(buffer.size.toInt() / 2)` at 60,327, enters the serialized array-index loop at 60,602, and performs:

```text
samples[i] = buffer.readShortLe()
```

The `ShortArray.set` expression is at 60,765 and `readShortLe` is at 60,819. The completed array is returned at 60,935 and is the `buf` used by audited body 93.

**Verified format implication:** the Kotlin multipart aggregation buffer is a sequence of signed 16-bit values encoded as two-byte little-endian units. The even-size invariant and paired `writeShortLe`/`readShortLe` are direct evidence for this internal buffer only.

**Unresolved:** no packet header, chunk header, MTU rule, BLE characteristic framing, or device-file container is exposed by this buffer. Treating the internal buffer layout as BLE wire framing or on-device storage format would exceed the evidence.

## 6. `sampleRate` producer and propagation

**Verified:** `PPAudioTimeline.sampleRateHz` initializer body 1 `[135960,135995)` is exactly the getter call `PPResultAudioTimeline_t.sampleRateHz(wrap)`. The connected IR identifies the value as `UInt`.

**Verified:** on the first part, `MultipartCollection.addPart` sets `_sampleRate = timeline.sampleRateHz` at byte 58,817 (timeline getter at 58,851). Later parts are compared against the retained value (`Boolean.not` at 58,914 and `EQEQ` at 58,928); mismatch constructs `IllegalArgumentException` at 59,065. The public sample-rate getter body 16 reads `_sampleRate` at 56,982 and throws `IllegalStateException` at 57,106 if no part has established it.

**Verified:** audited body 93 reads that retained `UInt` through `MultipartCollection.sampleRate` at 24,263 and applies `UInt.toLong` at 24,249. Therefore the final `TransferComplete.sampleRate: Long` originates from `PPResultAudioTimeline_t.sampleRateHz` and is consistency-checked across aggregated parts; no resampling or arithmetic rate transformation occurs in the exposed Kotlin path.

**Unresolved:** the external PPCommon implementation determines how `sampleRateHz` is decoded or selected from the original `ByteArray`; that producer logic is not in either exact KLIB.

## 7. Raw `ByteArray` to timeline relationship

**Verified:** the `PPCollection` anonymous initializer pins constructor parameter `data` at byte 140,145. Function expression 140,187 selects body 8 `[137920,138025)`, which invokes `memScoped` at 137,944; nested function expression 137,967 selects parse body 7 `[137576,137920)`.

**Verified:** parse body 7 calls the following external signature at byte 137,694:

```text
PPCommon.PPCollection_createFromBinaryData(
    dataPinned.addressOf(0),
    data.size.toULong(),
    errorPtr.ptr
)
```

The address call is at 137,710 and the `ByteArray.size` read is at 137,776.

**Verified:** after successful collection creation, the outer initializer calls `PPCollectionSimple_createAudioTimeline(nativeCollection)` at 141,211. Function expression 141,334 selects audio-result body 12, whose return is stored into the `PPCollection.audioTimeline` backing field by `IrSetField` at 141,587. The native collection is released with `PPCollection_free` at 141,662.

This is the complete serialized relationship available in the supplied KLIB:

```text
transfer-event ByteArray
  -> PPCollection_createFromBinaryData(...)          [external]
  -> PPCollectionSimple_createAudioTimeline(...)     [external]
  -> PPResultAudioTimeline_t
  -> ShortArray(sampleCount) + memcpy(size * 2)
  -> MultipartCollection.buffer::writeShortLe
  -> flushBuffer/readShortLe
  -> TransferComplete.samples
```

## 8. Exact external/unavailable-code boundary

**Verified:** the script scans all 29 serialized source chunks and all 427 recovered in-KLIB function/accessor/constructor declarations. It finds calls/signatures but no `IrFunction` declaration or body for:

- `PPCommon.PPCollection_createFromBinaryData`
- `PPCommon.PPCollectionSimple_createAudioTimeline`
- `PPCommon.PPCollection_freeAudioTimeline`
- `PPCommon.PPCollection_free`

**Verified:** the canonical manifest names their provider boundary as `io.github.coredevices.haversine:haversine-cinterop-PPCommon`. The previously audited target-specific `native/` directories are empty, so this exact corpus does not contain the provider implementation or machine code to continue through it.

**Unresolved at this exact boundary:** PPCommon’s binary parser, audio timeline construction, packet/container framing, codec or decompression, original device storage encoding, and any application/storage cryptography.

## 9. Certainty limits and protocol implications

- **Verified:** application-visible completion samples are a Kotlin `ShortArray`; PPCommon supplies a native `sampleCount`, sample pointer, and `sampleRateHz`; Kotlin copies `sampleCount * 2` bytes into an owned `ShortArray`.
- **Verified:** multipart assembly validates unique part indices, retains one sample rate, rejects rate mismatches, and concatenates part samples through a persistent little-endian two-byte buffer before producing the completion array.
- **Inferred:** the PPCommon result is PCM-like signed 16-bit sample data at `sampleRateHz`. “PCM-like” is deliberately weaker than a storage/wire codec conclusion because PPCommon may have decoded or transformed another representation first.
- **Unresolved:** original storage codec/container, transmitted audio format, BLE packet/chunk framing, and any transform performed inside the external parser/timeline functions.
- **Unresolved:** BLE link-layer encryption versus application/storage encryption. This trace reaches PPCommon parsing, not BLE configuration or cryptographic implementation.
- **Unresolved:** the persistent shared-secret hypothesis. No secret/key derivation, persistence, or cryptographic call is exposed by this connected IR segment, so neither presence nor absence is established.

## 10. Validation, preservation, and next trace

**Verified:** the decoder exits `0` only after validating artifact hashes/manifests, Phase 1 identity, source indexes, declaration/body linkage, exact call offsets, argument and function-reference relationships, lambda-to-body links, field assignment, absence of in-KLIB PPCommon implementations, relevant-file byte equality, and full semantic equality across both targets.

**Verified:** an independent second invocation and a byte comparison of both stdout captures are part of Phase 2 closure. The final validation result and output identity are recorded in the existing `./PROGRESS.md` chronological log.

**Verified preservation condition:** the canonical archives, extracted trees, acquisition evidence, provenance, Phase 1 decoder, and Phase 1 evidence were read only. Their identities are rechecked during closure.

**Unresolved / next outstanding trace:** inspect the remaining exact KLIB metadata around `haversine-cinterop-haversineSatelliteLibrary` to determine whether upstream transfer/BLE configuration or security facts are serialized. PPCommon codec/framing internals cannot be continued from this corpus unless an authoritative implementation-bearing input becomes available.
