# Pebble Index / Haversine `03202f5` recording-protocol report

Scope: the two exact brief-linked Kotlin/Native KLIBs, plus only their provenance-closed HSL and PPCommon implementation dependencies. Evidence labels in this report mean **Direct** (observed in exact metadata, bytes, symbols, relocations, DWARF, calls, or disassembly), **Strong inference** (the implementation supports the conclusion but does not name it directly), and **Unknown** (the authoritative artifacts do not determine it). “No” is always bounded to the stated host path; it is not a claim about unavailable firmware or live BLE state.

## 1. Executive answer

The strongest answer is that the recording representation consumed by Haversine is a **PPCommon collection envelope**, not an audio file such as WAV, Ogg, or CAF. Within that envelope, audio is carried by either tag `80`, `UNCOMPRESSED_16BIT_AUDIO`, as signed 16-bit little-endian samples, or tag `81`, `COMPRESSED_16BIT_AUDIO`, as a custom differential Rice-family bitstream. The compressed record carries a parameter byte, an exact compressed-bit count, and an encoded `sampleRateHz`; PPCommon reconstructs 16-bit sample words with a second-difference recurrence. This is not IMA ADPCM, Speex, Opus, CELT, SILK, or an unresolved third-party decoder: the reached decoder is local in `DDRiceCompression.o`. Which of tags 80 and 81 occurs in a real Index recording is **Unknown** because no real collection payload was supplied. [PPCommon native evidence](../evidence/ppcommon-native-transfer-trace-03202f5/PPCOMMON-NATIVE-EVIDENCE.md) (`_PPCollection_createAudioTimeline`, ARM64 symbol `0x3b4`, x86_64 `0x37c`) is the direct codec source.

The transmitted host-visible representation is clearer than the on-ring representation. For a collection read, HSL sends a packed 13-byte Telesto `READ_MEMORY` request on the control characteristic and receives a packed 12-byte response plus a separately notified data stream. HSL concatenates those data bytes unchanged, and both adjacent Swift bridge bodies pass the exact pointer and accumulated length to `collectionTransferDidFinishWith`. The PPCommon envelope starts at callback byte zero. Thus the application/protocol bytes delivered by the ring-facing CoreBluetooth boundary are directly PPCommon-parseable clear bytes. The ring’s physical flash layout, whether firmware stores these exact bytes, and whether firmware constructs, transforms, or decrypts them before notification are **Unknown** because no authoritative firmware implementation exists. [Outer-framing evidence](../evidence/hsl-outer-recording-framing-03202f5/OUTER-FRAMING-EVIDENCE.md) and [ring-boundary evidence](../evidence/ring-storage-precallback-03202f5/RING-STORAGE-PRECALLBACK-EVIDENCE.md) establish this boundary without equating it to storage.

Haversine/PPCommon outputs one linear buffer of 16-bit sample words and the record’s encoded sample-rate field. The Kotlin wrapper copies `sampleCount * 2` bytes into a `ShortArray`, concatenates multipart timelines through `writeShortLe`/`readShortLe`, verifies a common rate, and constructs `TransferStatus.TransferComplete(samples, sampleRate, ...)`. No resampling occurs in this path. The known Pebble application then removes DC bias, resamples from that rate to 16 kHz, and writes raw mono PCM16LE. The original numeric sample rate is **Unknown**: a `u32le sampleRateHz` field is proven, but no actual field value was observed. [Phase 1](../evidence/phase1-transfercomplete-03202f5/PHASE1-EVIDENCE.md) and [Phase 2](../evidence/phase2-collection-trace-03202f5/PHASE2-EVIDENCE.md) provide the exact Kotlin IR chain.

Security conclusions are layer-specific:

| Question | Answer | Evidence-bounded meaning |
|---|---|---|
| BLE link encryption/authentication/bonding | **Unknown** | HSL uses ordinary CoreBluetooth connect/discover/notify/write calls, but neither controls nor reads negotiated security state. |
| Haversine application-layer recording encryption | **No, on the admitted host path** | Callback bytes go unchanged to the PP parser and direct PCM/DD-Rice decoder; the complete reached closure has no key or cipher call. |
| Ring storage-at-rest encryption | **Unknown** | Firmware and physical storage are outside the authoritative corpus. |
| Registration-derived host shared secret | **No** | Registration creates a clear 141-byte UID/timestamp/fingerprint record; the fingerprint is deterministic and unkeyed, no host key is exchanged or stored, and recording decode is keyless. |
| Some independent firmware secret or BLE bond | **Unknown** | Its existence and lifetime require firmware or runtime evidence. |

These determinations are supported by the exhaustive [security carrier](../evidence/security-secret-analysis-03202f5/SECURITY-EVIDENCE.md), not by absence of a few strings.

## 2. End-to-end data path

The evidence-backed pipeline is:

```text
microphone
  -> [physical sampling and ring storage format: Unknown]
  -> [firmware-side packaging/decryption/materialization: Unknown]
  -> PPCommon collection envelope as exposed to the host
       -> tag 80: s16le samples, or
       -> tag 81: DD-Rice parameters + bit count + sampleRateHz + MSB-first bits
       -> optional tag 82 multipart metadata
  -> Telesto data characteristic, split across CoreBluetooth notifications
  -> HSL concatenates bytes to collectionData unchanged
  -> Foundation Data -> NSData
  -> IOSHaversineTransferDelegate: NSData -> ByteString -> ByteArray
  -> PPCollection_createFromBinaryData
  -> GSParseRecordsInRawData
  -> PPCollection_createAudioTimeline
       -> tag 80 direct copy, or tag 81 differential Rice decode
  -> PPResultAudioTimeline_t { sampleRateHz, sampleCount, samples, multipart fields }
  -> Kotlin ShortArray(sampleCount), memcpy(sampleCount * 2)
  -> MultipartCollection.addPart / writeShortLe
  -> MultipartCollection.flushBuffer / readShortLe
  -> TransferStatus.TransferComplete(samples: ShortArray, sampleRate: Long, ...)
  -> Pebble app: DC-bias removal -> resample to 16 kHz -> raw mono PCM16LE
```

### Outer transfer

The collection index range is first read from virtual address `0x40030005` as `[rangeStart:u16le][rangeEnd:u16le]`. For each selected index, HSL sends `READ_MEMORY` type `3` to `0x40020000 | collectionIndex`, offset `0`, request length `0`. Zero is a request convention, not an empty object: the response’s `length` controls completion. Reads advance in modulo-`UInt16` order to exclusive `rangeEnd`; a delegate may select/resume the starting index. The containment helper’s 512-step guard is only a sanity bound and is **not** a collection-count or capacity limit. [Outer-framing evidence](../evidence/hsl-outer-recording-framing-03202f5/OUTER-FRAMING-EVIDENCE.md), `__TransferOperation_startNextChild` at ARM64 `[0x130,0x244)` and x86_64 `[0x103,0x213)`.

Control and data use distinct characteristics:

- control: `C0EF558A-2058-FABF-A140-8D5ACDE50B39`;
- data: `DAAD3D52-237C-90A7-B54B-8854A134D801`.

Outbound HSL asks CoreBluetooth for `maximumWriteValueLengthForType:` using raw write type `1` and slices data accordingly. Inbound boundaries are whatever `Data` values CoreBluetooth supplies per notification. HSL adds no per-notification header and accepts control/data arriving in fragments; data can precede the complete response. No static numeric MTU or notification size is encoded. The HSL collection buffer is 655,360 bytes, which is a host bound, not an observed recording size or ring capacity.

### Exact host bridge into PPCommon

The main transfer receive body only bounds and `memcpy`-appends data. Both adjacent Swift bridge bodies are required to close the transition:

- pointer/length bridge: device ARM64 `[0x3c4,0x4a4)`, simulator ARM64 `[0x394,0x464)`, simulator x86_64 `[0x370,0x430)`;
- delegate-dispatch body: device ARM64 `[0x4a4,0x530)`, simulator ARM64 `[0x464,0x4f0)`, simulator x86_64 `[0x430,0x4b0)`.

The second dispatches `collectionTransferDidFinishWith:collectionIndex:satelliteId:`. Canonical IR body 6 at `ir/bodies.knb [81022,81299)` calls the common delegate at byte `81039` after `NSData -> ByteString -> ByteArray`. `handleDidFinish` body 85 constructs `PPCollection(index, data)` at byte `16462`. No codec, decryptor, record parser, resampler, or mean-centering step occurs before that PPCommon call. [Phase 3 evidence](../evidence/phase3-satellite-metadata-03202f5/PHASE3-EVIDENCE.md) and [ring-boundary evidence](../evidence/ring-storage-precallback-03202f5/RING-STORAGE-PRECALLBACK-EVIDENCE.md).

### PPCommon to `TransferComplete`

`_PPCollection_createFromBinaryData` copies the callback buffer and calls locally resolved `_GSParseRecordsInRawData`. `_PPCollection_createAudioTimeline` turns tag 80 or 81 into one 16-bit sample sequence and returns the encoded `sampleRateHz`. Canonical `PPAudioTimeline` allocates `ShortArray(sampleCount)` and calls `memcpy(destination, result.samples, samples.size * 2)` at IR byte `136607`. Multipart `addPart` appends every `Short` through `buffer::writeShortLe` at `[59938,60005)`; `flushBuffer` reconstructs through `readShortLe` at byte `60819`. Later parts must match the first part’s sample rate. `emitCompleteTransfer` body 93 (`ir/bodies.knb [23514,24730)`) constructs `TransferComplete` at byte `24015`, taking `samples <- flushBuffer()` and `sampleRate <- multipart.sampleRate.toLong()`. [Phase 1](../evidence/phase1-transfercomplete-03202f5/PHASE1-EVIDENCE.md) and [Phase 2](../evidence/phase2-collection-trace-03202f5/PHASE2-EVIDENCE.md).

### Separate diagnostic path

`HaversineReadLastAudioSamplesOperation.o` is a distinct public/diagnostic API called by `readLastAudioSamples` and `readLastAudioSamplesAndRunDiagnostics`. It reads up to 8,192 bytes per diagnostic collection, invokes the same PP parser/decoder, concatenates decoded `uint16` samples, and mean-centers them as `clamp(sample - mean + 32768, 0, 65535)`. That transform is **not** part of the collection delegate or `TransferComplete` path and must not be applied by an independent implementation of the main transfer. [Ring-boundary evidence](../evidence/ring-storage-precallback-03202f5/RING-STORAGE-PRECALLBACK-EVIDENCE.md), sections 7–9.

## 3. Codec analysis

### Classification

The host-consumed collection supports two audio encodings:

| Tag | Name | Encoding | Sample rate | Direct decoder behavior |
|---:|---|---|---|---|
| 80 | `UNCOMPRESSED_16BIT_AUDIO` | Linear signed 16-bit little-endian sample words | `u32le` in record | Copies `(payloadLength - 4) / 2` samples directly. |
| 81 | `COMPRESSED_16BIT_AUDIO` | Custom differential Rice-family stream, optionally dropping sample LSBs | `u32le` in record | Local `DDRiceCompression.o` decoder reconstructs 16-bit words. |

There is one sample stream, no channel-count field, and exactly one decompression-channel state in `_PPCollection_createAudioTimeline`; the host representation is therefore mono/single-channel. This is a **strong inference** about the PPCommon record, not proof of the physical microphone topology. Both encodings yield 16-bit two’s-complement sample bits at the Kotlin `ShortArray` boundary. Tag 81 is potentially lossy when its low-nibble parameter is nonzero because omitted low sample bits are restored as zeros.

No fixed audio frame size is present. A tag 80/81 record is variable length, bounded by its record length; tag 81 additionally carries an exact bit count. No actual record was supplied, so the normal tag, numeric rate, typical duration, and typical record size are unknown.

### Tag 80

Within the record payload:

```text
[sampleRateHz:u32le]
[samples:s16le[payloadLength - 4]]
```

`_PPCollection_createAudioTimeline` allocates an even-byte sample buffer, copies from payload offset four, returns `(payloadLength - 4) / 2`, and propagates `sampleRateHz`. The later Kotlin copy and `ShortArray` type establish signed interpretation. This is raw PCM-like data **inside the collection record**; it is not proof that ring flash stores raw PCM.

### Tag 81

Within the record payload:

```text
[ddRiceParameters:u8]
[compressedBitCount:u32le]
[sampleRateHz:u32le]
[MSB-first bitstream: ceil(compressedBitCount / 8)]
```

The record is rejected when `(payloadLength - 9) * 8 < compressedBitCount`. The low nibble of `ddRiceParameters` is the number of omitted sample LSBs; the high nibble is the unary escape threshold. `_DDRiceDecompressionDecoder_readBit` is MSB-first. The exact reached decoder starts its quantized sample and previous-difference state at zero, decodes one modulo second difference at a time, and reconstructs each output with:

```text
low = ddRiceParameters & 0x0f
escape = ddRiceParameters >> 4
M = 1 << (16 - low)

decode_code():
    if read_bit() == 1:
        return 0
    magnitude = 1
    while magnitude < escape:
        if read_bit() == 0:
            magnitude += 1
            continue
        sign = read_bit()
        return magnitude if sign == 0 else (M - magnitude)
    return read_msb_first_bits(16 - low)   # unary escape/raw modulo value

previous_difference = 0
quantized_word = 0
while bits remain:
    second_difference = decode_code()
    previous_difference = (previous_difference + second_difference) mod M
    quantized_word = (quantized_word + previous_difference) mod M
    sample_bits = (quantized_word << low) & 0xffff
    emit int16(sample_bits)
```

The implementation’s native state uses 16-bit modular arithmetic; the `mod M` form above is the equivalent quantized-domain description. Decoder status `3` means bitstream exhaustion and is accepted as successful completion. The direct symbols are `_DDRiceDecompressionDecoder_readBit` (ARM64 `0x3b8`, x86_64 `0x33f`), `_DDRiceDecompressionChannel_decodeDiff` (ARM64 `[0x47c,0x608)`, x86_64 `[0x3df,0x591)`), and `_DDRiceDecompressionChannel_nextWord` (ARM64 `[0x608,0x638)`, x86_64 `[0x591,0x5b5)`). Their branches from `_PPCollection_createAudioTimeline` occur at ARM64 `0x4c0`, `0x4d4`, `0x504`, `0x514` and x86_64 `0x4b0`, `0x4c3`, `0x4fe`, `0x511`. Complete disassembly is in [PPCommon raw evidence](../evidence/ppcommon-native-transfer-trace-03202f5/raw-output.txt).

This algorithm justifies “custom differential Rice-family compression with optional low-bit truncation.” It is not predictor/step-table IMA ADPCM, and no Speex/Opus/SILK/CELT or other codec call is reachable from the record decoder.

## 4. Frame/protocol structure

Three independent layers must not be collapsed: CoreBluetooth notification/write chunks, outer HSL/Telesto control and reassembly, and inner PPCommon collection/record framing. A fourth, physical ring storage, is unknown.

### Telesto request and response

The 13-byte request is a packed, little-endian in-memory structure:

| Offset | Size | Meaning |
|---:|---:|---|
| 0 | 1 | operation type (`3` = `READ_MEMORY`) |
| 1 | 4 | address (`0x40020000 \| collectionIndex` for a collection) |
| 5 | 4 | offset (`0`) |
| 9 | 4 | requested length (`0` for collection reads) |

The separate 12-byte response is:

| Offset | Size | Meaning |
|---:|---:|---|
| 0 | 4 | `error:u32le` |
| 4 | 4 | `info:u32le` |
| 8 | 4 | `length:u32le` |

Control notifications are accumulated to exactly 12 bytes. Data notifications are passed in arrival order; if the response already exists, HSL clips delivery to its remaining length, and if data arrives first, it records the count. A read completes only when the response is complete and accumulated data is at least `response.length`. The response is a Telesto operation record, not part of the PPCommon payload. `TelestoController_receiveCtrlBytes` is ARM64 `[0x56c,0x628)` / x86_64 `[0x53f,0x5e8)`; `receiveDataBytes` is ARM64 `[0x628,0x748)` / x86_64 `[0x5e8,0x70c)`. [Outer-framing evidence](../evidence/hsl-outer-recording-framing-03202f5/OUTER-FRAMING-EVIDENCE.md).

### PPCommon collection envelope

`_GSParseRecordsInRawData` accepts the following observed envelope alternatives:

```text
if total_length < 3: reject
if total_length > 3 and byte[3] == 0:
    require u24le(byte[0:3]) == total_length
    first record tag is byte[4]
else:
    require u24be(byte[0:3]) == total_length - 3
        or (byte[0] == 0xff and u16le(byte[1:3]) == total_length - 3)
    first record tag is byte[3]
```

Every record begins with `tag:u8`. Audio tags 80/81 use `payloadLength:u32le`; other implemented tags through 84 use `payloadLength:u16le`. The cursor advances by tag, length field, and payload. The envelope begins at HSL callback offset zero; it is not a BLE-fragment header.

### Reached records

| Tag | Name | Length field | Supported payload fields |
|---:|---|---|---|
| 2 | `SWING_UTC` | `u16le` | `seconds:u32le`, with an alternate six-byte big-endian millisecond interpretation when the observed length/padding conditions select it |
| 53 | `SWING_TIME_CORRECTION` | `u16le` | `diff:u32le`; parser adds `diff + 1` to time |
| 80 | `UNCOMPRESSED_16BIT_AUDIO` | `u32le` | `sampleRateHz:u32le`, then `s16le[]` |
| 81 | `COMPRESSED_16BIT_AUDIO` | `u32le` | parameter byte, `compressedBitCount:u32le`, `sampleRateHz:u32le`, MSB-first bits |
| 82 | `COLLECTION_MULTI_PART_INFO` | `u16le` | `startIndex:u32le`, `isMultiPart:u8`, `isFinalPart:u8` |
| 83 | `BUTTON_PRESS_SEQUENCE` | `u16le` | `sequence:u32le`, `count:u32le`; bits map to `long ` / `short ` |
| 84 | `LIFETIME_COLLECTION_COUNT` | `u16le` | `count:u32le`; initialized in `PPCollection` but not used by the `TransferComplete` aggregation |

Tag 82 lets the Kotlin layer join multiple collection timelines. `MultipartCollection.addPart` enforces unique indices, retains one common `sampleRateHz`, rejects a mismatch, appends samples in processing order, and ultimately records whether the index set is contiguous. Transfers therefore occur incrementally across notifications and potentially across multiple stored collection indexes; they are not necessarily one BLE packet or one stored object.

### Integrity and reliability

Directly observed checks are:

- envelope and record lengths, including compressed-bit-count bounds;
- exact 12-byte response accumulation and response `error/info/length` fields;
- per-fragment bounds and a 655,360-byte main HSL collection buffer limit;
- unique multipart indices, one consistent sample rate, final/multipart flags, and an emitted contiguity result;
- control/data send-completion bookkeeping inside the CoreBluetooth adaptor path.

Not observed in the reached HSL/PPCommon path are a CRC, checksum, cryptographic hash/tag, FEC, HSL per-chunk sequence number, HSL retransmission algorithm, or collection-delete acknowledgement. CoreBluetooth/BLE may provide lower-layer reliability, acknowledgement, retransmission, and link integrity, but those layers are explicitly outside this application-protocol finding. The Telesto pending-confirmation flags are local send-callback bookkeeping and must not be promoted to a ring-level acknowledgement scheme.

## 5. Cryptography analysis

| Layer | Determination | Basis |
|---|---|---|
| BLE link encryption | **Unknown** | The live negotiated CoreBluetooth/peripheral state is external. |
| Explicit HSL BLE pairing/authentication controls | **Not observed** | Full symbol/string/relocation/selector coverage finds no pairing, bonding, authenticated-write, encryption-required, or negotiated-state API. |
| Haversine application-layer recording encryption | **No on the admitted host path** | Reassembled bytes are passed unchanged to a keyless PP parser and direct PCM/DD-Rice decoder. |
| HSL application-data encryption | **No** | The programmed version-1 UID/timestamp/fingerprint record is clear and unkeyed. |
| Ring storage-at-rest encryption | **Unknown** | No ring firmware or physical storage implementation is available. |
| HSL-selected local cache encryption/protected store | **No** | HSL JSON-encodes cached state and uses standard `NSUserDefaults`, not Keychain/cipher APIs. |
| iOS protection beneath `NSUserDefaults` | **Unknown** | The effective filesystem data-protection class and device state are not exposed. |

### BLE link layer

HSL calls `connectPeripheral:options:` with `options=nil` (device ARM64 call `0x2cd0`, simulator ARM64 `0x2c34`, x86_64 `0x2e63`), subscribes to two Telesto characteristics with `setNotifyValue:true`, checks only characteristic property bit `0x8`, and performs ordinary writes. Nil options and ordinary GATT operations prove neither encryption nor its absence. A packet capture, paired-device database, or CoreBluetooth runtime state is required. [Security evidence](../evidence/security-secret-analysis-03202f5/SECURITY-EVIDENCE.md), “BLE link security.”

### Application layer

The exact reached chain is `CoreBluetooth value -> HSL copies -> both Swift bridges -> Kotlin ByteArray -> PP parser -> PCM copy/DD-Rice decode`. No transform or cipher occurs. An exhaustive census over all 37 HSL and eight PPCommon objects in each of device ARM64, simulator ARM64, and simulator x86_64 found no AES/CCM/GCM/CTR/CBC/XTS, ChaCha, Poly1305, Salsa, HKDF, HMAC, keyed SHA, Curve25519/X25519/P-256/ECDH, nonce, key-generation, CommonCrypto, CryptoKit, `SecItem`, `SecKey`, or `SecRandom` symbol/string/relocation target. The broad Swift `-framework Security` linker option has no reached API reference and is treated as autolink contamination, not crypto evidence.

Therefore Haversine does not receive application-layer ciphertext and decrypt it before decoding. Firmware could still decrypt or materialize bytes before CoreBluetooth delivery, but that would be a storage/firmware behavior, not Haversine application-layer transfer encryption.

### Storage

The host cache contains clear application state in JSON under a UUID-derived `NSUserDefaults` key. This is not the recording store and says nothing about ring flash. The fact that host-consumed recording bytes are clear and parseable likewise does not prove that the ring persistently stores them in clear; firmware may store, construct, compress, or decrypt a different representation before transmission. Ring-at-rest encryption remains **Unknown**, not “no.”

## 6. Key-management analysis

### Registration record

The registration/programming path is a provisioning record, not a key exchange. Canonical `programSatelliteWithUserID` passes the caller’s `userId` and `time(NULL)` to PPCommon. The exact PPCommon structures are:

```text
PPRingUser            = uid:char[129]                         # 129 bytes
PPRingApplicationData = fingerprint:u32, timestamp:u32, user  # 137 bytes
```

Version-1 serialization is exactly 141 bytes:

| Offset | Size | Field |
|---:|---:|---|
| 0 | 4 | `version:u32le = 1` |
| 4 | 4 | `fingerprint:u32le` |
| 8 | 4 | `timestamp:u32le` |
| 12 | 129 | clear, NUL-padded `uid` bytes |

The fingerprint zero-pads the UID to 132 bytes, interprets 33 little-endian words, applies an unkeyed `mixBits32` function, and XOR-folds the results. The mixer constants are `0x7ed55d16`, `0xc761c23c`, `0xe9f8cc1d`, `0xaccf6200`, `0xfd7046c5`, and `0xb55a4f09`. Normal user matching compares only the low 16 bits; `0xffff` means “no user,” and `0xDEADDEAD` is an exact failsafe sentinel. This value is neither a key nor a cryptographic authentication tag. [PPCommon native evidence](../evidence/ppcommon-native-transfer-trace-03202f5/PPCOMMON-NATIVE-EVIDENCE.md), “Ring application-data serialization and fingerprint.”

HSL copies the 141-byte record, prepends `u32le(payload.count + 4)`, and issues Telesto `ERASE_AND_PROGRAM_MEMORY` type `5` at address `0x40000000`, offset `0`, priority `1`. The 13-byte control request and separately sent length-prefixed clear bytes travel through the locally resolved controller and CoreBluetooth adaptor. Only after successful completion does HSL cache the original unprefixed application data. [HSL native evidence](../evidence/hsl-native-application-state-03202f5/HSL-NATIVE-EVIDENCE.md), `_TelestoController_addOperation` and `performTelestoProgramWithErase`.

### Explicit shared-secret hypothesis answers

| Question | Evidence-backed answer |
|---|---|
| Is an application secret generated during registration? | **No in the admitted host implementation.** The only derived value is deterministic, unkeyed fingerprint data. |
| Is a secret received from the ring? | **No host receive/state path does so.** A firmware-only value remains unknown. |
| Is a public/private key exchange performed? | **No.** No public/private-key, ECDH, Curve25519/X25519, P-256, random-key, or equivalent call exists. |
| Is a persistent key stored by Haversine? | **No.** HSL stores clear cached state/application data through JSON and standard `NSUserDefaults`. |
| Where is a key stored? | No host application key exists to locate. The clear cache key is `HaversineSatelliteState_` plus `UUID.uuidString`. |
| How is state associated with a ring? | By satellite UUID in the cache. `pairedSatelliteIdProvider(): String?` is used for case-normalized transfer-permission equality, not key selection. |
| Does recording decoding reference registration state/key material? | **No.** The complete collection parser/DD-Rice closure has no application-data, fingerprint, key-store, or cipher dependency. |
| Does removal/reset invalidate old-recording decoding? | **Unknown.** The host decoder is keyless, but firmware access and reset effects were not observed. |
| Is BLE bonding the only persistent cryptographic relationship? | **Unknown.** No host application secret exists, but bonding or another firmware relationship is not visible. |

The proposed mechanism—registration exchanges or derives a persistent host secret, the ring encrypts recordings with it, and Haversine decrypts them—is therefore **refuted for the admitted host implementation**. This conclusion is stronger than “no obvious key strings”: it follows the complete registration serializer, HSL programmer/cache, callback path, and decoder closure across all three native slices. [Security evidence](../evidence/security-secret-analysis-03202f5/SECURITY-EVIDENCE.md), “Persistent shared-secret hypothesis.”

### Persistence and lifecycle

`HaversineUserDefaultsCache.cacheState` JSON-encodes `CacheableState` and stores `NSData` under the UUID-derived key; startup fetches and JSON-decodes the same value. `HaversineSatelliteState.applicationData` returns a copy, and canonical `applicationDataUserId` invokes the keyless PPCommon deserializer.

`HaversineSatellite.eraseApplicationData()` issues `ERASE_MEMORY` type `1` at `0x40000000`, offset `0`, length `1`, and clears cached application data only after success. `HaversineSatelliteManager.forgetSatellite(id:)` only removes a manager dictionary entry; it has no ring erase, cache setter, `NSUserDefaults`, or cache-clear call. `clearCache()` and `clearCache(for:)` exist and use `removeObjectForKey:`, but have zero local callers in every slice. None of these facts establishes whether a live reset prevents access to old recordings or changes firmware/bond material.

## 7. Relevant symbols/functions

### Backward chain to `TransferComplete`

| Layer | Exact anchor | Role |
|---|---|---|
| Canonical metadata | `coredevices.haversine.TransferStatus.TransferComplete`, `13_haversine.knm` class `[1337,1516)`, constructor byte `1344` | Declares nine fields, including `samples: ShortArray` and `sampleRate: Long`. |
| Canonical producer | `HaversineTransferDelegate.emitCompleteTransfer`, signature 368; body 93 `ir/bodies.knb [23514,24730)`; constructor expression `24015` | Supplies `flushBuffer()` samples and `multipart.sampleRate.toLong()`, then emits to `MutableSharedFlow`. |
| Canonical aggregators | `processMultiPartAudio`, body 88 `[20981,22619)`; `processSinglePartAudio`, body 89 `[22619,23108)` | Add timelines and call `emitCompleteTransfer` at `21889`, `22456`, and `23029`. |
| Canonical callback worker | `handleDidFinish`, body 85 `[15775,20720)` | Constructs `PPCollection(index,data)` at `16462`; selects single/multipart processing. |
| HSL/Kotlin bridge | `IOSHaversineTransferDelegate.collectionTransferDidFinishWith`, body 6 `[81022,81299)` | Converts `NSData -> ByteString -> ByteArray` and calls the common delegate at `81039`. |
| PP parser root | `_PPCollection_createFromBinaryData`, `PPCollection.o` | ARM64 symbol `0x0c`, file offsets `0x21c`/`0x22c`; x86_64 symbol `0x14`, file offset `0x214`; branches to local `_GSParseRecordsInRawData` at ARM64 `0x68`, x86_64 `0x76`. |
| PP audio root | `_PPCollection_createAudioTimeline`, `PPCollection.o` | ARM64 `[0x3b4,0x5ac)`, file offsets `0x5c4`/`0x5d4`; x86_64 `[0x37c,0x5b1)`, file offset `0x57c`; direct copy or local DD-Rice decode. |
| Kotlin native copy | `PPAudioTimeline` initializer/copy lambda, body 13 `[136577,136845)` | Calls `memcpy` at `136607` for `samples.size * 2` before PP result free at `139972`. |
| Multipart buffer | `MultipartCollection.addPart`, body 25 `[58544,60012)`; `flushBuffer`, body 27 `[60060,60969)` | `writeShortLe` then `readShortLe`; unique indexes and common rate. |

The constructor data flow is:

```text
satellite                 <- satellite
collectionStartCount      <- multipart.startIndex.toLong()
buttonSequence            <- multipart.finalSequence
collectionIndex           <- multipart.indices.last()
samples                   <- multipart.flushBuffer()
sampleRate                <- multipart.sampleRate.toLong()
buttonReleaseTimestamp    <- multipart.releaseTimestamp
transferCompleteTimestamp <- Clock.System.now()
isContiguous              <- multipart.isContiguous()
```

### Native transfer and codec symbols

| Symbol/body | Device ARM64 | Simulator ARM64 | Simulator x86_64 | Material fact |
|---|---:|---:|---:|---|
| `__TransferOperation_startNextChild` | `[0x130,0x244)` | `[0x130,0x244)` | `[0x103,0x213)` | Builds `READ_MEMORY`, `0x40020000 \| index`, zero offset/length. |
| `__TransferOperation_handleReceivedDataFromChild` | `[0x244,0x310)` | `[0x244,0x310)` | `[0x213,0x2d4)` | Bounds and `memcpy`-appends collection bytes. |
| Swift pointer bridge | `[0x3c4,0x4a4)` | `[0x394,0x464)` | `[0x370,0x430)` | Constructs `Data` from exact pointer/length. |
| Swift delegate body | `[0x4a4,0x530)` | `[0x464,0x4f0)` | `[0x430,0x4b0)` | Dispatches collection completion callback. |
| CoreBluetooth receive entry | `[0x72a8,0x7488)` | `[0x7140,0x7300)` | `[0x7c90,0x7e60)` | Gets `CBCharacteristic.value`; `_objc_msgSend` at `0x7354`, `0x71cc`, `0x7d16`. |
| `_DDRiceDecompressionDecoder_readBit` | `[0x3b8,0x414)` | `[0x3b8,0x414)` | `[0x33f,0x384)` | Reads MSB first and returns `255` on exhaustion. |
| `_DDRiceDecompressionChannel_decodeDiff` | `[0x47c,0x608)` | `[0x47c,0x608)` | `[0x3df,0x591)` | Unary/escape signed modulo second-difference decoder. |
| `_DDRiceDecompressionChannel_nextWord` | `[0x608,0x638)` | `[0x608,0x638)` | `[0x591,0x5b5)` | Two accumulators plus low-bit restoration. |

`_objc_msgSend` has zero definitions after all 37 HSL plus eight PPCommon members in each slice are searched; the relevant object links `-framework CoreBluetooth`. It is the exact host implementation boundary, not a claim that an HSL or PP symbol is missing.

### Application-data and state symbols

- `programSatelliteWithApplicationData`: canonical body 88 `[121081,121494)`, selector call `[121374,121494)`.
- `programSatelliteWithUserID`: canonical body 113 `[132852,133301)`, worker body 112 `[130830,132852)`; calls `PPRingUser_init` at `[131583,131621)`, `time(NULL)` at `[131667,131701)`, `PPRingApplicationData_init` at `[131741,131801)`, and serializer at body 107 `[129903,130043)`.
- `_PPRingApplicationData_init`: ARM64 `0x1bc`, x86_64 `0x17d`; local fingerprint branches `0x1dc`/`0x195`.
- `_PPRingApplicationData_serialize`: ARM64 `0x394`, x86_64 `0x2ee`; v1 branch `0x3ec`/`0x32e`.
- `_PPRingApplicationData_deserialize`: ARM64 `0x430`, x86_64 `0x34f`; v1 branch `0x44c`/`0x369`.
- HSL `_TelestoController_addOperation`: uniquely defined in `TelestoController.o::__TEXT,__text+0x0`; only archive caller `HaversineLinkController.o::__TelestoOperation_start` at relocation `0xb30` on ARM64 and `0xa3c` on x86_64.

### Architecture comparison

The canonical device and simulator KLIBs contain no native payload; their 39 non-manifest regular files, including every analyzed IR/linkdata member, are byte-identical. Their only material packaging difference is the target manifest/directory (`ios_arm64` versus `ios_simulator_arm64`). [Acquisition provenance](../evidence/acquisition/PROVENANCE.md).

The exact HSL dependency contains 37 object members in each applicable native slice. Device ARM64, simulator ARM64, and simulator x86_64 share all 4,910 linkable `(member,symbol)` definitions. Symbol-record counts are 12,105, 12,089, and 10,026 respectively. The selected Telesto controller bodies are byte-identical between ARM64 slices; Swift/CoreBluetooth bodies vary due to target lowering, ARC, and stack probes. x86_64 uses different instructions/offsets and strips local selector labels, but retained method strings, selector references, constants, layouts, direct-call multisets, and behavior agree. [HSL native evidence](../evidence/hsl-native-application-state-03202f5/HSL-NATIVE-EVIDENCE.md) and [outer-framing evidence](../evidence/hsl-outer-recording-framing-03202f5/OUTER-FRAMING-EVIDENCE.md).

The exact PPCommon dependency contains the same eight members in device ARM64, simulator ARM64, and simulator x86_64. All slices share 69 linkable `(member,symbol)` definitions; every one of 32 selected functions is present, and fourteen canonical roots yield the same 27-function recursive closure. Device and simulator ARM64 have 244 definitions each; x86_64 has 236. Parser, DD-Rice, and fingerprint code hashes sometimes differ through register allocation/instruction scheduling, while field offsets, constants, resolved calls, recurrence, and results agree. No trace-relevant function is absent from an applicable architecture. [PPCommon native evidence](../evidence/ppcommon-native-transfer-trace-03202f5/PPCOMMON-NATIVE-EVIDENCE.md).

## 8. Evidence

### Exact artifact identities

| Role | Exact file | Target/slices | SHA-256 |
|---|---|---|---|
| Canonical Haversine | `artifacts/03202f5/downloads/haversine-iosarm64-03202f5.klib` | `ios_arm64`; serialized IR/linkdata, no native members | `4f14675b857cff246dbc8ad607c3003972cc04506823e5ab40a42055eb7ec576` |
| Canonical Haversine | `artifacts/03202f5/downloads/haversine-iossimulatorarm64-03202f5.klib` | `ios_simulator_arm64`; serialized IR/linkdata, no native members | `9ba0534f81762d59c2e73b24f053933836fe10cbdf7497d578f8e950f53e46a7` |
| HSL cinterop | `evidence/hsl-dependency-provenance-03202f5/artifacts/haversine-iosarm64-03202f5-cinterop-haversineSatelliteLibrary.klib` | device ARM64, 37 objects | `d515f1a62ad2ed7479fa964cbeb2f63e68443d4309d83c87fed4ba8f9ab1dc21` |
| HSL cinterop | `evidence/hsl-dependency-provenance-03202f5/artifacts/haversine-iossimulatorarm64-03202f5-cinterop-haversineSatelliteLibrary.klib` | simulator ARM64/x86_64, 37 objects each | `98cf6bad80999aa22bc58597b43bf5400ce7e0a486481199b8a757f0f54555bf` |
| PPCommon cinterop | `evidence/ppcommon-dependency-provenance-03202f5/artifacts/haversine-iosarm64-03202f5-cinterop-PPCommon.klib` | device ARM64, 8 objects | `d77e25abb94f8a199dab7857cb8250d0022460e0319a843fc8805c46244d2732` |
| PPCommon cinterop | `evidence/ppcommon-dependency-provenance-03202f5/artifacts/haversine-iossimulatorarm64-03202f5-cinterop-PPCommon.klib` | simulator ARM64/x86_64, 8 objects each | `d6ada452614b9c178206f3ca81ed9c70499dc021b70fd21af15dd11442aa117b` |

The dependency chain is exact: root component `io.github.coredevices.haversine:haversine:03202f5`; device publication/variant/target `haversine-iosarm64:03202f5` / `iosArm64ApiElements-published` / `ios_arm64`; simulator publication/variant/target `haversine-iossimulatorarm64:03202f5` / `iosSimulatorArm64ApiElements-published` / `ios_simulator_arm64`. The dependency unique names are `haversine-cinterop-haversineSatelliteLibrary` and `haversine-cinterop-PPCommon`. No guessed standalone version, nearby artifact, repository snapshot, or alternate architecture is used. [HSL provenance](../evidence/hsl-dependency-provenance-03202f5/HSL-DEPENDENCY-EVIDENCE.md) and [PPCommon provenance](../evidence/ppcommon-dependency-provenance-03202f5/PPCOMMON-DEPENDENCY-EVIDENCE.md).

### Admitted claim carriers

| Carrier | Narrative SHA-256 | What it directly supports | Reproducibility identity |
|---|---|---|---|
| [Acquisition provenance](../evidence/acquisition/PROVENANCE.md) | `9403bf9aa72a1a32172c6875503de587f273a706ab1d8f2c742c7fe9b2681c4e` | Exact URLs, hashes, KLIB structure, empty canonical native payloads, byte-identical common files | `closure-validation.txt`; ZIP/member/hash inventories |
| [Phase 1](../evidence/phase1-transfercomplete-03202f5/PHASE1-EVIDENCE.md) | `486d3c11c43b8acf5496287817a14b004843144bc2aa8712c1ab75be19ca9095` | `TransferComplete` declaration, producer, constructor data flow | Decoder `b01360b225460ab65d1011976981b19788e510ad084d72733aa265bf8af78198` |
| [Phase 2](../evidence/phase2-collection-trace-03202f5/PHASE2-EVIDENCE.md) | `13fc02e245777061e09ddfbeb53288f4cc585f2d85c48af093c476f8312705ad` | ByteArray-to-PP calls, native-result copy, multipart samples/rate | Repeated decoder stdout `95503f4aeaebb38d384a3dd8670411cdc426e267ed13901f533a374e612f69b6` |
| [Phase 3](../evidence/phase3-satellite-metadata-03202f5/PHASE3-EVIDENCE.md) | `4276f3c701fb6bbbd1f98cec6389f26a6fa20de3524f55f9ec73c1a211d6d73c` | HSL callback override, registration/state path, complete census | `decoder-output.txt` `cfb432b80a99f9746ee0c2fd2536bca705bf893011893f1bb813fbcb40de4803` |
| [HSL dependency](../evidence/hsl-dependency-provenance-03202f5/HSL-DEPENDENCY-EVIDENCE.md) | `5adb2bad5b642577caa7a950d890c8950ae57230d2d66f08c15b6989bba5b0da` | Exact HSL provenance and device/simulator payload classification | `validation-output.txt` `a49e3acb53fed02e75d9ff3d41b60c23281a0e34613418643eedfd67bb600e42` |
| [HSL native](../evidence/hsl-native-application-state-03202f5/HSL-NATIVE-EVIDENCE.md) | `075909865c2a54263f6f80b4bab212295f39202fb49f248d14fd22bd8f9fd851` | Telesto queue/records, application-data programming, UserDefaults state | `validation-output.txt` `d854985b46cbf90012cd477864e953207134110bbec994a00915df5748280ce3` |
| [PPCommon dependency](../evidence/ppcommon-dependency-provenance-03202f5/PPCOMMON-DEPENDENCY-EVIDENCE.md) | `941a3d21f38483465d447021dd5097b31f660cff2930e51ddab5472666e40445` | Exact PP provenance and three native slices | `validation-output.txt` `0ccbffdf211ec2747a8e83b69d94f8e92c2d4ea5aa13125c3122d4386fd06ccc` |
| [PPCommon native](../evidence/ppcommon-native-transfer-trace-03202f5/PPCOMMON-NATIVE-EVIDENCE.md) | `b7a062d51b06261a6e812a46d2fc45cbbec09f586299736e704d8ec81f61c8c6` | Envelope/records, tag 80/81 codec, multipart, application record/fingerprint | `validation-output.txt` `e9fd5c60ce202b7367eff6252579d1c1df378c60bb3c3703c3d7777090aa741a` |
| [Outer framing](../evidence/hsl-outer-recording-framing-03202f5/OUTER-FRAMING-EVIDENCE.md) | `663ad4aadbaabc2ae83b13fb036a4aa4d72cf4c87682aa4a6aabf738dfde07b5` | Request/response, collection order, reassembly, CoreBluetooth boundary | `validation-output.txt` `d65da2b5bb135c4ced8c33297c2e013ec3e65f7b8786fd7024a3a7b2708c99f6` |
| [Ring/pre-callback boundary](../evidence/ring-storage-precallback-03202f5/RING-STORAGE-PRECALLBACK-EVIDENCE.md) | `c4386afc848bebf9e720d3ed90a2e773a18b0c3c599a60d018b7853857f044dd` | Exact firmware boundary, both Swift bridges, diagnostic-path exclusion | `validation-output.txt` `e8e3cf4b199a31812b97bbbd65b826e10d27165193980b87e97cb72780247c0b` |
| [Security/secret](../evidence/security-secret-analysis-03202f5/SECURITY-EVIDENCE.md) | `0d9ff039eb5145ca8381c687f6158304744b959c7b1607f00ac128b8801093a0` | Layered security and persistent-secret conclusions | `validation-output.txt` `9f634b8db9c9a78487479b640c6fb5050150337e531ab18ca93cb871e99af77b` |

Each native validator builds archive-wide definition maps before accepting an external boundary. Regression probes reject `_TelestoController_addOperation`, `_GSParseRecordsInRawData`, `_PPCollection_createAudioTimeline`, and other locally defined symbols as “unresolved,” while accepting `_objc_msgSend` or `_malloc` only after full applicable-slice searches. The report uses the repaired round-007 Phase 3 carrier, repaired round-010 HSL carrier, and reconciled round-013 PPCommon carrier; it does not reuse superseded Phase 3 candidates, the round-009 Telesto boundary, or timed-out PPCommon identities.

## 9. Remaining unknowns

| Unknown | Why current evidence cannot decide it | Authoritative evidence that would resolve it |
|---|---|---|
| Physical ring storage representation and organization | Host virtual addresses and “stored” names do not expose flash writes, sectors, files, or persistent bytes. | Exact firmware image/source for the applicable Index firmware, plus its identity/build mapping; ideally flash extraction. |
| Whether firmware transforms/decrypts bytes before transmission | The first host coordinate is `CBCharacteristic.value`; firmware is absent. | Firmware implementation or paired collection capture correlated with flash bytes. |
| Ring storage-at-rest encryption and firmware-secret lifetime | No firmware key/storage/reset body is present. | Firmware plus controlled provision/reset/flash experiments and authoritative device state. |
| Actual audio tag used by recordings | Both tags 80 and 81 are implemented; no real recording payload was supplied. | A genuine transferred collection or Haversine callback capture. |
| Numeric original sample rate | Only the encoded `sampleRateHz:u32le` field and propagation are observed. | A real tag 80/81 record, runtime `TransferComplete`, or authenticated firmware configuration. |
| Physical microphone format/channel topology | The host record is one sample stream; sensor hardware/firmware setup is absent. | Firmware/audio-driver configuration or hardware documentation tied to this device revision. |
| Typical record/frame sizes and negotiated BLE chunk sizes | Lengths are variable and CoreBluetooth maximum write length is queried live. | GATT/HCI capture from a real transfer with negotiated ATT MTU. |
| BLE encryption, authentication, and bonding state | CoreBluetooth and the peripheral stack own it; HSL neither requests nor reads it. | Paired iOS runtime state and over-the-air/HCI evidence. |
| OS protection of the UserDefaults backing file | HSL selects only `NSUserDefaults`; filesystem protection is below it. | On-device container/file metadata in relevant locked/unlocked states. |
| Firmware-only secret or bond material | No host reference proves or disproves it. | Firmware, OS bond database, or protocol capture around pairing/reset. |
| Post-reset access to old recordings | Host decoding is keyless, but firmware authorization/storage retention was not tested. | Controlled live-device registration, recording, forget/erase/reset, reconnect, and download experiment. |
| Safe acknowledgement/deletion protocol | The reached transfer path exposes read completion but no collection delete operation or deletion acknowledgement. | HSL source/body trace for deletion if present, firmware command table, or controlled GATT capture of app deletion. |
| Error-code semantics in `TelestoResponse.error/info` | Layout and completion use are known, but the complete value enumeration/firmware behavior is not. | Firmware definitions, HSL error mapping for all cases, or runtime failure captures. |

HSL source and debug symbols would improve names and readability, but are not substitutes for firmware/runtime evidence where the boundary is genuinely external. An actual app binary is useful only if it contains additional deletion, pairing, or runtime policy not present in these exact libraries. None of these unknowns justifies guessing a rate, tag, key, MTU, storage layout, or delete command.

## 10. Independent-client implications

An independent iOS client can now be started, but it cannot yet be made operationally complete or safe for destructive actions from static evidence alone.

### 1. Discover an Index

The observed app pairing anchor uses service `607B5C9B-3700-4E94-F44A-2DF900BCB0C3` and characteristic `DAAD3D52-237C-90A7-B54B-8854A134D801`. HSL’s exact native path discovers services/characteristics and uses the Telesto control characteristic `C0EF558A-2058-FABF-A140-8D5ACDE50B39` plus that data characteristic. A client can scan, identify candidates, connect, discover the service, and require both characteristics. HSL metadata also exposes satellite IDs, advertisements, manager discovery callbacks, and a case-normalized paired-ID transfer policy. What remains to validate is the complete advertisement filter and behavior across unregistered/failsafe devices.

### 2. Connect and authenticate/pair

HSL connects with nil CoreBluetooth options, subscribes to notifications on both Telesto characteristics, and uses ordinary writes. The visible app pairing flow’s one-byte `00` write with response is a real behavioral anchor, but the static host corpus does not show negotiated bonding/encryption or a second application key exchange. An independent client should reproduce the visible write and normal CoreBluetooth flow, observe actual OS pairing prompts/state, and record a packet/runtime trace before calling this authentication complete. It should not invent a shared secret or application cipher.

### 3. Enumerate recordings

After subscribing to control/data notifications, pack a little-endian Telesto request:

```text
type=3, address=0x40030005, offset=0, length=4
```

Parse the returned data as `[rangeStart:u16le][rangeEnd:u16le]`, and parse the separate 12-byte response as `error/info/length`. Apply the application’s resume/start selection if known, validate it within the modulo-`UInt16` range, then iterate to exclusive `rangeEnd`. Do not impose a 512-record limit; that constant is only a containment-loop guard.

### 4. Download one recording/collection

For index `i`, send:

```text
pack_le(type:u8=3, address:u32=0x40020000 | i, offset:u32=0, length:u32=0)
```

Write the 13 control bytes using the CoreBluetooth write mode corresponding to HSL’s raw type `1`, and accept fragmentation according to the live maximum write length. Accumulate control notifications to 12 bytes and data notifications in arrival order. Data may precede the response; retain it. Complete only after the response is present and accumulated data reaches `response.length`, clipping excess to that length. Enforce a defensible allocation bound; HSL’s exact main-path bound is 655,360 bytes. Then pass the reassembled data bytes unchanged to the PPCommon envelope parser.

### 5. Parse and decode to PCM

Implement all admitted envelope length alternatives and bounds-check every record. For tag 80, read `sampleRateHz:u32le` and copy the remaining even number of bytes as signed PCM16LE. For tag 81, validate the nine-byte fixed payload prefix and compressed bit count, then implement the MSB-first DD-Rice decoder in section 3. Treat the sample bits as signed 16-bit output. For tag 82, use `startIndex`, `isMultiPart`, and `isFinalPart` to join parts; reject duplicate indexes and rate mismatches. Preserve tags 2/53/83/84 as metadata. Do not apply the separate diagnostic path’s mean-centering to the main transfer. Emit a sample array plus the **encoded** sample rate; resample to 16 kHz only as a later app-level choice.

### 6. Acknowledge or delete safely

The current evidence supports operation completion through `TelestoResponse.error/info/length` and local CoreBluetooth send callbacks, but it does **not** identify a collection acknowledgement or deletion command. `eraseApplicationData` at `0x40000000` is registration-state erasure and must never be repurposed as recording deletion. Until a genuine delete command, response semantics, retry/idempotency behavior, and range-update effect are captured or recovered, an independent client should be strictly read-only.

### Implementation readiness

| Capability | Readiness |
|---|---|
| BLE discovery and characteristic setup | **Partially understood**; UUIDs and HSL calls are known, full advertisement/auth behavior needs live validation. |
| Registration application-data record | **Understood on host**; clear 141-byte record, HSL length prefix/program address, no host secret. |
| Collection enumeration | **Substantially understood**; range request/layout and index order are known. |
| Collection download/reassembly | **Substantially understood**; request/response, characteristics, length completion, and byte identity are known. |
| Collection parser | **Understood for reached envelope and tags 2/53/80–84**. |
| Audio decode | **Implementable** for tag 80 and tag 81; actual tag/rate require a sample. |
| PCM output | **Understood**; one signed 16-bit stream plus encoded rate, multipart concatenation, optional later resampling. |
| BLE security/bonding | **Unknown at runtime**. |
| Ring-at-rest format/encryption | **Unknown without firmware**. |
| Safe acknowledgement/deletion | **Unknown; keep the client read-only**. |

The practical implementation boundary is therefore crisp: build discovery, Telesto read/reassembly, PPCommon parsing, and both audio decoders now; validate pairing, actual tag/rate, and live chunking with a real ring; and do not enable deletion until its genuine firmware-backed protocol is independently established.
