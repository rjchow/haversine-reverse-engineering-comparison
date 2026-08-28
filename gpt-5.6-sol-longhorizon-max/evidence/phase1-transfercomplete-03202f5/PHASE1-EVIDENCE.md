# Phase 1 KLIB evidence: `TransferStatus.TransferComplete`

Version: `03202f5`
Evidence carrier: `./evidence/phase1-transfercomplete-03202f5/`
Classification rule: statements below are **Observed**, **Inferred**, or **Unresolved**. No Mach-O code or native disassembly is claimed.

## Reproduction method

Run:

```sh
python3 ./evidence/phase1-transfercomplete-03202f5/decode_phase1.py
```

The decoder is a bounded, standard-library-only implementation for the KLIB big-endian blob tables, protobuf wire records, Kotlin `BinarySymbolData`, and Kotlin `BinaryNameAndType` used in this increment. It validates table bounds and unique matches before printing findings. Decoder SHA-256 at completion: `b01360b225460ab65d1011976981b19788e510ad084d72733aa265bf8af78198`.

Kotlin IR field numbers were checked against JetBrains Kotlin `v2.2.20` `KotlinIr.proto` at `https://raw.githubusercontent.com/JetBrains/kotlin/v2.2.20/compiler/ir/serialization.common/src/KotlinIr.proto`, streamed SHA-256 `bf9a64a652584082a0811ff38effdd4f0f4a8b1c8cb013881ea39f6e3155f954`. That schema is a decoding specification, not a substitute analysis artifact; all findings below come from the two audited local KLIBs.

## Exact target validation

Observed:

- `./artifacts/03202f5/downloads/haversine-iosarm64-03202f5.klib`: SHA-256 `4f14675b857cff246dbc8ad607c3003972cc04506823e5ab40a42055eb7ec576`; extracted manifest target `ios_arm64`.
- `./artifacts/03202f5/downloads/haversine-iossimulatorarm64-03202f5.klib`: SHA-256 `9ba0534f81762d59c2e73b24f053933836fe10cbdf7497d578f8e950f53e46a7`; extracted manifest target `ios_simulator_arm64`.
- The decoder independently compared the 11 analysis-bearing entries used here. Every corresponding entry is byte-identical across targets, and the complete decoded semantic summary is identical.

Relevant common-entry identities:

| SHA-256 | Bytes | KLIB-relative entry |
|---|---:|---|
| `6288180a0284e746cfe1ab1b5a658f26a9474fa6337e69b98393ed3744799ac7` | 2,529 | `linkdata/package_coredevices.haversine/02_haversine.knm` |
| `965e673bd8ee9e9888c0f5c2460b77f61af13d440002d53c3d6eddbb241d2ebc` | 1,655 | `linkdata/package_coredevices.haversine/10_haversine.knm` |
| `442ddd31a2191d7d28a4e50825866e5dbae089b5e2a8e34c40958d84f7b862a1` | 1,553 | `linkdata/package_coredevices.haversine/13_haversine.knm` |
| `e56c96e9b82d1e8048daab6106c4d91c6a8cb5c5b86349479a77ba0f4b07cf48` | 259 | `linkdata/package_coredevices.haversine/14_haversine.knm` |
| `88bc402caa288fdd438fc2b1ff7130743731798920e430cfcd47f53615400a20` | 559 | `linkdata/package_coredevices.haversine/15_haversine.knm` |
| `e3fd608497deb8a2e9050341b3204bc9b69a79f5f4196d4dd64a3f1cc59a7492` | 6,725 | `ir/fileEntries.knf` |
| `22aa21d375229618e52c5cbbb485b5a825acd2d2f117f49bd3b4ab1c435a5cfa` | 43,969 | `ir/strings.knt` |
| `3120a9356ed31e3c33193482ddd25561d2ccca8c4a4f43dfb44f84fdd186658e` | 43,779 | `ir/debugInfo.knd` |
| `57bf932f808ec128b9d21e45499db57ae5314c9133c504ff9980b478ef8889a1` | 60,250 | `ir/signatures.knt` |
| `651eff0de63b70664ef55aef3b3a37ab03c5d0b321470f6eae0223d61276619a` | 40,668 | `ir/irDeclarations.knd` |
| `e27eb1b9ee91a07718f11c4104de6a7d3260d7ee2162df29a1b011976b1b9fdf` | 141,926 | `ir/bodies.knb` |

## `TransferComplete` declaration

Observed in `linkdata/package_coredevices.haversine/13_haversine.knm`:

- Exact qualified identity: `coredevices.haversine.TransferStatus.TransferComplete`.
- Qualified-name ID `7`; class message bytes `[1337,1516)`.
- Literal `TransferComplete`: metadata string ID `13`, byte offset `215`.
- Primary-constructor message begins at byte `1344`.

Constructor order and types:

| Arg | Name | Type | Name byte | Parameter byte | Type-record byte |
|---:|---|---|---:|---:|---:|
| 0 | `satellite` | `coredevices.haversine.KMPHaversineSatellite` | 58 | 1,346 | 1,479 |
| 1 | `collectionStartCount` | `kotlin.Long` | 530 | 1,352 | 1,483 |
| 2 | `buttonSequence` | `kotlin.String?` | 298 | 1,358 | 1,487 |
| 3 | `collectionIndex` | `kotlin.Int` | 349 | 1,364 | 1,493 |
| 4 | `samples` | `kotlin.ShortArray` | 558 | 1,370 | 1,497 |
| 5 | `sampleRate` | `kotlin.Long` | 579 | 1,376 | 1,483 |
| 6 | `buttonReleaseTimestamp` | `kotlin.time.Instant?` | 591 | 1,382 | 1,501 |
| 7 | `transferCompleteTimestamp` | `kotlin.time.Instant` | 615 | 1,388 | 1,507 |
| 8 | `isContiguous` | `kotlin.Boolean` | 642 | 1,394 | 1,511 |

The eight subclass properties after inherited `satellite` are serialized at bytes `1400`, `1409`, `1418`, `1427`, `1436`, `1445`, `1454`, and `1463`, in the same order as arguments 1–8.

## Immediate backward trace and producer body

Observed source-table anchors:

- `fileEntries.knf` index `2`, record byte `414`: `upstream-ci/haversine-kmp/haversine/src/commonMain/kotlin/coredevices/haversine/HaversineTransferDelegate.kt`.
- `fileEntries.knf` index `13`, record byte `2884`: `upstream-ci/haversine-kmp/haversine/src/commonMain/kotlin/coredevices/haversine/TransferStatus.kt`.

Observed declaration/body linkage:

- `emitCompleteTransfer` is signature record `368` at `signatures.knt` byte `6760`; debug record `128` at `debugInfo.knd` byte `5974` is `emitCompleteTransfer(coredevices.haversine.KMPHaversineSatellite;coredevices.haversine.MultipartCollection){}`.
- Its `IrFunction` begins at `irDeclarations.knd` byte `4824`, has symbol `94208` (`FUNCTION_SYMBOL`, signature ID `368`), and points to body ID `93`.
- Body ID `93` occupies `bodies.knb` bytes `[23514,24730)`.
- The body declares `buf` (symbol `97288`, declaration byte `23533`) initialized by `MultipartCollection.flushBuffer(multipart)` and `isContiguous` (symbol `98056`, declaration byte `23602`) initialized by `MultipartCollection.isContiguous(multipart)`.
- `TransferComplete.<init>` is signature record `391` at byte `7042`; debug record `137` at byte `6304` carries the exact nine-argument signature shown above.
- Its constructor expression starts at body byte `24015` and is the second argument to `kotlinx.coroutines.flow.MutableSharedFlow.emit` on `_transferStatus`.

Observed argument data flow:

```text
satellite                  <- satellite
collectionStartCount       <- multipart.startIndex.toLong()
buttonSequence             <- multipart.finalSequence
collectionIndex            <- multipart.indices.last()
samples                    <- buf, where buf := multipart.flushBuffer()
sampleRate                 <- multipart.sampleRate.toLong()
buttonReleaseTimestamp     <- multipart.releaseTimestamp
transferCompleteTimestamp  <- Clock.System.now()
isContiguous               <- isContiguous, where isContiguous := multipart.isContiguous()
```

Observed immediate upstream call references:

- `HaversineTransferDelegate.processMultiPartAudio(KMPHaversineSatellite, PPCollection)`: signature record `350`, body ID `88` at byte `20981`; two calls to `emitCompleteTransfer` at body expression bytes `21889` and `22456`.
- `HaversineTransferDelegate.processSinglePartAudio(KMPHaversineSatellite, PPCollection)`: signature record `351`, body ID `89` at byte `22619`; one call to `emitCompleteTransfer` at body expression byte `23029`.

This establishes more than string adjacency: signature IDs are decoded from each call symbol, the declaration explicitly selects body ID `93`, and body call/constructor records identify all inputs.

## Connected audio, storage, BLE, framing, and crypto layer

Observed in the decoded IR string/declaration neighborhood:

- `HaversineTransferDelegate.kt` contains `audioTimeline`, `PPAudioTimeline`, `processMultiPartAudio`, `processSinglePartAudio`, and `sampleRate` (representative `strings.knt` bytes `4607`, `4620`, `5093`, `5114`, and `5520`).
- `MultipartCollection.kt` contains `sampleRateHz`, `samples`, `writeShortLe`, `readShortLe`, and the literal `Buffer size must be even to read 16-bit samples.` (bytes `12228`, `12493`, `12560`, `12783`, and `12594`).
- `PPAudioTimeline.ios.kt` exposes `PPResultAudioTimeline_t`, `sampleRateHz`, `sampleCount`, and `samples` (bytes `41166`, `41202`, `41312`, and `41454`).
- `PPCollection.ios.kt` names `PPCollectionSimple_createAudioTimeline`, `PPResultAudioTimeline_t`, `samples`, and `PPCollection_freeAudioTimeline` (bytes `43480`, `43565`, `43605`, and `43625`).
- The bounded storage vocabulary found `CollectionIndexStorage` and cached-advertisement/update state. It did not expose a connected persisted-audio format in this evidence layer.

The decoder searched every entry in all 29 `ir/strings.knt` source chunks. Category totals were: audio `47`, storage `21`, BLE `0`, framing `0`, and crypto `0`. Regexes are embedded in `decode_phase1.py`. Zero hits are bounded vocabulary results, not universal absence proofs.

## Certainty and remaining blockers

- **Observed:** `TransferComplete` has the exact declaration and field structure above; the producer body and upstream call relationships are serialized in the KLIB IR and are identical across both targets.
- **Observed:** the connected layer passes a `ShortArray` plus a `Long` sample rate to completion status; multipart code names little-endian short writes/reads and requires an even byte count for 16-bit samples.
- **Inferred:** `ShortArray`, `writeShortLe`/`readShortLe`, and the even-byte invariant support signed 16-bit little-endian handling inside `MultipartCollection`. This does not prove the original device-side storage encoding or BLE transmission encoding.
- **Unresolved:** device-side stored codec/container; BLE packet/chunk framing; BLE link-security settings; application/storage encryption; and the persistent shared-secret hypothesis.
- **Unresolved:** behavior may reside behind external `HaversineSatelliteLibrary` or `PPCommon` interfaces, neither of which has an implementation payload in these exact KLIB entries.
- **Blocker retained:** both exact KLIBs lack Mach-O payloads; this increment is metadata/IR analysis, not native disassembly.

## Validation result

`python3 ./evidence/phase1-transfercomplete-03202f5/decode_phase1.py` exited `0` after checking both exact archive hashes, both manifest targets, the relevant cross-target file identities, decoded semantic equality, unique signature/declaration matches, body linkage, exact constructor arity, and the expected two immediate caller declarations.
