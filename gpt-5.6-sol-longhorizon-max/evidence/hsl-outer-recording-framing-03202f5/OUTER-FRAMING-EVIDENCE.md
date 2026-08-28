# Outer recording-transfer framing evidence (`03202f5`)

## 1. Status, scope, and result

This is the single bounded outer-framing increment requested after the admitted
PPCommon native trace. It uses only the exact already-admitted canonical, HSL,
and PPCommon artifacts for component version `03202f5`; no dependency, source
snapshot, mirror, or alternate version was acquired.

The bounded trace is now closed from the HSL collection-transfer operation to
the CoreBluetooth-facing boundary across device ARM64, simulator ARM64, and
simulator x86_64. The central result is:

```text
PPCommon collection bytes
    = bytes beginning at offset 0 of the completed HSL collection callback

HSL/Telesto request
    = 13-byte control record
      [type:u8 = READ_MEMORY]
      [address:u32le = 0x40020000 | collectionIndex:u16]
      [offset:u32le = 0]
      [length:u32le = 0]

HSL/Telesto response
    = 12-byte control record
      [error:u32le][info:u32le][length:u32le]
      plus `length` bytes on the separate Telesto data characteristic

HSL callback data
    = data-characteristic bytes concatenated in arrival order, unchanged
```

The request length of zero is an exact field value, not a zero-byte transfer:
the response's `length` field governs read completion. HSL adds no header to the
data-channel bytes before invoking
`collectionTransferDidFinishWith(data:collectionIndex:satelliteId:)`.

This closes outer HSL/Telesto framing and the local CoreBluetooth packetization
rule. It does not determine ring storage, pre-callback firmware
transformation, ATT/L2CAP framing, negotiated MTU values, BLE security, or
firmware-side secret lifetime. Those remain Unknown.

## 2. Exact inputs and reproducible method

`analyze_outer_framing.py` pins and revalidates all consumed identities before
analysis, including:

- the brief at SHA-256
  `941cb0d94c37b5ac9373faaa431ec149e962137768db92a4c55d76420babbaf4`;
- both canonical KLIBs at
  `4f14675b857cff246dbc8ad607c3003972cc04506823e5ab40a42055eb7ec576`
  and
  `9ba0534f81762d59c2e73b24f053933836fe10cbdf7497d578f8e950f53e46a7`;
- the exact device/simulator HSL KLIBs at
  `d515f1a62ad2ed7479fa964cbeb2f63e68443d4309d83c87fed4ba8f9ab1dc21`
  and
  `98cf6bad80999aa22bc58597b43bf5400ce7e0a486481199b8a757f0f54555bf`;
- the exact device/simulator PPCommon KLIBs at
  `d77e25abb94f8a199dab7857cb8250d0022460e0319a843fc8805c46244d2732`
  and
  `d6ada452614b9c178206f3ca81ed9c70499dc021b70fd21af15dd11442aa117b`;
- the admitted Phase 2 and Phase 3 anchors and all four files in each admitted
  HSL-native and PPCommon-native carrier.

The pinned predecessor analyzers repeat the exact root component, Apple
publication, variant, target, manifest, native archive, and simulator fat-slice
checks. The HSL inputs therefore remain:

- device publication `haversine-iosarm64:03202f5`, variant
  `iosArm64ApiElements-published`, target `ios_arm64`;
- simulator publication `haversine-iossimulatorarm64:03202f5`, variant
  `iosSimulatorArm64ApiElements-published`, target `ios_simulator_arm64`;
- cinterop identity
  `io.github.coredevices.haversine:haversine-cinterop-haversineSatelliteLibrary`.

The analyzer then:

1. parses all 37 objects in device ARM64 and both simulator slices;
2. saves every one of the 34,220 Mach-O symbol records;
3. builds an archive-wide definition index before classifying any boundary;
4. saves complete relocation maps for the seven relevant members in every
   slice;
5. validates DWARF layouts, enums, callback signatures, constants, and source
   coordinates;
6. maps and disassembles 27 selected bodies in every slice;
7. resolves each selected direct call against all 37 members; and
8. saves exact Objective-C selector, characteristic UUID, relocation, call, and
   local-entry coordinates at the framework boundary.

Reproduction from `workspace root`:

```sh
python3 -B evidence/hsl-outer-recording-framing-03202f5/analyze_outer_framing.py --write-raw
python3 -B evidence/hsl-outer-recording-framing-03202f5/analyze_outer_framing.py --write-validation
python3 -B evidence/hsl-outer-recording-framing-03202f5/analyze_outer_framing.py --verify-only
```

Boundary regressions:

```sh
python3 -B evidence/hsl-outer-recording-framing-03202f5/analyze_outer_framing.py --check-unresolved _HaversineTransferCollectionsOperation_init
python3 -B evidence/hsl-outer-recording-framing-03202f5/analyze_outer_framing.py --check-unresolved _TelestoController_receiveDataBytes
python3 -B evidence/hsl-outer-recording-framing-03202f5/analyze_outer_framing.py --check-unresolved _objc_msgSend
```

The first two must exit `1` and identify their local defining members. The last
must exit `0`, after every member of every slice is searched.

## 3. The three framing/storage layers are distinct

### PPCommon collection-record framing

Direct predecessor evidence establishes the collection envelope consumed after
the callback:

- an envelope-level three-byte length form, with the admitted little-/big-endian
  alternatives;
- a `tag:u8` per record;
- `payloadLength:u16le` for the ordinary reached records and
  `payloadLength:u32le` for tags 80/81;
- tags 80/81 for uncompressed/compressed audio and tag 82 for multipart
  metadata.

The current HSL trace proves that this envelope begins at byte zero of the
collection callback payload. HSL does not prepend a collection index, Telesto
response, BLE-fragment header, or HSL length field to that payload before
PPCommon receives it.

### Outer HSL/Telesto framing

This increment establishes a separate control protocol: packed 13-byte
requests, packed 12-byte responses, two Telesto characteristics, response-data
reassembly, and collection-range ordering. These fields do not belong to the
PPCommon record envelope.

### Ring storage

The virtual address names and the fact that HSL reads a collection do not prove
the on-device storage representation. The exact host artifacts do not show
whether firmware stores the same PPCommon bytes, constructs them at read time,
or transforms/decrypts them before transmission. Ring storage and pre-callback
transformation remain Unknown and are not inferred here.

## 4. Exact HSL collection-read requests

Direct DWARF in
`HaversineTransferCollectionsOperation-1b03d6b35479582ddfbbfc570532354b.o`
defines the four operation phases:

1. `TRANSFER_OPERATION_PHASE_READ_STORED_INDEXES` (`0`);
2. `TRANSFER_OPERATION_PHASE_READ_COLLECTIONS` (`1`);
3. `TRANSFER_OPERATION_PHASE_READ_ADVERTISING_DATA` (`2`);
4. `TRANSFER_OPERATION_PHASE_FINISHED` (`3`).

The same DWARF defines `TelestoRequest` as 13 packed bytes:

| Offset | Size | Field |
|---:|---:|---|
| 0 | 1 | `TelestoOperationType type` |
| 1 | 4 | `uint32_t address` |
| 5 | 4 | `uint32_t offset` |
| 9 | 4 | `uint32_t length` |

All applicable targets are little-endian and the structure is copied directly
to the control outbox. The exact phase constants are identical in all three
slices:

- stored-index read:
  `03 05 00 03 40 00 00 00 00 04 00 00 00`;
- current-advertising-data read:
  `03 0e 00 03 40 00 00 00 00 0a 00 00 00`.

Decoded, those are `READ_MEMORY` (`3`) at addresses `0x40030005` and
`0x4003000e`, offset zero, lengths 4 and 10. Their `dataToSend` pointer is null.

For each actual collection,
`__TransferOperation_startNextChild` constructs this request at runtime:

```text
type    = 3 (READ_MEMORY)
address = 0x40020000 | collectionIndex:u16
offset  = 0
length  = 0
dataToSend = null
```

Direct coordinates are `[0x130,0x244)` on both ARM64 slices and
`[0x103,0x213)` on simulator x86_64. The ARM64 body loads the unaligned
`rangeStart` at operation offset `0x7b`, ORs it with decimal `1073872896`
(`0x40020000`), stores operation type `3`, and zeroes the request offset/length.
The x86_64 body independently emits the same `orl $0x40020000` and zero fields.

The request's one-byte operation type is a typed field, not a synchronization
marker. No sequence, checksum, CRC, nonce, or authentication tag exists in the
13-byte layout.

## 5. Response header and data-channel reassembly

Direct DWARF in `TelestoController.o` defines `TelestoResponse` as 12 packed
bytes:

| Offset | Size | Field |
|---:|---:|---|
| 0 | 4 | `uint32_t error` |
| 4 | 4 | `uint32_t info` |
| 8 | 4 | `uint32_t length` |

The controller copies these bytes directly, so the three values are
little-endian on all applicable slices.

`_TelestoController_receiveCtrlBytes` is at `[0x56c,0x628)` on both ARM64
slices and `[0x53f,0x5e8)` on x86_64. It:

- permits the 12-byte response to arrive in multiple control notifications;
- appends each fragment into the response structure;
- rejects any fragment that would exceed 12 total bytes; and
- invokes completion checking when exactly 12 bytes have arrived.

`_TelestoController_receiveDataBytes` is at `[0x628,0x748)` on both ARM64
slices and `[0x5e8,0x70c)` on x86_64. It forwards data to the active operation
in notification order. When the 12-byte response is already present, it limits
the forwarded count to the remaining `response.length`; when data precedes the
response, it forwards the notification count and records it. Completion for a
read requires a complete response and accumulated data bytes greater than or
equal to `response.length`.

The collection operation's
`__TransferOperation_handleReceivedDataFromChild` is at `[0x244,0x310)` on
both ARM64 slices and `[0x213,0x2d4)` on x86_64. Its phase-1 path:

- bounds `currentOperationBytesRead + chunkLength` to 655,360;
- computes `collectionData + currentOperationBytesRead`;
- calls only `memcpy` (apart from cold assertion helpers); and
- increments `currentOperationBytesRead` by the copied count.

DWARF independently defines `collectionData` as `uint8_t[655360]` at operation
offset `0x7f`, and `currentOperationBytesRead` at `0xa0090`. Therefore HSL's
maximum admitted collection callback payload is 655,360 bytes. This is a host
buffer limit, not proof of ring storage capacity or a normal observed
collection length.

There is no HSL data-channel header, delimiter, marker, checksum, or per-chunk
sequence. The only boundary is notification length supplied by CoreBluetooth;
HSL concatenates the bytes.

## 6. Collection ordering and unchanged callback delivery

`TelestoStoredCollectionIndexes` is exactly four packed bytes:

```text
[rangeStart:u16le][rangeEnd:u16le]
```

After the stored-index child completes, the operation can use the prior
`lastTransferEndIndex` as a resume candidate, invokes the host delegate's
`firstCollectionToTransferInRange`, validates the returned start within the
modulo-`UInt16` range, and invokes `willTransferCollectionsInRange`. The
containment helper has a 512-step sanity bound; that is a validation guard, not
evidence that the ring stores exactly 512 collections.

During phase 1, reads proceed in `UInt16` increment order. After each Telesto
child completes successfully,
`__TransferOperation_handleCompletionFromChild` calls the finish delegate with:

```c
collectionTransferDidFinish(
    context,
    collectionData,
    currentOperationBytesRead,
    currentCollectionIndex
)
```

It then increments the current index. Phase 1 ends when that index equals the
exclusive `rangeEnd`; HSL next reads the ten advertising bytes and then
finishes. The advertising-data parser skips its own first two bytes, but that
side read is not delivered as a PPCommon collection and does not alter the
collection payload.

The Swift bridge body is at `[0x4a4,0x530)` on device ARM64,
`[0x464,0x4f0)` on simulator ARM64, and `[0x430,0x4b0)` on x86_64. It constructs
Foundation `Data` directly from the supplied `[pointer, pointer + length)`
range, bridges it to `NSData`, and dispatches
`collectionTransferDidFinishWith:collectionIndex:satelliteId:`. There is no
intervening parser or transform.

The admitted Phase 3 callback then performs
`NSData -> ByteString -> ByteArray`, and the admitted Phase 2 path constructs
`PPCollection(index, data)`. The admitted PPCommon implementation copies that
ByteArray and parses its envelope. This closes the exact layer transition:

```text
Telesto data bytes
 -> HSL contiguous collectionData
 -> Foundation Data/NSData
 -> Kotlin ByteArray
 -> PPCommon collection envelope at payload byte 0
 -> records/audio
 -> TransferComplete
```

## 7. CoreBluetooth-facing transport and chunking

The exact characteristic UUID bytes occur in every
`CBConnectedPeripheralAdaptor.o` slice:

- Telesto control: `C0EF558A-2058-FABF-A140-8D5ACDE50B39`;
- Telesto data: `DAAD3D52-237C-90A7-B54B-8854A134D801`.

### Outbound

The control sender passes raw CoreBluetooth write-type value `1` into the
private send body. Transfer reads have no data-outbox payload, so their only
outbound protocol record is the 13-byte control request.

The private body asks `CBPeripheral` for
`maximumWriteValueLengthForType:` using raw type `1`, slices the Foundation
`Data` into bounded contiguous ranges, and passes each range to
`writeValue:forCharacteristic:type:`. The code supports splitting even a
control record if the reported maximum were smaller; no extra HSL fragment
header is inserted.

Exact ARM64 selector/call coordinates are:

| Slice | Selector | Selector relocation | `_objc_msgSend` call |
|---|---|---:|---:|
| device ARM64 | `maximumWriteValueLengthForType:` | `0x5460` | `0x546c` |
| device ARM64 | `writeValue:forCharacteristic:type:` | `0x5af0` | `0x5b04` |
| device ARM64 | `writeValue:forCharacteristic:type:` | `0x5b48` | `0x5b5c` |
| simulator ARM64 | `maximumWriteValueLengthForType:` | `0x5398` | `0x53a4` |
| simulator ARM64 | `writeValue:forCharacteristic:type:` | `0x5a28` | `0x5a3c` |
| simulator ARM64 | `writeValue:forCharacteristic:type:` | `0x5a80` | `0x5a94` |

Simulator x86_64 resolves its same-object selector references without selector
relocations. The evidence therefore preserves the exact selector-string object
offsets, all 13 `_objc_msgSend` branch relocations in the private send range
`[0x5890,0x6760)`, and complete disassembly rather than inventing a one-to-one
relocation that is not present.

`_objc_msgSend` has zero definitions after all 37 members of every slice are
searched. CoreBluetooth's implementation of
`writeValue:forCharacteristic:type:` is the genuine outbound implementation
boundary.

### Inbound

The local framework entry is the Objective-C/Swift implementation of
`peripheral:didUpdateValueForCharacteristic:error:` in
`CBConnectedPeripheralAdaptor.o`. Exact local ranges are:

- device ARM64 `[0x72a8,0x7488)`;
- simulator ARM64 `[0x7140,0x7300)`;
- simulator x86_64 `[0x7c90,0x7e60)`.

The adaptor bridges the characteristic's `NSData` value to Foundation `Data`.
`handleUpdatedValue` compares the characteristic to the saved control/data
objects and directly reaches both local
`receiveTelestoCtrlBytes`/`receiveTelestoDataBytes` paths. Their
`withUnsafeBytes` closures pass the unchanged base pointer and `Data.count` to
the C `HaversineLinkController`, which calls the locally defined Telesto
controller receivers above.

CoreBluetooth is the external invoker of this delegate entry. The raw evidence
preserves the selector string, method symbol/range, callers found inside the
archive, complete relocations, and complete disassembly. No claim is made about
the framework's ATT/L2CAP reassembly or radio packets before the callback.

### What “chunking” means here

Direct static evidence establishes a rule, not an observed number:

- outbound chunks are no larger than the dynamically returned maximum write
  length for raw type `1`;
- inbound chunks are the Foundation `Data` values delivered per CoreBluetooth
  notification;
- HSL does not add a length, sequence, marker, or checksum to either chunk;
- Telesto supplies cross-notification completion through its separate response
  `length`, not through a header on each data notification.

No live transfer or negotiated maximum was available, so reporting a numeric
MTU/chunk size would be unsupported.

## 8. Headers, lengths, markers, checksums, and byte order

Direct findings for the reached outer layer:

| Question | Result |
|---|---|
| Request header | Packed 13-byte Telesto request |
| Response header | Packed 12-byte Telesto response |
| Collection request length | Exactly `0`; response supplies actual length |
| Stored-index side read | Address `0x40030005`, requested length `4` |
| Advertising side read | Address `0x4003000e`, requested length `10` |
| Collection maximum in HSL | 655,360-byte accumulation buffer |
| Byte order | Little-endian for all multibyte request/response/index fields |
| Collection ordering | Delegate-selected/resumed start, then modulo-`UInt16` increments to exclusive end |
| HSL per-data-chunk header | None |
| HSL marker/delimiter | None |
| HSL sequence number | None |
| HSL checksum/CRC | None in the reached request/response/copy path |
| HSL payload encryption | No transform/cipher field or call in the reached path |

“No HSL payload encryption” is a bounded host-path observation. It is not a
claim about BLE link encryption, firmware transformation, ring storage
encryption, or other operations.

PPCommon collection-record framing remains separately described by its admitted
envelope and tag/length fields. The fact that HSL preserves the bytes does not
turn those PPCommon fields into BLE-fragment headers or prove their on-device
storage form.

## 9. Cross-target comparison

Coverage is complete for all applicable exact slices:

| Slice | Members | Symbol records | Definitions | Linkable `(member,symbol)` definitions |
|---|---:|---:|---:|---:|
| device ARM64 | 37 | 12,105 | 9,418 | 4,910 |
| simulator ARM64 | 37 | 12,089 | 9,418 | 4,910 |
| simulator x86_64 | 37 | 10,026 | 7,355 | 4,910 |

All 4,910 linkable member/symbol definitions are identical across the three
slices. Every selected body is present in every slice.

The device and simulator ARM64 native transfer bodies are byte-identical for
start-next, chunk receipt, and child completion:

- start-next: 276 bytes,
  `fc0e63c48163818ef7ccb68202e076f0a8254325f4ca9e749b1368ed6bdbf8da`;
- chunk receipt: 204 bytes,
  `2e834d01512874314a7dde4b3ffda35a23a896ac6a5983a0ea7215f944ca5798`;
- child completion: 744 bytes,
  `cb3ec8d7491769e902277f7bb48200d570432c446042a36bcc2d0ff0ad83b261`.

The selected Telesto receive/completion bodies are also byte-identical between
the ARM64 slices. Swift/CoreBluetooth adaptor bodies differ in size because of
target-specific lowering, ARC, and stack-probe code, without changing the
relevant constants, selectors, characteristic identities, fields, local call
edges, or boundaries.

Simulator x86_64 uses different instructions and offsets. It independently
contains the same request constant bytes, packed layouts, dynamic
`0x40020000 | index` construction, 655,360-byte bound, response-length
completion rule, characteristic routes, callback pointer/length delivery, and
CoreBluetooth selectors. No material framing difference was found.

## 10. Certainty, exclusions, and remaining boundary

### Direct / high confidence

- The exact request constants, dynamic collection request, structure layouts,
  callback signatures, buffer bounds, phase enum, and virtual-address constants
  are present in DWARF, object bytes, and disassembly in all three slices.
- Every received collection chunk is memcpy-appended unchanged; the callback
  Foundation `Data` is constructed from that exact pointer/length.
- The response length controls read completion, and control/data use distinct
  characteristics.
- CoreBluetooth packetization is dynamic maximum-write-length slicing outbound
  and notification-sized Data inbound, with no HSL per-chunk envelope.
- The admitted PPCommon envelope begins at HSL callback payload byte zero.
- `_objc_msgSend` is archive-absent; the local caller/entry coordinates at both
  CoreBluetooth directions are persisted.

### Derived / bounded interpretation

- An independent client should treat a collection as one Telesto read operation
  whose data bytes may span many CoreBluetooth notifications; it should use the
  12-byte response length for completion and then pass exactly the reassembled
  payload to the PPCommon envelope parser.
- The type byte is an operation discriminator, not evidence of a stream sync
  marker. The 512-step containment guard should not be promoted to a storage
  capacity.

### Unknown / explicitly not claimed

- ring storage layout and capacity;
- any firmware-side transformation between storage and Telesto response data;
- firmware construction/validation of the 12-byte response;
- negotiated BLE maximum write length or observed notification sizes;
- ATT/L2CAP/radio packet boundaries, retransmission, pairing, bonding, or link
  encryption;
- application/storage encryption outside this reached host copy path;
- firmware-side persistent secrets and their lifetime.

`HaversineReadLastAudioSamplesOperation` and the separate public
`readCollectionData(at:)` API are adjacent paths, not the audited
`TransferComplete` collection-delegate path, and were not substituted for it.
The analysis also makes no new ring-storage, BLE-security, application/storage
encryption, or secret-lifetime claim.

The bounded outer-framing subtask is complete. The next independent work remains
ring-side storage/pre-callback transformation and the separately classified
security/secret questions; the final ten-section report is still outstanding.
