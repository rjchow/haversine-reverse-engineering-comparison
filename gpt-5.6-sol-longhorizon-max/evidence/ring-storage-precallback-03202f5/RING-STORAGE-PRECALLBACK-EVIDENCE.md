# Ring storage and pre-callback boundary evidence (`03202f5`)

## 1. Status, scope, and bounded result

This is the single bounded ring-storage/pre-callback increment requested after
the admitted HSL outer-framing and PPCommon native-semantic increments. It uses
only the already-admitted exact canonical, HSL, and PPCommon artifacts for
component version `03202f5`. No dependency, source snapshot, firmware image,
alternate version, mirror, or repository was acquired.

The strongest result supported by this exact corpus is:

```text
ring persistent storage
    -> [firmware implementation absent from admitted corpus]
    -> CoreBluetooth CBCharacteristic.value
    -> HSL characteristic routing / Telesto response handling
    -> unchanged collection-byte accumulation
    -> pointer+length Foundation Data / NSData bridge
    -> collectionTransferDidFinishWith
    -> Kotlin ByteArray
    -> PPCommon collection records
    -> TransferComplete
```

The exact ring-at-rest representation and any firmware-side operation between
persistent storage and `CBCharacteristic.value` remain **Unknown**. The
admitted artifacts contain host code, not the ring firmware body. They expose
no authoritative ring-firmware artifact identity that could be analyzed in
this round.

The host-side pre-callback result is direct and narrower: on the audited
`collectionTransferDidFinishWith` path, HSL performs no codec, decryption,
record parsing, or other payload transform. It routes notification `Data`,
concatenates/copies the bytes, and constructs the callback `Data` from the same
pointer and length.

An exhaustive candidate search also found and closed one separate adjacent
path: `HaversineReadLastAudioSamplesOperation.o`. It reads collection virtual
addresses, invokes the exact PPCommon collection/audio implementation, joins
decoded multipart samples, and mean-centers unsigned 16-bit output before the
separate `readLastAudioSamples` result callback. That diagnostic/public API is
not the collection-transfer callback and is not substituted for
`TransferComplete`.

## 2. Exact inputs and identity closure

`analyze_ring_storage_precallback.py` pins every directly consumed file before
analysis, including:

- the brief at SHA-256
  `941cb0d94c37b5ac9373faaa431ec149e962137768db92a4c55d76420babbaf4`;
- the exact canonical device/simulator KLIBs at
  `4f14675b857cff246dbc8ad607c3003972cc04506823e5ab40a42055eb7ec576`
  and
  `9ba0534f81762d59c2e73b24f053933836fe10cbdf7497d578f8e950f53e46a7`;
- the exact HSL device/simulator KLIBs at
  `d515f1a62ad2ed7479fa964cbeb2f63e68443d4309d83c87fed4ba8f9ab1dc21`
  and
  `98cf6bad80999aa22bc58597b43bf5400ce7e0a486481199b8a757f0f54555bf`;
- the exact PPCommon device/simulator KLIBs at
  `d77e25abb94f8a199dab7857cb8250d0022460e0319a843fc8805c46244d2732`
  and
  `d6ada452614b9c178206f3ca81ed9c70499dc021b70fd21af15dd11442aa117b`;
- the authoritative Phase 1–3 anchors; and
- all three files of the admitted PPCommon native carrier and all three result
  files plus analyzer of the admitted outer-framing carrier.

The imported admitted validators repeat the complete provenance chain:

- root component `io.github.coredevices.haversine:haversine:03202f5`;
- device publication/variant/target
  `haversine-iosarm64:03202f5` /
  `iosArm64ApiElements-published` / `ios_arm64`;
- simulator publication/variant/target
  `haversine-iossimulatorarm64:03202f5` /
  `iosSimulatorArm64ApiElements-published` / `ios_simulator_arm64`;
- HSL identity
  `io.github.coredevices.haversine:haversine-cinterop-haversineSatelliteLibrary`;
- PPCommon identity
  `io.github.coredevices.haversine:haversine-cinterop-PPCommon`;
- exact KLIB manifests, native archives, simulator fat slices, and all member
  identities.

No nearby architecture, publication, library version, source tree, or firmware
was used.

## 3. Reproducible method and saved evidence

The carrier contains four intended files after closure:

- `analyze_ring_storage_precallback.py`: bounded analyzer and validator;
- `raw-output.txt`: complete relevant raw evidence;
- `RING-STORAGE-PRECALLBACK-EVIDENCE.md`: this bounded interpretation; and
- `validation-output.txt`: closure transcript.

The analyzer:

1. parses all 37 HSL and all eight PPCommon objects in each applicable slice;
2. saves all 35,039 Mach-O symbol records;
3. builds a combined HSL+PPCommon definition index before declaring any
   unresolved target;
4. resolves every undefined name against all 45 members of its exact slice;
5. searches every member's defined text symbols, printable byte strings, and
   text relocations for the bounded recording/storage/pre-callback vocabulary,
   preserving a coverage row even when a member has zero hits;
6. saves complete raw relocation output for eight relevant HSL and three
   relevant PPCommon members in every slice;
7. disassembles ten callback-boundary bodies, all 14 functions in the complete
   read-last C member, and the exact 12-function PPCommon collection/audio
   closure in all three slices;
8. saves DWARF phase, operation, result, inline multipart, and inline final
   processing blocks from every read-last slice; and
9. compares device ARM64, simulator ARM64, and simulator x86_64.

Reproduction from `workspace root`:

```sh
python3 -B evidence/ring-storage-precallback-03202f5/analyze_ring_storage_precallback.py --write-raw
python3 -B evidence/ring-storage-precallback-03202f5/analyze_ring_storage_precallback.py --write-validation
python3 -B evidence/ring-storage-precallback-03202f5/analyze_ring_storage_precallback.py --verify-only
```

Boundary regressions:

```sh
python3 -B evidence/ring-storage-precallback-03202f5/analyze_ring_storage_precallback.py --check-unresolved _HaversineReadLastAudioSamplesOperation_init
python3 -B evidence/ring-storage-precallback-03202f5/analyze_ring_storage_precallback.py --check-unresolved _PPCollection_createAudioTimeline
python3 -B evidence/ring-storage-precallback-03202f5/analyze_ring_storage_precallback.py --check-unresolved _GSParseRecordsInRawData
python3 -B evidence/ring-storage-precallback-03202f5/analyze_ring_storage_precallback.py --check-unresolved _objc_msgSend
```

The first three must exit `1` and report their defining members. The last must
exit `0` only after all 37 HSL plus eight PPCommon members in every slice have
been searched.

## 4. Archive-wide candidate result

The combined native corpus contains the same 45 member names per slice: 37 HSL
and eight PPCommon. All three slices have the same 4,979 linkable
`(corpus, member, symbol)` definitions.

The exhaustive search classified the recording-related candidates as follows:

| Candidate | Direct disposition |
|---|---|
| `HaversineTransferCollectionsOperation-*` | Audited collection callback path; retained as the governing `TransferComplete` route |
| `HaversineReadLastAudioSamplesOperation.o` | Separate diagnostic/public collection/audio path; analyzed completely in this increment |
| `HaversineSensorStreamOperation.o` | Separate live sensor/stationary-data path; no `PPCollection`/audio-timeline call |
| `PPCollection.o`, `PPParsing.o`, `DDRiceCompression.o` | Locally resolved PPCommon collection/record/audio implementation |
| CoreBluetooth `value` dispatch | Exact external host boundary; zero combined-corpus definitions |

Within HSL, `HaversineReadLastAudioSamplesOperation.o` is the only member with
direct branch relocations to all four relevant PP APIs:

- `_PPCollection_createFromBinaryData`;
- `_PPCollection_createAudioTimeline`;
- `_PPCollection_free`; and
- `_PPCollection_freeAudioTimeline`.

Every one resolves uniquely in `PPCollection.o` after the PPCommon archive is
included in the combined map. This avoids falsely declaring the HSL archive's
PP references external.

Two separate public Swift continuations in `HaversineSatellite.o` call
`_HaversineReadLastAudioSamplesOperation_init` in every slice:

- `readLastAudioSamples`; and
- `readLastAudioSamplesAndRunDiagnostics`.

This confirms the adjacent path's public/diagnostic role. It does not make that
path the collection-transfer delegate route.

## 5. Exact firmware/host boundary

The first exact host coordinate after firmware/framework delivery is the
CoreBluetooth delegate implementation in
`CBConnectedPeripheralAdaptor.o`:

`peripheral:didUpdateValueForCharacteristic:error:`.

That body obtains the characteristic's `value` through `_objc_msgSend`, bridges
the returned `NSData` to Foundation `Data`, and feeds the local HSL routing
chain. Exact coordinates are:

| Slice | Local body | `value` selector relocation | `_objc_msgSend` call |
|---|---:|---:|---:|
| device ARM64 | `[0x72a8,0x7488)` | `0x734c` (`PAGEOFF12`; paired `0x7348`) | `0x7354` |
| simulator ARM64 | `[0x7140,0x7300)` | `0x71c4` (`PAGEOFF12`; paired `0x71c0`) | `0x71cc` |
| simulator x86_64 | `[0x7c90,0x7e60)` | `0x7d0b` (`__objc_selrefs`) | `0x7d16` |

The ARM64 slices retain `L_selector_data(value)` with exact string offsets. The
x86_64 object resolves that local label and retains a same-object
`__objc_selrefs` relocation, so the evidence preserves all exact `value\0`
object offsets rather than inventing a stripped label.

`_objc_msgSend` has zero definitions after every member of both archives is
searched. The same object contains an `LC_LINKER_OPTION` naming
`-framework CoreBluetooth` in every slice. CoreBluetooth is therefore the
authoritative external host dependency identity visible here.

This is not an identity for the ring firmware. Neither the exact KLIB
manifests, Gradle module metadata, archive members, nor native load commands
name an implementation-bearing firmware artifact. Per the round boundary, no
new candidate was acquired.

## 6. Main collection callback: no HSL payload transform

The saved boundary bodies preserve this exact local chain:

```text
CBCharacteristic.value
 -> Foundation Data
 -> CBConnectedPeripheralAdaptor.handleUpdatedValue
 -> HaversineLinkControllerAdaptor.receiveTelestoDataBytes
 -> HaversineLinkController_receiveTelestoDataBytes
 -> TelestoController_receiveDataBytes
 -> _TransferOperation_handleReceivedDataFromChild
 -> memcpy append into collectionData
 -> _TransferOperation_handleCompletionFromChild
 -> Swift pointer/length bridge
 -> collectionTransferDidFinishWith
```

The transfer receive body calls only `memcpy` plus cold assertion helpers. The
callback length is the accumulated byte count. No parser, codec, cipher,
checksum, marker, nonce, tag, or record rewrite occurs in this reached HSL
segment.

Both adjacent Swift bridge bodies required by the outer-framing audit are
included, rather than citing only the delegate call:

- the pointer/length bridge (`swift_finish_bridge`): device ARM64
  `[0x3c4,0x4a4)`, simulator ARM64 `[0x394,0x464)`, simulator x86_64
  `[0x370,0x430)`;
- the dispatched delegate body (`swift_finish_delegate`): device ARM64
  `[0x4a4,0x530)`, simulator ARM64 `[0x464,0x4f0)`, simulator x86_64
  `[0x430,0x4b0)`.

The bridge constructs Foundation `Data` from exactly the supplied pointer range
and the delegate body dispatches
`collectionTransferDidFinishWith:collectionIndex:satelliteId:`. The admitted
Phase 3 override then performs `NSData -> ByteString -> ByteArray`; the
admitted Phase 2 path constructs `PPCollection(index, data)`.

Thus the PPCommon envelope begins at callback payload byte zero. This proves a
host-consumed transfer representation, not ring-at-rest identity.

## 7. Separate `readLastAudioSamples` implementation

### Phase machine and reads

DWARF defines seven phases with exact values:

| Value | Phase |
|---:|---|
| 0 | `PHASE_READ_CACHED_STATE` |
| 1 | `PHASE_READ_RX_RSSI` |
| 2 | `PHASE_READ_BATTERY_VOLTAGE` |
| 3 | `PHASE_READ_COLLECTION_COUNT` |
| 4 | `PHASE_READ_LAST_COLLECTION` |
| 5 | `PHASE_READ_MULTIPART_COLLECTIONS` |
| 6 | `PHASE_FINISHED` |

The first two are diagnostic side reads through locally resolved HSL
operations. The directly embedded 24-byte `TelestoInputParameters` constants
are identical in all slices:

| Phase | Request |
|---|---|
| battery voltage | type `READ_MEMORY` (`3`), address `0x40030003`, offset `0`, length `2`, null data |
| collection count | type `READ_MEMORY` (`3`), address `0x40030000`, offset `0`, length `2`, null data |

For actual collection reads, `startNextChild` constructs:

```text
type    = READ_MEMORY (3)
address = 0x40020000 | collectionIndex:u16
offset  = 0
length  = 0
data    = null
```

It first uses `collectionCount - 1` as the latest collection index. When the
latest collection's PPCommon multipart fields identify a final multipart
event, the operation can read from the reported start index through the prior
parts and then process the saved final collection.

The collection-count field and `collectionCount - 1` calculation do not prove
storage capacity, retention policy, physical sectors, or an observed count.

### Buffers and parsing

DWARF defines the operation as 20,672 bytes (`0x50c0`) with:

- `lastCollectionBuffer: uint8_t[8192]` at offset `0x10a0`;
- `finalCollectionBuffer: uint8_t[8192]` at offset `0x30a0`;
- `finalCollectionSize` at `0x50a0`;
- multipart indexes/flags at `0x50a8` through `0x50ad`; and
- dynamic combined-sample pointer/count/capacity at `0x50b0` through `0x50bc`.

The receive body copies Telesto response bytes into these buffers with
`memcpy`/`_appendDataToDestination`. The 8,192-byte bounds belong to this
diagnostic operation. They are not the 655,360-byte main transfer buffer, a BLE
chunk size, a normal observed collection size, or ring capacity.

`_processAudioCollection` then passes the exact buffer pointer and received
length to the uniquely resolved PPCommon parser, creates an audio timeline,
and appends `sampleCount * 2` bytes from its returned sample pointer to a
dynamically grown `uint16_t` buffer. The first timeline value assigned while
the result's `sampleRateHz` field is zero supplies that field; a zero value can
leave the field eligible for a later assignment. No numeric sample rate was
observed or inferred.

### Direct post-decode transformation

After all selected collection timelines are concatenated, the inlined
`_finishAudioProcessing` logic does this when `combinedSampleCount > 0`:

```text
mean = sum(uint16 samples) / sampleCount
for each sample:
    centered = sample - mean + 32768.0
    output = uint16(clamp(centered, 0.0, 65535.0))
```

The `32768.0` bias is an ARM64 immediate (`0x40e0000000000000`) and an x86_64
literal. `65535.0` is present as a double literal in all slices. ARM64 uses
floating subtract/add plus conditional-select clamps; x86_64 independently
uses `subsd`, `addsd`, `maxsd`, and `minsd`.

The C completion passes a 4,160-byte (`0x1040`)
`HaversineReadLastAudioSamplesResult`, whose DWARF fields include the samples
pointer, sample count, sample-rate field, collection metadata, and diagnostic
fields.

This mean-centering is direct host transformation, but only on the separate
`readLastAudioSamples` result path. It is neither a firmware transformation nor
an operation performed before `collectionTransferDidFinishWith`.

## 8. PPCommon collection/audio closure

The four HSL PP calls expand to exactly 12 branch-reachable PPCommon functions
in every slice:

- `_PPCollection_createFromBinaryData`;
- `_GSParseRecordsInRawData`;
- `_PPCollection_createAudioTimeline` and its cold helper;
- `_PPCollection_free` and `_PPCollection_freeAudioTimeline`;
- DD-Rice decoder/channel initialization;
- bit reading;
- difference decoding and its cold helper; and
- next-word reconstruction.

All definitions, sections, offsets, cross-library call sites, recursive local
edges, runtime boundaries, and complete disassemblies are saved. False-boundary
tests reject the parser, audio timeline, and DD-Rice decoder as unresolved.

The admitted PPCommon semantics remain:

- collection envelope and per-record tag/length framing;
- tag 80 uncompressed signed 16-bit little-endian audio with encoded
  `sampleRateHz`;
- tag 81 compressed differential Rice-family audio with encoded bit count,
  parameters, and `sampleRateHz`; and
- tag 82 multipart start/final metadata.

The current increment directly proves that the separate read-last operation
feeds its firmware-exposed collection response bytes into that same local
parser/decoder. It does not prove which tag is present in an actual recording,
an observed numeric sample rate, or that the same representation exists
unchanged in persistent storage.

## 9. Required layer separation

### Stored bytes

**Unknown.** The exact host artifacts contain no firmware flash-write or
persistent-storage read implementation. `TELESTO_COLLECTION_BASE`, collection
count, and “stored” names establish a host protocol address space, not the
physical at-rest representation. The ring may store the same PPCommon bytes,
construct them at read time, transform them, or decrypt them before delivery.

### Firmware-side pre-callback transformation

**Unknown.** No ring firmware body is present. Any compression, packaging,
decryption, validation, or materialization before CoreBluetooth provides
`CBCharacteristic.value` lies beyond the admitted implementation boundary.

### HSL collection callback

**Direct.** HSL routes, concatenates, bounds, and copies the Telesto data bytes,
then bridges the exact pointer/length to the collection delegate. No reached
HSL payload transform occurs before `collectionTransferDidFinishWith`.

### Separate read-last diagnostic callback

**Direct.** After receiving collection responses, this separate HSL API invokes
PPCommon parsing/audio expansion, concatenates multipart decoded samples, and
mean-centers the `uint16_t` result. This must not be attributed to the main
collection callback.

### PPCommon collection records

**Direct predecessor evidence plus direct linkage here.** The envelope and
tags 80/81/82 are host-consumed collection representation. They are not a BLE
fragment header and are not proven ring-at-rest bytes.

### Outer transport framing

**Direct predecessor evidence.** The 13-byte Telesto request, 12-byte response,
control/data characteristics, response-length completion, and CoreBluetooth
notification reassembly remain a separate outer layer.

The outer-framing 512-step range-containment guard is not used here as a
collection-count or storage-capacity limit.

## 10. Cross-target comparison

Coverage is complete for the exact applicable native slices:

| Corpus / slice | Members | Symbol records |
|---|---:|---:|
| HSL device ARM64 | 37 | 12,105 |
| HSL simulator ARM64 | 37 | 12,089 |
| HSL simulator x86_64 | 37 | 10,026 |
| PPCommon device ARM64 | 8 | 275 |
| PPCommon simulator ARM64 | 8 | 275 |
| PPCommon simulator x86_64 | 8 | 269 |

The two ARM64 slices have identical request constants, phase/layout facts,
local call multisets, centering constants, and supported semantics. Most of the
14 read-last functions are byte-identical. The receive/completion bodies have
different hashes, while retaining the same fields, branches, direct local
targets, PP call sites, and result behavior; no unsupported cause is assigned
to the byte-level difference.

Simulator x86_64 uses different instructions, offsets, and body sizes. It also
merges one duplicate PP cleanup call that ARM64 emits in two branches. It
independently contains the same internal target sets, phase order, requests,
8,192-byte buffers, 12-function PP closure, multipart handling, concatenation,
mean-centering constants, callback boundary, and result layout.

No trace-relevant HSL or PPCommon definition is missing in an applicable
architecture.

## 11. Certainty, exclusions, and remaining work

### Direct / high confidence

- All exact input, archive, slice, member, and architecture identities are
  pinned and revalidated.
- Every symbol in both native archives is saved; every undefined name is
  resolved against the combined 45-member slice.
- The exact CoreBluetooth `value` selector and `_objc_msgSend` call coordinates
  are preserved, with zero local definitions.
- The main collection callback performs unchanged byte accumulation and the two
  adjacent Swift pointer/delegate bridges are both covered.
- The complete read-last C member, PP cross-library calls, and exact recursive
  PP collection/audio closure are covered.
- The diagnostic path's phase order, collection/count requests, buffer sizes,
  multipart decisions, decoded-sample concatenation, and mean-centering are
  supported by DWARF, relocations, calls, constants, and disassembly.

### Derived / bounded interpretation

- By the time a collection reaches HSL/PPCommon on the host, its representation
  is a PPCommon collection envelope. This does not establish when firmware
  created it.
- A compatible client can pass the exact reassembled main callback payload to
  the admitted PPCommon-format parser without applying the diagnostic API's
  mean-centering step.
- The diagnostic operation provides an independent host-side corroboration
  that collection virtual-address responses can be parsed and decoded as
  PPCommon collections.

### Unknown / not claimed

- physical ring storage layout, file/sector organization, retention, and
  capacity;
- whether persistent bytes equal, precede, or are transformed into the
  firmware-exposed PPCommon representation;
- firmware response construction and any firmware-side codec, compression,
  decryption, authentication, or validation;
- which audio tag occurs in a real recording;
- any observed numeric sample rate;
- BLE pairing, bonding, link encryption, ATT/L2CAP behavior, or negotiated MTU;
- application/storage encryption beyond the reached host copy/parse path; and
- firmware-side secret material or persistent-secret lifetime.

BLE security, application/storage encryption, secret lifetime, and final
ten-section report synthesis remain separate outstanding increments.
