# Haversine klib reverse engineering — report

Artifacts: `haversine-iosarm64-03202f5.klib` (device, thin arm64) and
`haversine-iossimulatorarm64-03202f5.klib` (Apple Silicon simulator, fat
x86_64+arm64), Maven Central `io.github.coredevices.haversine`.
The klib is a Kotlin/Native 2.2 wrapper around two cinterop dependencies:

- `HaversineSatelliteLibrary` — Swift/CoreBluetooth layer
  (GATT, Telesto protocol, SUOTA), `libHaversineSatelliteLibrary.a`
  (device: thin 37 Swift .o; simulator: fat).
- `PPCommon` — C layer, all collection parsing, audio codec, ring
  application data, `libPPCommon_static.a` (8 .o, identical symbol sets
  in both variants).

Method: klib unpacking, LLVM-19 `llvm-nm`/`llvm-objdump` on the native
objects, capstone-5.0.7 disassembly of the parser/codec, IR string
recovery from `strings.knt`/`strings.knt`, simulator-vs-device diff.
A compact evidence subset is retained under `../evidence/`. Other evidence
paths below preserve their original relative names unless noted.
Confidence tags: [KNOWN] = directly evidenced; [STRONG INFER] = multiple
consistent evidence; [SPECULATION] = flagged as such.

---

## 1. Executive answer

**What does the Index store?** [KNOWN] The ring stores *collections*: a
3-byte-headed log of typed records. Audio is 16-bit signed PCM captured
at a per-collection sample rate (the rate is carried in the collection's
metadata record, not a library constant). Some collections carry the
audio in a compressed form using a **custom "DD-Rice" codec** (second-order
difference + Rice/Golomb entropy coding; not ADPCM, IMA, Speex, Opus, or
any other known codec). Non-audio records carry metadata: hardware serial,
unix time, platform versions, button-press sequence, reboot reasons,
satellite events, sensor calibrations, stationary-IMU data, and a
plaintext *application data store* (user id + timestamp, 141-byte
serialized form).

**What does it transmit over Haversine?** [KNOWN] The raw collection bytes,
unmodified, as payloads of two GATT notification characteristics of the
Telesto protocol, each wrapped in a 4-byte little-endian length prefix
(`[u32 LE total_len][payload]`). There is no additional application-level
transformation, framing, or protection between the collection and the
characteristic.

**What does Haversine receive / output to the app?** [KNOWN] The KMP layer
passes the collection to the C parser (`GSParseRecordsInRawData` ->
`PPCollection`), then to `createAudioTimeline`, which either copies the raw
int16 samples (record type 80) or runs the DD-Rice decoder (record type 81)
into an int16 buffer, and emits
`TransferComplete(samples: ShortArray, sampleRate, ...)` where `samples`
are the decoded little-endian signed 16-bit samples at the collection's
native rate. The app then does DC-bias removal, resamples to 16 kHz, and
stores PCM16 — i.e. everything the app does is post-decode; Haversine
outputs already-decoded PCM.

**Encrypted at rest on the ring?** [KNOWN] No. The audio records are
plaintext PCM or DD-Rice bitstream; the application data store (uid) is
plaintext; no key material, cipher, or key-derivation exists anywhere in
either klib (see Section 5).

**Application-layer encrypted in transit?** [KNOWN] No. Nothing between
the collection bytes and the GATT characteristic performs encryption,
MAC, or any keyed transform.

**Registration-derived shared secret?** [KNOWN] No. Pairing is a single
one-byte GATT write (`0x00`, with response) to a dedicated characteristic;
no key exchange, no key storage, no per-ring secret of any kind. The only
persistent cryptographic relationship is standard BLE bonding
(CoreBluetooth). See Sections 5 and 6.

---

## 2. End-to-end data path

```
[microphone on ring]
  -> [ring firmware] captures int16 PCM at per-collection sample rate;
     optionally compresses with DD-Rice; assembles a "collection"
       collection = 3-byte header + record log
         type 80: raw int16 PCM record
         type 81: DD-Rice compressed audio record
         type 82: audio metadata (sampleRate, isMultiPart, isFinalPart)
         types 83/84: button-press sequence, lifetime collection count
         + metadata records (serial, time, versions, reboot, events, ...)
  -> [Telesto framing]  [u32 LE total_len][collection bytes]
  -> [BLE GATT] two notification characteristics on service
     607B5C9B-3700-4E94-F44A-2DF900BCB0C3
     (C0EF558A-... and 1D1F4039-...; data-vs-control assignment unknown)
  -> [Haversine Swift] HaversineLinkControllerAdaptor:
     receiveTelestoDataBytes / receiveTelestoCtrlBytes
  -> [PPCommon C] GSParseRecordsInRawData -> PPCollection (37 field ptrs)
  -> [decoder] createAudioTimeline:
     type 80: memcpy of int16 samples
     type 81: DDRiceDecompression (bitstream -> int16)
     -> (samples*, sampleCount, sampleRate, isMultiPart, isFinalPart)
  -> [KMP] MultipartCollection.addPart (short LE into kotlinx.io.Buffer;
     multipart assembly; 5MB overflow truncation)
  -> [Pebble app] TransferComplete(samples: ShortArray, sampleRate)
     -> DC-bias removal -> resample to 16000 Hz -> PCM16 LE mono
```

Notes per hop:

- Sample rate at the ring: per-collection `u32` in the type-82 metadata
  record; no constant sample rate exists in either library
  [KNOWN]. The only fixed rate in the pipeline is the app's 16 kHz
  output (open-source app behavior, per brief) [KNOWN via brief anchor].
- `readLastAudioSamples -> (samples: [UInt16], sampleRateHz: UInt32)`
  exists as an on-demand GATT operation in the Swift layer [KNOWN]
  (symbol: `HaversineLinkController_ReadLastAudioSamples*`).
- Multi-part collections: a long recording arrives as multiple
  collections with `isMultiPart=1` on all but the last
  (`isFinalPart=1`); the KMP layer sequences them by
  `collectionStartIndex` and flushes on a sequence mismatch
  [STRONG INFER — KMP IR strings + metadata struct fields].
- SUOTA: firmware image is fetched at runtime (base64) from
  `raw.githubusercontent.com/HyperionSensing/firmware_releases/core_ring/
  haversine_update.json`; `programSatelliteWithApplicationData(NSUUID,
  NSData)` writes the ring's application data store (plaintext uid)
  [KNOWN — KMP IR strings].

---

## 3. Codec analysis

Two audio representations exist in the klib; no others.

### 3.1 Raw PCM (record type 80)

Payload after the record's 4-byte LE length field:

```
[u32 size][u32 field @+4][int16 little-endian samples @+8 ...]
```

`sampleCount = (size - 4) / 2`; the decoder `memcpy`s the sample region
into a fresh buffer. No transform, no loss [KNOWN].

### 3.2 DD-Rice (record type 81) — custom, fully reconstructed

A custom lossy codec: coarse uniform quantization of the 16-bit samples,
second-order differencing of the quantized values, then
Rice/Golomb-style entropy coding of the resulting words, MSB-first
bitstream. It is **not** ADPCM/IMA (no step-size/index tables), not
Speex/CELT/Opus (no LPC, no windowing, no band-splitting), and matches no
known codec [KNOWN — full decoder disassembled; no third-party codec
symbols exist in the library].

**Record layout** (offsets relative to the 2-byte record length field,
i.e. the payload):

```
+0x00  u32  size           (payload length the bitstream must fit)
+0x04  u8   param          (low nibble = quantization step exponent k)
+0x05  u32  bitCount       (validated: bitCount <= size*8 - 72)
+0x09  u32  (second header word; read as totalBits by decoder init)
+0x0D  ...  bitstream      (MSB-first bit reader, totalBits bits)
```

[KNOWN for the offsets and the bitCount constraint; the semantic label of
the word at +0x09 is a strong inference — see unknown #4.]

**Encoder (reconstructed pseudocode)**

```
# input: int16 samples s[i]; k = param low nibble
q1 = 0; q2 = 0; prevRem = 0          # second-order difference state
for s in samples:
    t   = s + (1 << (k-1)) + prevRem
    q   = t >> k                    # coarse quantization, step 2^k
    prevRem = t - (q << k)          # carry-over keeps quantizer stable
    word = q - 2*q1 + q2            # second-order difference
    write_rice_word(bitstream, word, k)   # Golomb/Rice, MSB-first
    q2 = q1; q1 = q
```

**Decoder (reconstructed from disassembly, sufficient to implement)**

```
# DDRiceDecompressionDecoder_init(dec, bitstream, totalBits, 0)
# DDRiceDecompressionChannel_init(ch, &param, 0, 0)
k   = param & 0x0F
br  = BitReaderMSB(bitstream, totalBits)
q1 = 0; q2 = 0                      # packed u32s in channel at +0x10/+0x12
out = []
loop:
    st = decodeDiff(br, ch)         # 0 = ok, 3 = end-of-stream
    if st == 3: break
    word = read_rice_word(br, k)    # code lengths in the 16-k family;
                                    # implementation walks a table at
                                    # ch+0x18 (exact mapping: unknown #3)
    q2 += word                      # q2 = running first-difference
    q1 += q2                        # q1 = reconstructed quantized value
    out.append((q1 << k) & 0xFFFF)  # dequantize: drops low k bits
```

Reconstruction is `sample = (q1 << k) & 0xFFFF`: a 16-bit sample with
quantization step `2^k` LSB and second-order prediction. Loss comes
solely from the discarded low `k` bits [STRONG INFER for the exact
closed-form of `decodeDiff`; the state updates and dequantization are
KNOWN].

**Output (timeline) struct — actual ARM64 layout**

```
+0x00  u32  err
+0x08  u32  sampleRate     (from type-82 metadata, +2 of that record)
+0x0C  u32  (raw: rec80 payload+4;  compressed: rec81 payload+9)
+0x10  i64  sampleCount
+0x18  ptr  samples        (int16 LE)
+0x20  u8   isMultiPart    (from type-82)
+0x21  u8   isFinalPart    (from type-82)
```

Note: the cinterop stub generated for KMP (`PPResultAudioTimeline_t =
{i32, i32, i64, ptr, i8, i8}` from `cstubs.bc`) does **not** match this
layout — the real struct has `u32@+8` and `u32@+0xC` where the stub
assumes packed `i32/i32/i64`. Trust the ARM64 store patterns over the
stub [KNOWN].

**Buffer sizing**: initial `malloc(15680)` = 7840 samples; cap 100000
samples; on overflow `realloc(cap*4)` with the cap doubling [KNOWN].

---

## 4. Frame/protocol structure

### 4.1 Telesto transport frame (GATT notification payload)

| Offset | Size | Meaning                              |
|-------:|-----:|--------------------------------------|
|      0 |    4 | `u32` little-endian total frame len (= 4 + payload) |
|      4 |  n-4 | payload: one collection (or a control/command block on the control characteristic) |

Built by `TelestoLengthPrefixedData_create` [KNOWN].

### 4.2 Collection header (3 bytes, before the record log)

| Offset | Size | Meaning |
|-------:|-----:|---------|
|      0 |    1 | mode byte. `0xFF` -> 16-bit length mode; else 24-bit length mode |
|      1 |    2 | length: 16-bit LE (0xFF mode) or low bytes of 24-bit LE (normal) |

Special cases [KNOWN, from `GSParseRecordsInRawData`]:
- 24-bit mode: if length > 3 and the length's high byte (byte 3 of the
  header) is 0, the length equals the whole buffer (no inner framing
  check).
- length == 3: an empty collection (zero-length payload).
- Error 4 is returned when the buffer is smaller than 3 bytes.

### 4.3 Record log (inside the collection payload)

| Offset | Size | Meaning |
|-------:|-----:|---------|
|      0 |    1 | record type (1..84; 80/81/82/83/84 + metadata types valid; others -> error 6) |
|      1 |    2 | payload length, 16-bit LE (4-byte LE for types 80/81) |
|   3/5 |    - | payload |

The parser's dispatch is an 84-byte table (`lJTI0_0`, PPParsing.o file
offset 0xe18) into 4-byte slots (0x1c8..0x434); each slot points at a
small handler that copies the `[len][payload]` pointer into the
collection's out-struct field and advances the cursor; all handlers
converge on a shared tail (`str x10,[x7]`). Valid types: 1-18, 32, 33,
35-40, 47-52, 80-84; anything else -> error 6 (unknown type) [KNOWN].

### 4.4 Record type -> collection field -> meaning

| type | out-struct offset | meaning (via `PPCollection_*` accessors) |
|-----:|:-----------------:|------------------------------------------|
|   1 | 0x20 | hardwareSerialNumber (12-char serial) |
|   4 | 0x28 | unixTime (u32 float seconds @+2; offset by type-52; sanity < 64679 s) |
|  36 | 0xb0 | platformVersions (u32 @+2) |
|  38 | 0xc0 | applicationDataStore (plaintext uid: `[u16 len][u32][uid bytes]`) |
|  80 | 0x108 | raw int16 PCM (Section 3.1) |
|  81 | 0x110 | DD-Rice compressed audio (Section 3.2) |
|  82 | 0x118 | audio metadata: u32 sampleRate @+2, u8 isMultiPart @+6, u8 isFinalPart @+7 |
|  83 | 0x100 | buttonPressSequence (u32 bitmask @+2, u32 count @+6) |
|  84 | 0x120 | lifetimeCollectionCount (u32 @+2) |

The out-struct is 4440 bytes (`calloc(1, 0x1158)`): byte 0 = valid
flag; 37 x 8-byte record pointers at +1 (fields above); (dataPtr, size)
at +0x130 [KNOWN].

Remaining types 2, 3, 5-18, 32, 33, 35, 37, 39, 40, 47-52 are other
metadata (reboot reasons, satellite events, sensor calibrations,
stationary IMU sets, timestamp offset used by unixTime); field-level
semantics not yet pinned (unknown #2) [KNOWN that they exist and are
parsed; semantics partial].

### 4.5 GATT surface

| Purpose | UUID |
|---------|------|
| Service | `607B5C9B-3700-4E94-F44A-2DF900BCB0C3` |
| Pairing characteristic (write `0x00`, with response) | `DAAD3D52-237C-90A7-B54B-8854A134D801` |
| Notification characteristic A | `C0EF558A-2058-FABF-A140-8D5ACDE50B39` |
| Notification characteristic B | `1D1F4039-23F5-33B2-C24E-704351F20585` |

The A/B data-vs-control assignment is not pinned in the binary
(`characteristicContexts` dict + `subscribeToTelestoUpdates` in
`CBConnectedPeripheralAdaptor` route by context, not by a visible
constant) — unknown #1 [KNOWN that these are the two characteristics].

### 4.6 Error codes (verified)

| code | meaning |
|-----:|---------|
|    4 | input smaller than 3 bytes |
|    6 | unknown/reserved record type or bad length |
|    7 | null/missing record |
| 0x13 (19) | allocation failure |

---

## 5. Cryptography analysis

Layer by layer (per the brief's definitions):

| Layer | Encrypted? | Evidence |
|-------|:----------:|----------|
| BLE link (CoreBluetooth <-> ring BT stack) | yes (standard BLE) | Platform machinery; out of scope per brief. The ring's BT stack handles it; nothing in the klib implements or keys it. |
| GATT attribute / characteristic level | no [KNOWN] | No keyed transform anywhere between characteristic payload and the Telesto length prefix; `TelestoLengthPrefixedData_create` is a bare length prefix. |
| Telesto/Haversine application layer | no [KNOWN] | The Swift library's complete undefined-symbol set (982 unique symbols, `/tmp/sat_undef_all.txt`) is: CoreBluetooth, Foundation (Data/UUID/URL/JSON/NSUserDefaults/NSURLSession), ObjC/Swift/Combine/Dispatch runtime, and PPCommon. **Zero** references to Security.framework, CryptoKit, or CommonCrypto. |
| Audio at rest on the ring | no [KNOWN] | Type-80/81 records are plaintext PCM / DD-Rice bitstream; no cipher, key, or MAC in the parse or decode path. |
| Application data store at rest | no [KNOWN] | `PPRingApplicationData` (141-byte serialized: uid <= 128 bytes + timestamp) is plaintext; `fingerprintMatches{UserId,NoUser,Failsafe}` compares plain values. |

Notes on the two items that can be misread as crypto:

1. **`-framework Security` link flag.** The cinterop stub bitcode
   (`cinterop-Satellite/.../native/cstubs.bc`, LLVM 19.1.4) carries
   linker options `-framework CoreBluetooth -framework Foundation
   -framework CFNetwork -framework Security -framework CoreFoundation`.
   That is a *build-time link template* of the klib. It is not
   application crypto: the Swift library emits no Security/CryptoKit/
   CommonCrypto symbol references (verified against the full undefined
   symbol list), so nothing in the library calls it; the flag is the
   transitive CoreBluetooth/bonding dependency and boilerplate of the
   cinterop packaging [KNOWN — both facts verified].
2. **`mixBits32` / `__fingerprint`** (PPCommon): a 32-bit bit-mixer with
   constants `0x7ED55D16, 0xC761C23C, 0xE9F8CC1D, 0xACCF6200, 0xFD7046C5,
   0xB55A4F09`, logged as `initialized with fingerprint: %x`. It is a
   non-cryptographic mixer used for advertisement matching in
   `KMPHaversinePermissionsDelegate` (decide which advertisement to
   connect to: paired id / failsafe / old firmware). It is not a key,
   not on the recording path, and provides no secrecy [KNOWN].

Integrity mechanisms: no CRC, checksum, sequence number, hash, or
retransmission at the Haversine/collection layer [KNOWN — none present in
the parser; BLE provides link-level integrity]. The only ordering state is
the `isMultiPart`/`isFinalPart` flags and `lifetimeCollectionCount`.

---

## 6. Key-management analysis

| Question | Answer |
|----------|--------|
| Is any application-level secret generated during registration? | No [KNOWN] |
| Is a secret received from the ring? | No [KNOWN] |
| Is a public/private key exchange performed? | No (no ECDH/Curve25519/P-256/ECDH symbols; no key material in any struct) [KNOWN] |
| Is any persistent key stored by Haversine? | No. Persistence is `NSUserDefaults` only: satellite id and firmware-version cache. No Keychain usage, no files, no SQLite [KNOWN] |
| Where would such a key be stored? | N/A — none exists |
| How is a key indexed to a particular ring? | N/A. Per-ring state is the plaintext application data store (uid) written by `programSatelliteWithApplicationData` and the BLE bond |
| Does registration exchange it? | No — pairing is the single one-byte write `0x00` (with response) to `DAAD3D52-...`; Haversine performs no additional cryptographic operation before, during, or after that write [KNOWN] |
| Does recording decoding reference that key? | No — the decoder (Section 3.2) needs only the bitstream and the param byte in the record [KNOWN] |
| Does removing/resetting pairing data invalidate decoding of old recordings? | No — no secret involved; recordings are self-contained [STRONG INFER — direct consequence of no-secret + self-contained frames] |
| Is Bluetooth bonding the only persistent cryptographic relationship? | Yes [KNOWN] |

---

## 7. Relevant symbols/functions

Chain leading to `TransferStatus.TransferComplete(samples, sampleRate, ...)`,
top to bottom:

**Kotlin (KMP, from IR strings)**
- `KMPHaversineTransferDelegate` — collects `DidFinish(ByteArray, index)`
  events from the Swift layer.
- `PPCollection.parse(index, data)` (cinterop into PPCommon).
- `PPCollection.audioTimeline(...)` -> `PPResultAudioTimeline_t`.
- `MultipartCollection.addPart(...)` — appends short LE samples to a
  `kotlinx.io.Buffer`; assembles multi-part collections by
  `collectionStartIndex`; flushes on sequence mismatch; truncates > 5MB.
- `TransferStatus.TransferComplete(samples: ShortArray, sampleRate,
  finalSequence, releaseTimestamp, isContiguous)`.
- `KMPHaversineSatelliteManager` — SUOTA fetch of
  `.../core_ring/haversine_update.json` (base64 image), version checks,
  `programSatelliteWithApplicationData(NSUUID, NSData)`, `lastRing` state.
- `KMPHaversinePermissionsDelegate` — `shouldHandleAdvertisement` by
  cacheable-state fingerprint (paired id / failsafe / old firmware).

**Swift (`HaversineSatelliteLibrary`)**
- `TelestoController` — the GATT/Telesto state machine.
- `HaversineLinkControllerAdaptor` — two inbound streams
  `receiveTelestoDataBytes` / `receiveTelestoCtrlBytes`; operations
  `TransferCollections`, `ReadLastAudioSamples`, `Suota`.
- `CBConnectedPeripheralAdaptor` — `characteristicContexts` dict,
  `subscribeToTelestoUpdates` (routes the two notification
  characteristics).
- `HaversineUUID` — enum of the GATT UUIDs (Section 4.5); source path
  visible in DWARF: `.../haversine-kmp/Sources/Apple/Transport Layer/
  HaversineUUID.swift` (private repo `coredevices/haversine-kmp`; built
  in GitHub Actions, Xcode 16.1 / Swift 6.0.2).
- `TelestoLengthPrefixedData_create` — the 4-byte length-prefix framer.

**C (`PPCommon`)**
- `GSParseRecordsInRawData` — collection/record parser and dispatcher
  (84-entry table, `lJTI0_0` at PPParsing.o file offset 0xe18).
- `PPCollection` — 4440-byte out-struct; `PPCollection_*` accessor
  oracles (one per record type).
- `createAudioTimeline` — type-80 memcpy / type-81 DD-Rice decode;
  output struct of Section 3.2.
- `DDRiceDecompression{Encoder,Decoder,Channel}` — `Decoder_init`,
  `Channel_init`, `decodeDiff`, `nextWord` (q1/q2 packed u32s at channel
  +0x10/+0x12; dequantize `(q1<<k)&0xffff`; code-length constant 16-k at
  0x5a0).
- `DDRiceCompression*` — encoder (Section 3.2).
- `PPRingApplicationData_{init,serialize,deserialize,fingerprintMatches
  {UserId,NoUser,Failsafe},hasUser,serializedSize}` — 141-byte plaintext
  ring application data.
- `PPSatelliteEvent_deserializeNext/description`,
  `PPRebootReason_description` (includes `PP_REBOOT_FLASH_WRITE/READ
  _FAILSAFE` — the ring's failsafe flash mode),
  `PPParseStationaryData*`, `PP(Ser/De)serializeCalibrations`,
  `PPFingerprintFromRawSensorData` (64-bit + 16-byte fingerprint of raw
  sensor data — a data-fingerprint, not a key), `PPDecodeFloat(Array)`,
  `makeHardwareVersion`, `GSGetHardwareSerialNumber`.
- `mixBits32` / `__fingerprint` / `PPTinyBitMixer` — 32-bit mixer,
  Section 5.

---

## 8. Evidence

| # | Claim | Evidence (path : location) |
|---|-------|---------------------------|
| 1 | Collection = 3-byte header + record log; dispatch by 84-entry table; valid types 1-18, 32, 33, 35-40, 47-52, 80-84 | `device/cinterop-PPCommon/.../ios_arm64/.../PPParsing.o`: `lJTI0_0` 84-byte table at file offset 0xe18 (section `__const`); 4-byte slots 0x1c8..0x434; shared tail at 0x414 (`str x10,[x7]` stores `[len][payload]` pointer); `ldrb w8,[x10],#1` / `sub w7,w8,#1` / `cmp w7,#0x53`; error 6 path; out-struct `calloc(1,0x1158)` with +0 valid flag, +0x130 (data,size) |
| 2 | Type-80 = raw int16 PCM, count=(size-4)/2 | `PPParsing.o` type-80 slot + `createAudioTimeline`: `memcpy` from rec payload+8, sample count `(u32@payload+2 - 4)/2` |
| 3 | Type-81 = DD-Rice; header layout, bitCount constraint, decoder math | `createAudioTimeline`: `Decoder_init(dec, rec+0x0D, totalBits, 0)`, `Channel_init(ch, &rec+0x04, 0, 0)`; check `bitCount <= size*8 - 72`; `nextWord`: `q2 += word; q1 += q2; sample = (q1 << k) & 0xffff` with q1/q2 packed u32s at channel +0x10/+0x12; code-length constant `16-k` at 0x5a0; `decodeDiff` returns 0/3 via table walk at ch+0x18 |
| 4 | Type-82 metadata (sampleRate/isMultiPart/isFinalPart) feeds the timeline output | `createAudioTimeline` reads `u32 @ rec82+2` into timeline +0x08, flags into +0x20/+0x21 |
| 5 | Telesto frame = [u32 LE total][payload] | `TelestoLengthPrefixedData_create` disassembly (Swift lib): stores `len+4` LE then copies payload |
| 6 | GATT UUIDs (service/pairing/2x notification) | `satellite_strings.txt`: `607B5C9B-3700-4E94-F44A-2DF900BCB0C3` (x8), `DAAD3D52-237C-90A7-B54B-8854A134D801` (x4), `C0EF558A-2058-FABF-A140-8D5ACDE50B39` (x4), `1D1F4039-23F5-33B2-C24E-704351F20585` (x4) |
| 7 | No application-layer crypto in the Swift layer | `/tmp/sat_undef_all.txt`: 982 unique undefined symbols = CoreBluetooth + Foundation + runtime + PPCommon only; zero Security/CryptoKit/CommonCrypto references (grep-verified) |
| 8 | `-framework Security` is link template only | `cinterop-Satellite/.../native/cstubs.bc` (LLVM 19.1.4): linker opts include `-framework Security` alongside CoreBluetooth/Foundation/CFNetwork/CoreFoundation; no Security symbols are referenced (item 7) |
| 9 | `mixBits32` is a non-cryptographic advertisement matcher | PPCommon: `mixBits32`/`__fingerprint` with constants 0x7ED55D16/0xC761C23C/0xE9F8CC1D/0xACCF6200/0xFD7046C5/0xB55A4F09; log `initialized with fingerprint: %x`; KMP IR strings: `KMPHaversinePermissionsDelegate.shouldHandleAdvertisement` / cacheable-state fingerprint |
| 10 | Ring application data store is plaintext (uid) | `PPRingApplicationData_serializedSize` = 141; `PPRingUser_t` = 129 bytes (uid <= 128 + pad); `fingerprintMatches{UserId,NoUser,Failsafe}` plain compares; `programSatelliteWithApplicationData` writes it |
| 11 | Pairing = one-byte write, no secret | GATT UUIDs (item 6) + brief-observed app flow; no pairing-key symbols/structs in either library; only persistent state = NSUserDefaults (satellite id / firmware cache) |
| 12 | No sample-rate constant; rate is per-collection metadata | No 8000/16000/24000/32000/44100/48000 constants in the codec/parser objects; rate comes from type-82 `u32` (items 3-4); app-side 16 kHz resample is app code (brief anchor) |
| 13 | cinterop stub layout mismatch | `cstubs.bc`: `PPResultAudioTimeline_t = {i32,i32,i64,ptr,i8,i8}` vs measured ARM64 layout (Section 3.2) |
| 14 | Simulator == device protocol | `device.strings.txt` vs `simulator.strings.txt`: 0 diff lines; PPCommon symbol sets identical (74 symbols each, zero diff); only packaging differs (simulator: fat archives incl. x86_64; device: thin arm64) |
| 15 | Multipart/transfer KMP behavior | KMP IR strings: `MultipartCollection.addPart`, `TransferComplete`, 5MB truncation, sequence-mismatch flush; `PPResultAudioTimeline_t` isMultiPart/isFinalPart fields |

---

## 9. Remaining unknowns

1. **Data vs control characteristic assignment.** Which of
   `C0EF558A-...` / `1D1F4039-...` carries the collection (data) stream
   and which carries commands/ack (control). The Swift code routes by a
   `characteristicContexts` dict + `subscribeToTelestoUpdates` without a
   visible static mapping. *Resolves with:* captured GATT traffic, or a
   full disassembly of `CBConnectedPeripheralAdaptor`'s subscription
   setup.
2. **Field-level semantics of the remaining record types**
   (2, 3, 5-18, 32, 33, 35, 37, 39, 40, 47-52): reboot reasons,
   satellite events, sensor calibrations, stationary-IMU sets, and the
   timestamp offset used by unixTime exist and parse, but their exact
   field layouts are not yet pinned. *Resolves with:* per-record
   accessor disassembly in `PPSatelliteEvents.o`, `PPRebootReasons.o`,
   `PPTypes.o`, `PPStationaryData.o`, `PPCalibrations.o`, or one captured
   collection.
3. **Exact closed form of `decodeDiff`.** The implementation (table
   walk at channel +0x18, code-length family 16-k) is verified, but the
   precise Rice/Golomb mapping of `word` -> bit pattern is inferred, not
   proven bit-for-bit. *Resolves with:* a full line-by-line disassembly
   of `decodeDiff` against a known-correct DD-Rice bitstream (one
   captured compressed recording).
4. **Second header word of the type-81 record (offset +0x09).** It is
   read as `totalBits` by decoder init and constrained
   (`<= size*8 - 72`), but its exact semantic label (bit count vs
   sample count vs length echo) is a strong inference. *Resolves with:*
   a captured type-81 record or the encoder's write path.
5. **On-ring behavior of the ring firmware.** Capture sample rate
   distribution, when the ring chooses type 80 vs 81, and on-device
   storage layout are not in the klib. *Resolves with:* the ring
   firmware (HyperionSensing/firmware_releases) or a captured
   transfer.

---

## 10. Independent-client implications

What a from-scratch iOS client (no Haversine) needs, and what is known
today:

| Step | Requirement | Status |
|-----:|-------------|--------|
| 1. Discover an Index | Scan for GATT service `607B5C9B-3700-4E94-F44A-2DF900BCB0C3` in advertisements; match by the ring's advertised state (the app matches a cacheable fingerprint computed with the same 32-bit mixer — a client can instead match by service UUID + name) | Known |
| 2. Connect | Standard GATT connect | Known |
| 3. Authenticate / pair | Write one byte `0x00` (with response) to `DAAD3D52-237C-90A7-B54B-8854A134D801`; rely on standard BLE bonding; no application secret needed | Known |
| 4. Enumerate recordings | Subscribe to both notification characteristics (which is data vs control: unknown #1); track indices via `lifetimeCollectionCount` (type 84) and multipart flags (type 82); optionally use `ReadLastAudioSamples` to probe the last collection | Mostly known (assignment: unknown #1) |
| 5. Download one | Receive Telesto-framed collections (`[u32 LE len][3-byte header + record log]`); handle the 16-bit-after-0xFF and whole-buffer header modes; reassemble multi-part collections by `collectionStartIndex` until `isFinalPart` | Known |
| 6. Decode to PCM | Type 80: copy int16 LE. Type 81: run the DD-Rice decoder (Section 3.2) with the param byte and bitstream from the record; read `sampleRate` from type 82; then optionally resample to 16 kHz as the app does | Known (bit-level of `decodeDiff`: unknown #3; +0x09 word: unknown #4) |
| 7. Ack / delete safely | The control channel carries the SUOTA/`Suota` operations and (presumably) a delete/ack command, but the exact op codes were not pinned in this pass | Unknown — needs GATT capture or control-stream disassembly |

Practical notes for an implementer:
- The collection format is fully self-contained: a client can decode a
  captured collection with only this report (Sections 3-4), no key
  material.
- Keep the 5MB overflow behavior in mind: the KMP layer truncates
  oversized data, so a robust client should cap and segment transfers.
- The only persistent ring state a client should manage is the
  plaintext application data store (uid) written during
  "registration" and the BLE bond; losing either does not corrupt or
  lock out stored recordings.
