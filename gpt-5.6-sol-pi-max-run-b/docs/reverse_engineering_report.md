# Pebble Index / Haversine recording protocol report

Investigation target: Haversine revision `03202f5`
Artifacts: iOS ARM64 and iOS Simulator ARM64 Kotlin/Native klibs
Status labels: **Known** = directly demonstrated; **strong inference** = multiple consistent binary/firmware facts; **unknown** = not established by the available artifacts.

## 1. Executive answer

The Index does **not** transmit Speex, Opus, ADPCM, or ordinary raw PCM in its normal recording path. It stores and transfers a typed collection object containing mono audio encoded by a custom codec whose native symbols call it **`DDRiceCompression`**. The codec first quantizes a signed 16-bit PCM domain, calculates a second difference (delta of delta), and encodes that modular difference with a small-value bounded-unary code plus a full-width escape. Production ring firmware 3.60 uses codec parameter `0x84`: unary limit 8 and a four-bit quantization shift, so decoded PCM samples are multiples of 16 (effectively 12-bit precision in a PCM16 container).

For the Index firmware contemporaneous with revision `03202f5`, the recording sample rate is **8,000 Hz**. It is explicitly stored as a little-endian `uint32` in every audio record. Haversine does not assume it: it reads the field and returns it with `TransferComplete`. Firmware 3.60 constructs the field as bytes `40 1f 00 00`. Haversine decodes each stored collection part to a Kotlin `ShortArray`; for multipart recordings it concatenates decoded parts and emits signed mono PCM16 samples plus `sampleRate=8000`. The Pebble app subsequently removes bias/resamples to 16 kHz. Later firmware can write a different source rate, so clients must use the field.

Recordings are transferred incrementally at the GATT level but logically as **complete stored collection objects**. A Telesto read requests collection virtual address `0x40020000 | index` with length zero (whole object). Data notifications may have arbitrary BLE/MTU-sized boundaries. Haversine waits for the 12-byte Telesto response and its declared data length, then gives Kotlin one complete object. Long recordings span a contiguous sequence of roughly 4 KiB collection objects; there is no fixed audio frame size inside the compressed bitstream.

There is **no Haversine/application-layer recording encryption** and no registration-derived recording key. The decode path has no key, nonce, IV, tag, cipher, or hash input. Registration data is a version, a noncryptographic 32-bit fingerprint, a timestamp, and a user-ID string—not secret key material. Haversine persists ordinary cache/state in `NSUserDefaults`, not Keychain. BLE bonding/link encryption is the cryptographic relationship, but it is below Haversine and does not change the plaintext collection/codec format.

For physical storage at rest, the strongest evidence is that contemporaneous ring firmware builds the plaintext collection header and DDRice bitstream and programs them directly as the collection object later exposed by Telesto. No application secret, crypto transform, nonce, or authentication tag occurs in that path. Thus **application-secret storage encryption is no**. A completely transparent, device-internal flash-controller transform cannot be ruled out from client binaries alone, but nothing in the recovered ring firmware suggests one.

## 2. End-to-end data path

```text
ring microphone
  -> mono signed 16-bit sample domain at 8,000 Hz
  -> error-feedback quantization (firmware 3.60 shift = 4; effective 12-bit)
  -> second difference / delta-of-delta
  -> DDRice bounded-unary + raw-escape bit encoding (MSB-first)
  -> type 0x51 compressed-audio record
  -> typed, ~4 KiB stored collection object (possibly one of many multipart parts)
  -> Telesto READ_MEMORY of 0x40020000 | uint16_collection_index
  -> arbitrary GATT notification chunks on Telesto data characteristic
  -> Telesto controller accumulates exactly response.length bytes
  -> collectionTransferDidFinish(complete ByteArray, index)
  -> PPCollection_createFromBinaryData / GSParseRecordsInRawData
  -> PPCollection_createAudioTimeline
  -> DDRiceDecompressionChannel_decodeDiff + nextWord
  -> ShortArray mono signed PCM16 at 8,000 Hz
  -> MultipartCollection concatenation and contiguity checks
  -> TransferStatus.TransferComplete(samples, sampleRate=8000, ...)
  -> Pebble app bias removal and resampling to 16,000 Hz
```

### Transfer granularity

- **GATT granularity:** arbitrary CoreBluetooth notification/write chunks; no audio meaning should be assigned to an ATT payload boundary.
- **Telesto granularity:** one request/response operation and a response-declared number of data bytes.
- **Collection granularity:** one complete stored object per 16-bit collection index.
- **Recording granularity:** one collection for short audio, a contiguous set of collections for multipart audio.
- **Codec granularity:** one continuous bitstream per type-`0x51` record; predictor state resets to zero for each collection part.

Firmware 3.60 uses a 4 KiB collection backing area and a compressed-data threshold of `0x0f23` (3,875) bytes, reserving space for the 45-byte initial header and appended metadata. Sample count per part is variable because compression is variable-rate.

## 3. Codec analysis

### Identification

**Known:** the codec implementation is in archive member `libPPCommon_static.a(DDRiceCompression.o)`. Relevant native symbols include:

- `DDRiceCompressionChannel_encodeWord`
- `DDRiceDecompressionChannel_decodeDiff`
- `DDRiceDecompressionChannel_nextWord`
- `DDRiceCompressionEncoder_compressedBitCount`
- `DDRiceDecompressionDecoder_readBit/readBits`

No Speex, Opus, CELT, SILK, IMA/ADPCM, or other codec function is imported. There is no adaptive ADPCM step table or index table. The implementation is a custom predictive bit code.

### Parameters

One byte precedes the bitstream:

```text
high nibble = bounded-unary magnitude/escape limit
low nibble  = quantization/output left shift
```

Firmware 3.60 stores `0x84`, hence:

```text
unaryLimit = 8
shift      = 4
modulus    = 2^(16 - shift) = 4096
```

### Decoder

Bits are read most-significant-bit first. Let `D1` be the previous first difference and `Q` the previous quantized sample; both begin at zero for every collection.

```text
while bits remain:
    marker = readBit()

    if marker == 1:
        dd = 0
    else:
        magnitude = 1
        while magnitude < unaryLimit:
            continuation = readBit()
            if continuation == 1:
                sign = readBit()       # 0 positive, 1 negative
                dd = magnitude if sign == 0 else modulus - magnitude
                break
            magnitude += 1
        else:
            # unaryLimit zero bits select the escape form
            dd = readBits(16 - shift)

    D1 = (D1 + dd) mod 2^16
    Q  = (Q  + D1) mod 2^16
    sample_u16 = (Q << shift) mod 2^16
    output reinterpret sample_u16 as signed int16
```

Small nonzero magnitude `m` therefore has bits:

```text
0, (m - 1 zero bits), 1, sign
```

Zero is one bit (`1`). After `unaryLimit` zero bits, the stream contains the complete unsigned modular second difference in `16-shift` bits.

The encoder performs error-feedback quantization before calculating the second difference. With shift four, a source value need not merely truncate: for example, the recovered encoder maps `1000` to reconstructed `1008` because it carries quantization residual forward.

A directly executed round-trip test was made by changing only the simulator ARM64 object's Mach-O platform declaration from iOS Simulator to macOS and linking it into a harness:

```text
parameters:       0x84
input sample count: 16
compressed bits:  142
compressed bytes: aa200ff8e1800084000dc03d0c022f001f10
native output:     0,16,32,64,128,64,0,-64,-128,-256,-128,0,
                   1008,-1008,32752,-32752
```

`scripts/ddrice_decoder.py` reproduces this vector. `scripts/index_collection_decoder.py` implements current/legacy collection parsing and PCM extraction. A second harness ran the recovered native `PPCollection_createFromBinaryData` and `PPCollection_createAudioTimeline` against a synthetic current-format collection; it returned start index 42, sample rate 8000, 16 samples, multipart/final flags, and exactly the same PCM.

### Lossiness and terminology

- The predictor and entropy code are reversible given the quantized values.
- The production shift of four discards precision, so the complete microphone-to-output process is lossy.
- It is best described as **custom quantized double-delta/Rice-like compression**, not ADPCM and not a speech codec.

## 4. Frame and protocol structures

All multibyte fields below are little-endian unless stated otherwise.

### 4.1 GATT roles

| UUID | Role in Haversine | Firmware 3.60 max value length |
|---|---|---:|
| `607B5C9B-3700-4E94-F44A-2DF900BCB0C3` | Haversine service | — |
| `DAAD3D52-237C-90A7-B54B-8854A134D801` | Telesto data: write program payloads; notify read payloads | 181 |
| `C0EF558A-2058-FABF-A140-8D5ACDE50B39` | Telesto control: write 13-byte requests; notify 12-byte responses | 13 |
| `1D1F4039-23F5-33B2-C24E-704351F20585` | system-input characteristic | 12 |

The firmware 3.60 GATT database grants all three characteristic values write-request, write-command, and notification capabilities; each has a CCC descriptor. The native iOS adaptor subscribes to notifications on both Telesto characteristics. Normal Telesto control/data output uses CoreBluetooth `withoutResponse`; system input uses `withResponse`. The adaptor also consults `maximumWriteValueLength(for:)` and readiness to split outgoing bytes. The 181-byte data maximum is a characteristic/ATT limit, **not an audio frame size**, and these BLE chunk boundaries add no Telesto/audio header.

The visible iOS pairing write of `00` with response targets the Telesto data characteristic and causes CoreBluetooth bonding/security negotiation. It is not an application key exchange.

### 4.2 Manufacturer advertisement payload

`HaversineAdvertisementData_parseManufacturedData` accepts six bytes without a company ID or eight bytes with a two-byte manufacturer ID. After that optional prefix:

| Offset | Size | Meaning |
|---:|---:|---|
| 0 | 4 | cacheable-state fingerprint |
| 4 | 1 | truncated collection count |
| 5 | 1 | flags |

Flags:

| Bit | Meaning |
|---:|---|
| 7 | moving |
| 6 | needs servicing |
| 5 | in collection/recording state |
| 4 | has debug info |
| 3 | dark |

### 4.3 Telesto request

Packed 13-byte request (`TelestoRequest`):

| Offset | Size | Meaning |
|---:|---:|---|
| 0 | 1 | operation type |
| 1 | 4 | virtual address |
| 5 | 4 | offset |
| 9 | 4 | length |

Operation types:

| Value | Operation |
|---:|---|
| 1 | erase memory |
| 2 | program memory |
| 3 | read memory |
| 4 | cancel operation |
| 5 | erase and program memory |

### 4.4 Telesto response

Packed 12-byte response (`TelestoResponse`):

| Offset | Size | Meaning |
|---:|---:|---|
| 0 | 4 | error code |
| 4 | 4 | operation-specific info |
| 8 | 4 | data length |

For a read, data notifications are accumulated until exactly `length` bytes have arrived. Response and data can be fragmented independently.

### 4.5 Recording enumeration and read commands

| Purpose | Request |
|---|---|
| Enumerate stored indexes | read type 3, address `0x40030005`, offset 0, length 4 |
| Read one collection | read type 3, address `0x40020000 \| uint16(index)`, offset 0, length 0 |
| Read collection count | read type 3, address `0x40030000`, offset 0, payload type `uint16` |
| Reset/program collection count | erase+program type 5, address `0x40030000`, offset 0, payload `uint16` |

Enumeration payload (`TelestoStoredCollectionIndexes`):

| Offset | Size | Meaning |
|---:|---:|---|
| 0 | 2 | range start, inclusive |
| 2 | 2 | range end, exclusive |

Indexes wrap modulo 65,536. Start equal to end is empty. The transfer implementation sanity-limits a range to 512 collections.

### 4.6 Collection outer length

Current firmware:

| Offset | Size | Meaning |
|---:|---:|---|
| 0 | 4 | total collection object byte length, including this field |
| 4 | variable | typed records |

The parser also accepts two legacy three-byte prefixes:

1. `uint24_be` length of all following bytes.
2. `ff` followed by `uint16_le` length of all following bytes.

### 4.7 Typed collection records

Ordinary record:

| Offset | Size | Meaning |
|---:|---:|---|
| 0 | 1 | record type |
| 1 | 2 | payload size |
| 3 | variable | payload |

Large audio record types `0x50` and `0x51` replace the two-byte size with a four-byte size.

Production firmware 3.60 initially writes this 45-byte prefix:

| Collection offset | Contents |
|---:|---|
| 0 | `uint32` total length, finalized later |
| 4 | type `0x35`, size 4, swing-time correction (initially `ffffffff`) |
| 11 | type `0x52`, size 6, multipart metadata |
| 20 | type `0x53`, size 8, button sequence |
| 31 | type `0x51` compressed-audio header; bitstream starts at 45 |

At finalization it appends records for Unix time (`0x02`), platform versions (`0x25`), device ID (`0x01`), lifetime collection count (`0x54`), and conditionally application data (`0x27`).

### 4.8 Compressed audio record (`0x51`)

| Record offset | Size | Meaning |
|---:|---:|---|
| 0 | 1 | type `0x51` |
| 1 | 4 | payload size: `9 + compressed byte count` |
| 5 | 1 | DDRice parameter byte |
| 6 | 4 | exact valid bit count |
| 10 | 4 | sample rate Hz |
| 14 | variable | MSB-first DDRice bitstream |

There is no sample-count field. Decode symbols until the exact bit count is exhausted.

### 4.9 Uncompressed audio record (`0x50`)

| Record offset | Size | Meaning |
|---:|---:|---|
| 0 | 1 | type `0x50` |
| 1 | 4 | payload size: `4 + 2 * sampleCount` |
| 5 | 4 | sample rate Hz |
| 9 | variable | signed PCM16LE samples |

Haversine supports this alternate representation, but firmware 3.60 directly constructs `0x51`, establishing the normal ring format as compressed.

### 4.10 Multipart info (`0x52`)

| Payload offset | Size | Meaning |
|---:|---:|---|
| 0 | 4 | first collection index of this recording |
| 4 | 1 | is multipart |
| 5 | 1 | is final part |

Every part repeats the start index. The actual per-part sequence is its Telesto collection index.

### 4.11 Button sequence (`0x53`)

| Payload offset | Size | Meaning |
|---:|---:|---|
| 0 | 4 | gesture bitmask |
| 4 | 4 | gesture count |

Bit `i` set means `long`; clear means `short`. Haversine renders a string such as `"long short long "`. This is user gesture metadata, not a transport sequence number.

## 5. Cryptography analysis

| Layer | Result | Evidence |
|---|---|---|
| BLE link encryption | **Yes/expected after bonding** | Pairing deliberately causes CoreBluetooth bonding; BLE SMP/link crypto remains in the BLE stack and plaintext reaches Haversine. |
| Haversine application-layer recording encryption | **No** | Telesto returns a directly parseable collection; PPCommon immediately parses/decompresses it. No decrypt call, key, nonce, IV, tag, or crypto import exists in the complete path. |
| Ring logical storage-object encryption | **No** | Firmware constructs plaintext TLV headers and DDRice bytes and programs that collection object; the same representation is returned by Telesto. No registration key or crypto transform is present. |
| Completely transparent physical flash/controller encryption | **Unknown but unsupported** | Such a device-internal transform would not alter the protocol and is not evidenced in firmware/client code. |

Strict searches covered AES, CCM, GCM, CTR, CBC, XTS, ChaCha20, Poly1305, Salsa20, HKDF, HMAC, SHA-256, Curve25519, X25519, P-256/ECDH, CommonCrypto, CryptoKit, Keychain/SecItem, nonce/IV/tag terminology, imports, and constants. Swift mangling substrings such as `AESo` and `SHAASQ` are ABI syntax, not AES/SHA calls. BLE ROM/SMP crypto in ring firmware is link security, not recording crypto.

The native framework contains an unrelated default debug uploader with an HTTP API-key property. It is not referenced by collection parsing, DDRice, Telesto transfer, or registration and is not a ring secret. Likewise, any encryption the open Pebble app applies later to its own recording storage/cloud uploads occurs after `TransferComplete` and says nothing about ring storage or Haversine transport.

### Integrity and reliability

Application/protocol mechanisms that do exist:

- Telesto response error code.
- Response-declared total data length.
- Current collection outer total length.
- Per-record payload lengths.
- Exact compressed bit count, checked against available bytes.
- 16-bit collection indexes and an inclusive/exclusive stored range.
- Multipart start index, final flag, sample-rate consistency, and contiguity checks.
- A lifetime collection count.

Mechanisms not found in the recording path:

- CRC/checksum over a collection or audio record.
- Cryptographic hash/MAC/authentication tag.
- Per-packet application sequence number.
- FEC.
- Explicit application retransmission messages.
- Per-collection acknowledgement or delete command.

BLE itself supplies link-layer CRC/retries and, after bonding, link encryption; those are intentionally separate from this conclusion.

On native transfer failure the persisted successful index is not advanced, allowing a later operation to request it again. Once a complete collection callback arrives, Kotlin advances `lastSuccessfulCollectionIndex` **before** parsing it; malformed data emits `IrrecoverableDataDetected` but is deliberately skipped rather than retried forever.

## 6. Key-management analysis

### Registration payload

`PPRingApplicationData` is fixed-size version-1 data:

| Offset | Size | Meaning |
|---:|---:|---|
| 0 | 4 | format version (`1`) |
| 4 | 4 | noncryptographic fingerprint |
| 8 | 4 | Unix timestamp |
| 12 | 129 | user-ID C string storage |

The fingerprint routine XORs outputs of a simple 32-bit integer mixer over the user-ID buffer. Its constants and complete implementation are visible in `PPRingApplicationData.o`; it is not a KDF/MAC and is not secret.

`programSatelliteWithUserID` obtains the caller-provided user ID and current time, serializes this structure, and programs Telesto application-data address `0x40000000`. No secret is generated or returned. No public/private key exchange occurs. Haversine does not silently perform another exchange around the visible one-byte pairing write.

### Persistence

Haversine's iOS native layer uses `NSUserDefaults` key:

```text
HaversineSatelliteState_<CoreBluetooth UUID>
```

The JSON cache contains ordinary state such as satellite name, platform versions, serial number, sensor-config version, application data, advertised fingerprint, and last transfer-end index. There are no key/nonce fields and no Keychain use.

The Kotlin layer also receives persistence by dependency injection:

- `pairedSatelliteIdProvider`: app-stored ring UUID.
- `CollectionIndexStorage`: app-stored last successful collection index.

In the open app these map to preferences such as `ring_paired` and `lastSyncIndex`. Bluetooth bond keys are managed by iOS/CoreBluetooth, not Haversine.

### Registration hypothesis verdict

> App and ring derive a persistent application shared secret, recordings are encrypted with it, and Haversine decrypts them.

**Disproved for revision `03202f5`.**

1. No application secret is generated or received.
2. No app-layer key exchange exists.
3. Persisted Haversine state has no cryptographic key.
4. Recording decoding references no ring identity or state at all.
5. Raw old collection bytes remain decodable with only their codec parameter and bit count.
6. Removing app pairing preferences cannot cryptographically invalidate them. It may prevent reconnect/authorization, and pairing workflows may explicitly erase collections, but that is policy/data deletion rather than key destruction.
7. The only persistent cryptographic relationship evidenced is Bluetooth bonding.

## 7. Relevant symbols and call chain

### TransferComplete chain

```text
IOSHaversineTransferDelegate.collectionTransferDidFinishWith(NSData,...)
  -> NSData -> ByteString -> ByteArray
  -> HaversineTransferDelegate.collectionTransferDidFinish
  -> TransferEvent.DidFinish
  -> HaversineTransferDelegate.processEvents
  -> HaversineTransferDelegate.handleDidFinish
  -> PPCollection(index, data)
  -> PPCollection_createFromBinaryData
  -> GSParseRecordsInRawData
  -> PPCollectionSimple_createAudioTimeline (cinterop wrapper)
  -> PPCollection_createAudioTimeline
     -> for 0x51:
        DDRiceDecompressionDecoder_init
        DDRiceDecompressionChannel_init
        loop decodeDiff -> nextWord
  -> PPAudioTimeline copies native uint16 samples to Kotlin ShortArray
  -> processSinglePartAudio or processMultiPartAudio
  -> MultipartCollection.addPart / flushBuffer
  -> HaversineTransferDelegate.emitCompleteTransfer
  -> TransferStatus.TransferComplete(samples, sampleRate, ...)
```

### Important native offsets (simulator x86_64)

| Object | Symbol | Offset |
|---|---|---:|
| `PPParsing.o` | `GSParseRecordsInRawData` | `0x0000` |
| `PPCollection.o` | `PPCollection_createFromBinaryData` | `0x0014` |
| `PPCollection.o` | `PPCollection_createAudioTimeline` | `0x037c` |
| `DDRiceCompression.o` | `DDRiceDecompressionDecoder_readBit` | `0x033f` |
| `DDRiceCompression.o` | `DDRiceDecompressionChannel_decodeDiff` | `0x03df` |
| `DDRiceCompression.o` | `DDRiceDecompressionChannel_nextWord` | `0x0591` |
| `TelestoController.o` | `receiveCtrlBytes` | `0x053f` |
| `TelestoController.o` | `receiveDataBytes` | `0x05e8` |
| `TelestoController.o` | `_putTelestoRequestInOutbox` | `0x07f6` |
| transfer operation object | `_TransferOperation_startNextChild` | `0x0103` |
| transfer operation object | `_TransferOperation_handleReceivedDataFromChild` | `0x0213` |
| transfer operation object | `_TransferOperation_handleCompletionFromChild` | `0x02d4` |

Device ARM64 has the same named implementation; examples include `PPCollection_createAudioTimeline` at `0x03b4` and `DDRiceDecompressionChannel_decodeDiff` at `0x047c`.

### Ring firmware 3.60

| Address | Role |
|---:|---|
| `0x07fc57ec` | initialize collection compression/output state |
| `0x07fc5998` | close/flush compressed bytes and finalize a collection part |
| `0x07fc5a74` | construct and program the 45-byte collection/audio header |
| `0x07fc5b7c` | predictive/Rice audio encoding path |
| `0x07fc728d` | production codec parameter byte `0x84` |

At `0x07fc5a74`, the firmware stores type `0x51`, size `compressedBytes+9`, exact bit count, and sample-rate bytes `40 1f 00 00`. Its GATT attribute table begins at `0x07fc714c`; the three characteristic-value descriptors contain the reversed UUIDs, permissions, and maximum lengths 181/13/12 cited above.

## 8. Evidence inventory

### Primary klibs

| Artifact | SHA-256 |
|---|---|
| `haversine-iosarm64-03202f5.klib` | `4f14675b857cff246dbc8ad607c3003972cc04506823e5ab40a42055eb7ec576` |
| `haversine-iossimulatorarm64-03202f5.klib` | `9ba0534f81762d59c2e73b24f053933836fe10cbdf7497d578f8e950f53e46a7` |

Both contain serialized Kotlin IR and metadata, not top-level native objects. After target-name normalization, 39/40 files are byte-identical; only the target manifest differs. Kotlin implementation is therefore exactly shared across device and simulator.

Key generated evidence:

- `work/device/haversine-dump-ir.txt` — complete Kotlin IR, including original file paths and bodies.
- `work/device/PPCommon-dump-metadata.txt` — C enum values and struct layouts.
- `work/device/satellite-dump-metadata.txt` — Telesto/GATT-facing structures and virtual addresses.
- `work/simulator/PPCollection-x86_64-ghidra.c`
- `work/simulator/DDRiceCompression-x86_64-ghidra.c`
- `work/simulator/satellite-TelestoController-x86_64-ghidra.c`
- `work/simulator/satellite-HaversineTransferCollectionsOperation-...-x86_64-ghidra.c`
- `work/simulator/satellite-CBConnectedPeripheralAdaptor-x86_64-ghidra.c`
- `work/simulator/PPRingApplicationData-x86_64-ghidra.c`

### Cinterop native members

`haversine-cinterop-PPCommon` includes `libPPCommon_static.a` with:

```text
DDRiceCompression.o
PPParsing.o
PPCollection.o
PPRingApplicationData.o
...
```

`haversine-cinterop-haversineSatelliteLibrary` includes the Telesto controller, transfer operation, CoreBluetooth adaptor, Swift state/cache code, and DWARF source/type information.

### Firmware evidence

The Kotlin IR embeds `RING_UPDATE_URL` pointing to public branch `HyperionSensing/firmware_releases/core_ring/haversine_update.json`. Git history supplies firmware 3.60, published 2026-04-02, immediately before the Maven `03202f5` build dated 2026-04-06. Its image SHA-256 is:

```text
848c7ad335fd6e7c4fdf8a8bbc2414f73a9b495593b542e653e1519f877bf375
```

The 8 kHz and production-parameter conclusions are direct for that firmware and a strong match for the contemporaneous Haversine revision. These values are firmware-dependent: 3.49 used codec parameter `0x57`; 3.60 uses `0x84`; much later 3.75 still uses `0x84` but constructs sample-rate bytes `0d 27 00 00` (9,997 Hz). An independent client must therefore honor the per-record sample-rate and parameter fields rather than hardcode 8 kHz globally.

## 9. Remaining unknowns

1. **Physical microphone/ADC width:** the codec consumes a 16-bit sample domain, but the microphone's native converter resolution is not established.
2. **Transparent physical-flash protection:** no encryption appears in the logical storage path, but a capture of external flash or fully labeled ring storage-driver source would eliminate the theoretical possibility of hardware-transparent transformation.
3. **Captured production object:** native/synthetic tests validate the layouts and decoder, but a real transferred collection would provide an external test vector and verify optional-record variations.
4. **Exact operational timeouts/backoff:** the framework contains connection watchdogs and CoreBluetooth flow control, but a robust independent implementation should derive final timing from captures/device tests.
5. **BLE security permissions:** bonding behavior is clear; a GATT database capture would precisely document characteristic permission bits for every firmware version.
6. **Per-record application-data size/version differences:** old ring firmware and current PPCommon expose a small size discrepancy that does not affect audio decoding.
7. **Safe global erase policy:** `programCollectionCount(0)` via erase+program is the apparent all-collections reset used by higher-level workflows. There is no per-record acknowledgement/delete. Device testing should precede using the destructive command.

Artifacts that would resolve these most efficiently: a CoreBluetooth packet/log capture, one raw collection object, a flash dump, exact ring firmware symbols/source, and device tests of disconnect/retry/global reset.

## 10. Independent-client implications

A minimal independent iOS/macOS client now has enough information to download and decode recordings, subject to device testing:

1. **Discover**
   - Scan for service `607B...B0C3`.
   - Optionally parse the 6/8-byte manufacturer payload above.
   - Track the CoreBluetooth peripheral UUID; normal Haversine permissions key on it.

2. **Bond/authenticate**
   - Connect, discover the service and `DAAD...D801`.
   - Write `00` with response to trigger CoreBluetooth bonding.
   - Do not expect an application secret in return.
   - Old firmware may require the nonsecret version/fingerprint/timestamp/user-ID application structure to be programmed at `0x40000000`; newer app logic skips that on firmware >=3.62.

3. **Set up Telesto**
   - Subscribe to C0EF control notifications and DAAD data notifications.
   - Send packed 13-byte requests to C0EF.
   - Accumulate 12 control-response bytes and exactly `response.length` data bytes. Do not interpret BLE packet boundaries.

4. **Enumerate**
   - Read `0x40030005`, length 4.
   - Parse inclusive start/exclusive end with 16-bit rollover.
   - Maintain a local last-successful index per peripheral UUID.

5. **Download**
   - For each index, read `0x40020000 | index`, offset/length zero.
   - Validate Telesto error/length and collection outer/record lengths before advancing local state.

6. **Decode**
   - Parse the current/legacy outer prefix and TLVs.
   - For `0x51`, read parameters/bit count/rate and run the supplied DDRice pseudocode/script.
   - For `0x50`, read PCM16LE directly.
   - Concatenate parts whose actual indexes are contiguous and whose `startIndex`/sample rate match; finish on `isFinalPart`.

7. **Acknowledge/delete safely**
   - There is no on-ring per-collection acknowledgement or delete in the transfer operation.
   - Treat durable local persistence of the last verified collection index as the acknowledgement/resume mechanism.
   - A transport failure can be retried because no ring-side acknowledgement was sent.
   - Do not globally reset the collection count until every desired recording is durably processed. If an all-recordings erase is required, test erase+program of `uint16(0)` at `0x40030000` against the target firmware first.

Already understood: discovery service, characteristic roles, advertisement payload, Telesto request/response, enumeration/read addresses, object/TLV framing, multipart metadata, 8 kHz mono audio, codec decoder, and absence of an application recording key.

Still requiring interoperability tests: exact bonding UX across Apple platforms, timeout/burst tuning, old-firmware user-ID programming policy, and destructive all-collections reset behavior.
