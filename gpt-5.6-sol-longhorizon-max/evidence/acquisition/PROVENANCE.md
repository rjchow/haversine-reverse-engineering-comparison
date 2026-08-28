# Haversine `03202f5` artifact provenance and identity

Recorded: 2026-08-27T11:18:41Z

## Scope and authoritative origin

The source of truth is `./brief.md` (SHA-256 `941cb0d94c37b5ac9373faaa431ec149e962137768db92a4c55d76420babbaf4`). The version-scoped corpus below was acquired only from its exact lines 11 and 15 URLs. Downloads were written to `.part` paths with `curl --fail --location --remove-on-error` and promoted to the canonical names only after successful exit. There are no remaining `.part` files under `./artifacts/03202f5`.

## iOS ARM64 artifact

- Brief URL and effective URL: `https://repo1.maven.org/maven2/io/github/coredevices/haversine/haversine-iosarm64/03202f5/haversine-iosarm64-03202f5.klib` (unchanged; one `HTTP/2 200` response block).
- Canonical local path: `./artifacts/03202f5/downloads/haversine-iosarm64-03202f5.klib`.
- Response time: `2026-08-27T11:15:51Z`.
- Content type and length: `application/octet-stream`, 135,410 bytes; the local file is also 135,410 bytes.
- SHA-256: `4f14675b857cff246dbc8ad607c3003972cc04506823e5ab40a42055eb7ec576`.
- Maven Central sidecar URL: `https://repo1.maven.org/maven2/io/github/coredevices/haversine/haversine-iosarm64/03202f5/haversine-iosarm64-03202f5.klib.sha256` (`HTTP 200`, 64 bytes).
- Sidecar SHA-256 value: `4f14675b857cff246dbc8ad607c3003972cc04506823e5ab40a42055eb7ec576`; exact match with the local digest.
- SHA-1: `44e74fa88480eed6a0bc53c3b02ddb731248a6b6`; exact match with response header `x-checksum-sha1`.
- MD5: `7f3947b7cf8dfaff904dd0ce2edf9cbe`; exact match with response header `x-checksum-md5` and ETag.
- Container identity: ZIP archive/KLIB, deflate compression, 50 entries, 370,691 uncompressed bytes.
- Integrity: `unzip -t` exited 0 and reported no compressed-data errors.
- Extracted root: `./artifacts/03202f5/extracted/iosarm64/default/` (40 regular files, 370,691 bytes).
- Manifest identity: `short_name=haversine`, `unique_name=io.github.coredevices.haversine\:haversine`, `compiler_version=2.2.20`, `abi_version=2.2.0`, `metadata_version=1.4.1`, `native_targets=ios_arm64`.
- Architecture carrier: `./artifacts/03202f5/extracted/iosarm64/default/targets/ios_arm64/`. Its `included/` and `native/` directories exist but contain zero regular files.
- Analysis-bearing members: nine serialized Kotlin IR files under `default/ir/`, plus the serialized module and 29 package metadata files under `default/linkdata/`.

## iOS Simulator ARM64 artifact

- Brief URL and effective URL: `https://repo1.maven.org/maven2/io/github/coredevices/haversine/haversine-iossimulatorarm64/03202f5/haversine-iossimulatorarm64-03202f5.klib` (unchanged; one `HTTP/2 200` response block).
- Canonical local path: `./artifacts/03202f5/downloads/haversine-iossimulatorarm64-03202f5.klib`.
- Response time: `2026-08-27T11:15:51Z`.
- Content type and length: `application/octet-stream`, 135,476 bytes; the local file is also 135,476 bytes.
- SHA-256: `9ba0534f81762d59c2e73b24f053933836fe10cbdf7497d578f8e950f53e46a7`.
- Maven Central sidecar URL: `https://repo1.maven.org/maven2/io/github/coredevices/haversine/haversine-iossimulatorarm64/03202f5/haversine-iossimulatorarm64-03202f5.klib.sha256` (`HTTP 200`, 64 bytes).
- Sidecar SHA-256 value: `9ba0534f81762d59c2e73b24f053933836fe10cbdf7497d578f8e950f53e46a7`; exact match with the local digest.
- SHA-1: `2b4b20e3b1d57b21a423445ba63458edaa0b51b0`; exact match with response header `x-checksum-sha1`.
- MD5: `a3256e5d42eb7ce81d81d7ba88105ecd`; exact match with response header `x-checksum-md5` and ETag.
- Container identity: ZIP archive/KLIB, deflate compression, 50 entries, 370,701 uncompressed bytes.
- Integrity: `unzip -t` exited 0 and reported no compressed-data errors.
- Extracted root: `./artifacts/03202f5/extracted/iossimulatorarm64/default/` (40 regular files, 370,701 bytes).
- Manifest identity: `short_name=haversine`, `unique_name=io.github.coredevices.haversine\:haversine`, `compiler_version=2.2.20`, `abi_version=2.2.0`, `metadata_version=1.4.1`, `native_targets=ios_simulator_arm64`.
- Architecture carrier: `./artifacts/03202f5/extracted/iossimulatorarm64/default/targets/ios_simulator_arm64/`. Its `included/` and `native/` directories exist but contain zero regular files.
- Analysis-bearing members: nine serialized Kotlin IR files under `default/ir/`, plus the serialized module and 29 package metadata files under `default/linkdata/`.

## Binary/slice identity and cross-candidate comparison

- Neither canonical artifact is a Mach-O executable, universal binary, object, or static library. Each is a KLIB ZIP container, and neither archive contains a Mach-O member or any regular file in its target-specific `native/` directory. There is therefore no Mach-O CPU slice to enumerate in these supplied artifacts.
- The actual Phase 1 inputs supplied here are the serialized Kotlin IR (`default/ir/*`) and link metadata (`default/linkdata/*`), retained independently under both extracted architecture roots. Architecture provenance is carried by the separate exact Maven coordinates, each manifest's `native_targets` field, and the corresponding empty target directory name.
- All 39 same-relative-path regular files other than `default/manifest` compare byte-for-byte identical across the two extracted corpora. The differing regular file is `default/manifest` (iOS ARM64 SHA-256 `815e66763c687e47b010740cee22cb4ccd76f976df29b7cde212d7e12d2ffe6d`; simulator SHA-256 `1c155ad06eb6769aedd7feea41c70a2d4fff98a463e46050906b36e01a4168ad`). The remaining structural difference is the empty `ios_arm64` versus `ios_simulator_arm64` target directory.
- This comparison is a packaging/identity observation only. It does not establish any protocol, audio, framing, or cryptographic conclusion.

## Durable verification evidence

- Artifact HTTP headers: `iosarm64-response-headers.txt`, `iossimulatorarm64-response-headers.txt`.
- Checksum-sidecar values and HTTP headers: `haversine-iosarm64-03202f5.klib.sha256`, `haversine-iossimulatorarm64-03202f5.klib.sha256`, `iosarm64-sha256-response-headers.txt`, `iossimulatorarm64-sha256-response-headers.txt`.
- Full archive listings: `iosarm64-archive-listing.txt`, `iossimulatorarm64-archive-listing.txt`.
- Full archive integrity transcripts: `iosarm64-archive-test.txt`, `iossimulatorarm64-archive-test.txt`.
- Extracted-tree digest inventories: `iosarm64-extracted-sha256.txt`, `iossimulatorarm64-extracted-sha256.txt`.
- Extracted-tree file identification: `iosarm64-extracted-file-types.txt`, `iossimulatorarm64-extracted-file-types.txt`.
- Cross-tree comparison: `extracted-tree-diff.txt`.

All evidence filenames in this section are relative to `./evidence/acquisition/`.
