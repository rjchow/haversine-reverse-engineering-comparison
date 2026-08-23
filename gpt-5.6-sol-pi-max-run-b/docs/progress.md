# Haversine reverse-engineering progress

Last updated: 2026-08-23

## Goal

Determine the Pebble Index recording representation, Haversine transfer/framing and decode path, integrity mechanisms, and whether recording data uses application-layer/storage encryption or a registration-derived shared secret. Produce an evidence-cited technical report sufficient to guide an independent client.

## Status

- [x] Read `brief.md` completely.
- [x] Inventory the initially available files and local analysis tools.
- [x] Download and verify both Maven `.klib` artifacts.
- [x] Unpack and inventory both archives.
- [x] Compare manifests, metadata, symbols, strings, bitcode, and native objects across device/simulator and both cinterop dependencies.
- [x] Locate `TransferStatus.TransferComplete` construction and trace `samples` backward.
- [x] Identify and characterize the audio codec/representation, including a standalone decoder and native round-trip test vector.
- [x] Reconstruct GATT roles, Telesto request/response, collection/TLV, multipart, button, and audio framing.
- [x] Trace integrity, acknowledgement, retransmission, resume, and deletion behavior available in the binaries.
- [x] Trace relevant cryptography, registration, and persistent-state paths.
- [x] Verify applicable Kotlin/PPCommon conclusions across device and simulator variants.
- [x] Write and audit the final technical report (`REPORT.md`).

## Findings so far

### Artifact structure and cross-target comparison

- Downloaded both exact Maven artifacts. SHA-256:
  - iOS ARM64: `4f14675b857cff246dbc8ad607c3003972cc04506823e5ab40a42055eb7ec576`
  - iOS simulator ARM64: `9ba0534f81762d59c2e73b24f053933836fe10cbdf7497d578f8e950f53e46a7`
- Each `.klib` is a ZIP with 50 entries / 40 non-directory files and 370,691 (device) or 370,701 (simulator) uncompressed bytes.
- There are **no native objects, static libraries, or LLVM bitcode members in these top-level klibs**. Their implementation is serialized Kotlin IR (`bodies.knb`, declarations, signatures, types, debug info, and string tables) plus Kotlin metadata (`.knm`). The target `native/` and `included/` directories are empty.
- After normalizing the target directory name, 39 of 40 files are byte-identical across device and simulator. Only `manifest` differs: `native_targets=ios_arm64` versus `native_targets=ios_simulator_arm64` (and the corresponding empty target directory). Thus the Kotlin implementation under investigation is exactly identical across the two variants.
- Both were built by Kotlin `2.2.20` (`abi_version=2.2.0`, metadata `1.4.1`). The manifest names two especially important implementation dependencies: `haversine-cinterop-haversineSatelliteLibrary` and `haversine-cinterop-PPCommon`.

### First recovered transfer/decode path

The serialized IR string table exposes declarations, operations, literals, and cinterop calls—not merely public API names. It establishes this initial path:

`IOSHaversineTransferDelegate.collectionTransferDidFinishWith(NSData, index, satelliteId)`
→ converts `NSData` to Kotlin `ByteArray`
→ `HaversineTransferDelegate.collectionTransferDidFinish`
→ event `DidFinish(data, index, satellite)`
→ `handleDidFinish`
→ `PPCollection(index, data)`
→ native cinterop `PPCollection_createFromBinaryData(...)`
→ `PPCollectionSimple_createAudioTimeline(...)`
→ `PPAudioTimeline`
→ copies native `timeline.samples` into Kotlin `ShortArray`
→ single- or multipart accumulation
→ `TransferStatus.TransferComplete(... samples: ShortArray, sampleRate, ...)`.

Important direct evidence from `default/ir/strings.knt`:

- `PPCollection` calls `PPCollection_createFromBinaryData`, then accessors for Unix time, button sequence, lifetime count, and `PPCollectionSimple_createAudioTimeline`.
- `PPAudioTimeline` exposes `sampleRateHz`, `sampleCount`, `isMultiPart`, `isFinalPart`, `collectionStartIndex`, and `samples`. It allocates a Kotlin `ShortArray` and uses `memcpy` from the native `samples` pointer for `size * 2` bytes.
- `MultipartCollection.addPart` writes every returned `Short` into a `kotlinx.io.Buffer` with `writeShortLe`; `flushBuffer` requires an even byte count and reconstructs a `ShortArray` with `readShortLe`. This is an internal Kotlin accumulation representation, not yet evidence of wire endianness.
- Transfer logic rejects empty collection data, truncates oversized data to 5 MiB before parsing, distinguishes audio/non-audio, handles sequence mismatch/noncontiguous multipart collections, and emits `IrrecoverableDataDetected` on parse failure.

This means the top-level Haversine Kotlin klib does **not itself decode a recognizable codec**. Parsing/audio reconstruction occurs inside the transitive native `PPCommon` cinterop dependency.

### Native dependencies recovered

- Maven Gradle metadata disclosed and allowed downloading all per-variant files, including:
  - device `libPPCommon_static.a` (38,776 bytes) and simulator universal `libPPCommon_static.a` (75,512 bytes),
  - device `libHaversineSatelliteLibrary.a` (4,571,936 bytes) and simulator universal library,
  - cinterop LLVM bitcode stubs and complete cinterop metadata.
- Simulator static libraries contain x86_64 and arm64 slices. Device and simulator PPCommon implementations have the same function set; x86_64 was used for easier decompilation and arm64 disassembly was retained for verification.
- Installed exact Kotlin/Native 2.2.20 tooling. `klib dump-ir` recovered complete source-level Kotlin IR (including original source paths), and `klib dump-metadata` recovered C struct layouts and enum values.
- Installed Ghidra 12.1.3 and added `scripts/GhidraDecompileAll.java`; generated decompilations are under `work/simulator/*-ghidra.c`.

### Codec and exact audio records

**Directly established:** Index audio collections support record type `0x50` (`UNCOMPRESSED_16BIT_AUDIO`) and `0x51` (`COMPRESSED_16BIT_AUDIO`). Production firmware constructs `0x51` records. It is not ADPCM, Speex, Opus, or a standard speech codec. It is a custom lossless/quantized predictive Rice-like bit encoding named `DDRiceCompression` in symbols and source filenames.

`PPCollection_createAudioTimeline` has two paths:

- Type `0x50`: copy signed 16-bit samples directly from the record into a new buffer.
- Type `0x51`: initialize `DDRiceDecompressionDecoder`, repeatedly call `DDRiceDecompressionChannel_decodeDiff`, then `DDRiceDecompressionChannel_nextWord`, appending one 16-bit sample until the exact declared compressed bit count is exhausted.

Compressed record layout (all multibyte fields little-endian), established from PPCommon disassembly and contemporaneous ring firmware 3.60 construction:

| Record-relative offset | Size | Meaning |
|---:|---:|---|
| 0 | 1 | record type `0x51` |
| 1 | 4 | record payload size = `9 + ceil(compressedBitCount/8)` |
| 5 | 1 | codec parameters: high nibble controls bounded unary/Rice escape; low nibble is sample quantization/right-shift |
| 6 | 4 | exact compressed bit count |
| 10 | 4 | sample rate Hz |
| 14 | variable | MSB-first compressed bitstream |

Uncompressed record layout:

| Record-relative offset | Size | Meaning |
|---:|---:|---|
| 0 | 1 | record type `0x50` |
| 1 | 4 | payload size = `4 + 2 * sampleCount` |
| 5 | 4 | sample rate Hz |
| 9 | variable | native little-endian signed PCM16 samples |

The decoder reconstructs a mono sequence through two 16-bit integrations: decoded modular signed second difference → previous first difference → previous quantized sample, then left-shifts by the low codec-parameter nibble. There is one channel state and one output sample per decoded symbol, proving mono PCM output.

### Sample rate and ring-side representation

The sample rate is an explicit per-audio-record `uint32`, not hardcoded by Haversine. The exact ring firmware contemporaneous with artifact publication resolves its production value:

- The Haversine klib points to public `haversine_update.json` firmware metadata.
- Git history identified firmware 3.60 (published 2026-04-02, immediately before the 2026-04-06 `03202f5` artifacts).
- In firmware 3.60 function `0x07fc5a74`, the ring constructs the type-`0x51` record header byte-by-byte. It writes sample-rate bytes `40 1f 00 00`, i.e. **8,000 Hz little-endian**, before programming the header to collection storage.
- The same function sets type `0x51`, payload size `compressedBytes + 9`, codec parameter byte, and exact compressed bit count. Thus the format is used on-ring/in stored collections and then transferred unchanged as a Telesto collection object.

### Ring collection object framing

`GSParseRecordsInRawData` supports three outer length forms (legacy 3-byte big-endian payload length, `ff + uint16_le` payload length, and current `uint32_le` total-object length). Firmware 3.60 uses current `uint32_le` total length followed by typed records. Normal records use `type:u8 + payloadSize:u16_le + payload`; large audio records `0x50/0x51` use `type:u8 + payloadSize:u32_le + payload`. No collection-level CRC/checksum/hash/tag is parsed.

Firmware function `0x07fc5a74` writes a 45-byte initial header before compressed bytes:

- offset 0: current total collection size (`uint32_le`, later finalized),
- offset 4: type `0x35` swing-time-correction record (`size=4`, initially `0xffffffff`),
- offset 11: type `0x52` multipart info (`size=6`, start index, `isMultiPart`, `isFinalPart`),
- offset 20: type `0x53` button sequence (`size=8`, sequence and count),
- offset 31: type `0x51` compressed-audio header (14 bytes including type).

At finalization firmware appends ordinary metadata records from a descriptor table: `SWING_UTC` (`0x02`, 4-byte Unix time), platform versions (`0x25`, 4 bytes), device ID (`0x01`, 6 bytes), lifetime collection count (`0x54`, 4 bytes), and optionally application-data store (`0x27`, 140 bytes). This explains all metadata consumed by `PPCollection` and Haversine.

### Telesto collection transfer

The native transport uses two logical GATT streams: Telesto control and Telesto data. The application protocol has:

- 13-byte packed request: `type:u8`, `address:u32_le`, `offset:u32_le`, `length:u32_le`.
- Operations: erase=1, program=2, read=3, cancel=4, erase+program=5.
- 12-byte packed response: `error:u32_le`, `info:u32_le`, `length:u32_le`.
- Recording enumeration reads 4 bytes from virtual address `0x40030005` (`TELESTO_STORED_COLLECTION_INDEXES`).
- Each collection is read with type 3 from address `0x40020000 | collectionIndex`, offset 0, length 0 (whole object).
- Haversine accumulates arbitrary data-notification chunks up to 0xA0000 bytes, but invokes `collectionTransferDidFinish` only after the complete response-declared object length has arrived. Multipart recordings span multiple complete collection objects.
- Telesto itself exposes no packet sequence number, CRC, hash, FEC, or retransmission field in these binaries. It relies on ordered CoreBluetooth/GATT delivery and write/notification flow control; request completion is tied to a 12-byte response and exact response length.

### Registration/key-management evidence

The registration payload is **not a cryptographic key**. `programSatelliteWithUserID` creates `PPRingApplicationData` containing version 1, a 32-bit noncryptographic fingerprint, current Unix timestamp, and a 129-byte UID string. `PPRingApplicationData.c` computes the fingerprint using a simple integer bit mixer (visible constants and implementation), serializes a fixed 141-byte structure, and programs it to Telesto application-data address `0x40000000`.

No Haversine recording-decode function accepts or reads a key, UID, token, nonce, or device secret. PPCommon has no cryptographic imports. Strict symbol/import and literal searches of the complete Haversine native library found no AES/CCM/GCM/ChaCha/Poly1305/HKDF/HMAC/SHA-256/ECDH/X25519/CommonCrypto/CryptoKit/Keychain calls in the transfer path (Swift mangling substrings such as `AESo`/`SHAASQ` were rejected as false positives). Pairing persistence visible in the app is the ring UUID and last collection index; the UID is an authorization/ownership marker, not decode material. Modern app logic even skips application-data programming on firmware >=3.62, further contradicting a required shared recording key.

### Validation and implementation artifacts

- `scripts/ddrice_decoder.py` is a standalone recovered decoder. It passes a 142-bit native round-trip vector generated by directly executing the recovered ARM64 encoder/decoder object.
- `scripts/index_collection_decoder.py` parses all three accepted outer-length formats, ordinary/large TLVs, multipart/button metadata, type `0x50` PCM, and type `0x51` DDRice; it can emit raw PCM16LE.
- A synthetic current-format collection was parsed both by the Python implementation and by the recovered native `PPCollection_createFromBinaryData`/`PPCollection_createAudioTimeline` code linked as a macOS ARM64 harness. Both returned start index 42, rate 8000, 16 identical samples, and multipart/final flags.
- Exact GATT mapping recovered from Swift relocations/disassembly:
  - service `607B...B0C3`,
  - Telesto data `DAAD...D801`,
  - Telesto control `C0EF...0B39`,
  - system input `1D1F...0585`.
  Control/data are notification channels and normal writes use CoreBluetooth without-response; system input uses with-response. Firmware GATT descriptors show max value lengths 181 (data), 13 (control), and 12 (system input), with both write-request/write-command plus notify support; these are transport limits, not audio frames.
- Transfer performs read-only collection operations and sends no per-collection ACK/delete. Resume is local last-index persistence. `programCollectionCount(0)` is a separate destructive all-collection reset using Telesto erase+program at `0x40030000`.
- Haversine's native cache is JSON in `NSUserDefaults` under `HaversineSatelliteState_<UUID>`, containing nonsecret state/application data/fingerprint/last index. No Keychain key exists.
- `REPORT.md` now contains the requested ten-section technical report and independent-client procedure.

### Version nuance

The exact Haversine artifact was published 2026-04-06; firmware 3.60 was published 2026-04-02 and directly writes 8,000 Hz plus codec parameter `0x84`. These are per-record firmware values, not universal constants: much later firmware 3.75 writes 9,997 Hz while retaining parameter `0x84`. The report therefore tells independent clients to honor record fields.

### Initial environment

The repository initially contained only the brief, sandbox/runner files, and session logs. Available built-in tools include Apple `file`, archive tools, `strings`, LLVM-compatible `nm`, `otool`, Apple `objdump`, Python 3.13, `curl`, and Java. Standalone `llvm-dis`, `llvm-bcanalyzer`, Ghidra, radare2/rizin, and Kotlin `klib` were not initially on `PATH`.

## Evidence/artifact map

- `brief.md` — investigation requirements and known app behavior.
- Artifact URLs are recorded in `brief.md`; local downloads will go under `artifacts/`.
- Extracted files and generated inventories will go under `work/`.
- Reusable analysis scripts will go under `scripts/`.

## Immediate next actions

Core investigation and report are complete. Outstanding items require external/device evidence rather than more static analysis of the supplied artifacts:

1. Capture one real collection/GATT session to provide an external production test vector and tune timeouts.
2. Device-test old-firmware application-data programming and the destructive collection-count reset.
3. Obtain a flash dump or labeled lower storage driver if physical-media transparent encryption must be ruled out absolutely.

Final validation completed: both Python scripts compile; the DDRice native vector passes; the synthetic collection parser output matches the recovered native PPCommon output; strict crypto-import searches of codec/parser/transfer objects remain empty.

## Method/claim discipline

Major conclusions will be marked as directly known, strongly inferred, or unresolved, and will cite an archive member plus symbol/string/offset or recovered pseudocode. BLE link encryption will be kept separate from application-layer and storage-at-rest encryption.
