# Haversine RE — Progress Log

Task: Reverse-engineer the two `haversine` Kotlin/Native `.klib` artifacts (iosarm64 + iossimulatorarm64, build `03202f5`) to determine the audio format of Pebble Index 01 recordings, the Haversine protocol/framing, and any application-layer cryptography.

**Artifacts**
- Device: `haversine-iosarm64-03202f5.klib` → `analysis/iosarm64/`
- Simulator: `haversine-iossimulatorarm64-03202f5.klib` → `analysis/iossimulatorarm64/`

**Deliverable:** `docs/reverse_engineering_report.md` (10 sections per brief)

---

## Status

| Phase | Status | Notes |
|---|---|---|
| 0. Download + unpack klibs | DONE | Both extracted; KLIB v2 (zip). Also pulled speex klib + POMs + public repos. |
| 1. Inventory: members, manifests, metadata, bitcode | DONE | See findings below. |
| 2. Symbol/string inventory (codec, crypto, transfer terms) | DONE | strings.knt fully read; no crypto/codec strings in Kotlin layer. |
| 3. Locate TransferComplete creation + call chain back to BLE | DONE | Chain reconstructed (see below). |
| 4. Identify audio codec | DONE (strong) | Speex WB 16kHz — via companion speex klib + kotlin-speex repo + test data. NOT in haversine klib itself. |
| 5. Reconstruct framing / packet structure | DONE (partial) | "Collection"/"PPCollection" chunks; multi-part reassembly. Exact byte layout = C lib (private). |
| 6. Crypto analysis (recording path) | DONE (negative) | No app-layer crypto in Kotlin layer; pairing = 64-bit fingerprint. |
| 7. Persistent state / per-ring keys | DONE (negative for ring) | No **ring** key/secret; fingerprint + userId binding only. |
| 8. Device vs simulator comparison | DONE | IR identical; only target dir differs. |
| 8b. App-side (mobileapp) pipeline + crypto | DONE (new) | Found the public `mobileapp` repo (cloned at d59fcf4 by the bg agent before it was killed). Read RingSync/Resampler/RecordingPreprocessor/M4aEncoder/encryption. See below. |
| 9. Write REPORT.md | DONE | Final `docs/reverse_engineering_report.md` written (all 10 sections), integrating the app-side findings. |

## KEY FINDINGS (evidence-backed)

**KLIB FORMAT**: Both `.klib` are zip archives, KLIB v2 (Kotlin/Native, compiler 2.2.20, abi 2.2.0, metadata 1.4.1). Members: `default/manifest`, `default/ir/{bodies.knb, irDeclarations.knd, signatures.knt, types.knt, strings.knt, debugInfo.knd, files.knf, fileEntries.knf, irInlineDeclarations.knd}`, `default/linkdata/**` (Kotlin metadata .knm + `module`), `default/targets/<target>/{included,native}` (EMPTY here), `default/resources` (empty).
- **No LLVM bitcode, no machine code, no .a/.so, no C headers in these klibs.** The native code is in SEPARATE cinterop klibs.
- Manifest `depends` (key ones): stdlib, kotlinx-serialization-json 1.9.0, kermit 2.0.6, kotlinx-coroutines 1.10.2, kotlinx-io 0.7.0, ktor-client 3.2.1 (darwin), **`io.github.coredevices.haversine:haversine-cinterop-haversineSatelliteLibrary`**, **`io.github.coredevices.haversine:haversine-cinterop-PPCommon`**. (cinterop klibs NOT on Maven → 404; only in private repo.)
- Device vs simulator klib: **ir/* and linkdata/* byte-identical** (bodies.knb, strings.knt, signatures.knt, types.knt, all .knm are the same size/content); only `native_targets` + target dir name differ (ios_arm64 vs ios_simulator_arm64). So one codebase, two compiled targets.

**ARCHITECTURE**: Haversine Kotlin = thin wrapper over two C libraries:
- `HaversineSatelliteLibrary` (a.k.a. **Telesto**) — the ring protocol/codec (ObjC classes `HaversineSatellite*`, protocols).
- `PPCommon` — C structs/functions for "collections" and ring "application data" (`PPCollection_*`, `PPRing*`, `TelestoPlatformVersions`, `TelestoStoredCollectionIndexes`).
- Kotlin classes (package `coredevices.haversine`): `KMPHaversineSatelliteManager` (main), `KMPHaversineSatellite`, `KMPHaversineSatelliteState`, `KMPHaversineAdvertisement`, `KMPHaversineException`, `KMPHaversineDebugInfo/Dump/RebootReason`, `KMPHaversinePermissionsDelegate`, `KMPHaversineTransferDelegate`, `HaversineTransferDelegate` (common), `IOSHaversineTransferDelegate/PermissionsDelegate/DebugDelegate` (ObjC), `MultipartCollection`, `CollectionIndexStorage`, `TransferStatus` (sealed), `ppcommon.PPCollection`, `ppcommon.PPAudioTimeline`, `ppcommon.PPRingUser_t`, `ppcommon.PPRingApplicationData_t`, top-level `removeDCBias`, `fingerprintMatches*`.

**TRANSFER / TransferComplete CALL CHAIN** (the core deliverable):
1. C lib (Telesto) owns CoreBluetooth GATT. It drives a "collection transfer" and calls back into Kotlin via ObjC protocol **`HaversineCollectionTransferDelegate`** → `collectionTransferDidFinish(with data: NSData, collectionIndex: UShort, satelliteId)` (and `collectionTransferDidFail(...)`), plus `firstCollectionToTransferIn(range: TelestoStoredCollectionIndexes)`.
2. `IOSHaversineTransferDelegate` (NSObject) wraps `data` → `ByteArray`, index → Int, and forwards to the common `HaversineTransferDelegate` as event **`DidFinish(data: ByteArray, index: Int)`** (also `WillTransfer(range: IntRange, satellite)`, `DidFail(error)`).
3. `HaversineTransferDelegate.handleDidFinish`: guards empty data ("Received empty data for index"), guards size > `maxSize` (5MB; "Error data too large (N bytes), truncating to 5MB" → `copyOfRange`), then constructs **`ppcommon.PPCollection(index, data)`**.
4. `PPCollection` init calls C **`PPCollection_createFromBinaryData(data)`** (returns `SimpleResult_t`; error → `DataDecodeException("Failed to decode data")` / "Failed to create PPCollection from binary data: result"). Parses the ring's binary "collection".
5. `PPCollection` fields: `index`, `unixTime` (`PPCollectionSimple_unixTime`), `buttonPressSequence` (`PPCollectionSimple_buttonPressSequence`), `lifetimeCollectionCount` (`PPCollectionSimple_lifetimeCollectionCount`), and **`audioTimeline`** via C **`PPCollectionSimple_createAudioTimeline`** → `PPResultAudioTimeline_t` (freed via `PPCollection_freeAudioTimeline` / `PPCollection_free`).
6. `ppcommon.PPAudioTimeline` (wraps `PPResult_AudioTimeline_t`): **`sampleRateHz: UInt`, `sampleCount: ULong`, `samples: ShortArray`** (memcpy'd from a native `ShortArray` pointer → 16-bit), `isMultiPart: Boolean`, `isFinalPart: Boolean`, `collectionStartIndex: Int`.
7. `MultipartCollection`: accumulates parts. `addPart(index, sequence, timestamp, timeline)` writes `timeline.samples` as **16-bit little-endian into a `kotlinx.io.Buffer`** (via `writeShortLe`); enforces even buffer ("Buffer size must be even to read 16-bit samples"), contiguity ("Multipart collection is not contiguous"), sequence match ("Sequence mismatch. Expected A, got B. Flushing buffer."). `flushBuffer` reads back via `readShortLe` → `ShortArray`.
8. On the final part → **`TransferStatus.TransferComplete(collectionStartCount: Long, samples: ShortArray, sampleRate, buttonReleaseTimestamp, transferCompleteTimestamp, isContiguous: Boolean)`** (emitted via `emitCompleteTransfer`; guard "called with empty buffer"). Also `TransferTypeDetermined(isAudio, buttonSequence, collectionStartIndex, ...)`, `TransferInProgress`, `TransferStarted`, `TransferFailed`, `IrrecoverableDataDetected`.
- **Net: the ring sends binary "collections" (chunks) over GATT; the C lib (Telesto) parses each and returns 16-bit PCM + sampleRate; Kotlin reassembles multi-part collections and emits `TransferComplete(samples: ShortArray /* 16-bit LE PCM */, sampleRate)`.** Transfer is incremental (per-collection, indexed, multi-part reassembly), resumption via `lastSuccessfulCollectionIndex` (`CollectionIndexStorage`) + `firstCollectionToTransferInRange`.

**APP-SIDE PIPELINE (from the public `mobileapp` repo — the consumer of Haversine):**
- `RingSync.kt`: on `TransferComplete` → `removeDCBias(samples)` (Haversine helper) → `Resampler(sampleRate, TARGET_SAMPLE_RATE=16000).process(samples)` → saved as raw mono **PCM16 LE** (`toByteArrayLe()`, mime `audio/raw`) into both "normal" and "original" sinks. `TARGET_SAMPLE_RATE = 16000`.
- **Ring's native sample rate = 16000** — `SettingsViewModel.kt` parses the ring-reported `sampleRate` (default 16000); `AudioRecorder.{ios,android}` and upload both use 16000. So the resample to 16k is a no-op/defensive.
- `Resampler.kt`: sinc × Kaiser-window (β=6) polyphase resampler, 32 taps, 256 phases.
- `RecordingPreprocessor.kt` ("normal" audio): 4th-order Butterworth high-pass @30 Hz, then RMS gain (target ~7000, max 17×, no attenuation).
- `M4aEncoder.{ios,android}`: mono **AAC-in-M4A** (iOS `kAudioFormatMPEG4AAC`, `channels=1`; Android `MediaCodec`/`AAC_MIME`).
- **App-side CRYPTO (the only real app-layer crypto):** `AesCbcHmacCrypto` = **AES-256-CBC (PKCS7) + HMAC-SHA256 (Encrypt-then-MAC)**, wire `IV(16)‖HMAC(32)‖ct`. Key = 32 random bytes (`SecRandomCopyBytes`), **per-user (indexed by email `kSecAttrAccount`), stored in iOS Keychain** (`kSecClassGenericPassword`, ThisDeviceOnly, iCloud-syncable) + Firebase cloud keychain; **opt-in** (`use_encryption`, default false). Applied to the app's **own M4A files** (`RecordingStorage.uploadRecordingSamples`) and **document metadata** (transcriptions/notes/items via `DocumentEncryptor`). **NOT a ring key; NOT on the Haversine transfer path; NOT the brief's hypothesized ring↔app shared secret.**

**AUDIO CODEC** (strong inference, from companion artifacts — NOT in the haversine klib):
- Sibling artifact `io.github.coredevices.speex:library` (same org, same build) = KMP wrapper over **libspeex** (`speex.def`: `staticLibraries = libspeex.a`, submodule `xiph/speex`).
- `SpeexCodec(sampleRate=16000L, bitRate=12800, frameSize=320)` uses **`speex_decoder_init(speex_wb_mode)`** (wideband = **16 kHz**), `speex_bits_init`, `speex_bits_read_from`, `speex_decode_int` → 16-bit samples. `SpeexDecodeResult {Success, EndOfStream, CorruptStream}`.
- Test data (`speex-frames.bin` 10461B → `audio-result.pcm` 213120B): **333 frames, each [1-byte length (≤32B)][Speex data]**; decodes to exactly **320 samples/frame = 106560 samples = 6.66 s @ 16 kHz**; measured **~12.2 kbit/s**.
- `pebble-capture/capture.py` uses **`libpebble2.services.voice`** → this is the **classic Pebble voice protocol** (Speex). Index ring is a Core Devices/Pebble product → same codec lineage.
- ⇒ **On-ring format = Speex (wideband, 16 kHz, ~12.8 kbit/s, 320-sample/20 ms frames, 1-byte length prefix per frame), packaged in the "PPCollection" binary. Sample rate = 16000 Hz.** (Haversine klib itself contains no Speex string — decoding is in the private C lib.)

**CRYPTOGRAPHY** (negative result for the recording path; app-side crypto exists but is user-scoped & post-Haversine):
- The Haversine **Kotlin layer has ZERO** crypto strings (no AES/ChaCha/HKDF/HMAC/SHA/CRC/nonce/IV/Keychain/CommonCrypto). Manifest `depends` has **no** Security.framework/CommonCrypto cinterop (only the two Haversine cinterops). The app consumes `TransferComplete` **with no key** (`RingSync.kt`).
- The **mobileapp** has real app-layer crypto (AES-256-CBC+HMAC-SHA256, per-user email key, iOS Keychain, opt-in) but it protects the **app's own M4A/notes at rest & in cloud — after the Haversine boundary**. Not a ring secret, not on the transfer path → the brief's "Index-specific shared secret" hypothesis is **DISPROVEN**.
- **No application-level shared secret.** Pairing/registration = **`programSatelliteWithUserID(userId, applicationData: NSData)`** → C `programWithApplicationData` → ring stores a **`PPRingApplicationData`** = serialized **`PPRingUser_t {timestamp: UInt, uid: String}`** (small struct, NOT a key). Identity is a **64-bit `Long` "fingerprint"** (`cacheableStateFingerprint` in BLE advertisement; matched by `fingerprintMatchesFailsafe`, `fingerprintMatchesUserId`, `OLD_FIRMWARE_FINGERPRINT`). 64 bits is an identifier, not a secure symmetric key.
- ⇒ **Recordings are NOT encrypted at the Haversine app layer with a registration-derived secret (no such secret exists). The persistent relationship is BLE bonding (link layer) + a 64-bit fingerprint / userId binding.** Cannot fully rule out a fixed-key transform inside the private C lib, but nothing in the benchmark artifacts indicates one, and the classic-Pebble-voice lineage is unencrypted.
- BLE link-layer encryption: present (standard CoreBluetooth), but per brief this is NOT application-level.

**PERSISTENT STATE**:
- `CollectionIndexStorage.lastSuccessfulCollectionIndex: StateFlow<Int>` (transfer-resume bookkeeping; in-klib, likely backed by the C lib or a small store — no Keychain in the Kotlin layer).
- `KMPHaversineSatelliteManager`: `cachedUpdate`/`cachedUpdateTime` (firmware download cache), `CACHE_SUBDIRECTORY = "haversine_download"`, `RING_UPDATE_URL = https://raw.githubusercontent.com/HyperionSensing/firmware_releases/core_ring/haversine_update.json` (firmware via GitHub raw, base64 `image` field, parsed JSON with `firmwareVersionMajor/Minor`, `hardwareVersionMajor/Minor`).
- `KMPHaversinePermissionsDelegate.OLD_FIRMWARE_FINGERPRINT: Long` (const).

**GATT (from brief, used by C lib not Kotlin)**: service `607B5C9B-3700-4E94-F44A-2DF900BCB0C3`, characteristic `DAAD3D52-237C-90A7-B54B-8854A134D801` (pairing write `00`).

## LOG
- 2026-08-26 (morning): downloaded both klibs; unpacked; read manifests; extracted & read full strings.knt; parsed .knm metadata into a temporary working file; confirmed C interop surface; downloaded & analyzed `speex` klib + `kotlin-speex` repo (source, speex.def, test data) → confirmed Speex WB 16k; checked public repos (haversine-kmp private; pebble-hwv = different product; sdk-core = old Pebble); launched a background agent to analyze mobileapp ring audio/crypto/sampleRate.
- 2026-08-26 (afternoon, this session): the background agent was killed mid-run but had **cloned the public `coredevices/mobileapp` repo at HEAD d59fcf4**. Recovered that clone and analyzed it directly: `libindex` (Haversine wrapper) + `experimental` (ring audio pipeline) + `resampler`. Read `RingSync.kt` (TransferComplete → removeDCBias → resample to 16000 → PCM16 LE `audio/raw`), `Resampler.kt` (sinc/Kaiser polyphase), `RecordingPreprocessor.kt` (30 Hz Butterworth + gain), `M4aEncoder.{ios,android}` (mono AAC-in-M4A), and the `encryption/` package (`AesCbcHmacCrypto` AES-256-CBC+HMAC-SHA256, `EncryptionKeyManager.ios` iOS Keychain per-user/email key, `DocumentEncryptor`, opt-in `use_encryption`). **Established the app-side pipeline and its user-scoped (not ring-scoped) crypto.** Wrote final `docs/reverse_engineering_report.md` (all 10 sections).
- **Task complete.** All 10 report sections written; every major claim tagged KNOWN / STRONG INFERENCE / SPECULATION with its source artifact. Outstanding items (exact on-ring collection byte layout, C-lib crypto/CRC, GATT choreography, OLD_FIRMWARE_FINGERPRINT value) are the private C-lib/firmware/GATT-capture unknowns listed in §9.
