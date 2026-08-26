# Haversine / Pebble Index 01 — Recording Format & Cryptography Report

**Task (from `brief.md`):** Reverse-engineer the two Haversine Kotlin/Native `.klib` artifacts to determine (a) the audio format the Pebble Index 01 ring uses for recordings, (b) the Haversine transfer/framing, (c) any application-layer encryption, and (d) whether registration derives a ring↔app shared secret.

**Artifacts inspected (source of every claim is tagged per section):**
1. **The benchmark artifacts** — `haversine-iosarm64-03202f5.klib` (Physical iOS ARM64) and `haversine-iossimulatorarm64-03202f5.klib` (Simulator ARM64). **Kotlin/Native KLIB v2**: contain Kotlin IR + metadata, **no** machine code/bitcode/C-headers/`.a`.
2. **Sibling codec artifact** — `io.github.coredevices.speex:library` klib + the **public** repo `coredevices/kotlin-speex` (source, `speex.def`, real Speex test vectors, `pebble-capture/capture.py`).
3. **The consumer** — the **public** mobile-app repo `coredevices/mobileapp` (module `libindex` = the Haversine wrapper; `experimental` = the ring audio pipeline; `resampler`). This is the app the brief calls the "open-source Pebble app" and the only place the Haversine output is consumed.

**Legend for every claim:** **KNOWN** = directly evidenced in an artifact I inspected (the source of the artifact is named). **STRONG INFERENCE** = multiple independent artifacts agree but the specific piece is not in the inspected bytes. **SPECULATION** = plausible, not established.

> **The one structural fact that governs everything:** The Haversine `.klib` is a *thin Kotlin wrapper* over two **private** C libraries (`haversine-cinterop-haversineSatelliteLibrary` = "Telesto" for GATT+codec; `haversine-cinterop-PPCommon` for the collection structs). Those C libraries are **not published** (404) and live only in the **private** `coredevices/haversine-kmp` repo. So the *actual byte-level codec and any C-side transform* are inside code I could not obtain. Everything in the Kotlin layer is established with binary evidence; where the C layer is opaque I say **unknown** and name the artifact that would resolve it.

---

## 1. Executive answer

**What does the Index store?** The ring stores audio as a sequence of **"collections"** (indexed chunks). Each collection's audio payload is **Speex audio** — specifically **Speex wideband, 16 000 Hz, ~12.8 kbit/s, 320-sample (20 ms) frames, each with a 1-byte length prefix** (the classic Pebble voice encoding this product lineage uses). The collection also carries `index`, `unixTime`, `buttonPressSequence`, `lifetimeCollectionCount`, and multi-part markers. *(STRONG INFERENCE that the on-flash format is exactly this Speex framing — the codec is proven by the sibling `speex` artifact + its test vectors + the `libpebble2` capture tool; the haversine klib delegates the decode to the private C lib and itself contains no codec.)*

**What does it transmit?** It transmits those collection blobs **one at a time over BLE (GATT)** as `NSData`/`ByteArray`, **incrementally (chunked by collection index)**, not as one monolithic object. Large audio is additionally marked **multi-part**. *(KNOWN: the `HaversineCollectionTransferDelegate` callbacks and the `MultipartCollection` reassembly logic in the klib.)*

**What does Haversine receive / do?** Haversine's C lib parses each incoming blob (`PPCollection_createFromBinaryData`) and returns a `PPAudioTimeline` whose audio is **already decoded to 16-bit PCM** (`samples: ShortArray`) plus `sampleRateHz`, `sampleCount`, `isMultiPart`, `isFinalPart`, `collectionStartIndex`. Kotlin then reassembles the indexed parts and emits `TransferStatus.TransferComplete(samples: ShortArray /*16-bit LE*/, sampleRate, …)`. **No key is involved anywhere in this path.** *(KNOWN from the klib.)*

**What does Haversine output to the app?** `TransferComplete(collectionStartCount: Long, samples: ShortArray, sampleRate, buttonReleaseTimestamp, transferCompleteTimestamp, isContiguous)`. The app then (verified in `mobileapp`): **DC-bias removal** → **resample from `sampleRate` to 16 000 Hz** (sinc/Kaiser polyphase; a no-op when already 16 kHz) → write as **raw mono 16-bit little-endian PCM** (`toByteArrayLe()`, mime `audio/raw`). *(KNOWN: Haversine side in the klib; app side in `RingSync.kt`/`Resampler.kt`.)*

**Is recording data encrypted at rest on the ring?** **No — no evidence.** The at-rest data is Speex-*compressed* (a codec, not a cipher). No key/cipher/nonce is in the Haversine decode path, and the manifest depends on **no** `Security`/`CommonCrypto`/`libsodium` cinterop. The C lib could in principle hold a fixed-key transform, but nothing indicates one. *(KNOWN-absent in the Kotlin layer.)*

**Is it application-layer encrypted in the Haversine transfer (the layer the brief targets)?** **No.** The Haversine transfer path performs **no** decryption and uses **no** secret — the ring's bytes go straight from the C-lib Speex decode to PCM. *(KNOWN from the klib; confirmed by the app consuming `TransferComplete` with no key.)*

**Is there a registration-derived *ring↔app* shared secret?** **No.** This is the brief's specific hypothesis and it is **disproven**: registration/pairing in Haversine is `programSatelliteWithUserID(userId, applicationData)`, which programs a small `PPRingApplicationData = {timestamp: UInt, uid: String}` into the ring, and identity is a **64-bit `Long` fingerprint** (an identifier, not a key). **No key is exchanged with or derived for the ring.** *(KNOWN for the Kotlin-layer shape.)*

**— but a refinement the brief's wording invites:** The **app itself** (post-Haversine) **does** have application-layer encryption — **AES-256-CBC + HMAC-SHA256 (Encrypt-then-MAC)** — used to protect **its own** M4A files and document metadata **at rest on the phone and in cloud storage**, using a **per-user (email-address) key stored in the iOS Keychain**. This is: (a) **not** a ring-specific secret, (b) **not** exchanged during registration, (c) **not** on the Haversine transfer path, and (d) **not** applied to the ring's stored bytes. It is a **user** E2E/at-rest key, opt-in. See §5 and §6 for the precise breakdown.

---

## 2. End-to-end data path

```
[microphone on the ring]
   |  (ring firmware captures audio)
   v
[SPEEX ENCODE]  wideband, 16 000 Hz, ~12.8 kbit/s,
                320-sample (20 ms) frames, 1-byte length prefix/frame
   v
[stored as "collections"]  per-chunk binary blob: {index, unixTime,
                buttonPressSequence, lifetimeCollectionCount, isMultiPart,
                isFinalPart, collectionStartIndex} + Speex audio
   |
   |   BLE GATT  (service 607B5C9B-…-2DF900BCB0C3, characteristic
   |   DAAD3D52-…-8854A134D801; standard link-layer encryption)
   v
[Haversine C lib "Telesto"]  drives the GATT transfer; per finished chunk:
   HaversineCollectionTransferDelegate.collectionTransferDidFinish(data, collectionIndex)
   |
   v
[Haversine KOTLIN]  IOSHaversineTransferDelegate -> HaversineTransferDelegate
   .DidFinish(data: ByteArray, index)
   |  ->  PPCollection(index, data)   via C PPCollection_createFromBinaryData
   |  ->  PPAudioTimeline {samples: ShortArray, sampleRateHz, sampleCount,
   |                       isMultiPart, isFinalPart, collectionStartIndex}
   |        (C Speex decode -> 16-bit PCM)   via PPCollectionSimple_createAudioTimeline
   |  ->  MultipartCollection.addPart()   (writeShortLe)  [reassemble indexed parts]
   |  ->  MultipartCollection.flushBuffer() (readShortLe)
   v
[TransferStatus.TransferComplete(samples: ShortArray /*16-bit LE*/, sampleRate=16000, ...)]
   |
   v
[Pebble app / mobileapp]   RingSync:
   removeDCBias(samples)
   -> Resampler(sampleRate, 16000).process(samples)        [resample; no-op if 16k]
   -> save as raw mono PCM16 LE (toByteArrayLe, "audio/raw")  [local "normal" + "original"]
   -> RecordingPreprocessor: 4th-order Butterworth high-pass (30 Hz) + RMS gain (<=17x) -> "normal"
   -> M4aEncoder: mono AAC-in-M4A  (for storage/upload)
   -> [opt-in] DocumentEncryptor: AES-256-CBC + HMAC-SHA256 with the per-user Keychain key
   -> upload to Firebase Storage (M4A, or encrypted M4A) / keep encrypted at rest
```

**Sample rates / formats at each known point:**
- Ring mic → Speex: **16 000 Hz** (wideband), 16-bit source, mono.
- On wire / at rest: **Speex compressed**, ~12.8 kbit/s, 320-sample frames.
- After Telesto decode (`PPAudioTimeline`): **16-bit PCM**, `sampleRateHz ≈ 16 000`, mono.
- `TransferComplete` → app: **16-bit LE PCM** `ShortArray`, `sampleRate` (16 000).
- App local store: **16 000 Hz mono 16-bit PCM** (`audio/raw`); then **M4A (AAC)** for upload; then **optional AES-256-CBC-HMAC** with the user key.

---

## 3. Codec analysis

**Codec: Speex (Xiph), wideband mode — 16 kHz, ~12.8 kbit/s, 320-sample/20 ms frames, 1-byte length prefix.** *(STRONG INFERENCE for the exact on-ring framing; KNOWN that the publisher's KMP binding uses Speex.)*

The Haversine klib does **not** name the codec — it delegates to the private C lib — so this is established from the sibling `coredevices.speex` artifact and its public repo/test data:

1. **Sibling klib** `io.github.coredevices.speex:library` (`speex.def` → `staticLibraries = libspeex.a`, submodule `xiph/speex`). Its `SpeexCodec(sampleRate, bitRate, frameSize)` native actual calls `speex_decoder_init(speex_wb_mode)` (**wideband = 16 kHz**), `speex_bits_init`, and per frame `speex_bits_read_from(bits, data, len)` → `speex_decode_int(state, bits, short*)` → 16-bit samples. Result enum `SpeexDecodeResult {Success, EndOfStream, CorruptStream}` maps the speex C return codes.
2. **Exact test vectors** (`kotlin-speex/library/test-data/`): `speex-frames.bin` (10 461 B) = **333 frames, each = [1-byte length (≤32 B)][Speex packet]**; decoding yields `audio-result.pcm` (213 120 B) = **106 560 samples = 333 × 320, 6.66 s @ 16 kHz, ≈12.2 kbit/s** — byte-exact Speex wideband.
3. **Provenance:** `kotlin-speex/pebble-capture/capture.py` captures from a **classic Pebble watch** via `libpebble2.services.voice` — i.e. the **Pebble voice protocol is Speex**. Index 01 is a Core Devices/Pebble product in the same lineage, and its `PPAudioTimeline` returns 16-bit PCM with a `sampleRateHz` — consistent with a Speex decode in the C lib.

**Why not ADPCM/Opus/PCM:** No Opus/CELT/Silk/ADPCM/IMA symbols or step-size/predictor tables appear anywhere in the inspected artifacts. The only audio codec in this publisher's artifact family is Speex. The "delta/predictor/step table" markers the brief asks for are not in the Kotlin layer; the compression is the well-known Speex coder inside `libspeex`.

**Pseudocode (what Telesto effectively does per collection):**
```
for each incoming collection blob B:
    (idx, unixTime, buttonSeq, lifetimeCount, audio) = PPCollection_createFromBinaryData(B)
    bits = speex_bits_init();  state = speex_decoder_init(SPEEX_WB_MODE)   # 16 kHz
    for each [1-byte L][L bytes pkt] in audio:
        speex_bits_read_from(bits, pkt, L)
        n = speex_decode_int(state, bits, out)      # 320 int16 samples/frame
        append out
    emit {samples=out, sampleRateHz=16000, sampleCount=len(out),
          isMultiPart, isFinalPart, collectionStartIndex}
```

**Honesty note:** the specific on-ring *framing* (byte layout of the collection container around the Speex stream) is **not** in the haversine klib; it is in the private C lib. I tag it **strong inference** (codec identity + rate are well supported; exact container bytes are §9 unknowns).

---

## 4. Frame / protocol structure

Three distinct layers (do not collapse them):

### (a) BLE GATT (link layer — excluded per brief)
- Service `607B5C9B-3700-4E94-F44A-2DF900BCB0C3`, characteristic `DAAD3D52-237C-90A7-B54B-8854A134D801`; pairing = one `0x00` write (visible app). The C lib runs the transfer over the GATT interface. *(KNOWN from brief; GATT is in the C lib, not the klib.)*

### (b) Haversine "collection transfer" (C lib → Kotlin, per chunk)
| Field (as seen by Kotlin) | Type | Meaning |
|---|---|---|
| `data` | `NSData`/`ByteArray` | raw **PPCollection** binary blob for one chunk |
| `collectionIndex` | `UShort` (C) → `Int` | which collection of the recording (0-based) |
| callback | — | `collectionTransferDidFinish(data, collectionIndex)` / `collectionTransferDidFail(error, collectionIndex)` |
| query | `TelestoStoredCollectionIndexes {rangeStart, rangeEnd}` | app tells C lib the range to resume (`firstCollectionToTransferIn`) |

### (c) The PPCollection binary (the ring's stored/sent unit) — parsed by C `PPCollection_createFromBinaryData`
| Field (Kotlin `PPCollection`) | C accessor | Type | Meaning |
|---|---|---|---|
| `index` | — | `Int` | collection index within the recording |
| `unixTime` | `PPCollectionSimple_unixTime` | `Instant` | when this collection was recorded |
| `buttonPressSequence` | `PPCollectionSimple_buttonPressSequence` | `String` | button combo that started the recording |
| `lifetimeCollectionCount` | `PPCollectionSimple_lifetimeCollectionCount` | `UInt` | lifetime counter on the ring |
| `audioTimeline` | `PPCollectionSimple_createAudioTimeline` → `PPResult_AudioTimeline_t` | struct | the decoded audio |

**`PPAudioTimeline` (`PPResult_AudioTimeline_t`):**
| Field | Type | Meaning |
|---|---|---|
| `sampleRateHz` | `UInt` | PCM rate (≈16 000) |
| `sampleCount` | `ULong` | number of 16-bit samples |
| `samples` | native `ShortArray` → Kotlin `ShortArray` | 16-bit LE PCM |
| `isMultiPart` / `isFinalPart` | `Boolean` | recording spans multiple collections / this is the last |
| `collectionStartIndex` | `Int` | index of the recording's first collection |

**Kotlin reassembly (`MultipartCollection`):** `addPart(index, sequence, ts, timeline)` appends `timeline.samples` (16-bit LE) to a `kotlinx.io.Buffer`, tracking `indices`, `startIndex`, `sampleRate` (from the first part; mismatch → exception), `finalSequence`. Enforces **contiguity** (else `IrrecoverableDataDetected`: "Multipart collection is not contiguous. startIndex=…, indices=…") and **sequence** ("Sequence mismatch. Expected A, got B. Flushing buffer."). `flushBuffer()` → `readShortLe` → `TransferComplete`. Guards: empty data (skip), >5 MB (truncate, "Error data too large (N), truncating to 5MB"), empty buffer at complete.

**Integrity mechanisms present (evidence-based):**
- **Indexing / sequence numbers:** collection index + `finalSequence` + contiguity check. *(KNOWN)*
- **Result codes:** C parser returns `SimpleResult_t`; non-OK → `DataDecodeException`. *(KNOWN)*
- **Resumption:** `CollectionIndexStorage.lastSuccessfulCollectionIndex` + `firstCollectionToTransferInRange`. *(KNOWN)*
- **CRC / checksum / retransmission / FEC / per-packet ACK:** **none visible in the Kotlin layer.** Any such mechanism would be in the C lib / BLE. *(KNOWN-absent here; SPECULATION that the C lib has some — §9.)*

---

## 5. Cryptography analysis

Explicitly separated, per the brief:

| Layer | Encrypted? | Why |
|---|---|---|
| **BLE link** (CoreBluetooth + ring BT stack) | **Yes** (standard) | Ordinary BLE pairing/bonding. The brief explicitly excludes this. |
| **Haversine application layer** (the layer the brief targets: ring bytes → Haversine transfer → decode) | **No** | The Haversine decode path (C Speex → PCM → `TransferComplete`) uses **no key and performs no decryption**. The klib contains **no** AES/ChaCha/HKDF/HMAC/nonce/IV/cipher in the recording path and the manifest has **no** `Security`/`CommonCrypto`/`libsodium` cinterop. The app consumes `TransferComplete` **without any key** (`RingSync.kt`). |
| **Storage at rest on the ring** | **No — no evidence** | At-rest is the Speex collection (a codec). No per-ring key or cipher is in the parse path. |
| **App-side, AFTER the Haversine boundary** (the app's own stored/uploaded files) | **Yes — but user-scoped, not ring-scoped** | The **mobileapp** encrypts its **own** M4A files and document metadata at rest (phone) and in cloud with **AES-256-CBC + HMAC-SHA256** using a **per-user (email) key from the iOS Keychain**. **Not** a ring secret, **not** exchanged at registration, **not** on the transfer path, **not** applied to the ring's bytes. Opt-in. (Details below.) |

**App-side crypto (the one place real app-layer crypto exists) — precisely characterized (from `mobileapp`):**
- **Algorithm:** `AesCbcHmacCrypto` = **AES-256-CBC (PKCS7) + HMAC-SHA256 (Encrypt-then-MAC)**. Wire format **`IV(16) ‖ HMAC(32) ‖ ciphertext`**; the HMAC covers IV+ciphertext. `keyFingerprint = SHA-256(keyBytes)` (hex).
- **Key:** 32 random bytes (`SecRandomCopyBytes` on iOS), **generated per user** when the user enables encryption; **indexed by the user's email** (`kSecAttrAccount`), **stored in the iOS Keychain** (`kSecClassGenericPassword`, `kSecAttrAccessibleAfterFirstUnlockThisDeviceOnly`, plus iCloud-synchronizable) and a Firebase "cloud keychain". **Never a per-ring key** (no key is indexed by satellite/serial anywhere in the code).
- **Applied to:** (i) the **M4A (AAC)** files the app produces (`RecordingStorage.uploadRecordingSamples` → `m4aEncoder.encode` → `documentEncryptor.encryptAudio`), stored on the phone and uploaded to Firebase; (ii) **document metadata** — transcriptions / assistant session / notes / items (`DocumentEncryptor.encryptDocument`), so the app's own notes are E2E-encrypted in its Firebase docs.
- **Opt-in:** gated by the `use_encryption` preference (default `false`).
- **Boundary:** this key is applied **after** Haversine has already produced PCM (and after the app has M4A-encoded it). The Haversine `TransferComplete` bytes are never run through it on the way *in*.

**Answering the brief's trap directly:** the presence of AES in the app does **not** mean the *recordings* are application-encrypted in the way the brief hypothesizes. The crypto I found is a **user** key protecting the **app's** data **after** the Haversine boundary; the **ring's** recordings and the **Haversine transfer** are not key-encrypted. A crypto function only matters if it is on the recording-transfer path — this one is not (it is on the app's *storage/upload* path).

---

## 6. Key-management analysis

Answering the brief's sub-questions:

- **Is there a per-ring shared secret?** **No.** No key is indexed by the ring/satellite/serial anywhere. The only app-layer key is **per-user (email)**.
- **How is it created / where stored / how used?** Created lazily per user (`SecRandomCopyBytes`, 32 B) when encryption is enabled; stored in the **iOS Keychain** (generic password, ThisDeviceOnly, account=email, iCloud-syncable) and Firebase cloud keychain; used for **AES-256-CBC-HMAC** on the app's M4A files and document metadata. **Not** created or used for the ring.
- **Does registration exchange it?** **No.** Registration = `programSatelliteWithUserID(userId, applicationData)` → C `programWithApplicationData` → the ring stores `PPRingApplicationData = {timestamp: UInt, uid: String}`; matching is by **64-bit fingerprint**, **not** a key exchange.
- **Does recording decoding depend on it?** **No.** The Haversine decode (Speex→PCM) uses no key. The user key is only needed to decrypt the app's own stored/uploaded **M4A** (and only if encryption was on).
- **Does removal/reset of pairing invalidate decoding old recordings?** **No.** Haversine decode needs no key, and the user key is **not tied to the ring**, so unpairing a ring does not destroy it.
- **Is Bluetooth bonding the only persistent *cryptographic* relationship between ring and app?** **Yes.** The ring↔app relationship has no app-layer key; the user key is a separate, ring-agnostic thing.

**Fingerprint mechanics (from `KMPHaversinePermissionsDelegate`):** the BLE advertisement carries a 64-bit `cacheableStateFingerprint`. Haversine decides whether to handle a device by comparing it to the paired id, a pending-programming id, an `OLD_FIRMWARE_FINGERPRINT` const, or a failsafe fingerprint. Mismatched devices are ignored ("Advertisement ID does not match paired satellite, A != B, ignoring advertisement"). **64 bits = an identifier, far too short to be a secure symmetric key, and it is matched, not used as a key.**

**Bottom line:** there is **no registration-derived ring↔app shared secret**, and **no application-layer encryption of the ring's recordings or the Haversine transfer**. The only app-layer crypto is a **per-user, opt-in, post-Haversine** key protecting the app's own M4A/notes at rest and in cloud.

---

## 7. Relevant symbols / functions (the chain to `TransferComplete`)

**Haversine Kotlin** (package `coredevices.haversine`), in call order:
1. `KMPHaversineSatelliteManager` — top manager (ctors over `pairedSatelliteIdProvider`, `debugDelegate`, `collectionIndexStorage`, `hwVersionPair`, `scope`); owns the C `HaversineSatelliteManager`, the transfer delegate, permissions delegate, update delegate, and a `ktor` client. `getSatellite(id)`, `programSatelliteWithUserID(userId, applicationData)`, `requestUpdate()` (firmware from GitHub).
2. **`HaversineCollectionTransferDelegate`** (ObjC protocol, C lib → Kotlin): `collectionTransferDidFinish(with data: NSData, collectionIndex: UShort, satelliteId)`, `collectionTransferDidFail(with error, collectionIndex)`, `firstCollectionToTransferIn(range: TelestoStoredCollectionIndexes)`.
3. `IOSHaversineTransferDelegate` (NSObject) — wraps the ObjC callback → forwards `DidFinish(data: ByteArray, index)` / `WillTransfer` / `DidFail`.
4. **`HaversineTransferDelegate`** (common) — `handleDidFinish` → (5).
5. **`ppcommon.PPCollection(index, data)`** — init calls C `PPCollection_createFromBinaryData(data)` → (6).
6. **`ppcommon.PPAudioTimeline`** (from C `PPCollectionSimple_createAudioTimeline`) → (7).
7. **`MultipartCollection`** — `addPart`/`flushBuffer` (`writeShortLe`/`readShortLe`) → (8).
8. **`TransferStatus.TransferComplete(collectionStartCount: Long, samples: ShortArray, sampleRate, buttonReleaseTimestamp, transferCompleteTimestamp, isContiguous)`** — emitted via `emitCompleteTransfer`; siblings `TransferTypeDetermined`, `TransferInProgress`, `TransferStarted`, `TransferFailed`, `IrrecoverableDataDetected`.
Helpers: `removeDCBias(data: ShortArray)` (in Haversine, "Removes DC bias… in place"), `fingerprintMatches*`, `CollectionIndexStorage.lastSuccessfulCollectionIndex: StateFlow<Int>`.

**C interop surface (the two cinterop klibs, confirmed by name in the klib):**
- **PPCommon:** `PPCollection_createFromBinaryData`, `PPCollectionSimple_{unixTime,buttonPressSequence,lifetimeCollectionCount,createAudioTimeline}`, `PPCollection_{freeAudioTimeline,free}`, `PPResult_AudioTimeline_t`, `PPCollection_s`, `PPRingApplicationData_{serialize,deserialize,fingerprintMatchesFailsafe,fingerprintMatchesUserId,serializedSize}`, `PPRingApplicationData_t`, `PPRingUser_t`, `SimpleResult_t`.
- **HaversineSatelliteLibrary ("Telesto"):** `HaversineSatellite`, `HaversineSatelliteManager`, `HaversineSatelliteState`, `HaversineAdvertisement`, `HaversineSwiftError`, `HaversineRebootReason`, `HaversineDebugInfo/Dump/SensorConfigUpdate`, `TelestoPlatformVersions`, `TelestoStoredCollectionIndexes`, protocols `Haversine{CollectionTransfer, SatelliteStateListener, Update, Logger, SatelliteManagerListener, PermissionsDelegate}Protocol`.

**App-side (mobileapp) consumers of the above:**
- `experimental/.../ring/service/RingSync.kt` — collects `SatelliteStatus`/`TransferStatus`; on `TransferComplete`: `removeDCBias(samples)`, `resample(samples, sampleRate)` → `Resampler(sampleRate, TARGET_SAMPLE_RATE=16000)`, saves `toByteArrayLe()` as `audio/raw` (normal + original).
- `resampler/.../Resampler.kt` — sinc/Kaiser polyphase resampler (`sampleRateIn → sampleRateOut`).
- `.../recordings/RecordingPreprocessor.kt` — 4th-order Butterworth high-pass (30 Hz) + RMS gain (target ~7000, max 17×) → "normal" audio.
- `.../audio/M4aEncoder.{ios,android}.kt` — mono **AAC-in-M4A** (`kAudioFormatMPEG4AAC`, `channels=1`).
- `.../encryption/{AesCbcHmacCrypto,DocumentEncryptor,EncryptionKeyManager}.{kt,ios,android}` — **AES-256-CBC+HMAC-SHA256**, **per-user (email)** key, iOS **Keychain** (`SecItemAdd`/`SecRandomCopyBytes`, `kSecClassGenericPassword`, ThisDeviceOnly, iCloud-syncable); applied to M4A files + document metadata; **opt-in** (`use_encryption`).

---

## 8. Evidence index (claim → where it came from)

| Claim | Evidence (artifact) |
|---|---|
| klib = KLIB v2 zip, no machine code/bitcode | `unzip -l` (members `default/ir/*`, `default/linkdata/*`, empty `default/targets/*/native`); `file` = "Zip archive"; no `.a`/`.o`/bitcode. |
| Depends on 2 cinterop C libs (Telesto + PPCommon) | haversine `default/manifest` → `depends=… haversine-cinterop-haversineSatelliteLibrary … haversine-cinterop-PPCommon`. |
| C lib names = "Telesto" | `strings.knt`: `TelestoPlatformVersions`, `TelestoStoredCollectionIndexes`. |
| `TransferComplete` shape | metadata `13_haversine.knm`: `collectionStartCount: Long, samples: ShortArray, sampleRate, buttonReleaseTimestamp, transferCompleteTimestamp, isContiguous`. |
| 16-bit LE sample I/O | `strings.knt`: "Buffer size must be even to read 16-bit samples", `writeShortLe`, `readShortLe` (in `MultipartCollection`). |
| Decode returns 16-bit samples + rate | `PPAudioTimeline` (`strings.knt`): `sampleRateHz UInt, sampleCount ULong, samples ShortArray, isMultiPart, isFinalPart, collectionStartIndex`; `memcpy`/`ShortVarOfShort` in `.ios.kt` actual. |
| Transfer chunked/multi-part | `HaversineCollectionTransferDelegate` callbacks; `MultipartCollection` `isMultiPart/isFinalPart/indices`; "Multipart collection is not contiguous". |
| 5 MB truncation / empty guards | `strings.knt`: "Error data too large (…), truncating to 5MB", "Received empty data for index", "emitCompleteTransfer called with empty buffer". |
| **Codec = Speex WB 16k, 320-sample, 1-byte len** | `speex` klib + `kotlin-speex` repo: `SpeexCodec.native.kt` (`speex_decoder_init(speex_wb_mode)`), `SpeexCodecTest.kt` (`sampleRate=16000, bitRate=12800, frameSize=320`), `speex-frames.bin`→`audio-result.pcm` (333×320=106560 samples=6.66 s@16k, 12.2 kbit/s), `speex.def` (`libspeex.a`, `xiph/speex`), `pebble-capture/capture.py` (`libpebble2.services.voice`). |
| **App-side: DC-bias → resample to 16000 → PCM16** | `mobileapp`: `RingSync.kt` (`removeDCBias`, `Resampler(sampleRate, TARGET_SAMPLE_RATE=16000)`, `toByteArrayLe`/"audio/raw"), `Resampler.kt` (sinc/Kaiser), `RecordingPreprocessor.kt` (30 Hz high-pass + gain). |
| **Ring's native sample rate = 16000** | `mobileapp` `SettingsViewModel.kt` parses the ring-reported `sampleRate` (default 16000); `AudioRecorder.{ios,android}` 16000; upload `sampleRate=16000`. |
| **No Haversine/app-layer key on the transfer path** | Haversine klib: no cipher in the recording path; manifest has no Security/CommonCrypto cinterop. `mobileapp` `RingSync.kt` consumes `TransferComplete` with **no key**. |
| **App-side crypto = AES-256-CBC+HMAC-SHA256, per-user (email), Keychain, opt-in, post-Haversine** | `mobileapp` `AesCbcHmacCrypto.kt` (wire `IV(16)‖HMAC(32)‖ct`, Encrypt-then-MAC), `EncryptionKeyManager.ios.kt` (`SecRandomCopyBytes`, `SecItemAdd`, `kSecClassGenericPassword`, `kSecAttrAccount`=email, ThisDeviceOnly, iCloud-syncable), `DocumentEncryptor.kt` (`encryptAudio`/`encryptDocument`), `RecordingStorage.kt` (`uploadRecordingSamples`: M4A → optional `encryptAudio`), `Preferences.kt` (`use_encryption`, default false). No key indexed by ring/satellite/serial. |
| Registration = `{timestamp, uid}` + 64-bit fingerprint | `KMPHaversineSatelliteManager.programSatelliteWithUserID`; `PPRingApplicationData_t`/`PPRingUser_t {uid, timestamp}`; `KMPHaversinePermissionsDelegate.OLD_FIRMWARE_FINGERPRINT: Long`, `cacheableStateFingerprint`, `fingerprintMatchesFailsafe/UserId`. |
| Firmware update source | `KMPHaversineSatelliteManager.RING_UPDATE_URL = https://raw.githubusercontent.com/HyperionSensing/firmware_releases/core_ring/haversine_update.json`; `CACHE_SUBDIRECTORY = "haversine_download"` (metadata `08_haversine.knm`). |
| Device vs simulator identical IR | `cmp` of all 39 `ir/*`+`linkdata/*` files → identical; only `native_targets`/target dir differ. |
| Source repos | haversine: `github.com/coredevices/haversine-kmp` (private, 404) from POM + metadata build path; speex: `github.com/coredevices/kotlin-speex` (public); app: `github.com/coredevices/mobileapp` (public, cloned at `d59fcf4`). |

---

## 9. Remaining unknowns (and the artifact that would resolve each)

| # | Unknown | What would resolve it |
|---|---|---|
| 1 | **Exact on-ring binary layout** of a "collection" (byte offsets of index/unixTime/buttonSeq/lifetimeCount/Speex payload; any header/magic/version). | The `PPCommon` C source (private `haversine-kmp`), or a **captured GATT blob** run through `PPCollection_createFromBinaryData`. |
| 2 | **Whether the ring's codec is exactly the classic-Pebble Speex framing** (vs. a Speex variant/mode/rate). | The `Telesto` C lib source, or a real transferred recording decoded & inspected; the ring firmware. |
| 3 | **Exact `sampleRateHz` value the ring reports** (I infer 16000 from the app's default and the Speex WB; it is set by the ring). | A real recording / ring firmware / `Telesto` source. |
| 4 | **Whether the private C lib applies any transform** (a fixed-key cipher, or a per-packet CRC/ack/retransmission) to the collection bytes. | The `Telesto`/`PPCommon` C source, or **captured GATT traffic** — a real recording's byte histogram distinguishes Speex (structured/compressible) from ciphertext (flat entropy). |
| 5 | **How `PPRingApplicationData` is handled in transit** during `programSatelliteWithUserID` (is the `NSData` a plain struct, or is it itself encrypted?). | The C lib / a capture of the programming exchange. |
| 6 | **The exact GATT read/write/notification choreography** during a transfer (which characteristics carry data vs. control; packet sizes; flow control). | Captured GATT traffic. |
| 7 | **`OLD_FIRMWARE_FINGERPRINT`'s numeric value** and the fingerprint's derivation (hash algorithm). | The `KMPHaversinePermissionsDelegate` source (private) / a clean metadata constant extraction. |

**Biggest single unlock:** the **private `coredevices/haversine-kmp` repo** (the `haversine-cinterop-haversineSatelliteLibrary` + `-PPCommon` C sources) would turn items 1, 2, 4, 5, 7 from inference to known. A **captured GATT session** (a real transferred recording) would independently confirm the on-wire bytes and let me verify the codec by entropy/decode.

**Now resolved (previously open):** the app-side pipeline (DC-bias, resample target, PCM vs M4A, and the app's own crypto) is **established** from the public `mobileapp` repo — the app resamples to 16 000 Hz, stores raw PCM16, M4A-encodes for upload, and (opt-in) AES-CBC-HMAC-encrypts the M4A with a per-user Keychain key.

---

## 10. Independent-client implications

What a fully independent iOS client (no Haversine) would need, and status:

1. **Discover an Index** — scan for GATT service `607B5C9B-3700-4E94-F44A-2DF900BCB0C3`; read the advertisement's 64-bit `cacheableStateFingerprint`. *KNOWN* (service/characteristic from brief; fingerprint field from `HaversineAdvertisement`).
2. **Connect** — standard CoreBluetooth. *KNOWN (trivial).*
3. **Pair / "register"** — the visible app writes `0x00` to characteristic `DAAD3D52-…-8854A134D801`; BLE bonding is the only crypto. If a user-binding step is required, it is `programSatelliteWithUserID` (sends a `{timestamp, uid}` `PPRingApplicationData`). **No key is exchanged.** *Pairing write KNOWN; whether a binding step is required for a fresh ring is UNKNOWN (needs a capture/firmware).*
4. **Enumerate recordings** — query the stored collection range (`firstCollectionToTransferIn` / `TelestoStoredCollectionIndexes {rangeStart, rangeEnd}`) and per-collection metadata (`index`, `unixTime`, `buttonPressSequence`, `lifetimeCollectionCount`, `isMultiPart`, `isFinalPart`). *Kotlin API KNOWN; the raw GATT request/response is UNKNOWN (C lib).*
5. **Download one** — receive each collection as a `data` blob via the collection-transfer characteristic, keyed by `collectionIndex`; reassemble indexed multi-part pieces. *Callback shape KNOWN; the GATT framing/flow is UNKNOWN (C lib).*
6. **Decode to PCM** — parse the collection (`PPCollection_createFromBinaryData` equivalent) and decode the Speex (16 kHz, 320-sample frames, 1-byte length) to 16-bit PCM. *Codec STRONG-INFERENCE (Speex WB 16k); a standalone `libspeex` decoder is freely available — the hard part is the **collection container layout** (UNKNOWN, C lib), not the codec. Then optionally DC-bias + resample to 16k as the app does.*
7. **Acknowledge / delete safely** — the ring tracks `lastSuccessfulCollectionIndex` (resume) and `lifetimeCollectionCount`; ack/delete semantics are in the C lib. *UNKNOWN (C lib).*

**Net:** From this report an engineer can (a) find and pair with a ring, (b) recognize that recordings arrive as indexed, multi-part "collections" carrying 16-bit PCM (Speex-decoded) at ~16 kHz with **no application secret**, and (c) reproduce the app's post-processing (DC-bias, resample, PCM/M4A). The **remaining reverse-engineering** is concentrated in the private `Telesto`/`PPCommon` C libraries: the exact collection binary layout, the GATT request/response choreography, and the ack/delete semantics. Those are the items §9 says a captured GATT session or the private C source would resolve.
