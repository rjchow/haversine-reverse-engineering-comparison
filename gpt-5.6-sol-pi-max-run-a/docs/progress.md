# Haversine reverse-engineering investigation log

This is the durable checkpoint for the investigation requested in `brief.md`. Update it after each meaningful step so work can resume after context compaction.

## Objective

Recover, with binary evidence, the Index 01 recording/audio representation, Haversine framing and decoding path, integrity/reliability behavior, and any application-layer or at-rest cryptography/key management from the two Kotlin/Native artifacts at version `03202f5`.

## Current status

**Phase:** report complete; targeted validation/follow-up only
**Last updated:** 2026-08-23T08:47:05Z

## Work plan / outstanding tasks

- [x] Download both Maven `.klib` artifacts and verify hashes.
- [x] Inventory and extract every member of the two primary archives and their bundled cinterop dependencies.
- [x] Identify and install the matching Kotlin/Native 2.2.20 tools; dump the primary library IR and cinterop metadata.
- [x] Diff primary manifests/IR and extract/compare native objects from device and simulator variants.
- [x] Build protocol/audio/codec/crypto/persistence symbol, string, import, and algorithm-signature inventories.
- [x] Locate `TransferStatus.TransferComplete` construction and trace `samples` backward through Kotlin into native PPCommon decoding.
- [x] Recover and characterize the byte-to-`ShortArray` decoder, including ring-side encoder confirmation.
- [x] Recover transport, collection, metadata-record, and audio-bitstream layouts separately.
- [x] Trace integrity, sequencing, acknowledgement, resume, and retransmission behavior.
- [x] Trace registration and all possible key generation/storage/use paths.
- [x] Establish recording-path crypto status separately from BLE link security.
- [x] Compare all key findings in both architecture artifacts.
- [x] Produce the requested technical report with evidence, unknowns, and independent-client implications (`REPORT.md`).

## Chronological log

### 2026-08-23T08:08:22Z — Initialized

- Read `brief.md` in full.
- Repository initially contains only `brief.md`, launcher/session files, and no downloaded artifacts.
- Basic Apple/binutils tools are available (`file`, `unzip`, `zipinfo`, `strings`, `nm`, `otool`, `objdump`, `xcrun`). Standalone LLVM utilities, Kotlin `klib`, Ghidra, and rizin/radare2 are not currently on `PATH`; alternate installed toolchains still need investigation.
- Maven endpoints are reachable. HEAD responses report 135,410 bytes (iosArm64; SHA-1 `44e74fa88480eed6a0bc53c3b02ddb731248a6b6`) and 135,476 bytes (iosSimulatorArm64; SHA-1 `2b4b20e3b1d57b21a423445ba63458edaa0b51b0`).

### 2026-08-23T08:11:38Z — Primary archives and hidden implementation payload recovered

- Downloaded and verified both requested artifacts. SHA-256: device `4f14675b857cff246dbc8ad607c3003972cc04506823e5ab40a42055eb7ec576`; simulator `9ba0534f81762d59c2e73b24f053933836fe10cbdf7497d578f8e950f53e46a7`.
- Each requested `.klib` is a ZIP containing serialized Kotlin IR (`bodies.knb`, declarations, signatures, strings, types, debug info) plus Kotlin metadata. Compiler is Kotlin 2.2.20, ABI 2.2.0, metadata 1.4.1. There is no direct native object in the primary archive.
- Aside from target name and manifest, all primary Kotlin IR files are byte-identical across device and simulator.
- Gradle module metadata revealed two same-module cinterop artifacts not obvious from the POM. Downloaded/extracted both variants:
  - `cinterop-haversineSatelliteLibrary` embeds `libHaversineSatelliteLibrary.a` (4,571,936-byte device ARM64 archive; 9,005,008-byte universal simulator archive).
  - `cinterop-PPCommon` embeds `libPPCommon_static.a` (38,776-byte device ARM64 archive; 75,512-byte universal simulator archive).
  - Both also include LLVM-bitcode cinterop stubs and detailed Kotlin/Native declarations.
- Extracted device static archives into individual symbol-rich Mach-O objects. Satellite object names identify transport/transfer components, notably `HaversineTransferCollectionsOperation`, `TelestoController`, and `HaversineLinkController`. PPCommon object names include `PPCollection.o` and, critically, `DDRiceCompression.o` (algorithm identity still to be proven by code tracing).
- Kotlin IR strings expose the high-level completion path: transferred collection bytes -> `PPCollection_createFromBinaryData` -> `PPCollectionSimple_createAudioTimeline` -> `PPResultAudioTimeline_t.samples` -> Kotlin `PPAudioTimeline.samples: ShortArray` -> multipart buffering via little-endian 16-bit writes/reads -> `TransferStatus.TransferComplete(samples, sampleRate, ...)`. This is an initial string-table observation; exact IR/native call chains and implementations remain to be recovered.
- Empty published source JARs confirm source is not directly bundled. Downloaded common and target metadata JARs for declaration recovery.

### 2026-08-23T08:17:53Z — Matching IR tooling, full native debug data, and real codec path

- Installed the matching Kotlin/Native 2.2.20 distribution locally and successfully ran `klib dump-ir` on the primary artifact (8,689 lines / 1.28 MB). This recovers function bodies rather than relying on strings. Cinterop metadata dumps recover full public C/Objective-C declarations.
- Found that the native satellite C objects retain rich DWARF despite the library appearing compiled/stripped at first glance: exact typedefs, struct member offsets, enum values, local-variable names, source paths, and source line mappings are available. Simulator archives are universal x86_64+arm64; extracted both, enabling simpler x86_64 disassembly.
- Recovered the current transfer operation structure and Telesto requests from DWARF/disassembly:
  - packed 13-byte request = `u8 type, u32 address, u32 offset, u32 length`;
  - packed 12-byte response = `u32 error, u32 info, u32 length`;
  - stored-index read targets virtual address `0x40030005`, length 4;
  - collection read targets `0x40020000 | uint16_index` and buffers up to 655,360 bytes;
  - advertising-state read targets `0x4003000e`, length 10;
  - each completed collection is delivered as one `(byte*, size, uint16 index)` delegate callback, though Telesto/BLE streams its bytes in smaller chunks.
- Disassembled `PPCollection_createAudioTimeline` and established two supported audio record paths:
  1. uncompressed: sample rate is a 32-bit field and the remaining payload is copied as 16-bit samples;
  2. compressed: initializes `DDRiceDecompressionDecoder`, repeatedly calls `DDRiceDecompressionChannel_decodeDiff` then `nextWord`, and appends reconstructed 16-bit samples until end-of-bitstream. Sample rate is again a 32-bit record field.
- Disassembled `DDRiceCompression.o`. Bits are consumed MSB-first. One decompression channel reconstructs a second-order predictor (`first_delta += decoded_diff; sample += first_delta`) and applies a configurable left shift from the low nibble of a one-byte channel header. The high nibble controls the unary/Rice escape threshold. Exact signed residual mapping and full decoder pseudocode are still being normalized and tested.
- Exact-word crypto scan over Kotlin/native names, strings, and undefined imports returned no AES/CommonCrypto/CryptoKit/ChaCha/HKDF/HMAC/SHA/key-exchange/encrypt/decrypt primitives. This is strong negative evidence but recording, registration, and persistence paths are still being audited before a final `no`.

### 2026-08-23T08:34:51Z — Ring encoder found; 8 kHz, 12-bit quantization, exact audio records

- The Haversine IR itself contains a mutable firmware-update URL. Cloned its public `HyperionSensing/firmware_releases` history and recovered Core Ring firmware **3.60** (commit `95352ed`, 2026-04-02), the release immediately preceding the Haversine artifact publication on 2026-04-06. This is a directly linked supplementary artifact, not an unrelated firmware guess.
- Decoded the 29,412-byte SUOTA image. Its 64-byte update header precedes a Cortex-M Thumb payload loaded at `0x07fc0000`. Built Ghidra's missing macOS ARM64 decompiler, seeded its vector table, and recovered 183 functions to `analysis/firmware_v3.60_decompiled.c`.
- Located the ring-side counterpart of `DDRiceCompressionChannel_encodeWord` at firmware address `0x07fc5b7c`; its instruction-level algorithm matches PPCommon's app-side decoder. This proves the codec is produced on the ring and is not merely a legacy decoder bundled in the client.
- Located compressed-record construction at firmware `0x07fc5a74`. It explicitly emits record type `0x51` (`COMPRESSED_16BIT_AUDIO`) and writes the sample-rate bytes `40 1f 00 00` = **8000 Hz little-endian**. This resolves the pre-resampling sample rate.
- The ring's channel configuration byte is read from `0x07fc728d` and is **`0x84`** in firmware 3.60 through current 3.75: high nibble 8 is the unary escape threshold; low nibble 4 means samples are quantized/right-shifted by four bits (with quantization-error feedback) before second-difference coding. Decoder output is left-shifted by four, so Haversine returns PCM16-valued samples whose low four bits are zero. Thus the codec is lossy **12-effective-bit mono audio carried in 16-bit words**, followed by custom double-delta/Rice-family entropy coding.
- Exact compressed audio record, established by matching ring encoder and PPCommon decoder:
  - `u8 type = 0x51`
  - `u32 payloadSizeLE`
  - `u8 channelConfig` (`0x84` for firmware 3.60+)
  - `u32 compressedBitCountLE`
  - `u32 sampleRateHzLE` (`8000`)
  - MSB-first compressed bitstream (`ceil(bitCount/8)` bytes)
- Alternate supported record type `0x50` is uncompressed PCM16: `u8 type`, `u32 payloadSizeLE`, `u32 sampleRateHzLE`, then little-endian 16-bit sample words. The matching ring firmware's active write path emits `0x51`, establishing current on-ring/transmitted form rather than just decoder capability.
- Ring compression frames are collection-sized rather than fixed-duration codec frames. Firmware closes/rolls a part at 32,144 compressed bits (about 4,018 compressed bytes, leaving collection header space in a 4 KiB buffer). Kotlin then concatenates decoded parts across contiguous collection indices.
- Recovered deterministic registration application data. It is exactly a versioned 141-byte serialization containing `version=1`, a non-cryptographic 32-bit fingerprint, Unix timestamp, and a 129-byte user-ID field. No key/secret/public key exists in the structure. The fingerprint is an unkeyed integer mixer over the user ID (and matching checks only its low 16 bits); failsafe marker is `0xDEADDEAD`. This strongly disproves the proposed registration-derived application secret.
- Downloaded the same-version Android AAR only as corroborating evidence. Its public debug JNI constants confirm record IDs (`0x50`, `0x51`, `0x52` multipart, `0x53` button sequence, `0x54` lifetime count) and Java transport code confirms the same GATT UUID roles. Final claims will remain anchored to the requested iOS payloads plus the firmware directly named by them.

## Evidence index

- Primary manifests: `artifacts/extracted/{iosarm64,iossimulatorarm64}/default/manifest`
- Kotlin IR: `artifacts/extracted/iosarm64/default/ir/` (byte-identical implementation in simulator variant)
- Native device objects: `analysis/archive-members/iosarm64/{satellite,ppcommon}/`
- Native cinterop manifests/stubs: `artifacts/extracted/iosarm64/cinterop-{satellite,ppcommon}/default/`
- Maven metadata and hashes: `artifacts/original/{iosarm64,iossimulatorarm64}/*.module`
- Initial high-level names/path: `artifacts/extracted/iosarm64/default/ir/strings.knt`
- Full matching-toolchain Kotlin IR dump: `analysis/haversine_main_ir_dump.txt`
- Cinterop declaration dumps: `analysis/{ppcommon,satellite}_cinterop_metadata_dump.txt`
- Native symbol/string inventories: `analysis/inventory/`
- Native transfer DWARF: `analysis/dwarf/transfer_collections_c_debug_info.txt`
- Key x86_64 disassemblies: `analysis/{ddrice,ppcollection,ppparsing,ppring_application_data,transfer_collections_c}_x86_otool.txt`
- Ring firmware history/images: `artifacts/firmware/`
- Ghidra ring-firmware decompilation: `analysis/firmware_v3.60_decompiled.c` (encoder `0x07fc5b7c`, record writer `0x07fc5a74`)
- Standalone recovered collection/audio decoder: `scripts/ddrice_decoder.py`
- Final technical report: `REPORT.md`

## Conclusions checkpoint

- **Known:** matching firmware stores and sends type-`0x51` custom DD-Rice compressed audio at 8 kHz, mono. Configuration `0x84` drops four source LSBs with error feedback and uses unary threshold 8; Haversine reconstructs signed PCM16-valued samples.
- **Known:** the collection and compressed-record layouts, Telesto request/response structs, enumeration address, collection virtual address, GATT UUID roles, and multipart assembly path are recovered in `REPORT.md`.
- **Known:** normal transfer is incremental over BLE/Telesto but complete per collection at the Kotlin callback; a recording is a sequence of collection-sized compressed parts rather than one monolithic object.
- **Known:** there is no registration-derived shared secret and no application-layer recording encryption. Registration data is deterministic version/fingerprint/timestamp/user-ID data only; decoding is keyless.
- **Known at firmware application level:** the DD-Rice bytes and plaintext record header are passed directly to collection storage with no crypto transform. Only an unobservable transparent hardware/ROM storage mechanism remains theoretically unknown.
- **Known:** integrity is structural (lengths, bit count, error responses, indexes, multipart flags, contiguity checks), not CRC/MAC/FEC. BLE supplies its own lower-layer CRC/retries/encryption.

### 2026-08-23T08:47:05Z — Audit closed and report written

- Normalized the current collection envelope and exact firmware-written 45-byte part header: total-size prefix, type `0x35` correction record, `0x52` multipart metadata, `0x53` button sequence, and `0x51` audio header/bitstream.
- Recovered all GATT UUID roles and Telesto command/response behavior. Confirmed collection index enumeration (`0x40030005`), object reads (`0x40020000 | index`), streamed response-length bounding, and absence of a per-recording delete/ACK.
- Audited `TelestoController`: it accumulates a 12-byte response, gates read completion on the response length, ignores excess bytes, and has no packet sequence, checksum, FEC, or selective retransmission layer.
- Completed crypto signature/import scans (including AES S-box, SHA table, ChaCha, and Poly1305 signatures): zero hits in the recording implementation/firmware. Traced the ring-side compressor directly into storage and the transfer bytes directly into PPCommon.
- Recovered persistence: iOS native cache uses `NSUserDefaults` with `HaversineSatelliteState_`-prefixed per-UUID state; no Keychain/Security API or key field. The only persistent cryptographic relationship is the OS BLE bond.
- Added and syntactically tested `scripts/ddrice_decoder.py`, including current collection iteration and both compressed/uncompressed audio record parsing. Synthetic signed/escaped residual vectors round-trip through the recovered bit grammar.
- Wrote the requested 11-section technical report to `REPORT.md` and verified all cited local evidence files exist.
