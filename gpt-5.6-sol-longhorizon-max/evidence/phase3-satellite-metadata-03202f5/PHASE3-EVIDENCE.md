# Phase 3 KLIB evidence: `haversineSatelliteLibrary` metadata boundary

Version: `03202f5`
Evidence carrier: `./evidence/phase3-satellite-metadata-03202f5/`
Starting point: the audited Phase 2 `ByteArray -> PPCommon -> PPAudioTimeline -> MultipartCollection -> TransferComplete` trace
Scope: the complete KLIB-visible `haversine-cinterop-haversineSatelliteLibrary` signature/call census; every local cross-reference connected to collection transfer, registration/pending discovery, application data, or satellite-state delivery; and an exhaustive bounded byte search of both canonical KLIBs and both audited extracted trees

Classification rule: **Verified** means decoded from both canonical KLIBs and asserted by `decode_phase3.py`. **Inferred** is reserved for a conclusion that follows from verified facts but is not itself serialized. **Unresolved** marks behavior hidden behind an unavailable implementation or outside this bounded metadata set. A bounded zero-hit result is never promoted to a whole-library absence claim.

## 1. Reproduction method and authoritative inputs

Run:

```sh
python3 -B ./evidence/phase3-satellite-metadata-03202f5/decode_phase3.py
```

Compare deterministic output:

```sh
cmp \
  ./evidence/phase3-satellite-metadata-03202f5/decoder-output.txt \
  <(python3 -B ./evidence/phase3-satellite-metadata-03202f5/decode_phase3.py)
```

**Verified:** the saved decoder uses only Python’s standard library and the audited Phase 2 decoder. It performs binary/text reads, hashing, protobuf/IR decoding, assertions, and stdout/stderr output; it contains no file-write, subprocess, or network mechanism.

| Carrier | Bytes | Lines | SHA-256 |
|---|---:|---:|---|
| `decode_phase3.py` | 163,871 | 3,609 | `e1424ec3839f9aabe9334eaa952cbccfe6b2e1c164f60c78209a5880eaaa1018` |
| `decoder-output.txt` | 137,558 | 990 | `cfb432b80a99f9746ee0c2fd2536bca705bf893011893f1bb813fbcb40de4803` |

The decoder requires these audited predecessor identities before doing any Phase 3 work:

- `decode_phase2.py`: `f3ac774163499bdc504c8816bc06799974225f46b4bcbe83de3891f9f93ee60e`
- `PHASE2-EVIDENCE.md`: `13fc02e245777061e09ddfbeb53288f4cc585f2d85c48af093c476f8312705ad`

It then independently requires both canonical archives and target manifests:

| Target | Canonical archive SHA-256 | Manifest bytes / SHA-256 | `native_targets` |
|---|---|---|---|
| iOS ARM64 | `4f14675b857cff246dbc8ad607c3003972cc04506823e5ab40a42055eb7ec576` | 1,402 / `815e66763c687e47b010740cee22cb4ccd76f976df29b7cde212d7e12d2ffe6d` | `ios_arm64` |
| iOS Simulator ARM64 | `9ba0534f81762d59c2e73b24f053933836fe10cbdf7497d578f8e950f53e46a7` | 1,412 / `1c155ad06eb6769aedd7feea41c70a2d4fff98a463e46050906b36e01a4168ad` | `ios_simulator_arm64` |

## 2. Cross-target corpus and identity

**Verified:** the seven IR files decoded in this increment are byte-identical across targets:

| KLIB-relative entry | Bytes | Common SHA-256 |
|---|---:|---|
| `ir/fileEntries.knf` | 6,725 | `e3fd608497deb8a2e9050341b3204bc9b69a79f5f4196d4dd64a3f1cc59a7492` |
| `ir/strings.knt` | 43,969 | `22aa21d375229618e52c5cbbb485b5a825acd2d2f117f49bd3b4ab1c435a5cfa` |
| `ir/debugInfo.knd` | 43,779 | `3120a9356ed31e3c33193482ddd25561d2ccca8c4a4f43dfb44f84fdd186658e` |
| `ir/signatures.knt` | 60,250 | `57bf932f808ec128b9d21e45499db57ae5314c9133c504ff9980b478ef8889a1` |
| `ir/types.knt` | 8,905 | `f50948ff5a95bb44a327b8a6d267767c0b626f3bb8c5d4467998c361a9a813d7` |
| `ir/irDeclarations.knd` | 40,668 | `651eff0de63b70664ef55aef3b3a37ab03c5d0b321470f6eae0223d61276619a` |
| `ir/bodies.knb` | 141,926 | `e27eb1b9ee91a07718f11c4104de6a7d3260d7ee2162df29a1b011976b1b9fdf` |

**Verified:** searching only the exact `coredevices.haversine` metadata records for the literal `HaversineSatelliteLibrary` selects one contiguous eight-record set, byte-identical across targets:

| KLIB-relative metadata record | Bytes | Common SHA-256 |
|---|---:|---|
| `linkdata/package_coredevices.haversine/15_haversine.knm` | 559 | `88bc402caa288fdd438fc2b1ff7130743731798920e430cfcd47f53615400a20` |
| `linkdata/package_coredevices.haversine/16_haversine.knm` | 629 | `430fc38dbaffb461edf49c1c83af8be20a53ce5f6c1c6239f76b30943695625a` |
| `linkdata/package_coredevices.haversine/17_haversine.knm` | 1,034 | `73bc2cd3dfa13dbca2a728b4c178689bed44033b1497a2b77c56fd7ac84a65e4` |
| `linkdata/package_coredevices.haversine/18_haversine.knm` | 466 | `ff8c1c3aaaa32d9bae970f5163e26615731d4dd320213d4fe8401ff50469fa16` |
| `linkdata/package_coredevices.haversine/19_haversine.knm` | 354 | `b4627483ec4163809753094967f12d9b2ed36ebe6976aefa25c45fc02df687b7` |
| `linkdata/package_coredevices.haversine/20_haversine.knm` | 583 | `9d21aeb147a716840361926c43095506bf16e7522634e2bbf2afad4e72eb2e2e` |
| `linkdata/package_coredevices.haversine/21_haversine.knm` | 2,914 | `6895a4d64e4a5da43b261819f5646998ff820c49eadfc5c45af60802cd292da3` |
| `linkdata/package_coredevices.haversine/22_haversine.knm` | 581 | `8915d7ade3626231feda73870e6c06baeb8d76127fdcf2d099d4c0368382abb1` |

Their matching IR source records are file indexes 17 through 24. Exact `ir/fileEntries.knf` record ranges are `[3543,3767)`, `[3775,3956)`, `[3964,4229)`, `[4237,4389)`, `[4397,4540)`, `[4548,4762)`, `[4770,5708)`, and `[5716,5940)` respectively. The complete serialized paths are printed in `decoder-output.txt`.

**Verified:** both targets decode to the same asserted Phase 3 semantic summary. Across these eight source chunks there are 137 HSL signature records, 115 unique resolved HSL signatures, 67 HSL call records, and 45 unique called HSL signatures. Scanning every source chunk recovers 427 local functions/accessors/constructors and zero declaration whose resolved signature begins `HaversineSatelliteLibrary.`. “Same asserted summary” is a cross-target statement, not a claim that unavailable HSL/PPCommon implementations were recovered.

### Complete HSL signature/call census reconciliation

The repaired census is bounded by the complete serialized local IR, not a selected name list:

- all 3,631 signature records in all 29 indexed source tables of `ir/signatures.knt` are resolved; exact prefix `HaversineSatelliteLibrary.` selects 137 records / 115 unique members;
- every decodable call or constructor expression in all 622 records of `ir/bodies.knb` is scanned; this finds 67 HSL call expressions / 45 unique called members;
- direct top-level and embedded-listener override fields are reconciled separately, yielding 25 HSL override edges; and
- the remaining 70 HSL members with no local call expression are printed individually as explicit bounded zero-local-caller results. For an external callback or type symbol, zero local calls is expected and does not imply that the missing HSL implementation never invokes or uses it.

`decoder-output.txt`, under `COMPLETE HSL SIGNATURE/CALL CENSUS RECONCILIATION`, persists one entry for every unique member. Each entry contains every signature record (source index, signature ID, byte range, debug name), every local call site (source/body/range), every recovered override edge, its local-call count, and one of these asserted dispositions:

| Disposition | Unique members | Justification |
|---|---:|---|
| include: satellite/manager/listener/programming/state | 26 | Direct satellite registration or state-delivery surface |
| include: advertisement registration/state | 6 | Permission-wrapper or nearby-state input |
| include: registration permission | 3 | Advertisement/satellite admission during pending programming |
| include: manager environment setup | 2 | Environment type/constructor that installs delegates |
| include: state-wrapper incidental | 5 | Platform-version members read by the delivered-state wrapper |
| exclude: collection boundary/policy | 11 | Already traced transfer callback/range/eligibility surface, not registration/application data |
| exclude: debug reporting | 18 | Core-dump/reboot/debug surface |
| exclude: firmware/sensor update | 11 | Update-only surface |
| exclude: logging | 8 | Logging adapter surface |
| exclude: error adapter | 4 | Generic Swift-error wrapper outside the application-data programming callback |
| exclude: interop object scaffold | 21 | Generated `equals`/`hashCode`/`toString` protocol bridge members |

The 42 included members and 73 justified exclusions sum to all 115 unique census entries. In particular, the included set now covers `HaversineSatellite.addListener`, `.removeListener`, `.state`, `HaversineSatelliteStateListenerProtocol.satelliteDidUpdateState`, every HSL state getter used by `KMPHaversineSatelliteState`, both programming names, the manager discovery path, and the advertisement/permission path. No unmatched or silently dropped HSL member remains within this bounded signature/call census.

### Exact bounded whole-corpus search

The repaired decoder now searches, separately for each target:

1. every byte of the raw canonical `.klib` stream (135,410 iOS ARM64 bytes; 135,476 Simulator ARM64 bytes);
2. every byte of all 40 regular ZIP members after decompression, bounded by the complete 50-entry archive inventory (370,691 and 370,701 uncompressed bytes respectively); and
3. every byte of all 40 corresponding regular files under the audited extracted `default/` root.

The matching rule is case-insensitive ASCII substring search with overlapping matches retained. Every decompressed member is asserted byte-equal to its extracted counterpart before its offsets are reused. The normalized results are identical across targets. `decoder-output.txt` saves every term, positive/negative count, member path, and zero-based member/extracted byte offset.

Positive result counts are:

| Term | Occurrences | Files |
|---|---:|---:|
| `applicationData` | 38 | 4 |
| `applicationDataUserId` | 6 | 3 |
| `programWithApplicationData` | 3 | 3 |
| `programSatelliteWithApplicationData` | 3 | 3 |
| `programSatelliteWithUserID` | 3 | 3 |
| `userId` | 22 | 6 |
| `pendingProgramming` | 16 | 4 |
| `PendingProgrammingOperation` | 4 | 3 |
| `satelliteProgrammingUpdates` | 5 | 3 |
| `ProgrammingUserId` | 4 | 3 |
| `PPRingUser` | 6 | 3 |
| `PPRingApplicationData` | 18 | 3 |
| `fingerprintMatchesUserId` | 5 | 3 |
| `cacheableStateFingerprint` | 10 | 3 |
| `discoveredSatellites` | 3 | 2 |
| `satelliteManagerDidDiscoverSatellite` | 2 | 2 |
| `shouldHandleAdvertisement` | 7 | 4 |
| `pairedSatelliteIdProvider` | 10 | 4 |
| `HaversineSatelliteState` | 14 | 5 |
| `HaversineSatelliteStateListenerProtocol` | 1 | 1 |
| `KMPHaversineSatelliteState` | 7 | 4 |
| `satelliteDidUpdateState` | 2 | 2 |
| `addListener` | 6 | 3 |
| `removeListener` | 4 | 2 |
| `lastAdvertisement` | 15 | 4 |
| `inCollectionState` | 7 | 3 |
| `inFailSafeMode` | 7 | 3 |
| `platformVersions` | 6 | 2 |
| `truncatedCollectionCount` | 6 | 3 |
| `serialNumber` | 8 | 3 |
| `30s` | 1 | 1 |

Representative exact hits include `programSatelliteWithApplicationData` at `ir/strings.knt` byte 37,187 and `21_haversine.knm` byte 696; `programWithApplicationData` at 37,353 and 2,351; `programSatelliteWithUserID` at 38,087 and 956; and `applicationDataUserId` at `ir/strings.knt` bytes 39,880/39,918/40,392 and `22_haversine.knm` byte 300. The state-delivery vocabulary above is an explicit addition to the earlier search set; `decoder-output.txt` saves every matching member/file offset, including the single `30s` occurrence. These raw substring offsets complement, but do not replace, declaration/signature/body/call decoding.

The exact negative terms saved by the decoder include `registration`, `register`, `registrationToken`, `pairing`, `bonding`, `pairingSecret`, `sharedSecret`, `persistentSecret`, `secret`, Keychain/Security-framework and UserDefaults terms, SQLite/preferences terms, encrypt/decrypt/nonce/cipher terms, named symmetric/hash/KDF/key-exchange algorithms, and explicit private/public/symmetric/device-secret terms. All have zero raw-archive and member/extracted hits under that exact matching rule. This is only a result for the supplied bytes and terms; it is not evidence about absent dependency implementations.

## 3. Exact dependency coordinate and authoritative-input lead

**Verified:** both manifests contain exactly one raw dependency token at manifest bytes `[1072,1149)`:

```text
io.github.coredevices.haversine\:haversine-cinterop-haversineSatelliteLibrary
```

The unescaped coordinate is:

```text
io.github.coredevices.haversine:haversine-cinterop-haversineSatelliteLibrary
```

**Verified:** the KLIB `depends` entry serializes dependency names, not a version for this cinterop coordinate. The `03202f5` version of the enclosing Haversine artifact must not be silently assigned to this dependency.

**Unresolved / future acquisition candidate:** the exact coordinate is an authoritative-input lead only. An authoritative dependency-resolution record must first pin its version and artifact identity; an implementation-bearing framework, library, source archive, or other real provider would then be needed before claiming its internals. No speculative artifact was downloaded in Phase 3.

## 4. Collection-transfer linkdata declarations and types

**Verified:** `17_haversine.knm` contains `coredevices.haversine.IOSHaversineTransferDelegate` at class bytes `[781,1003)`. Its decoded supertypes are `platform.darwin.NSObject` at type bytes `[936,938)` and `HaversineSatelliteLibrary.HaversineCollectionTransferDelegateProtocol` at `[940,942)`.

Its four protocol-facing methods are:

| Function bytes | Decoded signature |
|---:|---|
| `[805,832)` | `collectionTransferDidFailWith(error: HaversineSatelliteLibrary.HaversineSwiftError, collectionIndex: kotlin.UShort, satelliteId: platform.Foundation.NSUUID): kotlin.Unit` |
| `[834,861)` | `collectionTransferDidFinishWith(data: platform.Foundation.NSData, collectionIndex: kotlin.UShort, satelliteId: platform.Foundation.NSUUID): kotlin.Unit` |
| `[863,884)` | `firstCollectionToTransferIn(range: kotlinx.cinterop.CValue<HaversineSatelliteLibrary.TelestoStoredCollectionIndexes>, for: platform.Foundation.NSUUID): kotlin.UShort` |
| `[886,907)` | `willTransferCollectionsIn(range: kotlinx.cinterop.CValue<HaversineSatelliteLibrary.TelestoStoredCollectionIndexes>, for: platform.Foundation.NSUUID): kotlin.Unit` |

For the completion callback, raw parameter records are `data` `[838,842)`, `collectionIndex` `[844,848)`, and `satelliteId` `[850,854)`. Their type-table records are `NSData` `[986,988)`, `UShort` `[980,984)`, and `NSUUID` `[944,946)`.

The same types independently resolve in the IR type table at file index 19: `NSData` type 12 at `ir/types.knt` `[4462,4469)`, `UShort` type 8 at `[4434,4441)`, `NSUUID` type 1 at `[4381,4388)`, and `CValue<TelestoStoredCollectionIndexes>` type 16 at `[4490,4500)`.

Raw metadata string anchors include:

- `17_haversine.knm` string 6 `HaversineSatelliteLibrary` at `[87,112)`;
- string 7 `HaversineCollectionTransferDelegateProtocol` at `[114,157)`;
- string 26 `collectionTransferDidFinishWith` at `[436,467)`;
- string 21 `collectionIndex` at `[381,396)`;
- string 22 `UShort` at `[398,404)`;
- string 28 `NSData` at `[475,481)`;
- string 34 `TelestoStoredCollectionIndexes` at `[546,576)`.

## 5. Environment registration and callback-to-Phase-2 trace

**Verified:** manager source index 23 owns `environment: HaversineSatelliteLibrary.HaversineEnvironment` in `21_haversine.knm` property bytes `[1709,1719)` and `wrap: HaversineSatelliteLibrary.HaversineSatelliteManager` at `[1721,1728)`. The environment initializer is body 66, `ir/bodies.knb` `[112503,112952)`; it calls `HaversineEnvironment.<init>` at byte 112,503 with:

- `IOSHaversineTransferDelegate(this::getSatellite, transferDelegate)`;
- `IOSHaversinePermissionsDelegate(permissionsDelegate)`;
- `IOSHaversineDebugDelegate(debugDelegate)`;
- the update delegate;
- the two hardware-version values converted to `UByte`.

The `this::getSatellite` function-reference record is at byte 112,540. Manager wrapper initializer body 82 `[119528,119593)` calls `HaversineSatelliteManager.<init>(environment)` at 119,528.

**Verified:** serialized override-symbol fields directly bind the local methods to HSL protocol members:

| Override field bytes | Local method | External member |
|---:|---|---|
| `[25622,25624)` | `IOSHaversinePermissionsDelegate.shouldTransferCollectionsOn` | `HaversinePermissionsDelegateProtocol.shouldTransferCollectionsOn` (signature 33) |
| `[30040,30042)` | `IOSHaversineTransferDelegate.collectionTransferDidFailWith` | `HaversineCollectionTransferDelegateProtocol.collectionTransferDidFailWith` (signature 35) |
| `[30140,30142)` | `IOSHaversineTransferDelegate.collectionTransferDidFinishWith` | `HaversineCollectionTransferDelegateProtocol.collectionTransferDidFinishWith` (signature 47) |
| `[30222,30225)` | `IOSHaversineTransferDelegate.firstCollectionToTransferIn` | `HaversineCollectionTransferDelegateProtocol.firstCollectionToTransferIn` (signature 66) |
| `[30309,30312)` | `IOSHaversineTransferDelegate.willTransferCollectionsIn` | `HaversineCollectionTransferDelegateProtocol.willTransferCollectionsIn` (signature 74) |

**Verified:** completion callback body 6 is `ir/bodies.knb` `[81022,81299)`. At byte 81,039 it calls the local common delegate with this serialized argument flow:

```text
commonTransferDelegate.collectionTransferDidFinish(
    data.toByteString().toByteArray(),
    collectionIndex.toInt(),
    KMPHaversineSatellite(getSatellite(satelliteId))
)
```

The nested calls are `ByteString.toByteArray` at 81,096, `toByteString` at 81,109, `UShort.toInt` at 81,156, and `KMPHaversineSatellite.<init>` at 81,193. This is the immediate upstream carrier for the Phase 2 event `ByteArray`.

**Verified local behavior:** the callback body has the above conversion and dispatch calls; it contains no in-body parser, packet assembler, codec, crypto, or resampler call.

**Unresolved helper boundary:** `toByteString` and `ByteString.toByteArray` resolve to external dependency signatures, so their implementations are not claimed. More importantly, the supplied HSL metadata does not show how the library produced the callback’s opaque `NSData` before invoking the protocol.

## 6. Registration and application-data programming/state path

This section repairs the prior carrier’s material omission. The symbols below were present in the canonical metadata/IR but were not decoded or incorporated into the original Phase 3 conclusions.

### Public/local declarations and the HSL programming boundary

**Verified linkdata declarations in `21_haversine.knm`:**

| Function bytes | Decoded signature |
|---:|---|
| `[1560,1587)` | `programSatelliteWithApplicationData(satellite: HaversineSatelliteLibrary.HaversineSatellite, applicationData: platform.Foundation.NSData, continuation: kotlin.coroutines.Continuation<kotlin.Unit>): kotlin.Unit` |
| `[1601,1623)` | `programSatelliteWithUserID(satelliteId: kotlin.String, userId: kotlin.String): kotlin.Result<kotlin.Unit>` |

The first function’s raw parameter records are `satellite` `[1564,1568)`, `applicationData` `[1570,1574)`, and `continuation` `[1576,1580)`; their type records are `[1819,1821)`, `[1861,1863)`, and `[1865,1871)`. The user-ID method’s two `String` parameters are `[1605,1609)` and `[1611,1615)`, sharing type record `[1917,1919)`; its `Result<Unit>` return type is `[1909,1915)`.

**Verified IR anchors at source index 23 (`KMPHaversineSatelliteManager.ios.kt`):**

| Local symbol | Signature record | `IrFunction` | Body |
|---|---:|---:|---:|
| `programSatelliteWithApplicationData` | ID 643, `ir/signatures.knt` `[51739,51763)` | 38,140 | body 88, `ir/bodies.knb` `[121081,121494)` |
| `programSatelliteWithUserID` | ID 822, `[53799,53824)` | 38,478 | body 113, `[132852,133301)` |
| `startScanning` | ID 677, `[52242,52267)` | 38,430 | body 105, `[129635,129756)` |

HSL’s external member `HaversineSatellite.programWithApplicationData` is signature ID 654 at `ir/signatures.knt` `[51883,51908)`, debug name `objc:programWithApplicationData:completionHandler:`. Local body 88 calls it at expression bytes `[121374,121494)` with the exact decoded shape:

```text
HaversineSatellite.programWithApplicationData(
    satellite,
    applicationData,
    completionHandler
)
```

Before that call, body 88 sends `SatelliteStatus.ProgrammingUserId.InProgress`; completion lambda body 87 `[119975,121081)` maps a null `NSError` to `Completed` and success-resume, or a non-null error to `Failed` and failure-resume. These local status/continuation mechanics are visible. HSL’s programming implementation, what it transmits, and what it persists are not.

**Exact naming reconciliation:** `programSatelliteWithApplicationData` is the local `KMPHaversineSatelliteManager` bridge and has two local call expressions, at `[121951,122096)` and `[130260,130378)`. `programWithApplicationData` is the distinct external `HaversineSatellite` member called once by that bridge, at `[121374,121494)`. An exact-name scan of all 427 recovered local declarations finds zero local declaration named `programWithApplicationData`. The earlier shorthand must therefore not be used as an alias for the local helper.

### Caller user ID to opaque `NSData`

`programSatelliteWithUserID` enters coroutine worker body 112 `[130830,132852)`. The saved call and function-expression anchors establish this local sequence:

```text
ringUser = PPCommon.PPRingUser_init(userId)                 // [131583,131621)
now = time(NULL).toUInt()                                   // time [131667,131701)
appData = PPCommon.PPRingApplicationData_init(ringUser, now)// [131741,131801)
size = PPCommon.PPRingApplicationData_serializedSize(appData)// [131847,131885)
bytes = ByteArray(size)
PPCommon.PPRingApplicationData_serialize(appData, bytes, size)// body 107 [129903,130043)
nsData = NSData.dataWithBytes(bytes, bytes.size)
uuid = NSUUID(satelliteId)
satellite = wrap.discoveredSatellites[uuid]                 // HSL [132232,132294)
```

If the satellite is already in `discoveredSatellites`, body 108 `[130244,130378)` calls the local NSData helper at `[130260,130378)`. Otherwise, the 15-second timeout path saves `PendingProgrammingOperation(NSUUID, NSData, Continuation<Unit>)` at `[130513,130597)`. The pending carrier’s linkdata class bytes are `[2669,2881)`; its properties are exactly `satelliteId: NSUUID` `[2804,2811)`, `applicationData: NSData` `[2813,2820)`, and `continuation: Continuation<Unit>` `[2822,2829)`.

**Direct observation:** the KLIB-visible initializer inputs are caller `userId` and a `time(NULL)`-derived value. No key/secret/random/key-exchange parameter is passed by this local path. **Boundary:** PPCommon’s initializer/size/serialize implementations are signature-only, so their byte layout and any hidden behavior are not claimed.

### Pending discovery and advertisement permission cross-references

`startScanning` links to callbackFlow body 104 `[124183,129635)`, which embeds a local HSL listener class at `IrClass` bytes `[124247,128728)`. Its method `satelliteManagerDidDiscoverSatellite` is `IrFunction` byte 124,318, body 95 `[122179,122567)`, with a serialized override field `[124406,124409)` to `HaversineSatelliteManagerListenerProtocol.satelliteManagerDidDiscoverSatellite` (external signature 696 at `[52405,52431)`).

Listener body 95 reads `pendingProgramming` and links to body 94 `[121790,122179)`. Body 94 compares `HaversineSatellite.id` at `[121843,121880)` with `PendingProgrammingOperation.satelliteId`, invokes `programSatelliteWithApplicationData` at `[121951,122096)` when they match, and clears the pending property. HSL scan setup body 98 calls `addListener` `[123155,123238)` and `scanForSatellitesWithCompletionHandler` `[123248,123373)`; cleanup body 103 calls `removeListener` `[123707,123790)` and `stopScanning` `[123995,124057)`.

The manager’s `permissionsDelegate` initializer body 64 `[112280,112434)` captures a pending-ID provider lambda body 63 `[111721,112280)`. That lambda reads the pending operation at `[111834,111874)` and exposes its UUID string. The iOS permission adapter has two additional audited override edges omitted from the earlier carrier:

| Override bytes | Local callback | HSL protocol member |
|---:|---|---|
| `[25494,25496)` | `shouldHandleAdvertisement` | `HaversinePermissionsDelegateProtocol.shouldHandleAdvertisement` |
| `[25558,25560)` | `shouldHandleSatellite` | `HaversinePermissionsDelegateProtocol.shouldHandleSatellite` |

`shouldHandleAdvertisement` adapter body 3 `[80127,80253)` wraps the HSL advertisement and calls common policy body 24 `[37396,40300)`. That wrapper reads HSL `id`, `name`, `date`, `rssiObjc`, and `cacheableStateFingerprint` in property-initializer bodies 1/3/5/7/9 at call offsets 82,361, 82,463, 82,570, 82,704, and 82,993. Only local `id` and `cacheableStateFingerprint` participate in the decoded policy; name/date/RSSI are incidental eager wrapper population. The policy compares advertisement ID with the pending-programming ID at expression `[38197,38318)` and also calls the distinct local `fingerprintMatchesFailsafe` helper. `shouldHandleSatellite` stores the wrapped satellite in the local `lastRing` state flow.

This is registration/discovery coordination by identifiers and an opaque fingerprint field. It is not evidence that any of those values are cryptographic secrets.

### Satellite listener/state delivery and `KMPHaversineSatelliteState` construction

`20_haversine.knm` exposes `KMPHaversineSatellite.state` at property bytes `[480,493)` with type `StateFlow<KMPHaversineSatelliteState?>` at `[537,543)`. In source index 22 (`KMPHaversineSatellite.ios.kt`), the property is signature ID 35 / `ir/signatures.knt` `[37755,37777)`, `IrProperty` 35,775, backing field 35,794, lazy initializer body 13 `[89633,89691)`, and getter ID 233 / `[40315,40334)`, `IrFunction` 35,814, body 14 `[89691,89829)`.

The saved function-expression links make the full delivery chain explicit:

```text
state lazy initializer body 13
  -> stateIn/callbackFlow builder body 12 [89312,89633)
     -> embedded listener flow body 11 [84717,89312)
        -> awaitClose cleanup body 10 [84627,84717)
```

Body 12 calls `callbackFlow` at `[89361,89438)` and `stateIn` at `[89342,89627)`. Its initial value is constructed at `[89524,89621)` as:

```text
KMPHaversineSatelliteState(
    wrap.state,   // HaversineSatellite.state [89541,89599)
    true
)
```

Body 11 declares the embedded listener class at `IrClass` `[84775,89107)`. Its `satelliteDidUpdateState(satellite,newState,oldState)` method is `IrFunction` 84,840, signature ID 55, body 9 `[84161,84627)`. Override bytes `[84934,84937)` bind it to external signature ID 82, `HaversineSatelliteStateListenerProtocol.satelliteDidUpdateState` at `ir/signatures.knt` `[38329,38352)`. The callback has zero local call expressions because it is an external-protocol entry point; the override edge is its local dispatch evidence.

The listener flow constructs the listener at `[89115,89135)`, calls `HaversineSatellite.addListener` at `[89151,89227)`, and registers `awaitClose` at `[89235,89312)`. Cleanup body 10 calls `HaversineSatellite.removeListener` at `[84641,84717)`. This accounts for all three auditor-named HSL members and the callback edge.

On each callback, body 9 reads `HaversineSatellite.lastAdvertisement` at `[84223,84257)` and its `HaversineAdvertisement.date` at `[84209,84263)`, reads `Clock.System.now` at `[84298,84332)`, and constructs the updated wrapper at `[84395,84615)`. The exact decoded Boolean is `(now - lastAdvertisement.date) <= Duration.parse("30s")`; string ID 93 is the literal `30s` at `ir/strings.knt` `[28353,28356)`. The wrapper containing the callback’s `newState` and this Boolean is emitted through `ProducerScope.trySend` at `[84356,84621)`.

Source index 24 declares `KMPHaversineSatelliteState.<init>(wrap: HaversineSatelliteState, _nearby: Boolean)` as signature ID 1 / `[54950,54972)`, `IrFunction` 38,719, body 0 `[133517,133571)`. Its `wrap` field initializer body 1 `[133571,133587)` stores constructor symbol 516; `_nearby` initializer body 3 `[133648,133664)` stores symbol 1,028. Thus both the initial and callback paths carry the actual HSL state object into the wrapper; this is not inferred from property names alone.

The associated wrapper getter bodies are all persisted:

| Local getter/body | Direct source |
|---|---|
| `isInCollectionState`, body 5 `[133725,133811)` | `HaversineSatelliteState.inCollectionState` `[133749,133805)` |
| `isNearby`, body 6 `[133811,133878)` | local `_nearby` field getter `[133835,133872)` |
| `isInFailsafeMode`, body 7 `[133878,133964)` | `HaversineSatelliteState.inFailSafeMode` `[133902,133958)` |
| `firmwareVersion`, body 9 `[134114,134287)` | `platformVersions` `[134162,134218)` and lambda body 8 major/minor calls `[133998,134035)` / `[134051,134088)` |
| `truncatedCollectionCount`, body 10 `[134287,134392)` | HSL count `[134324,134380)` followed by `UByte.toInt` `[134311,134386)` |
| `serialNumber`, body 11 `[134392,134478)` | HSL serial `[134416,134472)` |
| `applicationDataUserId`, bodies 12–16 | HSL application data plus the PPCommon decode described next |

The bounded all-body local-call census finds exactly two calls to the state wrapper constructor (initial body 12 and update body 9), and zero calls to the public/local `KMPHaversineSatellite.state` getter or `applicationDataUserId` getter. Those zero results mean no caller is serialized in these 622 local bodies; they do not mean external consumers cannot call the exported properties.

### HSL state `applicationData` to local `applicationDataUserId`

`22_haversine.knm` exposes local `applicationDataUserId: kotlin.String?` at property bytes `[505,518)` with type bytes `[543,547)`. In IR, the property signature is ID 56 at `[55722,55745)`, `IrProperty` byte 39,296, backing field 39,315, lazy initializer body 15 `[135460,135517)`, and getter signature ID 102 at `[56357,56376)`, `IrFunction` byte 39,335, body 16 `[135517,135653)`.

The lazy initializer links through body 14 `[135109,135460)` to decode body 12 `[134478,135066)`. HSL’s external `HaversineSatelliteState.applicationData` is signature ID 68 at `[55845,55869)`, debug name `objc:applicationData`; body 12 calls it at `[134514,134572)`, and the call’s IR type record is `NSData` at `ir/types.knt` `[8311,8319)`. The local decode is:

```text
data = wrap.applicationData
rc = PPCommon.PPRingApplicationData_deserialize(outStruct, data.bytes, data.length)
if (rc == 0) outStruct.user.uid.toKString() else null/error path
```

Exact calls are deserialize `[134674,134839)`, `PPRingApplicationData_t.user` `[134965,135002)`, `PPRingUser_t.uid` `[134951,135010)`, and `toKString` `[134937,135016)`. This directly observes user-data structure and round-trip intent, not a secret’s value, lifetime, storage, or cryptographic role.

### User-fingerprint wrapper and hypothesis effect

Source index 25 declares `coredevices.haversine.fingerprintMatchesUserId` at `IrFunction` 39,445, signature ID 8 / `[56569,56590)`, body 1 `[135746,135846)`. It calls external `PPCommon.PPRingApplicationData_fingerprintMatchesUserId(fingerprint.toUInt(), userId)` at `[135770,135840)`. Exhaustive local call decoding finds zero calls to this local wrapper. The active advertisement policy instead calls `fingerprintMatchesFailsafe` at `[37769,37803)`.

The exact local application/state caller census over all 622 bodies is:

| Local symbol | Call expressions | Sites |
|---|---:|---|
| `KMPHaversineSatelliteManager.programSatelliteWithApplicationData` | 2 | source 23/body 94 `[121951,122096)`; body 108 `[130260,130378)` |
| `KMPHaversineSatelliteManager.programSatelliteWithUserID` | 0 | explicit bounded zero-local-caller |
| `KMPHaversineSatelliteState.<init>` | 2 | source 22/body 9 `[84395,84615)`; body 12 `[89524,89621)` |
| `KMPHaversineSatellite.state::<get-state>` | 0 | explicit bounded zero-local-caller |
| `KMPHaversineSatelliteState.applicationDataUserId::<get-applicationDataUserId>` | 0 | explicit bounded zero-local-caller |
| `fingerprintMatchesUserId` | 0 | explicit bounded zero-local-caller |

These are local IR caller results only. `programSatelliteWithUserID` and property getters are public surfaces and may be invoked by code outside the supplied KLIB; the decoder does not turn a bounded zero into dead-code or whole-program absence.

**Verified:** application/user data exists; the local path serializes caller `userId` plus time-derived input, programs an opaque `NSData`, and later deserializes HSL state data to `user.uid`. The local pending carrier is an in-memory operation tuple, not a demonstrated persistent secret store.

**Not established:** serialized bytes, fingerprint algorithm/meaning, persistence location or lifetime, confidentiality, key generation/exchange, cryptographic use, and any connection to recording decoding. The missing HSL/PPCommon implementations block those claims. This evidence weakens the idea that the visible KLIB code explicitly creates or stores a secret, but it neither proves nor disproves hidden dependency or ring behavior. The persistent-shared-secret hypothesis remains unresolved.

## 7. Collection range, state, and permission members

**Verified:** `firstCollectionToTransferIn` body 8 `[81665,81789)` selects lambda body 7 `[81299,81665)`. The lambda reads `TelestoStoredCollectionIndexes.rangeStart` at byte 81,433 and `.rangeEnd` at 81,493, converts both `UShort` values to `Int`, creates a Kotlin `IntRange` with `until`, calls the common `firstCollectionToTransferInRange` at 81,347, and converts the result back through `toUShort` at 81,329.

**Verified:** `willTransferCollectionsIn` body 10 `[82137,82251)` selects lambda body 9 `[81789,82137)`. It reads the same range members at 81,900 and 81,964 and calls the common `willTransferCollectionsInRange` at 81,808.

**Verified:** `16_haversine.knm` decodes `shouldTransferCollectionsOn(satellite: HaversineSatelliteLibrary.HaversineSatellite): kotlin.Boolean` at function bytes `[541,556)`. Its local body 5 `[80381,80509)` calls `KMPHaversinePermissionsDelegate.shouldTransferCollections` at 80,405.

The directly connected common policy body 27 `[40593,41465)`:

- invokes `pairedSatelliteIdProvider()` at byte 40,673;
- lowercases the non-null paired identifier at 40,862;
- lowercases `satellite.id` and compares it with the paired identifier at 41,069/41,083;
- contains three serialized null constants (`[40799,40812)`, `[40823,40836)`, `[41036,41049)`), two `true` constants (`[40847,40860)`, `[41183,41196)`), and one `false` constant (`[41198,41211)`).

**Verified:** `pairedSatelliteIdProvider` is `kotlin.Function0<kotlin.String?>`; its manager metadata property is `[1625,1635)` with type bytes `[1777,1783)`. The boundary subset contains exactly three pairing-adjacent string records: manager IR string 5 at byte 31,843, accessor string 25 at 32,090, and `21_haversine.knm` string 5 at byte 72.

**Verified classification:** this exposed policy is case-normalized satellite-identifier matching for transfer eligibility. A nullable string identifier and equality check are not evidence of cryptographic pairing, BLE bonding, key derivation, or a persistent shared secret.

**Verified:** `22_haversine.knm` exposes the complete local state wrapper surface: `wrap`, `_nearby`, `isInCollectionState`, `isNearby`, `isInFailsafeMode`, `firmwareVersion`, `truncatedCollectionCount`, `serialNumber`, and `applicationDataUserId`, with exact property/type ranges printed in `decoder-output.txt`. Section 6 accounts for every construction/update body and every direct HSL getter call. This state surface supplies registration/application-data observations; it does not expose the missing HSL implementation that constructs the underlying state.

## 8. `samples`, `sampleRate`, audio, and framing boundary

**Verified:** the original transfer-boundary vocabulary subset comprises every string in the eight HSL-reference KNMs, every IR string in matching source chunks 17–24, and all 115 unique resolved HSL signatures. Under the exact recorded case-insensitive patterns, it has zero hits for:

- `sample`, `samples`, `sampleRate`, `sampleCount`, `sampleRateHz`, `audio`, PCM, or named codec terms;
- frame, packet, chunk, fragment, MTU, header, or payload terms.

**Verified:** the HSL completion callback exposes an opaque `NSData`, not `samples`, `sampleRate`, an audio timeline, a codec result, a frame collection, or a packet type. No literal constants occur in the decoder’s explicitly named original transfer-only body subset (`18:5`, `19:5–10`, `23:66/82`, `24:5/10`). That statement is not extended to the newly decoded registration/application bodies, which legitimately contain values such as a 15-second timeout.

**Evidence-backed boundary:** Phase 3 extends the trace only to:

```text
unavailable HaversineSatelliteLibrary implementation
  -> HaversineCollectionTransferDelegateProtocol.collectionTransferDidFinishWith(
         data: NSData, collectionIndex: UShort, satelliteId: NSUUID
     )
  -> toByteString().toByteArray()
  -> HaversineTransferDelegate.collectionTransferDidFinish(...)
  -> audited Phase 2 ByteArray -> PPCommon -> samples/sampleRate path
```

**Unresolved:** what the ring stores, how HSL receives or aggregates BLE chunks, the wire or container framing, and whether HSL transforms the data before the callback. Phase 3 adds no direct codec or framing conclusion.

## 9. BLE encryption, application/storage encryption, and shared-secret test

**Verified bounded negative:** the original HSL-reference subset has the recorded zero pattern hits for:

- BLE, Bluetooth, GATT, characteristic, service, peripheral, central, pairing, bond, or bonding;
- encrypt/decrypt, crypto, cipher, AES, ChaCha20, Poly1305, nonce, HMAC, HKDF, key, Keychain, private/public key, secret, or shared secret;
- persistent-secret, UserDefaults, or secure-storage terms.

The repaired whole-corpus search independently covers both raw archives, all decompressed members, and all audited extracted files with the expanded registration/secret/persistence/algorithm term list recorded in Section 2 and `decoder-output.txt`. This is reproducible and useful for defining the evidence horizon, but it is not a universal absence proof: the implementation-bearing HSL and PPCommon dependencies are missing.

**Verified distinction:** `pairedSatelliteIdProvider(): String?` is used by local transfer-permission logic for identifier equality. Nothing in the exposed operations makes it a BLE link key, application key, storage key, or persistent secret.

**Verified KLIB-visible registration result:** `programSatelliteWithUserID` passes caller `userId` and a `time(NULL)`-derived value to PPCommon application-data routines, then passes their opaque `NSData` result to HSL. The visible path has no explicit generated/received key, secret argument, key exchange, persistence API, or reference from recording decoding to this registration data. The `PendingProgrammingOperation` property is used as local asynchronous coordination and is cleared by its callback/cancellation paths; that does not prove where HSL or the ring persist programmed data.

**Unresolved:** BLE link-layer encryption cannot be determined because no BLE configuration or transport implementation is serialized here. Application/storage encryption cannot be determined because neither the HSL producer/programmer nor PPCommon implementations are present. The persistent shared-secret hypothesis remains explicitly unresolved: the repaired metadata supplies no affirmative local secret evidence, but it cannot prove absence of hidden generation, storage, lifetime, cryptographic use, or recording dependence.

## 10. Exact external-library and PPCommon gaps

**Verified:** HSL types, protocol members, constructors, and properties occur as type/signature/call references, while no HSL-prefixed function implementation exists among all 427 recovered local declarations. Both target-specific `native/` directories remain empty. The local trace therefore enters external-library territory:

1. upstream, at the unknown implementation that invokes `HaversineCollectionTransferDelegateProtocol` with `NSData`;
2. laterally, at `HaversineEnvironment`, `HaversineSatelliteManager`, and other HSL member calls;
3. laterally, at PPCommon `PPRingUser`/`PPRingApplicationData` initialization, serialization, deserialization, and fingerprint helpers in the registration/state path; and
4. downstream, at the separately audited PPCommon parse/timeline boundary after the collection callback data becomes a Kotlin `ByteArray`.

**Unresolved and prohibited from inference:** HSL BLE behavior, pre-callback buffering/framing/transformation/security, and every PPCommon internal parse/codec/crypto behavior. The coordinate lead is not an implementation substitute.

## 11. Validation, preservation, and precise next tasks

**Verified:** `decode_phase3.py` exits `0` only after checking predecessor identities, both canonical archive hashes, manifest targets, empty target-native directories, exact dependency byte location, all 15 earlier common-file identities, all source indexes, the 29-source/3,631-signature/622-body census bounds, all 115 HSL-member dispositions, 137 HSL signature records, 67 HSL call expressions, 25 recovered override edges, 70 zero-local-caller results, every named local caller result, the full satellite listener/state-construction/update/cleanup chain, all wrapper getters, application-data coroutine/lambda/listener links, exact call offsets, complete ZIP/extracted member correspondence, bounded positive/negative search results, and byte/semantic equality across targets.

**Verified reproducibility:** after the final decoder change, three independent `cmp` executions matched fresh decoder stdout byte-for-byte to the saved output. Three additional fresh executions were mutually byte-identical and each produced SHA-256 `cfb432b80a99f9746ee0c2fd2536bca705bf893011893f1bb813fbcb40de4803`, 990 lines, and 137,558 bytes. Both the old 156-line/20,100-byte baseline and the superseded 451-line/60,263-byte partial repair are retired and must not be used as current-carrier evidence.

**Verified integrity/preservation:** both archives pass fresh `unzip -tqq`; both 40-file extracted SHA-256 inventories pass; the brief, both canonical archives, and Phase 1/2 decoder/evidence hashes retain their audited values. The carrier remains the only `phase3-*` evidence directory and contains exactly the same three intended files: decoder, saved output, and evidence report. Static inspection finds no write, subprocess, or network mechanism in the repaired decoder.

**Verified preservation condition:** Phase 3 reads the audited corpus and predecessor evidence only. Closure validation must retain the canonical archive hashes, extracted-tree inventories, and Phase 1/2 hashes.

**Status boundary:** this carrier now supplies a reproducible bounded census/state-delivery repair candidate. It does not claim PPCommon/HSL implementation recovery, codec/framing/encryption/shared-secret resolution, the ten-section final report, or overall project completion; independent audit remains the acceptance boundary for trusting this repair as closed Phase 3 state.

Precise outstanding tasks:

1. Obtain authoritative dependency-resolution metadata for the exact enclosing `03202f5` artifact, pin the HSL and PPCommon cinterop dependencies’ versions and artifact hashes, and only then acquire implementation-bearing inputs through an authorized future increment.
2. With that real implementation, trace collection callback production backward through BLE characteristics, chunk/packet aggregation, link-security configuration, and any application/storage transform.
3. Obtain an implementation-bearing PPCommon input before continuing through binary parsing, original storage format, codec/decompression, or PPCommon cryptography.
4. Determine the serialized `PPRingApplicationData` layout, fingerprint semantics, persistence/lifetime, and whether HSL/ring code applies any secret or cryptographic transform; do not infer those properties from names.
5. Keep BLE link security, application/storage encryption, and the persistent shared-secret hypothesis separately classified until direct evidence exists.
6. Preserve these repaired Phase 3 findings for the eventual target comparison and ten-section technical report; do not treat this bounded increment as overall completion.
