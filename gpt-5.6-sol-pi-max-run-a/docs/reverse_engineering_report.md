# Pebble Index 01 recording format and Haversine protocol

## Scope and confidence labels

This report analyzes Haversine version `03202f5` for iOS ARM64 and iOS Simulator ARM64. It also uses two directly related artifacts exposed by those packages:

1. the bundled native cinterop archives `libHaversineSatelliteLibrary.a` and `libPPCommon_static.a`; and
2. Core Ring firmware 3.60 from the mutable firmware URL embedded in Haversine. Firmware 3.60 was published on 2026-04-02, immediately before this Haversine artifact on 2026-04-06.

Labels used below:

- **Known** — directly established by IR, metadata, DWARF, disassembly, or matching ring encoder code.
- **Strong inference** — supported by multiple independent findings but not directly observable at every hardware boundary.
- **Unknown** — the available artifacts cannot settle it.

## 1. Executive answer

The Index 01 does **not** send raw PCM, ADPCM, Speex, or Opus in its normal recording path. Current matching ring firmware takes one mono stream of signed 16-bit sample words at **8,000 samples/second**, quantizes away four least-significant bits with error feedback, then applies a custom codec named `DDRiceCompression`: a second-order/delta-of-delta predictor followed by a thresholded unary/Rice-family bit code. Firmware 3.60 and later use channel configuration `0x84`: unary escape threshold 8 and right shift 4. The effective audio precision in the compressed representation is therefore 12 bits, reconstructed into PCM16-valued words whose low four bits are zero.

The ring stores that compressed bitstream inside typed **collection records**. A recording is usually multipart: each collection contains a variable-length compressed bitstream of roughly up to 4 KiB, plus metadata identifying the original collection start and whether this is the final part. Haversine reads each stored collection through the Telesto virtual-memory protocol. Telesto streams the object over separate control and data GATT characteristics; Haversine buffers a complete collection before handing it to Kotlin.

`libPPCommon` validates the collection and record lengths, decodes each `0x51` compressed-audio record back to 16-bit sample words, and returns a native `PPResultAudioTimeline_t`. Kotlin copies those words into `ShortArray`, concatenates decoded multipart collections, checks duplicate/missing collection indexes and sample-rate consistency, and constructs `TransferStatus.TransferComplete(samples, sampleRate=8000, ...)`. Haversine does **not** resample at this boundary. The Pebble app subsequently removes DC bias and resamples 8 kHz PCM16 to 16 kHz.

There is no recording-path application-layer encryption and no registration-derived recording key. Pairing creates the normal OS/BLE bond. For firmware of this artifact's era, the app may additionally program a 141-byte application-data object containing only a version, an unkeyed fingerprint, a Unix timestamp, and the user's textual ID. It contains no key material. Recording decoding takes only collection bytes and in-band codec parameters; it never requests a key.

The matching firmware writes the plaintext collection header and DD-Rice bytes directly to its collection storage path. Thus there is **no firmware/application-level recording encryption at rest using the app, user ID, or bond secret**. A hypothetical transparent hardware/ROM flash-encryption layer cannot be disproved absolutely from these files, but no such layer or key flow appears and it is not involved in Haversine decoding.

## 2. End-to-end data path

```text
Index microphone
  -> one stream of 8,000 signed 16-bit sample words/second
  -> quantization with error feedback, dropping 4 LSBs (firmware config 0x84)
  -> second difference: dd[n] = (q[n]-q[n-1]) - (q[n-1]-q[n-2])
  -> custom DD-Rice MSB-first bitstream
  -> COMPRESSED_16BIT_AUDIO record (type 0x51)
  -> ~4 KiB collection object with multipart/button metadata
  -> ring collection storage
  -> Telesto READ_MEMORY at 0x40020000 | collectionIndex
  -> Telesto data notifications in transport-sized chunks
  -> HaversineTransferCollectionsOperation buffers one complete collection
  -> Kotlin ByteArray callback
  -> PPCollection_createFromBinaryData / GSParseRecordsInRawData
  -> PPCollection_createAudioTimeline
  -> DDRiceDecompressionChannel_decodeDiff + nextWord
  -> native uint16_t sample array
  -> Kotlin ShortArray
  -> multipart concatenation and TransferComplete(sampleRate=8000)
  -> Pebble app DC-bias removal
  -> app resampling to 16,000 Hz
  -> raw mono PCM16LE storage/processing
```

### Boundary distinctions

| Boundary | Representation |
|---|---|
| Ring encoder input | One stream of 16-bit sample words, 8 kHz |
| Ring collection storage | Typed collection records; normal audio record is compressed type `0x51` |
| Telesto/Haversine application payload | The stored collection object, incrementally transported as data bytes |
| PPCommon decoder output | Native 16-bit words plus in-band sample rate and multipart metadata |
| `TransferComplete` | Kotlin `ShortArray`, mono PCM16-valued samples at 8 kHz |
| Pebble app output | Resampled 16 kHz mono PCM16LE |

The GATT notification size is not an audio-frame size. BLE/MTU chunking, Telesto object boundaries, collection boundaries, and codec bitstream boundaries are four different layers.

## 3. Codec analysis

### Identification

The codec identity is directly supported by both sides of the path:

- `libPPCommon_static.a` contains `DDRiceCompression.o`.
- `PPCollection_createAudioTimeline` actually calls:
  - `DDRiceDecompressionDecoder_init`
  - `DDRiceDecompressionChannel_init`
  - `DDRiceDecompressionChannel_decodeDiff`
  - `DDRiceDecompressionChannel_nextWord`
- Core Ring firmware 3.60 contains the matching encoder at `0x07fc5b7c` and writes its result as record type `0x51` at `0x07fc5a74`.

This rules out an unused/legacy dependency-name explanation.

### Parameters used by the ring

The one-byte channel configuration packs two nibbles:

```text
config = (unaryEscapeThreshold << 4) | droppedLsbCount
```

For firmware 3.60 through 3.75:

```text
config = 0x84
threshold H = 8
shift S = 4
residual width W = 16 - S = 12 bits
modulus M = 2^W = 4096
```

The encoder first quantizes a 16-bit sample to a 12-bit circular value. It adds half an LSB and carries quantization error forward before shifting, rather than simply truncating every word independently. It then computes first and second differences.

### Bit coding

Bits are read and written **most-significant-bit first** within each byte. For a modulo residual `r` in `[0, M)`:

```text
1                              residual 0
0 repeated m times, 1, sign    magnitude m, for 1 <= m < H
0 repeated H times, raw[W]     escape followed by raw modulo residual
```

For the short form:

- `sign=0` means `+m`;
- `sign=1` means `-m`, represented as `M-m`.

Examples for `H=8`:

```text
1           ->  0
010         -> +1
011         -> -1
0010        -> +2
0011        -> -2
00000000 + 12 raw bits -> escaped residual
```

Despite the internal name, this is not a standard standalone FLAC/Rice frame. It is a custom double-delta code with a unary small-value form and fixed-width escape.

### Reconstruction

PPCommon initializes one channel with sample and first-difference state equal to zero. In pseudocode:

```text
S = config & 0x0f
H = config >> 4
W = 16 - S
M = 1 << W

firstDelta = 0       // uint16 state
sample = 0           // uint16 state

while compressed bits remain:
    residual = decodeResidual(H, W, M)
    firstDelta = (firstDelta + residual) mod 65536
    sample = (sample + firstDelta) mod 65536
    outputWord = (sample << S) mod 65536
    emit int16(outputWord)
```

Because `S=4`, output words are multiples of 16. Haversine exposes those bit patterns as signed Kotlin `Short` values.

A runnable recovered parser/decoder is in [`scripts/ddrice_decoder.py`](../scripts/ddrice_decoder.py). Its residual coder was cross-checked with synthetic positive, negative, zero, and escaped residuals.

### Sample width and channels

- **Input word width:** 16 bits.
- **Effective compressed precision in current firmware:** 12 bits after the four-bit quantization shift.
- **Decoder output width:** signed 16-bit values.
- **Channels:** one. There is one channel header, one predictor state, one decoded sample array, and no channel-count field.
- **Sample rate:** 8,000 Hz, explicitly written little-endian as `40 1f 00 00` by ring firmware 3.60.
- **Fixed codec frame size:** none. A compressed record is a variable-length bitstream; sample count is recovered by decoding until `compressedBitCount` is exhausted.

### Alternate uncompressed support

PPCommon also accepts record type `0x50`:

```text
u8   type = 0x50
u32  payloadSizeLE            // 4 + 2*sampleCount
u32  sampleRateHzLE
s16  samplesLE[sampleCount]
```

If both uncompressed and compressed records are present, `PPCollection_createAudioTimeline` checks the uncompressed record first. This is decoder capability, not the normal matching-firmware write path: the ring encoder recovered from firmware emits `0x51`.

## 4. Frame and protocol structure

### 4.1 GATT roles

| Role | UUID | Direction/use |
|---|---|---|
| Haversine service | `607B5C9B-3700-4E94-F44A-2DF900BCB0C3` | Discovery |
| Telesto data | `DAAD3D52-237C-90A7-B54B-8854A134D801` | Bulk request data and response data; notification subscription |
| Telesto control | `C0EF558A-2058-FABF-A140-8D5ACDE50B39` | Requests and 12-byte responses; notification subscription |
| System input | `1D1F4039-23F5-33B2-C24E-704351F20585` | System-input commands/disconnect signaling |

The visible iOS bonding write of `00` with response goes to the **Telesto data** characteristic. Its purpose is to make CoreBluetooth satisfy the characteristic's BLE security requirement and create a normal bond; it is not a Haversine key exchange.

### 4.2 Telesto request

`TelestoRequest` is packed, 13 bytes, little-endian:

| Offset | Size | Meaning |
|---:|---:|---|
| 0 | 1 | operation type |
| 1 | 4 | virtual address |
| 5 | 4 | offset |
| 9 | 4 | requested length |

Operation types recovered from DWARF:

| Value | Operation |
|---:|---|
| 0 | no operation |
| 1 | erase memory |
| 2 | program memory |
| 3 | read memory |
| 4 | cancel operation |
| 5 | erase and program memory |

For a read, request data is empty. Program/erase-and-program operations send the request on control and the requested bytes on data.

### 4.3 Telesto response

`TelestoResponse` is packed, 12 bytes:

| Offset | Size | Meaning |
|---:|---:|---|
| 0 | 4 | error code |
| 4 | 4 | info |
| 8 | 4 | response data length |

`TelestoController_receiveCtrlBytes` accumulates exactly 12 bytes. For a read, completion waits until at least `response.length` data bytes have arrived. Excess data is logged and ignored. The `info` field is present but is not used by this client implementation in the recording path.

### 4.4 Collection enumeration and reads

Relevant virtual addresses:

| Address | Meaning |
|---:|---|
| `0x40020000 \| uint16(collectionIndex)` | stored collection object |
| `0x40030005` | `TelestoStoredCollectionIndexes` |
| `0x4003000e` | current advertising state |
| `0x40000000` | application-data store |

Enumeration is a type-3 read of `0x40030005`, length 4. Its result is:

```text
u16 rangeStartLE
u16 rangeEndLE
```

The transfer implementation treats the range as start-inclusive/end-exclusive and handles the 16-bit index domain. Each collection is then read with:

```text
type    = 3
address = 0x40020000 | index
offset  = 0
length  = 0                 // virtual object supplies its actual length
```

The native operation has a defensive 655,360-byte collection buffer, but current ring audio parts are much smaller.

### 4.5 Current collection envelope

Current ring collections begin with a four-byte total length:

| Offset | Size | Meaning |
|---:|---:|---|
| 0 | 4 | total collection byte size, little-endian, including this prefix |
| 4 | variable | typed records |

`GSParseRecordsInRawData` validates the total before walking records.

Most records use:

```text
u8  type
u16 payloadSizeLE
u8  payload[payloadSize]
```

Audio records `0x50` and `0x51` instead use a 32-bit payload size.

The ring firmware 3.60 part writer constructs this exact 45-byte pre-bitstream header:

| Offset | Size | Meaning |
|---:|---:|---|
| 0 | 4 | total collection size LE; finalized later |
| 4 | 1 | type `0x35` (`SWING_TIME_CORRECTION`) |
| 5 | 2 | payload size `4` |
| 7 | 4 | correction value, commonly `0xffffffff` |
| 11 | 1 | type `0x52` (`COLLECTION_MULTI_PART_INFO`) |
| 12 | 2 | payload size `6` |
| 14 | 4 | recording's collection start index/count LE |
| 18 | 1 | `isMultiPart` |
| 19 | 1 | `isFinalPart` |
| 20 | 1 | type `0x53` (`BUTTON_PRESS_SEQUENCE`) |
| 21 | 2 | payload size `8` |
| 23 | 4 | button sequence bit mask LE |
| 27 | 4 | button event count LE |
| 31 | 1 | type `0x51` (`COMPRESSED_16BIT_AUDIO`) |
| 32 | 4 | audio payload size LE = `9 + compressedBytes` |
| 36 | 1 | channel config, `0x84` |
| 37 | 4 | compressed bit count LE |
| 41 | 4 | sample rate LE, `8000` |
| 45 | variable | MSB-first DD-Rice bytes |

Button sequence bit `i` is rendered as `long` when set and `short` when clear; `count` says how many low-order events are valid. It is metadata, not a packet sequence number.

The parser also knows optional type `0x54`, `LIFETIME_COLLECTION_COUNT`, whose standard record payload is a 32-bit count.

### 4.6 Part size and incremental transfer

Firmware rolls the compressed part when the encoder bit counter reaches **32,144 bits** (`0x7d90`), approximately 4,018 compressed bytes. A long recording therefore spans sequential collection indexes. The exact number of audio samples per part varies with compressibility.

Transport progression is:

```text
one collection object
  -> many GATT notification chunks
  -> one native collection-complete callback
  -> one PPCommon decode
  -> one Kotlin multipart append
```

Only an `isFinalPart` collection causes final recording emission.

## 5. Integrity and reliability

### Present mechanisms

| Layer | Mechanism |
|---|---|
| Telesto command | 12-byte response with explicit error and expected data length |
| Collection | total-size prefix and per-record payload lengths |
| Compressed audio | explicit `compressedBitCount`, checked against payload capacity |
| Stored-object ordering | 16-bit collection indexes and stored start/end range |
| Multipart recording | `collectionStartIndex`, `isMultiPart`, `isFinalPart` |
| Kotlin assembly | duplicate-index rejection, equal-sample-rate requirement, final contiguity check |
| Resume behavior | persistent last-successful collection index; a later connection can continue |
| BLE itself | normal BLE link CRC, acknowledgement/retransmission, and (after bonding) link encryption |

### Not found

There is no recording-path:

- CRC field at the collection or audio level;
- additive checksum;
- cryptographic hash or MAC;
- per-chunk application sequence number;
- forward error correction;
- application-layer retransmission window;
- audio-frame acknowledgement;
- authentication tag.

The Telesto control response is a command response, not a per-audio-frame ACK. GATT/BLE handles lower-level delivery. On an operation failure, the transfer delegate reports failure; a later scan/connection may resume from the stored last-successful index rather than retransmitting selected chunks in-place.

No normal post-download deletion occurs in the analyzed transfer path. The client advances its own last-successful index. Collection erasure exists as a separate administrative operation (for example, pairing code can wipe factory recordings), but it is not an acknowledgement for every downloaded recording.

One implementation caveat: Kotlin stores `lastSuccessfulCollectionIndex` as soon as a native collection-complete event arrives, before all PPCollection decoding in `handleDidFinish` has succeeded. Higher app layers separately report irrecoverable parse/decode failures.

## 6. Cryptography analysis

### Status table

| Question | Answer | Evidence |
|---|---|---|
| BLE link encryption | **Yes, via normal OS BLE bonding** | iOS writes `00` with response to the Telesto data characteristic to trigger CoreBluetooth security; Android calls `createBond()` |
| Haversine application-layer encryption of recordings | **No** | Telesto bytes flow directly to `PPCollection_createFromBinaryData`; no decrypt/key parameter or crypto call exists |
| Registration-derived recording encryption | **No** | registration object has only version/fingerprint/timestamp/user ID; decoder never references it |
| Firmware-level software encryption at rest | **No evidence; direct plaintext storage path recovered** | ring encoder writes record header and DD-Rice output directly into collection storage |
| Hypothetical transparent hardware/ROM flash encryption | **Unknown, but unrelated to Haversine and unsupported by evidence** | opaque hardware internals cannot be excluded absolutely |

### Application-path audit

Exact-term searches and undefined-import audits across the Kotlin IR, all iOS native objects, PPCommon, and firmware found no recording-path implementation/import for:

- AES, CCM, GCM, CBC, CTR, XTS;
- ChaCha20, Poly1305, Salsa20;
- HKDF, HMAC, SHA-1/SHA-2;
- Curve25519/X25519/P-256/ECDH;
- key derivation, nonces, IVs, or authentication tags;
- Keychain/Security-framework key storage.

Known AES S-box, SHA constant-table, ChaCha, and Poly1305 signatures were also absent. More importantly than a string search, the fully traced decoder call takes only in-band collection bytes.

The open-source app now contains optional AES-CBC/HMAC encryption for **cloud uploads after recordings have become app audio**. That separate app feature is not present in Haversine's ring-transfer path and must not be mistaken for ring or protocol encryption.

### At-rest evidence

Firmware function `0x07fc5b7c` produces the DD-Rice bytes. Function `0x07fc5998` flushes that output buffer through the storage programming path, while `0x07fc5a74` rewrites the plaintext typed record header. No key is passed and no encryption transform is called between compression and storage. Telesto later exposes the same typed object that PPCommon parses.

That is sufficient to reject the proposed app/ring-shared-secret at-rest scheme. Only an invisible, ring-internal transparent storage transform could remain, and it would be decrypted before Telesto without Haversine involvement.

## 7. Key-management and registration analysis

### Registration object

`PPRingApplicationData_t` in memory is:

```text
u32 fingerprint
u32 timestamp
char userId[129]
padding to 140 bytes
```

Serialized version 1 is exactly 141 bytes:

| Offset | Size | Meaning |
|---:|---:|---|
| 0 | 4 | serialization version, `1` |
| 4 | 4 | non-cryptographic fingerprint |
| 8 | 4 | Unix timestamp |
| 12 | 129 | NUL-terminated/padded user ID |

The fingerprint is an unkeyed integer mixer over 33 padded 32-bit words of the user ID. `PPRingApplicationData_fingerprintMatchesUserId` compares only the low 16 bits. Special marker values include low-16 `0xffff` for no user and `0xDEADDEAD` for failsafe. This is identity/cache matching, not authentication or key derivation.

For firmware around 3.60, `programSatelliteWithUserID` serializes that object and uses Telesto erase-and-program on the application-data store. Later mobile-app logic skips this step for firmware 3.62 and newer.

### Answers to the explicit hypothesis questions

1. **Is an application-level secret generated?** No.
2. **Is a secret received from the ring?** No.
3. **Is a public/private key exchange performed?** No.
4. **Is a persistent application key stored by Haversine?** No.
5. **Where is per-ring state stored?** The native iOS cache uses `NSUserDefaults`, with prefix `HaversineSatelliteState_`; app code separately stores the paired ring ID and last collection index in preferences. The cached state includes ordinary application data and transfer position, not a key.
6. **How is state indexed?** By CoreBluetooth/`Foundation.UUID` satellite ID.
7. **Does recording decoding reference it?** No. Decoding accepts collection bytes and in-band codec fields only.
8. **Does removing pairing information invalidate old recording decoding?** No cryptographically. Already downloaded collection bytes remain independently decodable. Unpair/reset can prevent future BLE access or erase data as a policy action.
9. **Is Bluetooth bonding the only persistent cryptographic relationship?** Yes, in the analyzed system.

Haversine's permission delegate mostly compares the discovered peripheral UUID to the configured paired UUID. Advertisement fingerprints are used for failsafe/old-firmware handling, not as secrets.

## 8. Relevant symbols and call chain

### Kotlin chain to `TransferComplete`

From `analysis/haversine_main_ir_dump.txt`:

```text
IOSHaversineTransferDelegate.collectionTransferDidFinishWith(...)
  -> ByteString/NSData to ByteArray
  -> HaversineTransferDelegate.collectionTransferDidFinish(...)
  -> TransferEvent.DidFinish
  -> HaversineTransferDelegate.handleDidFinish(...)
  -> PPCollection(index, data)
  -> PPCollectionSimple_createAudioTimeline(...)
  -> PPAudioTimeline(PPResultAudioTimeline_t)
  -> processMultiPartAudio(...) or processSinglePartAudio(...)
  -> MultipartCollection.addPart(...)
  -> MultipartCollection.flushBuffer()
  -> HaversineTransferDelegate.emitCompleteTransfer(...)
  -> TransferStatus.TransferComplete(samples, sampleRate, ...)
```

`MultipartCollection.addPart` writes each already-decoded `Short` with `writeShortLe`; `flushBuffer` reads it back with `readShortLe`. This is concatenation/temporary buffering, not another codec transform.

### Native PPCommon

Device ARM64 object-relative symbols:

| Object/symbol | Offset |
|---|---:|
| `PPCollection.o: PPCollection_createAudioTimeline` | `0x3b4` |
| `DDRiceCompression.o: DDRiceDecompressionDecoder_readBit` | `0x3b8` |
| `DDRiceCompression.o: DDRiceDecompressionChannel_decodeDiff` | `0x47c` |
| `DDRiceCompression.o: DDRiceDecompressionChannel_nextWord` | `0x608` |
| `DDRiceCompression.o: DDRiceCompressionChannel_encodeWord` | `0x168` |
| `PPRingApplicationData.o: PPRingApplicationData_init` | `0x1bc` |
| `PPRingApplicationData.o: PPRingApplicationData_serialize` | `0x394` |

`PPCollection_createAudioTimeline` allocates an initial 100,000-word output array, grows it as needed, and loops `decodeDiff -> nextWord` until the bit reader returns end-of-data.

### Native transfer/Telesto

| Object/symbol | Role |
|---|---|
| `HaversineTransferCollectionsOperation-...o` | reads index range, collections, and advertising state |
| `_TransferOperation_startNextChild` | issues Telesto reads |
| `_TransferOperation_handleReceivedDataFromChild` | appends transport chunks into phase-specific buffers |
| `_TransferOperation_handleCompletionFromChild` | emits collection callbacks and advances index |
| `TelestoController_receiveCtrlBytes` | assembles 12-byte response |
| `TelestoController_receiveDataBytes` | streams bounded response data to operation callback |
| `CBConnectedPeripheralAdaptor` | GATT discovery, subscriptions, writes, notifications |

### Ring firmware

| Firmware 3.60 address | Recovered role |
|---:|---|
| `0x07fc5a74` | write multipart/button/compressed-audio record header; hardcode 8 kHz |
| `0x07fc5b7c` | encode 16-bit samples with the matching DD-Rice algorithm |
| `0x07fc5998` | close/flush compressed part to collection storage |
| `0x07fc69a8` | append MSB-first bits |
| `0x07fc728d` | channel configuration byte `0x84` |

## 9. Evidence inventory

Key durable artifacts in this investigation:

- Primary manifests: `artifacts/extracted/{iosarm64,iossimulatorarm64}/default/manifest`
- Full Kotlin IR dump: `analysis/haversine_main_ir_dump.txt`
- Cinterop declarations: `analysis/ppcommon_cinterop_metadata_dump.txt` and `analysis/satellite_cinterop_metadata_dump.txt`
- Device native objects: `analysis/archive-members/iosarm64/{ppcommon,satellite}/`
- Simulator x86_64 objects: `analysis/archive-members/iossimulatorarm64/{ppcommon,satellite}/x86_64/`
- Decoder disassembly: `analysis/ddrice_x86_otool.txt`
- Collection decoder disassembly: `analysis/ppcollection_x86_otool.txt`
- Collection parser disassembly: `analysis/ppparsing_x86_otool.txt`
- Registration serialization: `analysis/ppring_application_data_x86_otool.txt`
- Telesto controller: `analysis/telesto_controller_x86_otool.txt`
- Transfer operation: `analysis/transfer_collections_c_x86_otool.txt`
- Native DWARF: `analysis/dwarf/transfer_collections_c_debug_info.txt`
- Firmware image/history: `artifacts/firmware/`
- Firmware Ghidra output: `analysis/firmware_v3.60_decompiled.c`
- Reference decoder: `scripts/ddrice_decoder.py`
- Ongoing chronological record: `INVESTIGATION_LOG.md`

The device and simulator primary IR implementation is byte-identical. Native archives have the same object/source organization and declarations; the simulator archive is larger because it is universal x86_64+arm64. Important decoder and transfer findings were checked in device ARM64 and simulator x86_64 forms, with the encoder independently verified in ring firmware.

## 10. Remaining unknowns

1. **Microphone front-end details.** The firmware proves one 16-bit word stream at 8 kHz enters the encoder, but does not fully identify microphone ADC/PDM hardware precision or analog gain.
2. **Transparent hardware storage encryption.** No software/application storage encryption exists in the recovered path. Only an opaque transparent hardware/ROM mechanism remains theoretically untestable without hardware documentation or flash extraction.
3. **Exact BLE security parameters.** Bonding is clear; IO capability, negotiated key size, Secure Connections mode, and characteristic permission bits require a GATT/security capture or firmware symbols.
4. **All legacy collection envelope variants.** `GSParseRecordsInRawData` contains compatibility branches for older three-byte length headers. The current four-byte little-endian envelope is understood.
5. **Malformed-stream policy.** PPCommon uses one generic end status both at a clean bit boundary and if a code runs out of bits. A capture corpus would help match every corrupt-input edge case.
6. **Safe bulk erasure semantics.** Erasure is separate from normal download. Implementing it safely needs the exact later `eraseCollections` operation or a captured command; it should not be guessed.
7. **Physical transfer validation.** The codec is matched encoder-to-decoder statically, but a real collection capture would validate a standalone implementation against audible PCM and expose actual BLE notification pacing.

Most useful additional artifacts would be a GATT capture of one recording, a raw transferred collection, ring firmware symbols/source, and a before/after external-flash image.

## 11. Independent-client implications

A minimal independent client now has enough information to implement the core download and decode path, but not every production safety behavior.

### Understood

1. **Discover**
   - Scan for service `607B5C9B-3700-4E94-F44A-2DF900BCB0C3`.
   - Manufacturer data is accepted in 6-byte form or 8-byte form with a two-byte manufacturer prefix.
   - Payload: `u32 fingerprintLE`, `u8 truncatedCollectionCount`, `u8 flags`.
   - Flags: bit 7 moving, bit 6 needs servicing, bit 5 in collection state, bit 4 debug info, bit 3 dark.

2. **Bond**
   - Connect, discover the service and Telesto data characteristic.
   - Write `00` with response to `DAAD...`; let CoreBluetooth perform normal bonding.
   - No application secret exchange is required.

3. **Set up transport**
   - Discover data `DAAD...`, control `C0EF...`, and system-input `1D1F...`.
   - Subscribe to data and control notifications.
   - Serialize packed 13-byte Telesto requests and collect packed 12-byte responses.

4. **Enumerate**
   - Read four bytes at `0x40030005` as `rangeStart`, `rangeEnd`.
   - Maintain a per-ring last-successful 16-bit index and account for rollover.

5. **Download**
   - For each selected index, read `0x40020000 | index`, offset 0, length 0.
   - Use the response length to bound the data stream.
   - Buffer a complete collection before parsing it.

6. **Decode**
   - Validate the collection total length and record sizes.
   - Parse `0x52`, `0x53`, `0x54`, and audio `0x50`/`0x51` records.
   - Use the provided DD-Rice pseudocode/reference implementation.
   - Concatenate parts with the same start index/sample rate until `isFinalPart`.

7. **Acknowledge progress**
   - Persist the last successfully received and decoded collection index locally. There is no per-recording delete/ACK packet in this path.

### Firmware-era compatibility

For firmware around 3.60, registration can additionally require programming the 141-byte user application data to `0x40000000` using erase-and-program operation type 5. This is an identity record, not a secret. Current app behavior indicates firmware 3.62+ no longer needs that step.

### Still required for a robust product

- faithfully port Telesto timeout/cancel/error-state behavior;
- test 16-bit range rollover on a real ring;
- reproduce reconnect/backoff and wake-state timing;
- verify CoreBluetooth write pacing and notification subscription behavior on macOS/iOS;
- decide how to handle a collection received successfully but failing semantic decode;
- capture or reverse the separate erase-all command before offering deletion;
- never infer codec frames from ATT packet sizes;
- retain raw failed collection bytes for diagnostics rather than deleting anything.

The safest first independent implementation is therefore **read-only**: bond, enumerate, download, decode, and persist progress, while leaving collections untouched until erase semantics are verified on hardware.
