# Haversine klib RE — progress log

Goal: reverse-engineer haversine-iosarm64 + haversine-iossimulatorarm64
(v03202f5) per the benchmark prompt.

## Status
- [x] Read brief; set up plan
- [x] Downloaded both .klib artifacts (ZIP, ~135KB each)
- [x] Unpacked both; identical structure:
      default/manifest, default/linkdata/module,
      default/linkdata/package_coredevices.haversine/*.knm (25),
      default/linkdata/package_coredevices.haversine.ppcommon/*.knm (4),
      default/ir/{bodies.knb, debugInfo.knd, fileEntries.knf, files.knf,
      irDeclarations.knd, irInlineDeclarations.knd, signatures.knt, strings.knt, types.knt}
- [x] Manifest: Kotlin 2.2.20, ABI 2.2.0, metadata 1.4.1; deps: stdlib, kotlinx-serialization,
      kotlinx-coroutines, kotlinx-io, ktor (io/clients/websockets/SSE), kermit,
      cinterop: **haversine-cinterop-haversineSatelliteLibrary** + **haversine-cinterop-PPCommon**
      => audio codec likely in bundled C lib "Satellite"
- [ ] Phase 2: strings/symbols inventory
- [ ] Phase 3: parse serialized Kotlin/Native IR (bodies.knb) — need decoder for 2.2 format
- [ ] Phase 4: codec identification
- [ ] Phase 5: framing
- [ ] Phase 6: crypto
- [ ] Phase 7: persistent state
- [ ] Phase 8: sim vs device diff
- [ ] Final report

## Notes
- IR is NOT raw LLVM bitcode: it's Kotlin/Native 2.2 serialized Konan IR (knb/knd/knt/knf).
  Plan: (a) extract strings from strings.knt; (b) write a Python decoder for the 2.2 IR
  serialization if needed; (c) .knm Kotlin metadata may be parseable with kotlinc metadata.

## 2026-08-26 progress (session 1)
- Downloaded cinterop klibs from Maven (same version dir):
  - haversine-iosarm64-03202f5-cinterop-PPCommon.klib (52KB) -> libPPCommon_static.a (38KB, 8 .o) + cstubs.bc
  - haversine-iosarm64-03202f5-cinterop-haversineSatelliteLibrary.klib (1.27MB) -> libHaversineSatelliteLibrary.a (4.57MB) + cstubs.bc (64KB)
  - Simulator variants too (2.39MB Satellite).
- sources.jar is empty placeholder. GitHub repo coredevices/haversine-kmp referenced by POM (public? to check).
- Installed capstone + llvm-19 (system llvm is v14, bitcode is LLVM 19).
- PPCommon cinterop struct layouts (from cstubs.bc):
  - PPResultAudioTimeline_t = {i32, i32, i64, ptr, i8, i8}  (sampleRateHz, collectionStartIndex?, sampleCount, samples*, isMultiPart, isFinalPart)
  - PPRingUser_t = [129 x i8]; PPRingApplicationData_t = {i32, i32, PPRingUser_t}
  - PPRawSensorDataFingerprint_t = {i64, i64, [16 x i8]}
  - PPParsedSerialNumber_t_ = {i32, [13 x i8]}
  - PPParsedApplicationData_t = {i32, ptr, i64}
  - PPParsedStationaryDataHeader_t = 5 x i32; PPStationaryDataSet_t = {i32, ptr, i32}
  - GSAllSensorCalibrations_t = {i16+[2x i8], 3x{[9d],[3d]+{i32,[36d]}}, 2x{[9d],[3d]}}
  - PPCommon C API: GSParseRecordsInRawData, PPCreateCompressedSTFIFOParser, PPParseCompressedSTFIFOData,
    PPParseStationaryDataHeader/Sets, PPSerialize/DeserializeCalibrations, PPFingerprintFromRawSensorData,
    PPSatelliteEvent_deserializeNext/description, PPRebootReason_description, PPRingApplicationData_*
    (init/serialize/deserialize/fingerprintMatches{UserId,NoUser,Failsafe}/hasUser/serializedSize),
    PPTinyBitMixer, mixBits32, __fingerprint, PPRingUser_init, PPGenerateUniqueStaticRandomBluetoothAddress,
    makeHardwareVersion, PPDecodeFloat(Array)/PPEncodeFloat(Array), PP(Ser/De)serializeTimeSeries,
    GSGetHardwareSerialNumber, GSGetSwingTimestampInSecondsFromSwingIMUData,
    DDRice{Compression,Decompression}{Encoder,Decoder,Channel} (Rice coding audio codec!)
- GSParseRecordsInRawData (partial analysis): collection header = 3 bytes:
  - if byte0==0xFF: 16-bit LE length at [1..2] (payload = rest)
  - else 24-bit LE length at [0..2]
  - special: size==3 (zero-length payload), size>3 with byte3==0 (24-bit len == total size)
  then record log: per record [type byte][16-bit LE len][payload]; types 1..84 (84 types), 16-byte jump table.
- Kotlin side (from IR strings): KMPHaversineTransferDelegate collects DidFinish(ByteArray,index) events ->
  PPCollection.parse(index,data) -> audioTimeline(PPResultAudioTimeline_t) -> MultipartCollection.addPart
  (writes short samples LE into kotlinx.io.Buffer) -> TransferComplete(samples:ShortArray, sampleRate, finalSequence, releaseTimestamp, isContiguous).
  Multipart = multiple parts with increasing collectionStartIndex; "final part" terminates; sequence mismatch -> flush;
  5MB truncation of oversized data; "Received empty data" etc.
  KMPHaversineSatelliteManager: ktor client fetches haversine_update.json from
  https://raw.githubusercontent.com/HyperionSensing/firmware_releases/core_ring/haversine_update.json
  (company "HyperionSensing"!), Base64 image, version checks; programSatelliteWithApplicationData(NSUUID,NSData)
  writes PPRingApplicationData{PPRingUser{uid}} to ring; lastRing state; KMPHaversinePermissionsDelegate:
  shouldHandleAdvertisement by cacheableStateFingerprint matching (paired id / failsafe / old firmware).
- NEXT: (a) disasm DD-Rice decoder + PPCollection_createFromBinaryData + PPParseCompressedSTFIFOData;
  (b) Satellite lib symbol list + cstubs.bc (HaversineLinkController_s etc); (c) crypto search in satellite lib;
  (d) check GitHub repo; (e) sim vs device diff; (f) report.

## 2026-08-26 progress (session 2)

### Tooling fixes
- `llvm-objdump -h` "VMA" column is NOT the file offset in these Mach-O .o files; there is a ~0x2b0-byte Mach-O header before `__text`. Wrote a Python section parser (reads LC_SEGMENT_64 `sec_offset`/`sec_size`). Real file offsets for PPParsing.o: __text@0x2b0 (0xb68), __const(lJTI0_0)@0xe18 (0x54), __literal8@0xe70, __cstring@0xe78. (My session-1 dumps at "0xb68" were reading the header, not the table.)
- capstone 5.0.7: use `str(insn)` / `insn.mnemonic`+`insn.op_str`; `insn.instruction`/`.regs` do not exist.

### Record-type dispatch — DECODED (GSParseRecordsInRawData, PPParsing.o)
- Collection = 3-byte header (24-bit LE len, or 16-bit LE after 0xFF, or whole-buffer if byte3==0) then a record log.
- Each record: [type:1][len: 2-byte LE, or 4-byte LE for types 80/81][payload].
- Dispatch: `ldrb w8,[x10],#1` (type), `sub w7,w8,#1`, `cmp w7,#0x53` (type<=84 else err6), table byte `ldrb w20,[lJTI0_0, w7]`, `adr x19,#0x1c8; add x19,x19,w20,lsl#2; br x19`. lJTI0_0 = 84-byte table at file 0xe18; 37 distinct 4-byte slots at 0x1c8..0x434.
- Each slot: `ldrh/ldr w8,[x10]; add x8,x8,#2(or #4); <set x7=dest field>; b 0x414`.
- Shared tail (0x414): `str x10,[x7]` (field = pointer to [len][payload]); `add w8,w8,#1`; `add x6,x6,x8` (advance); loop. Error 6 = bad/unknown type.
- **VALID record types: 1-18, 32, 33, 35-40, 47-52, 80-84.** All others (19-31, 34, 41-46, 53-79) = reserved → error 6 if present. Types 80/81 use 4-byte lengths.
- Out-struct = 37 x 8-byte pointers at PPCollection+1 (fields 0x00..0x120). PPCollection+0 = 1-byte valid flag; PPCollection+0x130=(dataPtr,size).

### type → field → semantics (via PPCollection_* accessor oracles)
| type | out-offset | PPCollection+ | semantic |
|-----:|:---------:|:------------:|----------|
| 1 | 0x20 | 0x21 | hardwareSerialNumber (12-char serial) |
| 4 | 0x28 | 0x29 | unixTime (u32 float seconds @+2; +offset from type52; sanity <64679) |
| 36 | 0xb0 | 0xb1 | platformVersions (u32 @+2) |
| 38 | 0xc0 | 0xc1 | applicationDataStore (uid; [len:2][u32][uid...]) |
| 80 | 0x108 | 0x109 | UNCOMPRESSED raw int16 PCM ([u32 size][u32 @+4 = sampleRate/idx][int16 samples @+8]) |
| 81 | 0x110 | 0x111 | DD-RICE compressed ([u32 size][param @+4][u32 bitCount @+5][u32 @+9][bitstream @+13]; bitCount<=size*8-72) |
| 82 | 0x118 | 0x119 | audio metadata ([u32 sampleRate @+2][u8 isMultiPart @+6][u8 isFinalPart @+7]) |
| 83 | 0x100 | 0x101 | buttonPressSequence ([u32 bitmask @+2][u32 count @+6] -> string) |
| 84 | 0x120 | 0x121 | lifetimeCollectionCount (u32 @+2) |
- Remaining types (2,3,5-18,32,33,35,37,39,40,47-51,52) = other metadata (calibration, reboot reasons, satellite events, stationary IMU, etc.) — to be pinned from the other PPCommon .o files.
- **createAudioTimeline**: reads metadata (type82) for sampleRate/isMultiPart/isFinalPart; if type80 present -> memcpy raw PCM16 (sampleCount=(size-4)/2); else if type81 present -> DDRiceDecompressionDecoder_init(dec, bitstream=rec+13, totalBits, 0) + DDRiceDecompressionChannel_init(ch, paramPtr=rec+4,0,0); malloc 15680 (7840 samples), loop decodeDiff (0=ok,3=end)+nextWord -> int16; cap 100000 samples (realloc x4 bytes, double cap). On end: f=(sampleRate, rec[+9]), sampleCount, buffer, isMultiPart, isFinalPart.

### Next (this session)
- [ ] Pin remaining type semantics from PPSatelliteEvents.o / PPRingApplicationData.o / PPRebootReasons.o / PPTypes.o
- [ ] DD-Rice decodeDiff final bit-level verification
- [ ] Swift lib crypto search + Telesto/Link/Transfer/SUOTA disasm
- [ ] sample-rate constants; sim vs device diff; write REPORT.md

### Session 2 closeout (2026-08-26)
- Wrote `docs/reverse_engineering_report.md` (10 sections per brief; 515
  lines): exec answer, end-to-end path, codec analysis (DD-Rice pseudocode),
  frame/protocol tables, crypto, key-management, symbols, per-claim evidence,
  5 unknowns, independent-client 7-step table.
- Re-verified key claims before writing:
  - GATT UUIDs present in satellite_strings.txt (service x8, pairing x4, 2 notifications x4 each).
  - Crypto-negative re-confirmed: /tmp/sat_undef_all.txt (982 unique undefined syms) has zero Security/CryptoKit/CommonCrypto; only grep hits are Swift-mangled false positives (Foundation JSONEncoder "AES" type descriptor, Data slices) and the non-crypto "Fingerprint" mixer.
  - "-framework Security" located precisely: it is in the cinterop stub bitcode (cinterop-Satellite/.../native/cstubs.bc, LLVM 19.1.4) as a build-time linker opt alongside CoreBluetooth/Foundation/CFNetwork/CoreFoundation; the Swift lib itself references no Security symbols, so it is transitive boilerplate, not app crypto.
  - Simulator 9MB artifact is a FAT ar archive (x86_64 + arm64), not a dylib; packaging difference only, protocol identical (strings diff 0 lines, PPCommon 74-symbol sets identical).
- Diff results: sim vs device = identical protocol; only packaging (fat vs thin) and debug info differ.
- Crypto conclusion (final): no application-layer encryption at rest or in transit; no registration-derived shared secret; pairing = one-byte GATT write 0x00 with response; only persistent crypto relationship is standard BLE bonding; mixBits32 32-bit mixer is a non-crypto advertisement matcher.
- Remaining unknowns (in report §9): (1) data-vs-control characteristic assignment, (2) field semantics of remaining ~20 record types, (3) exact closed form of decodeDiff, (4) type-81 +0x09 header word semantics, (5) ring-firmware on-device behavior.
- Status: REPORT.md complete; PROGRESS.md updated; deliverables done.
