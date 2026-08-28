# HSL dependency provenance and payload classification (`03202f5`)

## Scope and result

This evidence increment resolves and acquires only the exact
`haversineSatelliteLibrary` cinterop inputs used by the two canonical Apple
variants. It does not acquire or analyze PPCommon, and it makes no HSL behavior,
codec, framing, encryption, or persistent-secret claim.

Authoritative-input closure succeeded. Maven Central's exact Gradle publication
metadata maps the canonical dependency unique name to one hash-pinned HSL
cinterop KLIB in each applicable Apple API variant. Both files were retrieved
from those mapped URLs and independently match the metadata's size, SHA-512,
SHA-256, SHA-1, and MD5 plus the repository's `.sha256` sidecar.

Both exact KLIBs are implementation-bearing through bundled native libraries:

- The iOS ARM64 KLIB contains an `ar` library with 37 ARM64 Mach-O object files;
  35 have nonzero code sections totaling 675,296 bytes.
- The iOS Simulator ARM64 KLIB contains a two-slice (`x86_64`, `arm64`) fat
  library. Each slice is an `ar` library with 37 Mach-O objects; 70 of the 74
  objects have nonzero code sections totaling 1,408,123 bytes.

Neither KLIB has a serialized `ir/bodies.knb` container. Each instead contains
declaration linkdata, one generated cinterop LLVM-bitcode wrapper, and the
bundled implementation-bearing native library. This classification establishes
payload availability only; it is not behavioral analysis.

## Identity derivation without a guessed version

1. Both audited canonical manifests contain the exact dependency unique name
   `io.github.coredevices.haversine:haversine-cinterop-haversineSatelliteLibrary`
   in `depends`. They contain no dependency version. The canonical manifest
   targets are separately fixed as `ios_arm64` and `ios_simulator_arm64`.
2. The brief's canonical KLIBs are files of the authoritative versioned Maven
   publications
   `io.github.coredevices.haversine:haversine-iosarm64:03202f5` and
   `io.github.coredevices.haversine:haversine-iossimulatorarm64:03202f5`.
3. Each exact platform `.module` record identifies its component as
   `io.github.coredevices.haversine:haversine:03202f5` and links to
   `../../haversine/03202f5/haversine-03202f5.module`. This appears at lines
   3–7 of each saved platform metadata file.
4. Inside the exact API variant, the publisher lists exactly one file whose
   logical and URL names contain
   `Cinterop-haversineSatelliteLibraryMain-03202f5.klib` and
   `-cinterop-haversineSatelliteLibrary.klib`. The mapping and hashes are at
   lines 90–97 of each platform `.module` file.
5. The acquired KLIB manifest independently closes the other end of the mapping:
   `interop=true`, `ir_provider=kotlin.native.cinterop`,
   `language=Objective-C`, `modules=HaversineSatelliteLibrary
   HaversineSatelliteLibrary.Swift`, the exact target, static library
   `libHaversineSatelliteLibrary.a`, and the same dependency `unique_name`.

Therefore the dependency does not need, and was not assigned, a guessed
standalone Maven module/version. Its exact published identity is the HSL
cinterop file carried by component version `03202f5` in each exact platform
publication and API variant:

| Canonical KLIB dependency name | Platform publication | Exact variant | Target | Exact HSL file |
| --- | --- | --- | --- | --- |
| `io.github.coredevices.haversine:haversine-cinterop-haversineSatelliteLibrary` | `io.github.coredevices.haversine:haversine-iosarm64:03202f5` | `iosArm64ApiElements-published` | `ios_arm64` | `haversine-iosarm64-03202f5-cinterop-haversineSatelliteLibrary.klib` |
| same | `io.github.coredevices.haversine:haversine-iossimulatorarm64:03202f5` | `iosSimulatorArm64ApiElements-published` | `ios_simulator_arm64` | `haversine-iossimulatorarm64-03202f5-cinterop-haversineSatelliteLibrary.klib` |

The simulator publication's bundled native library also has an `x86_64`
simulator slice. That does not change candidate selection: the publication
variant and cinterop KLIB manifest both identify the selected Kotlin/Native
target as `ios_simulator_arm64`.

## Authoritative source and retrieval record

The source boundary was the exact Maven Central distribution tree already
authoritative for the brief-linked artifacts:

`https://repo1.maven.org/maven2/io/github/coredevices/haversine/`

The bounded request set comprised the root `.module`/POM, both exact platform
`.module`/POM files, the two metadata-selected HSL KLIBs, and their two SHA-256
sidecars. All 10 requests returned HTTP 200 with no redirect. Requested URLs,
effective URLs, response sizes and hashes are saved in `retrieval-record.txt`;
full response records are under `responses/`.

The root POM identifies `https://github.com/coredevices/haversine-kmp` as the
project and SCM URL. No source-repository query was needed because exact,
implementation-bearing, hash-pinned target files were available directly from
the publication. No PPCommon artifact or PPCommon checksum endpoint was
requested. The unavoidable raw platform metadata includes the publisher's
separate PPCommon filename, but it was neither selected nor acquired.

## Acquired artifact identities

| Target | Bytes | SHA-512 | SHA-256 |
| --- | ---: | --- | --- |
| iOS ARM64 | 1,269,615 | `925e8ac746ccc47f2fd8d834d7b672fc1e76ee1620d850edf0241672b548740246a655cfd2ec3fef62585685d849a48e5bc1ca0f8d9737a2b196fbc197d714d2` | `d515f1a62ad2ed7479fa964cbeb2f63e68443d4309d83c87fed4ba8f9ab1dc21` |
| iOS Simulator ARM64 | 2,393,854 | `3622e63a1385bdf93aa3671f41f4f93c0d59ef5c9985205dea7a7f1fb0cd4460920055dd7b3401153e0c932761650a5856e88f46c1e5403fdde9cc4c1c6a6616` | `98cf6bad80999aa22bc58597b43bf5400ce7e0a486481199b8a757f0f54555bf` |

The exact SHA-1/MD5 values and all four metadata comparisons are saved in each
`inventories/*-classification.txt`. Each SHA-256 also exactly matches the saved
repository sidecar.

## Archive and implementation-payload evidence

Each artifact is a valid, duplicate-free, path-safe 16-entry ZIP/KLIB whose
members all pass CRC validation. Complete inventories include compressed and
uncompressed sizes, CRC32, member SHA-256, magic classification, and member
path. Extracted bytes under `extracted/` match the corresponding archive members.

### iOS ARM64

- KLIB manifest: `unique_name` exactly matches the canonical dependency;
  `native_targets=ios_arm64`; Kotlin/Native compiler `2.2.20`;
  `staticLibraries=libHaversineSatelliteLibrary.a`.
- No `ir/bodies.knb` member is present.
- `default/targets/ios_arm64/included/libHaversineSatelliteLibrary.a` is
  4,571,936 bytes, SHA-256
  `3683659731383b6ca779a75b05b249bacad12bbae727ccf7a948a3369c99cdaa`.
- The `ar` inventory contains 37 thin ARM64 Mach-O 64-bit objects. The saved
  Mach-O load-command/section census finds nonzero instruction/code sections in
  35 objects, 675,296 code bytes total.
- `default/targets/ios_arm64/native/cstubs.bc` is a 64,192-byte LLVM-bitcode
  wrapper, SHA-256
  `73889b6685864fc76dfc199a4ee0817e26609ed76158e8bec92a3dae111622cb`.

### iOS Simulator ARM64

- KLIB manifest: the same exact dependency `unique_name`;
  `native_targets=ios_simulator_arm64`; Kotlin/Native compiler `2.2.20`;
  `staticLibraries=libHaversineSatelliteLibrary.a`.
- No `ir/bodies.knb` member is present.
- `default/targets/ios_simulator_arm64/included/libHaversineSatelliteLibrary.a`
  is 9,005,008 bytes, SHA-256
  `bdffecdf1f46d9313a058df6f75bce2e53a8a2d3c038b4175faead1f59fa264b`.
- The file is a big-endian Mach-O universal container with an `x86_64` `ar`
  slice (4,437,656 bytes) and an `arm64` `ar` slice (4,567,304 bytes). Each has
  37 thin Mach-O 64-bit objects. Across both slices, 70 objects have nonzero
  instruction/code sections, 1,408,123 code bytes total.
- `default/targets/ios_simulator_arm64/native/cstubs.bc` is a 66,256-byte
  LLVM-bitcode wrapper, SHA-256
  `16306fd3b74df74936876ec7d882d3709a368a028f706eba145cfaa1dc391fa0`.

The object-level evidence is in `inventories/*-native-object-inventory.txt`.
Every row records its containing KLIB member/slice, object name, size, SHA-256,
magic type, CPU architecture, Mach-O file type, code-section count, and code
bytes. This is direct evidence of native implementation bodies, not merely a
filename-based inference.

## Reproduction and preservation validation

The bounded script is `acquire_validate_hsl.py`. It selects an artifact only
after asserting the canonical dependency name, exact component/version,
variant name, target attributes, and a unique HSL cinterop file mapping. It
checks repository sidecars, all metadata hashes, ZIP integrity, KLIB manifests,
fat/ar bounds, Mach-O object identities, and nonzero code sections. It contains
no HSL behavioral analysis.

Local read-only reproduction:

```sh
python3 -B ./evidence/hsl-dependency-provenance-03202f5/acquire_validate_hsl.py --verify-only
```

Read-only authoritative remote recheck of the same 10 endpoints:

```sh
python3 -B ./evidence/hsl-dependency-provenance-03202f5/acquire_validate_hsl.py --verify-remote
```

The saved deterministic result is `validation-output.txt`. It verifies:

- authoritative brief identity;
- all audited Phase 1–3 carrier hashes;
- both canonical archive hashes;
- all 40 files in each canonical extracted-tree hash inventory;
- root/platform POM and module identity;
- exact variant/file linkage and every acquired artifact hash;
- archive, manifest, target, native-object, and code-section classification;
- intentional exclusion of PPCommon acquisition.

## Evidence carrier

All new state is confined to this single extension:

`./evidence/hsl-dependency-provenance-03202f5/`

- `HSL-DEPENDENCY-EVIDENCE.md`: this result and interpretation boundary.
- `acquire_validate_hsl.py`: bounded acquisition and validation implementation.
- `retrieval-record.txt` and `responses/`: exact endpoint outcomes and headers.
- `metadata/`: saved root/platform publication metadata, POMs, and repository
  SHA-256 sidecars.
- `artifacts/`: exactly the two metadata-selected HSL KLIBs.
- `extracted/`: their member-exact extracted trees.
- `inventories/`: complete member/hash/manifest/native-object/classification
  evidence for each target.
- `validation-output.txt`: deterministic local validation result.

## Remaining boundary

Authoritative HSL implementation-bearing input is now available for both exact
Apple variants. Any behavioral reverse engineering of those bodies is a later
increment. PPCommon acquisition remains a separate outstanding prerequisite.
Audio codec/storage/wire format, framing, BLE versus application/storage
encryption, and persistent-secret semantics remain unresolved and are not
changed by this acquisition result.
