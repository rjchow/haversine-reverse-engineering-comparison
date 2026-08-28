# HSL native application-data programming and state-delivery trace (`03202f5`)

## 1. Scope, identity, and repaired result

This is the repaired in-place native-body carrier requested after the round_009
audit. It analyzes only the two exact HSL KLIBs admitted by round_008 and maps
them back to the authoritative round_007 declaration census. It does not acquire
or analyze PPCommon, does not attempt a separate recording codec investigation,
and is not the final ten-section report.

The analyzer revalidates the complete publication identity before native work:

- root component `io.github.coredevices.haversine:haversine:03202f5`;
- device publication `io.github.coredevices.haversine:haversine-iosarm64:03202f5`,
  variant `iosArm64ApiElements-published`, target `ios_arm64`, exact HSL file
  SHA-256 `d515f1a62ad2ed7479fa964cbeb2f63e68443d4309d83c87fed4ba8f9ab1dc21`;
- simulator publication
  `io.github.coredevices.haversine:haversine-iossimulatorarm64:03202f5`, variant
  `iosSimulatorArm64ApiElements-published`, target `ios_simulator_arm64`, exact
  HSL file SHA-256
  `98cf6bad80999aa22bc58597b43bf5400ce7e0a486481199b8a757f0f54555bf`;
- KLIB dependency identity
  `io.github.coredevices.haversine:haversine-cinterop-haversineSatelliteLibrary`;
- round_007 decoder output SHA-256
  `cfb432b80a99f9746ee0c2fd2536bca705bf893011893f1bb813fbcb40de4803`
  and narrative SHA-256
  `4276f3c701fb6bbbd1f98cec6389f26a6fa20de3524f55f9ec73c1a211d6d73c`.

The device native archive is 4,571,936 bytes at SHA-256
`3683659731383b6ca779a75b05b249bacad12bbae727ccf7a948a3369c99cdaa`.
The simulator fat archive is 9,005,008 bytes at SHA-256
`bdffecdf1f46d9313a058df6f75bce2e53a8a2d3c038b4175faead1f59fa264b`;
its x86_64 slice begins at file offset 48 and hashes to
`64719866eb17064860165f2bf8cc5cf2b2c09d6cffaaefa937c365365beeb679`,
and its ARM64 slice begins at 4,437,704 and hashes to
`6cf9d2cc62c9574f3fd6c2f20433106502cb03e29c1b07a6a9b89f177dfd1527`.

The central round_009 correction is definitive: `_TelestoController_addOperation`
is not external or unresolved. Every applicable exact slice defines it in
`TelestoController.o` at `__TEXT,__text+0x0`. The body is 224 bytes on device
ARM64 and simulator ARM64 and 225 bytes on simulator x86_64. The only archive
caller is `HaversineLinkController.o::__TelestoOperation_start`, at relocation
offset `0xb30` on both ARM64 slices and `0xa3c` on x86_64.

Following that body closes the previously missed local path. For this bounded
application-data programming operation, HSL sends:

1. a separate packed 13-byte Telesto control request;
2. the already length-prefixed application payload on the Telesto data channel;
3. both through locally present HSL callbacks and the CoreBluetooth adaptor,
   where the bytes are split to the peripheral's maximum write length.

The first genuine implementation boundary on that outbound path is the
CoreBluetooth Objective-C dispatch of
`writeValue:forCharacteristic:type:` through archive-undefined
`_objc_msgSend`, not `TelestoController.o`.

## 2. Reproducible exhaustive method and validator guard

The reproducible analyzer is `analyze_hsl_native.py` in this directory. It uses
Python's standard library and the installed LLVM tools. It:

1. checks the exact root/platform Gradle metadata hashes, root component,
   publication variants, targets, unique HSL file selection, sizes, artifact
   hashes, KLIB manifests, archive identities, and fat-slice identities;
2. parses every Darwin archive member in memory and verifies 37 uniquely named
   Mach-O objects plus the archive symbol table in each of device ARM64,
   simulator ARM64, and simulator x86_64;
3. parses every section and every symbol record in every object, persisting the
   member, table index, name, definition class, visibility, architecture,
   section, address, and object-file offset in `raw-output.txt`;
4. obtains every member's relocation table and resolves call targets against the
   exhaustive per-slice definition index before any external/unresolved claim;
5. maps the round_007 Objective-C selectors and declarations to the exact HSL
   native bodies;
6. records the `TelestoController.o` DWARF structures/enums, function ranges,
   callers, callees, relocations, and supporting ARM64/x86_64 disassembly;
7. compares the complete symbol carriers and all relevant direct-call target
   multisets across all three slices; and
8. checks the saved raw output byte-for-byte on `--verify-only`.

The exhaustive symbol censuses are:

| Slice | Object members | Symbol records | Definition records | Undefined records |
|---|---:|---:|---:|---:|
| device ARM64 | 37 | 12,105 | 9,418 | 2,687 |
| simulator ARM64 | 37 | 12,089 | 9,418 | 2,671 |
| simulator x86_64 | 37 | 10,026 | 7,355 | 2,671 |

The difference in total x86_64 definitions is architecture-specific local
labels/thunks. All 4,910 linkable `(member, symbol)` definitions, representing
4,163 unique linkable names, are present in every slice.

The analyzer has a data-driven list of all durable external-symbol claims. It
refuses each claim if any applicable archive definition index contains that
symbol. The validator includes a negative regression test that deliberately
tries to classify `_TelestoController_addOperation` as unresolved; the test is
required to raise an assertion identifying `TelestoController.o` in all three
slices. The same rejection can be reproduced directly:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 \
  ./evidence/hsl-native-application-state-03202f5/analyze_hsl_native.py \
  --check-unresolved _TelestoController_addOperation
```

That command must exit nonzero. Normal reproduction is:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 \
  ./evidence/hsl-native-application-state-03202f5/analyze_hsl_native.py \
  --write-raw

PYTHONDONTWRITEBYTECODE=1 python3 \
  ./evidence/hsl-native-application-state-03202f5/analyze_hsl_native.py \
  --verify-only
```

## 3. Reconciliation with the round_007 declaration census

The trace begins at audited round_007 anchors rather than an unrelated native
name search:

- `programSatelliteWithApplicationData`: local worker body 88 at KLIB IR range
  `[121081,121494)`, with its HSL selector call at `[121374,121494)`;
- `programSatelliteWithUserID`: local PPCommon construction/serialization,
  followed by the same local application-data helper;
- `HaversineSatelliteState.applicationData`: HSL call at
  `[134514,134572)` in `applicationDataUserId`;
- state listener `addListener`, `removeListener`, initial `state`, and
  `satelliteDidUpdateState:newState:oldState:` anchors from round_007;
- wrapper environment construction body 66 at `[112503,112952)`.

The selector `programWithApplicationData:completionHandler:` maps through
Objective-C metadata in `HaversineSatellite.o` to the Swift async
`program(applicationData:)` body. Device ARM64 starts at `0x182c0` with its
first resume at `0x1835c`; simulator ARM64 starts at `0x181e0` / `0x1827c`.
The application-data getter, state getter, add/remove listeners, callback
delivery, environment cache, and UserDefaults bodies remain the same directly
validated mappings documented below.

The local wrapper names `programSatelliteWithApplicationData`,
`programSatelliteWithUserID`, and `applicationDataUserId` still have zero exact
symbol/byte hits across every object in every slice. That bounded zero result is
consistent with their presence in the separate Kotlin wrapper. It does not
override the positive selector mapping.

## 4. Application-data programming through `TelestoController.o`

### HSL prefix and operation construction

`HaversineSatellite.o` copies the incoming Foundation `Data` and calls
`Data.prependTelestoLengthPrefix()` in `HaversineTypeExtensions.o`. That body
inserts at offset zero a native `UInt32(payload.count + 4)`. All applicable
architectures here are little-endian, so the resulting data-channel bytes begin
with a four-byte little-endian total length, including the prefix.

DWARF for `performTelestoProgramWithErase` supplies the constants:

- operation kind `5`;
- address `0x40000000`;
- offset `0`;
- priority raw value `1`.

The repaired `TelestoTypes.h` DWARF identifies kind `5` as
`TELESTO_ERASE_AND_PROGRAM_MEMORY`; it also identifies `2` as
`TELESTO_PROGRAM_MEMORY`. This removes the earlier uncertainty about the raw
kind name.

`TelestoOperation.init` owns a copy of the payload. Its start body calls
`_TelestoController_addOperation`, which allocates a 64-byte
`OperationQueueElement`, copies the 48-byte `TelestoControllerOperation`, and
copies the pointed-to data for the two sending operation kinds, `2` and `5`.
It appends the element and calls the local
`_startNextOperationIfNecessary` body.

### Exact Telesto control and data records

Direct DWARF in `TelestoController.o` gives the packed request layout:

| Offset | Size | Field |
|---:|---:|---|
| 0 | 1 | `TelestoOperationType type` |
| 1 | 4 | `uint32_t address` |
| 5 | 4 | `uint32_t offset` |
| 9 | 4 | `uint32_t length` |

`sizeof(TelestoRequest)` is exactly 13. `_putTelestoRequestInOutbox` copies
those 13 in-memory bytes to the controller's embedded control storage. Its
device/simulator ARM64 body is `[0x854,0x890)`; x86_64 is `[0x7f6,0x82f)`.
Because the request is copied directly on these little-endian targets, all
three 32-bit fields are little-endian.

The controller has separate 32-byte `ctrlOutbox` and `dataOutbox` structures.
Each contains a data pointer, remaining byte count, pending-confirmation flag,
and 13-byte embedded request storage. `_startNextOperationIfNecessary`
(`[0xe0,0x1a8)` on both ARM64 slices) fills the 13-byte control outbox and, for
kind `2` or `5`, points the data outbox at the separately owned payload and sets
its byte count from `request.length`.

`_processOutbox` (`[0x2c4,0x334)` ARM64; `[0x2da,0x340)` x86_64) refuses to
send while either channel has a pending confirmation, prioritizes the control
outbox, clears the selected remaining count, marks that channel pending, and
tail-calls the corresponding delegate:

```text
control bytes =
    u8(kind = ERASE_AND_PROGRAM_MEMORY)
    || u32le(address = 0x40000000)
    || u32le(offset = 0)
    || u32le(length = prefixedPayload.count)

data bytes =
    u32le(originalApplicationData.count + 4)
    || originalApplicationData
```

This byte description is proved for this application-data programming path. It
is not a claim about audio collection framing or recording storage.

### Locally resolved callback path to CoreBluetooth

`HaversineLinkController.o::__handleConnectionEstablished` installs
`__sendTelestoCtrlBytes` and `__sendTelestoDataBytes` into the exact
`TelestoControllerDelegateTable` passed to `_TelestoController_init`. Its DWARF
defines those two function pointers at delegate-table offsets 0 and 8 and the
context at offset 24.

The concrete connection-establishment specialization in
`CBCentralManagerAdaptor.o` installs the admitted
`CBConnectedPeripheralAdaptor` conformance and three local C bridges. The
control/data bridges in `HaversineLinkControllerAdaptor.o` copy the raw pointer
and length into Foundation `Data`, load that concrete transport delegate, and
route to the locally defined CoreBluetooth adaptor bodies. Archive-wide
resolution is important here: several bridge symbols are undefined in one
member but defined by another member in the same exact archive, so member-local
searching would repeat the round_009 error.

The concrete senders select these characteristic UUIDs:

- Telesto control: `C0EF558A-2058-FABF-A140-8D5ACDE50B39`;
- Telesto data: `DAAD3D52-237C-90A7-B54B-8854A134D801`.

Both sender bodies pass raw CoreBluetooth write-type value `1` into the shared
private send function. The raw output persists the instruction immediately
before that call on all three slices. The private sender calls
`maximumWriteValueLengthForType:` with raw type `1`, slices the supplied
Foundation `Data` into bounded chunks, bridges each chunk to `NSData`, and
dispatches `writeValue:forCharacteristic:type:`. Its disassembly contains raw
write values `0` and `1` in different chunk/final-write branches.

No locally resolvable call remains hidden between `TelestoController.o` and
this sender. The final HSL body is the private send function in
`CBConnectedPeripheralAdaptor.o`; the CoreBluetooth call is an Objective-C
message through `_objc_msgSend`. The exhaustive symbol index proves
`_objc_msgSend` has no definition in any applicable HSL slice, and the raw
boundary records include the caller member/function/range, call offsets,
selectors, architecture, and supporting disassembly.

### Response and completion path

`TelestoResponse` is another packed direct-memory structure:

| Offset | Size | Field |
|---:|---:|---|
| 0 | 4 | `uint32_t error` |
| 4 | 4 | `uint32_t info` |
| 8 | 4 | `uint32_t length` |

Its size is exactly 12, and its fields are little-endian on all three selected
slices. `TelestoController_receiveCtrlBytes` accepts fragments only while an
operation is outstanding, bounds them to the 12-byte structure, copies them,
and calls `_completeOperationIfNecessary` when all 12 bytes arrive.

The controller separately tracks control-send and data-send pending flags.
`TelestoController_ctrlBytesSent` and `TelestoController_dataBytesSent` clear
the corresponding flag, process the other outbox if ready, and retry completion.
This is local confirmation bookkeeping around the adaptor callbacks; it is not
evidence of a satellite-level acknowledgement or retransmission scheme.

Completion requires the 12-byte response and both pending flags clear. For a
read-memory operation it additionally waits until received data reaches the
response's `length`. It then removes/frees the queue element, starts the next
operation, converts the response error, and invokes the operation completion
delegate. That completion resumes the HSL operation stream; only after the
application-data operation succeeds does the Swift program body update cached
state.

The exact 13-byte request and 12-byte response expose no sequence, CRC,
checksum, hash, nonce, authentication tag, or codec field. The analyzed bodies
copy/queue/slice the application payload and expose no cipher or key call on
this path. These are bounded observations about application-data programming,
not proof that recordings, PPCommon data, the satellite, BLE link layer, or
other HSL operations lack integrity or encryption.

## 5. State delivery and host persistence

After successful completion, the Swift body copies the original unprefixed
application `Data` into `CacheableState.applicationData` and calls the private
cached-state setter. That setter rebuilds `HaversineSatelliteState` and enters
the public state setter.

The public setter:

1. reads the old `Combine.CurrentValueSubject` value;
2. publishes the new state;
3. invokes `satelliteDidUpdateState:newState:oldState:` on each listener; and
4. when cached state changed, dispatches the cache protocol's
   `cacheState(_:for:)` requirement for this satellite UUID.

This remains the native delivery edge into the authoritative round_007 Kotlin
listener override/body 9.

The wrapper-used `HaversineEnvironment` initializer constructs
`HaversineUserDefaultsCache`. Its store body JSON-encodes the entire
`CacheableState` and writes the resulting `NSData` to standard
`NSUserDefaults` under `HaversineSatelliteState_` plus `UUID.uuidString`. The
fetch body reads the same key and JSON-decodes it when a satellite is rebuilt.
The public `applicationData` getter returns a copied Foundation `Data` value
from that cached state.

Observation: these bodies prove host persistence of application data. They do
not establish that the bytes are secret, are a key, are shared with the ring,
are used by a cipher, or survive any particular reset/removal lifecycle.

## 6. Device and both simulator slices

The comparison covers every object and symbol, not only the functions selected
for narrative discussion:

- all three slices have the same 37 object-member names;
- all 4,910 linkable `(member, symbol)` definitions are identical across
  device ARM64, simulator ARM64, and simulator x86_64;
- the device and simulator ARM64 slices have an identical set of all 9,418
  definition records; their only undefined-symbol-set difference is 16
  device-only `___chkstk_darwin` stack-probe imports;
- x86_64 has fewer architecture-local labels/thunks, but no missing linkable
  definition;
- every relevant named body exists in all three slices, and after excluding ARC
  retain/release and the device stack probe, each relevant function has the same
  direct-call target multiset on all three architectures;
- every selected `TelestoController.o` ARM64 body is byte-identical between
  device and simulator, including add, queue/start, request packing, outbox
  processing, send callbacks, response receive, error handling, and completion;
- x86_64 uses different machine instructions and sizes but has the same DWARF
  layouts/enums and functional call edges. Complete x86_64 disassembly for the
  relevant controller bodies is persisted rather than inferred from ARM64.

The large CoreBluetooth adaptor bodies differ in size because of target/ARC
code generation. Their functional call targets, selected UUIDs, raw write-type
argument, maximum-write-length query, chunking calls, completion calls, and
CoreBluetooth selectors agree. No material semantic difference was found in
the repaired bounded path. This does not claim whole-library instruction
identity or resolve the broader recording path.

## 7. Observations, inferences, and unknowns

### Observations (direct evidence; high confidence)

- Exact round_008 component/publication/variant/target/file identities and all
  three implementation slices revalidate before analysis.
- `_TelestoController_addOperation` resolves uniquely to `TelestoController.o`
  in every slice; its caller and all direct local callees are recorded.
- The application-data operation is `ERASE_AND_PROGRAM_MEMORY` at address
  `0x40000000`, offset `0`, with a copied payload prefixed by its total
  four-byte little-endian length.
- Telesto control uses a packed 13-byte type/address/offset/length request;
  payload bytes are sent separately through a second outbox.
- The controller has per-channel pending-confirmation state and consumes a
  packed 12-byte error/info/length response before completion.
- All relevant HSL transport bridges and CoreBluetooth adaptor bodies are local
  and resolved; only the Objective-C/CoreBluetooth framework dispatch is
  external to these exact archives.
- Successful completion updates listener-visible state and persists the
  original unprefixed application bytes in UUID-keyed UserDefaults cached state.

### Inferences (supported linkage, stated separately)

- The round_007 local wrapper reaches this exact program body because its
  serialized selector maps through admitted Objective-C metadata to the native
  thunk/core.
- The private state setter's cache witness call resolves to
  `HaversineUserDefaultsCache.cacheState` because the requirement and concrete
  conformance tables are present in the same archive.
- The bytes handed to CoreBluetooth on this application-data path preserve the
  controller's request/data bytes except for the directly observed Foundation
  copying and maximum-write-length chunk boundaries. No selected body contains
  an intervening transformation.

### Unknown / prohibited conclusions

- PPCommon construction/interpretation of `programSatelliteWithUserID` and
  `applicationDataUserId` remains unknown. PPCommon was not acquired or
  analyzed here.
- Recording storage/transmission representation, audio codec, audio framing,
  sample rate, and recording reconstruction remain unresolved by this bounded
  application-data trace.
- Application/storage encryption, BLE link security, secret derivation,
  application-data cryptographic meaning, and remote persistence/lifetime
  remain unresolved.
- The 13-byte request and 12-byte response are Telesto operation records for the
  traced programming path. They must not be promoted into a complete recording
  protocol description.
- CoreBluetooth and the satellite firmware remain outside the HSL archive
  boundary. No claim is made about what occurs after `writeValue` dispatch or
  on the ring.

## 8. Bounded conclusion and next dependency

The round_009 defect is repaired: the carrier no longer treats a resolvable
symbol as external, and its validator cannot regress silently. The exhaustive
archive map proves that the Phase 3-linked application-data path continues
through `TelestoController.o`, a concrete 13-byte request/separate-data queue,
locally resolved transport bridges, CoreBluetooth chunking, a 12-byte response,
and completion-driven state persistence.

This narrows HSL behavior without overreaching. It does not resolve PPCommon,
the recording codec/framing path, recording encryption, or the persistent
shared secret hypothesis. Those remain separate outstanding increments requiring
their own provenance-closed implementation evidence.
