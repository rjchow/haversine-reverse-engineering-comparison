# Exact PPCommon dependency provenance and payload classification (`03202f5`)

## Scope and result

This carrier establishes authoritative-input closure for the PPCommon cinterop
dependency used by the two audited Haversine Apple KLIBs. It covers dependency
identity, publication/variant/target mapping, retrieval, hashes, archive
integrity, manifests, native containers, architecture coverage, and direct code
section presence. It does **not** disassemble or interpret PPCommon functions.

Both applicable exact PPCommon KLIBs are available and implementation-bearing:

- device: eight ARM64 Mach-O objects with nonempty `__text` sections;
- simulator: a two-slice universal library containing the same eight object
  names for ARM64 and x86_64, all with nonempty `__text` sections.

This is a payload-presence/classification result only. Object names such as
`DDRiceCompression.o`, `PPCollection.o`, and `PPRingApplicationData.o` are
archive inventory facts, not evidence of codec, framing, encryption,
BLE-security, or secret-lifetime behavior.

## Authoritative origin and identity chain

The identity was resolved only from previously audited inputs:

1. Both exact canonical `03202f5` KLIB manifests contain exactly one dependency
   named
   `io.github.coredevices.haversine:haversine-cinterop-PPCommon`. The manifests
   do not encode a standalone PPCommon version.
2. The audited root Gradle metadata for
   `io.github.coredevices.haversine:haversine:03202f5` uniquely maps the exact
   device and simulator API variants through `available-at` records.
3. The two audited target publication metadata files each retain the audited
   HSL cinterop file as an anchor and list exactly one PPCommon cinterop file in
   the same exact API variant.
4. Those PPCommon files therefore inherit their exact publication context from
   the root component version and target publication. No guessed standalone
   coordinate or version is assigned.

The metadata source bytes are pinned as follows:

| Role | Saved audited source | SHA-256 |
|---|---|---|
| root module | `hsl-dependency-provenance-03202f5/metadata/haversine-03202f5.module` | `fbec57094ef8dd94a9eecdfb342e355c6ba67001c8ec78165ae97c34dd13c65d` |
| device module | `hsl-dependency-provenance-03202f5/metadata/haversine-iosarm64-03202f5.module` | `0843b1791445ab65fa537c76aede94b1d4c660a6b86acfd9c5d40b959501c6b7` |
| simulator module | `hsl-dependency-provenance-03202f5/metadata/haversine-iossimulatorarm64-03202f5.module` | `c875d15237509df26c0f3b460cf70fcc2da1c95f958c9418a967a9422beb5b00` |

The HSL anchor files remain the exact audited inputs at SHA-256
`d515f1a62ad2ed7479fa964cbeb2f63e68443d4309d83c87fed4ba8f9ab1dc21`
(device) and
`98cf6bad80999aa22bc58597b43bf5400ce7e0a486481199b8a757f0f54555bf`
(simulator). The validator also pins all four repaired HSL-native carrier files;
it does not use superseded HSL evidence.

## Exact target selections

| Canonical dependency | Resolved root component | Platform publication | Variant / target | Logical file | Repository file |
|---|---|---|---|---|---|
| `haversine-cinterop-PPCommon` | `io.github.coredevices.haversine:haversine:03202f5` | `io.github.coredevices.haversine:haversine-iosarm64:03202f5` | `iosArm64ApiElements-published` / `ios_arm64` | `haversine-iosArm64Cinterop-PPCommonMain-03202f5.klib` | `haversine-iosarm64-03202f5-cinterop-PPCommon.klib` |
| `haversine-cinterop-PPCommon` | `io.github.coredevices.haversine:haversine:03202f5` | `io.github.coredevices.haversine:haversine-iossimulatorarm64:03202f5` | `iosSimulatorArm64ApiElements-published` / `ios_simulator_arm64` | `haversine-iosSimulatorArm64Cinterop-PPCommonMain-03202f5.klib` | `haversine-iossimulatorarm64-03202f5-cinterop-PPCommon.klib` |

The exact root `available-at` URLs are respectively:

- `../../haversine-iosarm64/03202f5/haversine-iosarm64-03202f5.module`
- `../../haversine-iossimulatorarm64/03202f5/haversine-iossimulatorarm64-03202f5.module`

The validator rejects a missing, duplicate, target-mismatched, component-
mismatched, or cross-target-duplicated selection.

## Retrieval and endpoint evidence

Acquisition occurred at `2026-08-27T16:23:01Z`. Ten bounded Maven Central GETs
were made: the root module/POM; both platform modules/POMs; and the two selected
PPCommon KLIBs plus their two SHA-256 sidecars. Every request returned HTTP 200,
had no effective-URL change, and is linked to a saved payload by byte count and
SHA-256.

Complete requested/effective URLs, status codes, response headers, payload byte
counts, and hashes are saved in `retrieval-record.txt` and `responses/`. All six
fresh module/POM responses compare byte-for-byte equal to the admitted round 8
HSL-provenance copies. No alternate version, publication, architecture, mirror,
repository, or source snapshot was queried.

A later read-only `--verify-remote` pass re-fetched the same ten endpoints; all
ten again returned HTTP 200 without redirect and compared byte-for-byte equal to
the saved inputs. Its exact deterministic endpoint result is preserved in
`remote-validation-output.txt`.

The selected artifact endpoints are:

- `https://repo1.maven.org/maven2/io/github/coredevices/haversine/haversine-iosarm64/03202f5/haversine-iosarm64-03202f5-cinterop-PPCommon.klib`
- `https://repo1.maven.org/maven2/io/github/coredevices/haversine/haversine-iossimulatorarm64/03202f5/haversine-iossimulatorarm64-03202f5-cinterop-PPCommon.klib`

## Artifact identities

| Target | Bytes | SHA-512 | SHA-256 | SHA-1 | MD5 |
|---|---:|---|---|---|---|
| iOS ARM64 | 52,154 | `bc3ea5280fbc2208f01af11be98d8cf7b0f64cbcfb026ee5cefe2ed1fdd6babfd697cb7720788ddcabd2561f81eff404b24b8f9bb9b9deabb9e64e5106ad80fc` | `d77e25abb94f8a199dab7857cb8250d0022460e0319a843fc8805c46244d2732` | `8f116be74171949b745bbf4a31d5e1de7df2810b` | `ea7520a2f11486d1b6c2d684cb4563ae` |
| iOS Simulator ARM64 publication | 65,671 | `579da2eeb6421ebde9e5d36f57a2cfe8d95d8f132fa8dd8e0932515050210818c009626a72b4f381f81b61df29a7a3ed0903fef50d768cf377035d7db5cda091` | `d6ada452614b9c178206f3ca81ed9c70499dc021b70fd21af15dd11442aa117b` | `d53c8b2ca5375599b415993830a29e65c8d6f891` | `aa94c263ea38b4db4e3d54b82f1f0e59` |

Every value matches the selected Gradle file record. Each downloaded SHA-256
also matches its repository sidecar.

## KLIB integrity and manifests

Both files are 18-entry ZIP/KLIB containers. Direct ZIP parsing verifies unique
and path-safe member names, all CRCs, and one manifest per KLIB. Stock `unzip -t`
independently reports no errors; its complete output is saved in
`tool-corroboration.txt`.

Both manifests report:

- `compiler_version=2.2.20`, `abi_version=2.2.0`;
- `interop=true`, `ir_provider=kotlin.native.cinterop`;
- `language=Objective-C`, `modules=PPCommon`, `package=PPCommon`;
- `staticLibraries=libPPCommon_static.a`;
- `unique_name=io.github.coredevices.haversine:haversine-cinterop-PPCommon`.

The device manifest has `native_targets=ios_arm64`; the simulator manifest has
`native_targets=ios_simulator_arm64`. Neither KLIB contains an `ir/bodies.knb`
container. That absence does not make the KLIBs metadata-only because each
bundles a code-bearing `libPPCommon_static.a`.

Complete archive listings, member hashes, exact manifests, extracted trees,
and payload classifications are saved under `inventories/` and `extracted/`.

## Direct implementation-body classification

### Device

`default/targets/ios_arm64/included/libPPCommon_static.a` is a 38,776-byte ar
archive at SHA-256
`83101cb5c59856f54c9f76e366ce58a324bb5f76abf17f11219efb7760fe56fb`.
It contains eight ARM64 Mach-O objects. Each has one nonempty `__text` section;
the sections total 10,856 bytes.

### Simulator

`default/targets/ios_simulator_arm64/included/libPPCommon_static.a` is a
75,512-byte Mach-O universal container at SHA-256
`d2942e9155e33550a74f383604648dc2bb120a734c8619f4769acec2f247c6ca`.
Its exact slices are:

- x86_64 ar slice: 36,560 bytes, SHA-256
  `f889bfb4f09675695631474742db80fb4dd6f16f0ce1b6f57334fd196af1fd97`;
- ARM64 ar slice: 38,904 bytes, SHA-256
  `f5789e06931706267924012aa0382a9cd71b3d2cd9b3378d9ce2e6d05e3a0a03`.

Each slice contains eight Mach-O objects with nonempty `__text`: 10,897 bytes
for x86_64 and 10,856 bytes for ARM64, or 21,753 bytes total.

Each KLIB also contains a target-specific `cstubs.bc` LLVM bitcode wrapper. The
classification relies on the separately included Mach-O static-library bodies,
not on treating cinterop stubs as PPCommon implementation.

## Architecture coverage comparison

All three admitted slices contain the same eight member names:

- `DDRiceCompression.o`
- `PPSatelliteEvents.o`
- `PPParsing.o`
- `PPRebootReasons.o`
- `PPBluetoothUtils.o`
- `PPTypes.o`
- `PPRingApplicationData.o`
- `PPCollection.o`

Device ARM64 and simulator ARM64 have equal per-member `__text` counts and byte
sizes, while their full object hashes differ. Simulator x86_64 has the same
member-name coverage with architecture-specific object hashes and code sizes.
The complete per-object hashes and code-section sizes are in
`inventories/architecture-comparison.txt` and the two
`*-native-object-inventory.txt` files. This is structural comparison only, not
a behavioral-equivalence claim.

## Reproducible validation and candidate hygiene

`acquire_validate_ppcommon.py` performs the following checks:

- pins the brief, canonical KLIBs, audited HSL provenance files, exact HSL
  anchors, and all four repaired HSL-native carrier files;
- proves root component, `available-at`, platform publication, POM, variant,
  target, HSL-anchor, and unique PPCommon-file mappings;
- verifies all four publisher hashes, sidecars, byte counts, KLIB integrity,
  path safety, manifests, extracted-member equality, native containers, fat
  slices, ar members, Mach-O architectures, and nonempty code sections;
- checks that the three exact architecture slices have eight shared object names
  and that the two ARM64 slices have matching per-member code-section sizes;
- links all ten response records to exact local payloads and URLs;
- rejects artifact-set contamination, transient candidates, and multiple
  PPCommon provenance carriers;
- reproduces independent `file`, `unzip`, `llvm-ar`, and `llvm-objdump`
  container/member/section checks without semantic disassembly.

The deterministic local result is saved in `validation-output.txt`.
The saved `negative-test-output.txt` records deliberate in-memory
mutations and proves rejection of a duplicate PPCommon variant candidate, a
wrong target mapping, a wrong root component version, and an artifact hash
mismatch; none of those mutations enters the evidence corpus.
`--verify-only` performs no network access or filesystem writes;
`--verify-remote` re-fetches only the same ten exact endpoints and requires
byte-for-byte equality with the saved inputs.

There is one PPCommon provenance carrier and exactly two admitted artifact
candidates, one uniquely selected for each target. No partial, temporary,
bytecode-cache, alternate-version, or alternate-publication candidate is part
of this carrier.

## Boundary and next step

Authoritative-input closure is satisfied for the applicable exact PPCommon
device and simulator inputs, and both contain implementation-bearing native
bodies. The next separately bounded increment may analyze those admitted bodies
and continue the backward trace from `TransferComplete`.

This carrier makes no finding about PPCommon codec behavior, stored or wire
formats, complete packet framing, application/storage encryption, BLE link
security, or persistent shared-secret construction and lifetime.
