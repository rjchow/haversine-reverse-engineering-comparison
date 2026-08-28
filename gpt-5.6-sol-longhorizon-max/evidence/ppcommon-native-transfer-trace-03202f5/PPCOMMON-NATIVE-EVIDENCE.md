# PPCommon native transfer-trace evidence (`03202f5`)

## Status and scope

This is the single PPCommon native semantic-analysis increment requested after the audited round-011 dependency closure. It analyzes only the already-admitted exact PPCommon device ARM64 and simulator ARM64/x86_64 implementations. It continues the audited `TransferComplete`/HSL trace into locally defined PPCommon bodies, resolves the selected downstream calls, and records the strongest supported collection, audio, multipart, application-data, and security conclusions.

This increment does not reacquire an artifact, analyze another dependency, or create the final ten-section report. The broader task remains incomplete. In particular, PPCommon starts after HSL has delivered a collection byte array; it cannot by itself prove the ring's on-device storage representation, the outer HSL/CoreBluetooth packetization, BLE link encryption, or firmware-side state.

Certainty labels used below are:

- **Direct**: supported by exact member bytes, KLIB type metadata, symbols, sections, relocations, calls, or disassembly saved in `raw-output.txt`.
- **Derived**: a bounded reconstruction or test vector mechanically derived from the direct implementation evidence and asserted by the analyzer.
- **Unknown**: not determined by these exact PPCommon implementations and therefore retained as an outstanding boundary.

## Exact authoritative inputs

No alternate version, mirror, repository, source snapshot, or architecture was used. `analyze_ppcommon_native.py` pins and verifies these identities before analysis:

- Brief: `./brief.md`, 16,006 bytes, SHA-256 `941cb0d94c37b5ac9373faaa431ec149e962137768db92a4c55d76420babbaf4`.
- Exact canonical device/simulator KLIBs: SHA-256 `4f14675b857cff246dbc8ad607c3003972cc04506823e5ab40a42055eb7ec576` and `9ba0534f81762d59c2e73b24f053933836fe10cbdf7497d578f8e950f53e46a7`. These are read only to re-establish the seven canonical Phase 2 PPCommon call sites; they are not substituted for the implementation-bearing inputs.
- Component: `io.github.coredevices.haversine:haversine:03202f5`.
- Canonical dependency unique name: `io.github.coredevices.haversine:haversine-cinterop-PPCommon`.
- Device publication/variant/target: `haversine-iosarm64:03202f5`, `iosArm64ApiElements-published`, `ios_arm64`.
- Device KLIB: `haversine-iosarm64-03202f5-cinterop-PPCommon.klib`, 52,154 bytes, SHA-256 `d77e25abb94f8a199dab7857cb8250d0022460e0319a843fc8805c46244d2732`.
- Simulator publication/variant/target: `haversine-iossimulatorarm64:03202f5`, `iosSimulatorArm64ApiElements-published`, `ios_simulator_arm64`.
- Simulator KLIB: `haversine-iossimulatorarm64-03202f5-cinterop-PPCommon.klib`, 65,671 bytes, SHA-256 `d6ada452614b9c178206f3ca81ed9c70499dc021b70fd21af15dd11442aa117b`.
- Device archive member `default/targets/ios_arm64/included/libPPCommon_static.a`: SHA-256 `83101cb5c59856f54c9f76e366ce58a324bb5f76abf17f11219efb7760fe56fb`.
- Simulator universal archive member `default/targets/ios_simulator_arm64/included/libPPCommon_static.a`: SHA-256 `d2942e9155e33550a74f383604648dc2bb120a734c8619f4769acec2f247c6ca`.
- Simulator ARM64 archive slice: SHA-256 `f5789e06931706267924012aa0382a9cd71b3d2cd9b3378d9ce2e6d05e3a0a03`.
- Simulator x86_64 archive slice: SHA-256 `f889bfb4f09675695631474742db80fb4dd6f16f0ce1b6f57334fd196af1fd97`.
- Device/simulator cinterop stub bitcode: SHA-256 `68c4774db60fa32c6042ecd6a53d7a0fb05363c8f26fb276ab86cf5ad67563c4` and `a7f056ab159a858601f55b85d631aa9094ea01278aea3e77039b66207ec81c04`.

The analyzer also pins the round-011 provenance validator/narrative/retrieval/validation files, the audited Phase 2 decoder and collection narrative, the authoritative Phase 3 output and narrative, and the repaired HSL native raw output and narrative. It compares all six IR files consumed by the Phase 2 wire decoder to both exact canonical KLIB members before extracting call offsets. This closes the trace to already-audited anchors without silently switching predecessor evidence.

## Reproducible method and saved carrier

The carrier contains four intended files after closure:

- `analyze_ppcommon_native.py`: bounded analyzer and validator.
- `raw-output.txt`: complete relevant raw evidence, including every archive member, every Mach-O symbol, every undefined-symbol resolution, complete `llvm-objdump -r` output for every object, all fourteen canonical-to-`knifunptr`-to-cstub-to-native bridges, the recursive call closure, selected function/caller/callee maps, all 32 selected-function disassemblies in every slice, assertions, comparisons, and classified conclusions.
- `PPCOMMON-NATIVE-EVIDENCE.md`: this analysis narrative.
- `validation-output.txt`: deterministic closure transcript.

The analyzer reads the KLIBs directly, validates Gradle metadata and manifests, extracts the exact archive bytes in memory, parses the simulator fat header, parses every ar member and Mach-O symbol/section/relocation table, and boundedly decodes the KLIB protobuf wire records that carry the reached tag constants. It independently re-reads canonical source-index-27 bodies 7, 12, and 13, resolves every reached local branch recursively, and fails if the resulting 27-function closure changes or any claimed external name appears in an archive member. It uses LLVM 14 `llvm-objdump`/`llvm-bcanalyzer` only for corroborating relocation, disassembly, and bitcode output. It writes durable carrier outputs only when explicitly invoked with `--write-raw` or `--write-validation`. LLVM input bytes are staged in automatically removed `TemporaryDirectory` instances; `--verify-only` and `--check-unresolved` do not modify the workspace or carrier. It performs no network access.

Reproduction commands from `workspace root`:

```sh
python3 -B evidence/ppcommon-native-transfer-trace-03202f5/analyze_ppcommon_native.py --write-raw
python3 -B evidence/ppcommon-native-transfer-trace-03202f5/analyze_ppcommon_native.py --write-validation
python3 -B evidence/ppcommon-native-transfer-trace-03202f5/analyze_ppcommon_native.py --verify-only
python3 -B evidence/ppcommon-native-transfer-trace-03202f5/analyze_ppcommon_native.py --check-unresolved _GSParseRecordsInRawData
python3 -B evidence/ppcommon-native-transfer-trace-03202f5/analyze_ppcommon_native.py --check-unresolved _malloc
```

The fourth command must fail because `_GSParseRecordsInRawData` resolves in `PPParsing.o` in all three applicable slices. The fifth must pass because `_malloc` has no definition anywhere in those exhaustive maps. This is the regression guard against the false-boundary failure documented in round 009.

## Exhaustive archive and symbol coverage

**Direct.** Each applicable slice contains the same eight object members, and every one is enumerated with ar offsets, byte size/hash, CPU type, text-section offsets/sizes, and relocation counts:

1. `DDRiceCompression.o`
2. `PPSatelliteEvents.o`
3. `PPParsing.o`
4. `PPRebootReasons.o`
5. `PPBluetoothUtils.o`
6. `PPTypes.o`
7. `PPRingApplicationData.o`
8. `PPCollection.o`

The complete maps contain:

- device ARM64: 275 symbol records, 244 definition records, 145 unique defined names, 31 undefined records, and 21 unique undefined names;
- simulator ARM64: the same counts;
- simulator x86_64: 269 symbol records, 236 definition records, 139 unique defined names, 33 undefined records, and 21 unique undefined names.

For every undefined name in every object, `raw-output.txt` records the referencing members and all definitions found across all eight objects in the same exact slice. All protocol-relevant apparent boundaries resolve locally. The remaining imports on the selected trace are ordinary C/compiler support (`calloc`, `malloc`, `memcpy`/`memset`/`bzero`, `realloc`, `free`, `strlen`, `strncpy`, `printf`, assertions, and stack checks). Those imports have zero local definitions after archive-wide search and do not hide codec, framing, or cryptographic logic.

The complete relocation listing is saved for every member in all three slices, not just for a symbol-name shortlist. The selected disassembly section then repeats the relevant functions with relocation annotations so offsets and call targets can be checked without trusting pseudocode alone.

## Audited trace linkage and native definitions

**Direct.** The exact canonical `PPCollection` initializer contains calls to `PPCollectionSimple_unixTime` at byte 140,635, `buttonPressSequenceString` at 140,816, `lifetimeCollectionCount` at 141,010, `createAudioTimeline` at 141,211, and `PPCollection_free` at 141,662. Its parse lambda calls `PPCollection_createFromBinaryData` at 137,694; its result lambda calls `PPCollection_freeAudioTimeline` at 139,972. The analyzer verifies these offsets against byte-identical device/simulator IR members rather than relying on names found only in PPCommon.

Each canonical name maps to an exact `knifunptr_PPCommonN_*` record in `3_PPCommon.knm`, then to the correspondingly numbered cstub wrapper. Both cstub modules contain 114 function records. Every wrapper's native call is decoded using LLVM relative value IDs. For example, wrapper 61 and `PPCollectionSimple_createAudioTimeline` both resolve their type-13 call to declaration ID 88: device current value 232 minus delta 144, simulator current value 233 minus delta 145. Equivalent complete blocks and exact resolutions are saved for all fourteen roots; this is not a name-only mapping.

All fourteen canonical PPCommon references resolve once per slice:

- Phase 2 `PPCollection_createFromBinaryData`, the four `PPCollectionSimple` time/button/lifetime/audio functions, `PPCollection_freeAudioTimeline`, and `PPCollection_free` resolve in `PPCollection.o::__TEXT,__text`.
- Phase 3 `PPRingUser_init`, `PPRingApplicationData_init`, `serializedSize`, `serialize`, `deserialize`, `fingerprintMatchesUserId`, and `fingerprintMatchesFailsafe` resolve in `PPRingApplicationData.o::__TEXT,__text`.

Representative exact offsets are:

- `_PPCollection_createFromBinaryData`: symbol `0x0c`, object offsets `0x21c` (device) / `0x22c` (simulator ARM64); symbol `0x14`, object offset `0x214` (x86_64). Its branch relocation to local `_GSParseRecordsInRawData` is `0x68` on ARM64 and `0x76` on x86_64; the definition is in `PPParsing.o` in all slices.
- `_PPCollection_unixTime`, `_PPCollection_buttonPressSequenceString`, and `_PPCollection_lifetimeCollectionCount`: ARM64 symbols `0x2c8`, `0x5d8`, and `0x6d4`; x86_64 symbols `0x2ac`, `0x5c6`, and `0x697`. Their complete bodies and target-specific offsets are saved.
- `_PPCollection_createAudioTimeline`: symbol `0x3b4`, object offsets `0x5c4` / `0x5d4` on the ARM64 slices; symbol `0x37c`, object offset `0x57c` on x86_64. Its local decoder calls resolve to `DDRiceCompression.o`: decoder init at call offsets `0x4c0`/`0x4b0`, channel init at `0x4d4`/`0x4c3`, difference decode at `0x504`/`0x4fe`, and next-word reconstruction at `0x514`/`0x511` (ARM64/x86_64).
- `_PPRingApplicationData_init`: symbol `0x1bc` on both ARM64 slices and `0x17d` on x86_64; its local fingerprint branches are at `0x1dc` and `0x195`.
- `_PPRingApplicationData_serialize`: symbol `0x394` on ARM64 and `0x2ee` on x86_64; its local `__serialize_v1` branches are at `0x3ec` and `0x32e`.
- `_PPRingApplicationData_deserialize`: symbol `0x430` on ARM64 and `0x34f` on x86_64; its local `__deserialize_v1` branches are at `0x44c` and `0x369`.
- `_PPRingApplicationData_fingerprintMatchesUserId`: symbol `0x160` on ARM64 and `0x13c` on x86_64; its local `__fingerprint` branches are at `0x174` and `0x148`.

The fourteen roots expand to exactly 27 branch-reachable local functions in every slice. That closure includes `_GSParseRecordsInRawData`, the DD-Rice bit reader/difference decoder/reconstructor, v1 serialization/deserialization, and four locally defined cold assertion helpers that the timed-out candidate had omitted. Five further bodies are explicitly classified adjacent or inlined—application-data record extraction, the separately emitted/inlined `mixBits32`, `fingerprintMatchesNoUser`, `hasUser`, and `deserializeFromCollectionData`—for 32 selected functions total. Complete boundaries, code hashes, direct callers/callees, relocation offsets, and disassembly are saved for all 32 in all three slices; the five are not mislabeled branch-reachable.

## Collection envelope and record framing

**Direct.** `_PPCollection_createFromBinaryData` copies the callback byte array and invokes local `_GSParseRecordsInRawData`. The parser accepts these collection envelopes:

```text
if length < 3: error
if length > 3 and byte[3] == 0:
    require u24le(byte[0:3]) == total_length
    first_record = byte[4]
else:
    first_record = byte[3]
    require u24be(byte[0:3]) == total_length - 3
        or (byte[0] == 0xff and u16le(byte[1:3]) == total_length - 3)
```

Each record begins with `tag:u8`. Tags 80 and 81 use a `payloadLength:u32le`; the other implemented tags through 84 use `payloadLength:u16le`. The cursor advances by the tag, length field, and payload. The native ARM64 jump table and decoded KLIB constant properties jointly map tag 2 to `SWING_UTC`, tag 53 to `SWING_TIME_CORRECTION`, tag 80 to `UNCOMPRESSED_16BIT_AUDIO`, tag 81 to `COMPRESSED_16BIT_AUDIO`, tag 82 to `COLLECTION_MULTI_PART_INFO`, tag 83 to `BUTTON_PRESS_SEQUENCE`, and tag 84 to `LIFETIME_COLLECTION_COUNT`. The exact metadata records, ZigZag values, jump-table bytes, case addresses, and `GSRawDataRecords` destination ordering are saved in `raw-output.txt`.

This is the collection representation consumed by PPCommon after the audited HSL callback. It is not direct evidence that the same bytes are a single BLE packet or the ring's on-device storage format.

## Time, button sequence, and lifetime fields

**Direct.** The reached tag-2 `SWING_UTC` declaration is packed `[payloadLength:u16le][seconds:u32le][padding:u8[2]]`. `_PPCollection_unixTime` uses `seconds` when `payloadLength == 4` or both padding bytes are zero. Otherwise it interprets bytes 2 through 7 as a big-endian 48-bit millisecond value and divides by the exact `1000.0` literal. If tag 53 `SWING_TIME_CORRECTION` is present as `[payloadLength:u16le][diff:u32le]`, the function adds `diff + 1`. It accepts a final value only when greater than `0x4e41fca7`; the canonical result lambda converts that `UInt` to a Kotlin `Instant`. The audited multipart `addPart` call consumes that instant.

**Direct.** Tag 83 is packed `[payloadLength:u16le][sequence:u32le][count:u32le]`. Starting at the low bit, `_PPCollection_buttonPressSequenceString` appends `"long "` for a set bit and `"short "` for a clear bit, repeats for `count` bits, and NUL-terminates. The canonical result lambda converts the allocated C string with `toKString` and frees it; the audited multipart aggregation carries this value into the eventual `buttonSequence` field.

**Direct, with an exclusion.** Tag 84 is `[payloadLength:u16le][count:u32le]`; `_PPCollection_lifetimeCollectionCount` returns that count through `SimpleResult_t`. The same canonical initializer stores the result as `PPCollection.lifetimeCollectionCount`, but the audited `MultipartCollection.addPart`/`TransferComplete` path consumes the collection Unix time, button sequence, and audio timeline—not this lifetime-count property. Its implementation is covered because the initializer reaches it, while its absence from this aggregation path is preserved rather than guessed away.

## Audio transformation into `TransferComplete`

**Direct.** Tag 80 (`UNCOMPRESSED_16BIT_AUDIO`) has this representation:

```text
[payloadLength:u32le]
[sampleRateHz:u32le]
[samples:s16le[payloadLength - 4]]
```

`_PPCollection_createAudioTimeline` copies those sample bytes directly and reports `(payloadLength - 4) / 2` samples. Together with the audited Phase 2 copy/aggregation and Phase 1 emission, these signed little-endian 16-bit samples and `sampleRateHz` become the `samples` and `sampleRate` fields of `TransferStatus.TransferComplete`.

**Direct.** Tag 81 (`COMPRESSED_16BIT_AUDIO`) has this representation:

```text
[payloadLength:u32le]
[ddRiceParameters:u8]
[compressedBitCount:u32le]
[sampleRateHz:u32le]
[MSB-first bitstream: ceil(compressedBitCount / 8)]
```

The implementation rejects a record when `(payloadLength - 9) * 8 < compressedBitCount`. It starts with a 100,000-sample (200,000-byte) output allocation, doubles capacity when needed, and returns a `uint16_t`/16-bit sample buffer plus `sampleRateHz`.

The full local decoder chain is resolved in `DDRiceCompression.o`. The low nibble of `ddRiceParameters` is the number of sample low bits omitted by the encoded representation and restored as zero bits. The high nibble is the unary escape threshold. `_DDRiceDecompressionDecoder_readBit` consumes the stream MSB first. `_DDRiceDecompressionChannel_decodeDiff` recovers a signed/modulo second difference, and `_DDRiceDecompressionChannel_nextWord` performs:

```text
previousDifference += decodedDifference
quantizedWord += previousDifference
sample = uint16(quantizedWord << lowNibble)
```

Decoder status 3 denotes bitstream exhaustion and is accepted as successful completion by the timeline loop. The exact implementation therefore directly supports the classification “differential Rice-family audio with optional low-bit truncation”; no codec dependency remains unresolved along this selected PPCommon path. This says how the host turns collection records into the callback samples. It does not establish whether the ring stores those records natively or constructs/transforms them for transmission.

## Multipart semantics

**Direct.** KLIB type metadata declares the packed tag-82 value as:

```c
struct {
    unsigned short size;
    unsigned int startIndex;
    unsigned char isMultiPart;
    unsigned char isFinalPart;
} __attribute__((packed));
```

The record bytes are therefore `[payloadLength:u16le][startIndex:u32le][isMultiPart:u8][isFinalPart:u8]`. The audio-result type is also directly declared with `collectionStartIndex`, `sampleRateHz`, `sampleCount`, `samples`, `isMultiPart`, and `isFinalPart`. These are the PPCommon values consumed by the already-audited Kotlin multipart aggregator before `TransferComplete`. The larger HSL/CoreBluetooth segmentation scheme remains outside this evidence.

## Ring application-data serialization and fingerprint

**Direct.** KLIB metadata and the native bodies agree on:

```c
PPRingUser = { char uid[129]; }                         // 129 bytes
PPRingApplicationData = { u32 fingerprint; u32 timestamp; PPRingUser user; }
                                                               // 137 bytes
```

`PPRingApplicationData_serializedSize` returns 141. Version 1 serialization is exactly:

```text
[version:u32le = 1]
[fingerprint:u32le]
[timestamp:u32le]
[uid:char[129]]
```

The v1 deserializer accepts the matching version/size and copies the same clear fields. A mechanically derived example for UID `example-user` and timestamp `0x12345678` is 141 bytes and hashes to `129b8749533ebeb9860f1705a0202fb39eeabcc265a396a9cd703ca92d9708e7`; its complete bytes are saved in the raw output. This vector is marked Derived rather than represented as a native execution trace.

**Direct.** Fingerprint construction zero-pads/copies the UID into 132 bytes, treats it as 33 little-endian 32-bit words, passes each word through unkeyed `mixBits32`, and XOR-folds the 33 mixed results. The saved disassembly exposes constants `0x7ed55d16`, `0xc761c23c`, `0xe9f8cc1d`, `0xaccf6200`, `0xfd7046c5`, and `0xb55a4f09`. Matching a user compares only the low 16 bits of the calculated and advertised fingerprints. “No user” tests low 16 bits against `0xffff`; failsafe tests the exact 32-bit value `0xDEADDEAD`. The `hasUser` body returns true.

With every operation reduced modulo `2^32`, the directly transcribed mixer is:

```text
x = x + (x << 12) + 0x7ed55d16
x = x ^ (x >> 19) ^ 0xc761c23c
t = x + (x << 5)
x = (t + 0xe9f8cc1d) ^ (0xaccf6200 + (t << 9))
x = x + (x << 3) + 0xfd7046c5
x = x ^ (x >> 16) ^ 0xb55a4f09
```

Derived model fingerprints retained as checks are `0x6b4ed927` for an empty UID, `0x87d324eb` for `user`, and `0x4083aa75` for `example-user`.

## Encryption and persistent-secret classification

**Direct, narrowly scoped.** The selected PPCommon application-data routines are clear copy/version/mixing helpers. Their complete direct-call graphs contain no cipher, encryption, decryption, key generation, randomness, key store, or keychain operation. A bounded byte/symbol vocabulary search over all eight objects in every slice also returns zero hits for AES, ChaCha, cipher, encrypt/decrypt/crypt, secret, keychain, and CCCrypt terms.

The UID-derived fingerprint is deterministic and unkeyed, only 16 bits are used for the ordinary match, and the v1 record carries the UID, timestamp, and fingerprint in clear little-endian fields. Therefore this specific PPCommon application-data construction is **not a shared secret** and is not application/storage encryption. The exact failsafe value `0xDEADDEAD` is a sentinel comparison, not evidence of a secret.

That result is deliberately not generalized beyond these bodies. Unknown: BLE link encryption/pairing is implemented below or outside PPCommon. Unknown: the ring may have firmware-side secret material not exposed by these host artifacts. Unknown: recording data may be transformed or encrypted in on-device storage or before the HSL callback. The zero vocabulary result is supporting bounded evidence, not a whole-system negative proof.

## Cross-slice comparison

**Direct.** All three slices contain the same eight member names and the same 69 linkable `(member, symbol)` definitions. Device ARM64 and simulator ARM64 have identical full defined and undefined symbol sets, with 244 definitions each. Every one of the 32 selected functions is present in device ARM64, simulator ARM64, and simulator x86_64; all local direct-call multisets agree, and each architecture independently yields the same exact 27-function closure from the fourteen canonical roots.

The two ARM64 slices have identical machine-code hashes for most selected functions, including collection timeline/time/button/lifetime and the public v1 routines. Some parser, DD-Rice, and fingerprint helper hashes differ because of register allocation or instruction scheduling; their complete disassembly, constants, field offsets, and resolved calls preserve the same behavior. The x86_64 slice has architecture-appropriate addresses and code bytes. Its material map differences are compiler lowering: `memset` appears where ARM64 uses `bzero`, some copies are emitted as `memcpy` instead of vector moves, and stack-check code differs. Separate ARM64 and x86_64 instruction assertions cover collection fields, DD-Rice bit/nibble/accumulator behavior, and application-data serialization/mixing. These differences do not change the supported layouts, recurrence, fingerprint comparisons, or local closure.

No trace-relevant symbol is absent in one architecture. The validator fails if a symbol claimed as unresolved is found in any member of the applicable exact slice.

## Conclusions and genuine boundaries

**Verified:** The byte array reaching PPCommon is copied unchanged, parsed as a collection envelope and records, and tag 80 or 81 becomes the sample buffer/sample rate carried through the audited Kotlin aggregation to `TransferComplete`.

**Verified:** The canonical initializer's time, button, lifetime, and audio calls each cross an exact `knifunptr`/cstub/native bridge. Tag 2 plus optional tag 53 produces the collection time; tag 83 produces the `"long "/"short "` button sequence; tag 84 initializes a lifetime count that the audited `TransferComplete` aggregation does not consume.

**Verified:** `UNCOMPRESSED_16BIT_AUDIO` is direct signed 16-bit little-endian PCM-like sample storage within the collection record. `COMPRESSED_16BIT_AUDIO` is a self-contained, locally decoded differential Rice-family representation with explicit bit count, sample rate, and low-bit truncation parameter.

**Verified:** The tag-82 multipart start/final fields align with the audited higher-level aggregation fields.

**Verified:** Registration application data is a 141-byte version-1 clear serialization with a deterministic unkeyed UID fingerprint. That construction performs no encryption and is not a shared secret.

**Verified:** Fourteen canonical roots recursively reach exactly 27 local functions in every slice, including all four cold helpers. Five adjacent/inlined bodies bring the fully disassembled relevant set to 32. Every reached unresolved direct call is an archive-absent libc/compiler runtime service, not another protocol, codec, framing, or cryptographic dependency boundary.

**Unknown:** Whether the ring's on-device storage uses the same collection/record bytes, a transformed form, or encrypted storage.

**Unknown:** The outer recording-transfer request/response framing and the relationship between collection records and CoreBluetooth chunks.

**Unknown:** BLE link encryption, pairing/bonding policy, and radio-layer security.

**Unknown:** Any persistent firmware-side shared secret or security mechanism outside the exact host PPCommon/HSL paths. The PPCommon UID fingerprint is specifically ruled out as such a secret, but that does not prove no other secret exists.

These Unknown items are genuine next boundaries for later, separately authorized work. They are not silently converted into PPCommon claims or used to declare the overall brief complete.
