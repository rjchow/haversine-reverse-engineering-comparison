# Exact 03202f5 host security and persistent-secret analysis

## Status and scope

This is the bounded security-analysis increment for the exact admitted `03202f5` host corpus. It is not the final ten-section technical report. It separately evaluates BLE link security, application-layer payload encryption, local host storage, the application-data lifecycle, and the persistent shared-secret hypothesis. It does not acquire or substitute firmware, alternate versions, architectures, repositories, source snapshots, or packet captures.

The evidence horizon is deliberately asymmetric:

- Direct host implementation evidence is available for the canonical Kotlin/Native declarations and for HSL and PPCommon native objects on device ARM64, simulator ARM64, and simulator x86_64.
- CoreBluetooth dispatch is an exact external boundary. No paired-device state or BLE packet capture is available.
- No provenance-closed ring-firmware implementation is available. Firmware storage, pre-callback transformations, Bluetooth bond material, and secret lifetime cannot be inferred from the host artifacts.

## Classification summary

| Question | Determination | Bounded reason |
| --- | --- | --- |
| BLE link security | **Unresolved** for the negotiated connection | HSL invokes ordinary CoreBluetooth connect, discovery, notification, and write operations, but the admitted code neither configures nor reads pairing, bonding, authentication, or negotiated link-encryption state. CoreBluetooth and the ring Bluetooth stack are external. |
| Explicit host BLE security controls | **Not observed** | The every-member symbol/string/relocation and actual-selector searches find no explicit pairing, bonding, authenticated-write, encryption-required, or link-security-state operation. This is a direct negative about the admitted host code, not a claim that the live link is unencrypted. |
| Application-layer payload encryption | **Refuted within the admitted host recording and application-data paths** | HSL passes the reconstructed collection bytes unchanged to the Kotlin/PPCommon path; PPCommon parses and DD-Rice-decodes those bytes without a key/cipher call; the programmed application-data record is clear and unkeyed. |
| HSL-selected protected local storage | **Refuted** | HSL JSON-encodes cached state and stores it under a UUID-derived key in standard `NSUserDefaults`. No Keychain, `SecItem`, key, cipher, or protected-file API is invoked. |
| OS/device protection of the `NSUserDefaults` backing store | **Unresolved / outside the artifacts** | Static HSL code does not expose the eventual filesystem data-protection class or live device state. |
| Ring storage-at-rest encryption | **Unresolved** | The admitted trace ends at CoreBluetooth. Host callback bytes do not prove the physical flash representation or a firmware-side pre-callback transform. |
| Specific registration-derived application shared-secret hypothesis | **Refuted for the admitted host mechanism** | No application secret is generated, received, exchanged, persisted, selected per ring, or supplied to recording decoding. The 141-byte provisioning record contains version, nonsecret fingerprint, timestamp, and UID. |
| Some other persistent firmware-side secret | **Unresolved** | The unavailable firmware and absent device/packet evidence prevent a conclusion about a firmware-only secret, bond material, lifetime, or access gating. |

“Refuted” above is intentionally scoped. It means the complete admitted host implementation does not implement or invoke the proposed mechanism. It is not a retrospective claim about unavailable firmware or runtime state.

## Exact inputs and identity closure

The analyzer rehashes and ZIP-tests every consumed KLIB before analysis. The raw transcript pins the following principal inputs at lines 6–31:

- `./brief.md`: SHA-256 `941cb0d94c37b5ac9373faaa431ec149e962137768db92a4c55d76420babbaf4`.
- Canonical device KLIB: SHA-256 `4f14675b857cff246dbc8ad607c3003972cc04506823e5ab40a42055eb7ec576`.
- Canonical simulator KLIB: SHA-256 `9ba0534f81762d59c2e73b24f053933836fe10cbdf7497d578f8e950f53e46a7`.
- Exact HSL device and simulator KLIBs: SHA-256 `d515f1a62ad2ed7479fa964cbeb2f63e68443d4309d83c87fed4ba8f9ab1dc21` and `98cf6bad80999aa22bc58597b43bf5400ce7e0a486481199b8a757f0f54555bf`.
- Exact PPCommon device and simulator KLIBs: SHA-256 `d77e25abb94f8a199dab7857cb8250d0022460e0319a843fc8805c46244d2732` and `d6ada452614b9c178206f3ca81ed9c70499dc021b70fd21af15dd11442aa117b`.
- All admitted Phase 2, Phase 3, HSL native, PPCommon native, outer-framing, and ring-boundary carrier files are individually hash-pinned by the analyzer. A changed predecessor blocks regeneration.

The publication chain remains component `io.github.coredevices.haversine:haversine:03202f5`, device variant `iosArm64ApiElements-published` / target `ios_arm64`, and simulator variant `iosSimulatorArm64ApiElements-published` / target `ios_simulator_arm64`.

The exact archive and slice identities are recorded at raw lines 161–307:

- HSL device ARM64 archive: `3683659731383b6ca779a75b05b249bacad12bbae727ccf7a948a3369c99cdaa`.
- HSL simulator ARM64 slice: `6cf9d2cc62c9574f3fd6c2f20433106502cb03e29c1b07a6a9b89f177dfd1527`.
- HSL simulator x86_64 slice: `64719866eb17064860165f2bf8cc5cf2b2c09d6cffaaefa937c365365beeb679`.
- PPCommon device ARM64 archive: `83101cb5c59856f54c9f76e366ce58a324bb5f76abf17f11219efb7760fe56fb`.
- PPCommon simulator ARM64 slice: `f5789e06931706267924012aa0382a9cd71b3d2cd9b3378d9ce2e6d05e3a0a03`.
- PPCommon simulator x86_64 slice: `f889bfb4f09675695631474742db80fb4dd6f16f0ce1b6f57334fd196af1fd97`.

No new implementation dependency was encountered.

## Exhaustive method

The analyzer performs all of these checks offline:

1. Revalidates every pinned identity and every consumed archive.
2. Searches every regular member of both canonical KLIBs and both exact HSL and PPCommon KLIBs for the declared security, key, crypto, storage, and lifecycle terms. The per-member identities and hit offsets are saved at raw lines 36–159.
3. Reconstructs device ARM64, simulator ARM64, and simulator x86_64 and inventories all 37 HSL plus 8 PPCommon object members in each slice.
4. Saves all 35,039 Mach-O symbol records with member, table index, section, value, and file offset. Counts are 12,105/12,089/10,026 for HSL and 275/275/269 for PPCommon across device ARM64/simulator ARM64/simulator x86_64 (raw lines 310, 12455, 24584, 34650, 34934, and 35218).
5. Resolves every undefined name against all 45 objects in its slice: 993 names for device ARM64 and 992 for each simulator slice. `_objc_msgSend` is accepted as external only after the full map has zero definitions (raw line 38476).
6. Searches every object’s exact symbols, printable strings with standalone crypto boundaries, and relocation targets. It separately searches BLE-security terms and storage/lifecycle terms. The saved result is zero cryptographic candidates and zero pairing/bonding/authenticated-write/encryption-required candidates across the whole native corpus (raw lines 40231–40232).
7. Saves every Mach-O linker option so the broad Swift `-framework Security` autolink cannot be mistaken for a reached cryptographic API.
8. Inventories actual Objective-C selector-reference symbols. It also records x86_64’s retained method strings and generic `__objc_selrefs` call sites because that exact architecture omits the ARM objects’ local `L_selector(...)` names.
9. Saves complete relocations for every selected security-relevant HSL/PPCommon member and complete disassembly for the BLE, callback, application-data, cache, lifecycle, PP parser, and DD-Rice functions.

The analyzer has an explicit false-boundary mode. A claim that a symbol is unresolved fails if any of the 45 objects in any slice defines it.

## BLE link security

### Direct host controls

The actual ARM64 selector-reference inventory contains the expected ordinary CoreBluetooth operations:

- Device ARM64 `CBCentralManagerAdaptor.o`: `connectPeripheral:options:` at selector value `0xf9a8` (raw line 40398).
- Simulator ARM64 equivalent: `0xf768` (raw line 40543).
- Device ARM64 `CBConnectedPeripheralAdaptor.o`: `maximumWriteValueLengthForType:` at `0x117d8`, `writeValue:forCharacteristic:type:` at `0x117e0`, `properties` at `0x117e8`, `setNotifyValue:forCharacteristic:` at `0x117f0`, `discoverCharacteristics:forService:` at `0x11800`, and `discoverServices:` at `0x11820` (raw lines 40414–40423).
- Simulator ARM64 contains the same selectors at architecture-relative values `0x11588` through `0x115d0` (raw lines 40559–40568).

The x86_64 objects strip these local selector symbols, an architecture difference that must not be reported as missing behavior. The method-name strings remain in the exact objects: `connectPeripheral:options:` at `CBCentralManagerAdaptor.o` file offset `0x12a0f`; notification/write/discovery strings at `CBConnectedPeripheralAdaptor.o` file offsets `0x12042`–`0x12107`; and generic `__objc_selrefs` loads appear in the disassembly (raw lines 40708–40715 and the selected disassembly section).

The private connect body is:

`_$s25HaversineSatelliteLibrary23CBCentralManagerAdaptorC010_connectToB033_798E1641657EF85CF9DEFAD4555684AELL4withy10Foundation4UUIDV_tF`

Its exact ranges and CoreBluetooth dispatch points are:

- Device ARM64 `CBCentralManagerAdaptor.o`, `[0x29d4,0x2d34)`, `_objc_msgSend` relocation at `0x2cd0`. Immediately before that call, `mov x3, #0` supplies nil `options:`.
- Simulator ARM64, `[0x2948,0x2c98)`, call at `0x2c34`, also preceded by `mov x3, #0`.
- Simulator x86_64, `[0x2b80,0x2ed0)`, call at `0x2e63`, with `xorl %ecx,%ecx` supplying the nil fourth argument.

These coordinates are in the HSL function/call map at raw lines 40841 onward, 41530 onward, and 42219 onward; the complete instructions are in the selected-disassembly section.

The `subscribeToTelestoUpdates...TY0_` body enables notifications on two Telesto characteristics:

- Device ARM64 `[0x2038,0x2358)`: `setNotifyValue:true` dispatches at `0x2190` and `0x21a4`.
- Simulator ARM64 `[0x2008,0x2328)`: dispatches at `0x2160` and `0x2174`.
- Simulator x86_64 `[0x2540,0x28b0)`: dispatches at `0x26cb` and `0x26e2`.

The ARM bodies materialize Boolean `1` in `w2`; x86_64 uses `movl $1,%edx`. These calls request notification delivery. They do not themselves prove an encrypted link.

The send body is `CBConnectedPeripheralAdaptor.send(bytes:to:type:)`. Across all slices it reads `CBCharacteristic.properties`, tests only property bit 3 (`0x8`, ordinary write support), obtains `maximumWriteValueLengthForType:`, and calls `writeValue:forCharacteristic:type:`. ARM64 uses `tbnz w0,#3`; x86_64 uses `testb $8,%al`. It does not inspect encryption-required or authenticated-signed-write property bits.

### Negative finding and runtime boundary

The actual-selector scan has zero selector names containing pairing, bonding, encryption, authentication, secure, Keychain, or `SecItem`. The independent standalone BLE-security candidate census is also zero. `centralManager:didUpdateANCSAuthorizationForPeripheral:` is present only as optional Objective-C protocol metadata on ARM64 and as a retained method string on x86_64; it is not an actual selector reference and it concerns ANCS authorization, not BLE link encryption.

Therefore, the strongest permissible result is:

- No explicit BLE security control or negotiated-security-state read is directly implemented by the admitted host objects.
- Whether CoreBluetooth and the peripheral negotiated encryption, authenticated pairing, or bonding is **Unresolved**. A live paired device, OS state, or packet evidence would be required. Nil connect options and ordinary notification/write calls do not establish an unencrypted link.

## Application-layer payload encryption

The admitted recording path reaches the following exact sequence without a cryptographic operation:

`CoreBluetooth callback -> HSL raw Data routing -> Telesto receive/operation completion -> collection buffer memcpy -> both adjacent Swift bridge bodies -> canonical Kotlin ByteArray -> PPCommon record parser -> direct PCM copy or DD-Rice decode`

The ring-boundary and outer-framing carriers already establish that HSL forwards the notification payload bytes and reassembled collection bytes unchanged at the host layer. This carrier preserves the complete relocations/disassembly for the callback, HSL transfer, both adjacent Swift bridge bodies, all selected PPCommon parser functions, and all DD-Rice decoder functions. It does not reinterpret the outer transfer’s 512-step guard as a collection-count limit.

The PP collection/audio closure has no dependency on `PPRingApplicationData`, its fingerprint, any key store, or any cipher. Raw line 43077 records this direct closure finding, while the PP call maps immediately above it show local resolution of `GSParseRecordsInRawData` and DD-Rice functions rather than a crypto boundary.

The all-member candidate census found no AES, AES-CCM/GCM/CTR/CBC/XTS, ChaCha, Poly1305, Salsa, HKDF, HMAC, SHA-keying, Curve25519/X25519/P-256/ECDH, cipher, nonce, symmetric/private/public key, `SecItem`, `SecKey`, `SecRandom`, CommonCrypto, or CryptoKit symbol/string/relocation target. This is stronger than a surface string search because it covers every symbol and relocation and the reached recording closure.

Many Swift HSL objects contain `-framework Security` in `LC_LINKER_OPTION`; PPCommon objects do not. The exact list is saved at raw lines 40234–40375. Because there is no direct Security/CommonCrypto/CryptoKit API reference, this broad Swift autolink is contamination, not evidence of cryptographic behavior.

The result is **Refuted within the admitted host recording path**: Haversine does not receive ciphertext and invoke an application-layer decryptor before PPCommon. This does not settle ring flash storage or a firmware-side transform that produces parseable clear bytes before CoreBluetooth delivery.

## Local storage protection

The only directly reached HSL persistence implementation is `HaversineUserDefaultsCache` in `HaversineEnvironment.o`:

- Actual device ARM64 selectors: `standardUserDefaults` `0x35c38`, `dataForKey:` `0x35c40`, `removeObjectForKey:` `0x35c48`, `setObject:forKey:` `0x35c50`, and `dictionaryRepresentation` `0x35c58` (raw lines 40434–40438).
- Simulator ARM64 equivalents are at `0x35a58`–`0x35a78` (raw lines 40579–40583).
- Simulator x86_64 retains the same method strings in `HaversineEnvironment.o` at file offsets `0x2cae5`–`0x2cb2c` (raw lines 40716–40720).

`fetchCachedState(for:)` invokes `dataForKey:` then `JSONDecoder.decode`:

- ARM64 function `[0x9c4,0xbb4)`, decoder call at `0xafc`, Objective-C dispatch at `0xa7c`.
- x86_64 function `[0xaa0,0xca0)`, decoder call at `0xbc6`, dispatch at `0xb3f`.

`cacheState(_:for:)` invokes `JSONEncoder.encode` then standard `NSUserDefaults.setObject:forKey:`:

- ARM64 function `[0xbb4,0xde0)`, encoder call at `0xccc`, Objective-C dispatches at `0xd18` and `0xd90`.
- x86_64 function `[0xca0,0xef0)`, encoder call at `0xdec`, dispatches at `0xe2f` and `0xea4`.

The key is derived from the satellite UUID and a Haversine cache prefix; the stored value is JSON-encoded cached state containing the clear application Data. The complete corpus contains no Keychain/`SecItem`, key, cipher, protected-file, or custom encrypted-store call.

Thus HSL-selected protected local storage is **Refuted**. Whether iOS applies a filesystem/device data-protection class beneath `NSUserDefaults` is outside these objects and remains **Unresolved**; absence of a HSL-selected protection API is not proof that the backing file is readable in every OS state.

## Application-data programming and readback

The canonical declarations and PPCommon bodies establish this host path:

1. `programSatelliteWithUserID` supplies the caller’s UID plus current time to `PPRingApplicationData_init`.
2. PPCommon produces a version-1 application-data record: in-memory `[fingerprint:u32][timestamp:u32][uid:char[129]]` (137 bytes), serialized as `[version:u32le=1][fingerprint:u32le][timestamp:u32le][uid:char[129]]` (141 bytes).
3. The “fingerprint” is an unkeyed deterministic 32-bit mix/XOR fold over a zero-padded UID. It is not an encryption key, authentication tag, or secret. User matching compares only its low 16 bits to the advertised low 16 bits.
4. HSL prefixes the clear record with its four-byte payload length and issues Telesto `ERASE_AND_PROGRAM_MEMORY` type 5 at address `0x40000000`, offset 0.
5. Only after successful completion does HSL place the original clear application Data into cached satellite state and the UUID-keyed `NSUserDefaults` JSON record.
6. The HSL state getter and `HaversineSatelliteState.applicationData` getter copy cached Data. Startup fetches the UUID-keyed JSON cache. Canonical `applicationDataUserId` deserializes that cached application Data without a key.

The precise canonical body IDs, KLIB offsets, PP layout, fingerprint pseudocode, and field behavior are reproduced at raw lines 40726–40738. The native programming/cache call maps and disassemblies begin at raw line 40840.

This establishes a provisioning/authorization record and host cache. It does not establish a firmware key, cryptographic proof of possession, firmware persistence beyond the observed memory request, or recording decryption dependence.

## Erase, forget, and cache-clear lifecycle

`HaversineSatellite.eraseApplicationData()` is fully resolved in `HaversineSatellite.o`. Its request body calls local `_TelestoOperation_init` with Telesto type 1 (`ERASE_MEMORY`), address `0x40000000`, offset 0, length 1, and no Data payload:

- Device ARM64 literal file offset `0x2d4c0`, bytes `0000004000000000`, `_TelestoOperation_init` relocation `0x18d74`.
- Simulator ARM64 literal file offset `0x2d2c0`, same bytes, relocation `0x18c84`.
- Simulator x86_64 uses inline immediates, with request body `[0x273e0,0x274d0)` and `_TelestoOperation_init` relocation `0x27455`.

Only the later success resume replaces cached `applicationData` with empty `Data` and invokes the cached-state setter: device `0x18ff0`, simulator ARM64 `0x18f00`, and simulator x86_64 `0x27735`.

`HaversineSatelliteManager.forgetSatellite(id:)` is materially different. Its complete direct-call set performs only access/copy/find/delete operations on the manager’s detected-peripheral dictionary:

- Device ARM64 `[0x570c,0x5804)`.
- Simulator ARM64 `[0x561c,0x5714)`.
- Simulator x86_64 `[0x6040,0x6130)`.

It has no ring erase, cached-state setter, UserDefaults, or cache-clear call.

`HaversineUserDefaultsCache.clearCache()` and `clearCache(for:)` remove prefix-selected/all cache entries or one UUID-derived entry via `removeObjectForKey:`. Their complete cross-archive relocation maps contain zero local callers in all three slices. They remain externally callable APIs; zero local callers is not a claim that an application cannot invoke them.

These lifecycle facts do not show that old recordings become undecodable. The admitted host decoder remains keyless. Any firmware-side authorization effect, secret erasure, or access denial after reset is **Unresolved**.

## Persistent shared-secret hypothesis: explicit answers

1. **Is an application-level secret generated during registration?** No such generation is implemented or invoked in the admitted host corpus. The generated fingerprint is deterministic and unkeyed.
2. **Is a secret received from the ring?** No host receive/callback/state path extracts or persists a secret. An unavailable firmware-only value remains outside the evidence horizon.
3. **Is a public/private key exchange performed?** No key-exchange, public/private-key, ECDH, Curve25519/X25519/P-256, or equivalent call is present in any object or reached path.
4. **Is a persistent key stored by Haversine?** No. HSL persists clear cached state/application Data through JSON and standard `NSUserDefaults`; it invokes no Keychain or cryptographic key API.
5. **Where is the key stored?** No host application key exists to locate. The clear cache is UUID-keyed `NSUserDefaults`, which is not a secret store selected by HSL.
6. **How is it indexed to a particular ring?** The clear cache is indexed by satellite UUID. `pairedSatelliteIdProvider` is a nullable string used for case-normalized transfer-permission equality. Neither is a key-selection or derivation input.
7. **Does recording decoding reference that key?** No. The complete PP parser/DD-Rice closure has no application-data, fingerprint, key, key-store, or cipher dependency.
8. **Does removal/reset invalidate decoding of old recordings?** Not established. `forgetSatellite` only removes a manager dictionary entry; application-data erase updates ring memory and host cached state, but the host decoder remains keyless. Firmware access behavior is unavailable.
9. **Is Bluetooth bonding the only persistent cryptographic relationship?** Unresolved. The host implements no application shared-secret relationship, but the artifacts and absent runtime evidence do not reveal whether bonding exists or whether some independent firmware secret exists.

Accordingly, the specific hypothesis—registration derives/exchanges a persistent application secret, the ring encrypts recordings with it, and Haversine later decrypts with it—is **Refuted for the admitted host mechanism**. The narrower proposition “firmware might maintain some other secret or BLE bond material” remains **Unresolved**, not supported or refuted.

## Cross-target comparison

All three slices contain the same 37 HSL and 8 PPCommon member names and the same 4,979 linkable `(corpus, member, symbol)` definitions. Material function sets, constants, direct semantic edges, and bounded classifications agree.

The two ARM64 slices retain equal named Objective-C selector references and, for many material bodies, identical code hashes. Architecture-relative addresses differ where expected. Simulator x86_64 uses different instruction lowering and often different body sizes/offsets, but independently shows:

- nil `connectPeripheral:options:` options;
- two `setNotifyValue:true` calls;
- the ordinary write-property bit `0x8` test;
- the same Telesto application-data program/erase types and address;
- the same JSON/`NSUserDefaults` cache APIs;
- the same PP application-data and recording-decoder semantics;
- no cryptographic call.

The important representation difference is evidence-preserving: x86_64 omits the ARM objects’ local `L_selector(...)` symbols. The carrier saves retained method-string file offsets and generic `__objc_selrefs` disassembly rather than falsely declaring selector-name equality.

## Reproduction and regression boundaries

From `workspace root`:

```sh
python3 -B evidence/security-secret-analysis-03202f5/analyze_security.py --write-raw
python3 -B evidence/security-secret-analysis-03202f5/analyze_security.py --write-validation
python3 -B evidence/security-secret-analysis-03202f5/analyze_security.py --verify-only
```

False-boundary probes must reject locally defined symbols:

```sh
python3 -B evidence/security-secret-analysis-03202f5/analyze_security.py --check-unresolved '_$s25HaversineSatelliteLibrary0aB0C20eraseApplicationDatayyYaKF'
python3 -B evidence/security-secret-analysis-03202f5/analyze_security.py --check-unresolved '_PPRingApplicationData_init'
python3 -B evidence/security-secret-analysis-03202f5/analyze_security.py --check-unresolved '_PPCollection_createAudioTimeline'
```

Each must exit 1 and name the defining member in all three slices. The genuine external boundary probe:

```sh
python3 -B evidence/security-secret-analysis-03202f5/analyze_security.py --check-unresolved '_objc_msgSend'
```

must exit 0 only after confirming zero definitions in all 45 objects per slice.

The analyzer is offline and uses only standard-library parsing plus the hash-pinned admitted analyzers. It does not make network requests, spawn a speculative acquisition workflow, or write outside this carrier when verifying.

## Firmware-side secret and remaining boundary

The security increment is complete at the admitted host boundary. These questions remain genuinely unresolved unless authoritative firmware or live runtime evidence is later admitted:

- negotiated BLE encryption/authentication/bonding state;
- the OS data-protection state beneath standard `NSUserDefaults`;
- the ring’s physical storage layout and storage-at-rest encryption;
- firmware-side pre-callback transformations;
- the existence and lifetime of an independent firmware secret or bond material;
- the post-reset ability of a live device to authorize or transfer old recordings.

Those unknowns must remain separate from the direct host findings. The next outstanding project task is synthesis of all admitted increments into the required final ten-section technical report; that report is intentionally not created here.
