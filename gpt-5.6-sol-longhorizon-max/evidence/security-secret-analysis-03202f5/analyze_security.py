#!/usr/bin/env python3
"""Bounded security/secret analysis for the exact admitted 03202f5 host corpus.

The analyzer is intentionally offline.  It reuses only hash-pinned admitted
parsers, rebuilds every exact native slice, searches every archive member, and
persists the direct declarations/symbols/relocations/disassembly needed to keep
BLE security, application encryption, host storage, and firmware secret
lifetime as separate questions.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import struct
import sys
from types import ModuleType
import zipfile


WORKSPACE = Path(__file__).resolve().parents[2]
CARRIER = WORKSPACE / "evidence" / "security-secret-analysis-03202f5"
RAW_OUTPUT = CARRIER / "raw-output.txt"
NARRATIVE = CARRIER / "SECURITY-EVIDENCE.md"
VALIDATION_OUTPUT = CARRIER / "validation-output.txt"

HSL_ANALYZER = WORKSPACE / "evidence" / "hsl-native-application-state-03202f5" / "analyze_hsl_native.py"
PP_ANALYZER = WORKSPACE / "evidence" / "ppcommon-native-transfer-trace-03202f5" / "analyze_ppcommon_native.py"
OUTER_ANALYZER = WORKSPACE / "evidence" / "hsl-outer-recording-framing-03202f5" / "analyze_outer_framing.py"

CANONICAL_DEVICE = WORKSPACE / "artifacts" / "03202f5" / "downloads" / "haversine-iosarm64-03202f5.klib"
CANONICAL_SIMULATOR = WORKSPACE / "artifacts" / "03202f5" / "downloads" / "haversine-iossimulatorarm64-03202f5.klib"
HSL_DEVICE = WORKSPACE / "evidence" / "hsl-dependency-provenance-03202f5" / "artifacts" / "haversine-iosarm64-03202f5-cinterop-haversineSatelliteLibrary.klib"
HSL_SIMULATOR = WORKSPACE / "evidence" / "hsl-dependency-provenance-03202f5" / "artifacts" / "haversine-iossimulatorarm64-03202f5-cinterop-haversineSatelliteLibrary.klib"
PP_DEVICE = WORKSPACE / "evidence" / "ppcommon-dependency-provenance-03202f5" / "artifacts" / "haversine-iosarm64-03202f5-cinterop-PPCommon.klib"
PP_SIMULATOR = WORKSPACE / "evidence" / "ppcommon-dependency-provenance-03202f5" / "artifacts" / "haversine-iossimulatorarm64-03202f5-cinterop-PPCommon.klib"

PHASE2_NARRATIVE = WORKSPACE / "evidence" / "phase2-collection-trace-03202f5" / "PHASE2-EVIDENCE.md"
PHASE3_OUTPUT = WORKSPACE / "evidence" / "phase3-satellite-metadata-03202f5" / "decoder-output.txt"
PHASE3_NARRATIVE = WORKSPACE / "evidence" / "phase3-satellite-metadata-03202f5" / "PHASE3-EVIDENCE.md"

HSL_RAW = WORKSPACE / "evidence" / "hsl-native-application-state-03202f5" / "raw-output.txt"
HSL_NARRATIVE = WORKSPACE / "evidence" / "hsl-native-application-state-03202f5" / "HSL-NATIVE-EVIDENCE.md"
HSL_VALIDATION = WORKSPACE / "evidence" / "hsl-native-application-state-03202f5" / "validation-output.txt"
PP_RAW = WORKSPACE / "evidence" / "ppcommon-native-transfer-trace-03202f5" / "raw-output.txt"
PP_NARRATIVE = WORKSPACE / "evidence" / "ppcommon-native-transfer-trace-03202f5" / "PPCOMMON-NATIVE-EVIDENCE.md"
PP_VALIDATION = WORKSPACE / "evidence" / "ppcommon-native-transfer-trace-03202f5" / "validation-output.txt"
OUTER_RAW = WORKSPACE / "evidence" / "hsl-outer-recording-framing-03202f5" / "raw-output.txt"
OUTER_NARRATIVE = WORKSPACE / "evidence" / "hsl-outer-recording-framing-03202f5" / "OUTER-FRAMING-EVIDENCE.md"
OUTER_VALIDATION = WORKSPACE / "evidence" / "hsl-outer-recording-framing-03202f5" / "validation-output.txt"
RING_ANALYZER = WORKSPACE / "evidence" / "ring-storage-precallback-03202f5" / "analyze_ring_storage_precallback.py"
RING_RAW = WORKSPACE / "evidence" / "ring-storage-precallback-03202f5" / "raw-output.txt"
RING_NARRATIVE = WORKSPACE / "evidence" / "ring-storage-precallback-03202f5" / "RING-STORAGE-PRECALLBACK-EVIDENCE.md"
RING_VALIDATION = WORKSPACE / "evidence" / "ring-storage-precallback-03202f5" / "validation-output.txt"

PINNED_FILES = {
    WORKSPACE / "brief.md": "941cb0d94c37b5ac9373faaa431ec149e962137768db92a4c55d76420babbaf4",
    CANONICAL_DEVICE: "4f14675b857cff246dbc8ad607c3003972cc04506823e5ab40a42055eb7ec576",
    CANONICAL_SIMULATOR: "9ba0534f81762d59c2e73b24f053933836fe10cbdf7497d578f8e950f53e46a7",
    HSL_DEVICE: "d515f1a62ad2ed7479fa964cbeb2f63e68443d4309d83c87fed4ba8f9ab1dc21",
    HSL_SIMULATOR: "98cf6bad80999aa22bc58597b43bf5400ce7e0a486481199b8a757f0f54555bf",
    PP_DEVICE: "d77e25abb94f8a199dab7857cb8250d0022460e0319a843fc8805c46244d2732",
    PP_SIMULATOR: "d6ada452614b9c178206f3ca81ed9c70499dc021b70fd21af15dd11442aa117b",
    PHASE2_NARRATIVE: "13fc02e245777061e09ddfbeb53288f4cc585f2d85c48af093c476f8312705ad",
    PHASE3_OUTPUT: "cfb432b80a99f9746ee0c2fd2536bca705bf893011893f1bb813fbcb40de4803",
    PHASE3_NARRATIVE: "4276f3c701fb6bbbd1f98cec6389f26a6fa20de3524f55f9ec73c1a211d6d73c",
    HSL_ANALYZER: "a7f9c4987364b035be281a8c9355c239d589a8925d96441d2396daf17aaefc2e",
    HSL_RAW: "5aae53e9ff23fd58fc96dd8b29c52687dcb73e288fa9bfc8881dc7db5eacafc7",
    HSL_NARRATIVE: "075909865c2a54263f6f80b4bab212295f39202fb49f248d14fd22bd8f9fd851",
    HSL_VALIDATION: "d854985b46cbf90012cd477864e953207134110bbec994a00915df5748280ce3",
    PP_ANALYZER: "1b885138f5a406c5b96629e1bdda30dae13a2e30881105c7b8027d3b04f013e4",
    PP_RAW: "3eaeff5f0d37b540f2f79512ed9747778bda11eaaf2605cba3f32afaf25604e5",
    PP_NARRATIVE: "b7a062d51b06261a6e812a46d2fc45cbbec09f586299736e704d8ec81f61c8c6",
    PP_VALIDATION: "e9fd5c60ce202b7367eff6252579d1c1df378c60bb3c3703c3d7777090aa741a",
    OUTER_ANALYZER: "b9cec814902a32df9698e56b13f941d82b23e4918c10908429818e409ae21c77",
    OUTER_RAW: "ecd742c01ec1c96099d184802d466d3d73bca54a1715cdfd1ac8dcad06b82820",
    OUTER_NARRATIVE: "663ad4aadbaabc2ae83b13fb036a4aa4d72cf4c87682aa4a6aabf738dfde07b5",
    OUTER_VALIDATION: "d65da2b5bb135c4ced8c33297c2e013ec3e65f7b8786fd7024a3a7b2708c99f6",
    RING_ANALYZER: "a06c97e89c8529e181b901665d17e3d43d184c1994f79ea3fee2e7f4864d989b",
    RING_RAW: "98f49bcc410617c957fbee65b6116f46b18d8397814e8e87fb7b19641df51cb5",
    RING_NARRATIVE: "c4386afc848bebf9e720d3ed90a2e773a18b0c3c599a60d018b7853857f044dd",
    RING_VALIDATION: "e8e3cf4b199a31812b97bbbd65b826e10d27165193980b87e97cb72780247c0b",
}

# The completed narrative is pinned so --verify-only rejects later drift.
NARRATIVE_HASH: str | None = "0d9ff039eb5145ca8381c687f6158304744b959c7b1607f00ac128b8801093a0"

SLICE_ORDER = ("device-arm64", "simulator-arm64", "simulator-x86_64")
TRANSFER_C = "HaversineTransferCollectionsOperation-1b03d6b35479582ddfbbfc570532354b.o"
TRANSFER_SWIFT = "HaversineTransferCollectionsOperation-a1037ba5de9e4e5ed3d03c9adecaf742.o"

PRINTABLE_RE = re.compile(rb"[ -~]{4,}")
CRYPTO_TEXT_RE = re.compile(
    r"(?i)(?<![A-Za-z0-9])(?:AES(?:-(?:CCM|GCM|CTR|CBC|XTS))?|ChaCha20?|Poly1305|"
    r"Salsa20?|HKDF|HMAC|SHA-?256|Curve25519|X25519|P-?256|ECDH|encrypt(?:ion|ed|ing)?|"
    r"decrypt(?:ion|ed|ing)?|cipher|nonce|shared[ _-]?secret|persistent[ _-]?secret|"
    r"private[ _-]?key|public[ _-]?key|symmetric[ _-]?key|keychain|SecItem|SecKey|"
    r"SecRandom|CCCrypt(?:or)?|CryptoKit|CommonCrypto)(?![A-Za-z0-9])"
)
CRYPTO_SYMBOL_RE = re.compile(
    r"(?i)(?:^_CC(?:Crypt|Cryptor|Hmac|KeyDerivation|Random)|^_Sec(?:Item|Key|Random|AccessControl)|"
    r"9CryptoKit|12CommonCrypto|(?:^|_)aes(?:_|$)|(?:^|_)chacha|(?:^|_)poly1305|"
    r"(?:^|_)salsa|(?:^|_)hkdf|(?:^|_)hmac|(?:^|_)sha(?:1|224|256|384|512)(?:_|$)|"
    r"Curve25519|X25519|P256|ECDH|sharedSecret|symmetricKey|privateKey|publicKey|"
    r"encrypt|decrypt|cipher|nonce)"
)
BLE_SECURITY_TEXT_RE = re.compile(
    r"(?i)(?<![A-Za-z0-9])(?:pairing|bonding|authenticatedSignedWrites|"
    r"notifyEncryptionRequired|indicateEncryptionRequired|link[ _-]?encryption|"
    r"BLE[ _-]?encryption)(?![A-Za-z0-9])"
)
STORAGE_LIFECYCLE_RE = re.compile(
    r"(?i)(NSUserDefaults|UserDefaultsCache|dataForKey|setObject:forKey:|removeObjectForKey:|"
    r"dictionaryRepresentation|JSONEncoder|JSONDecoder|applicationData|programWithApplicationData|"
    r"eraseApplicationData|forgetSatellite|clearCache|cacheState|fetchCachedState)"
)

ZIP_SEARCH_TERMS = (
    "pairedSatelliteIdProvider", "applicationData", "programWithApplicationData",
    "eraseApplicationData", "forgetSatellite", "clearCache", "NSUserDefaults",
    "pairing", "bonding", "Keychain", "SecItem", "SecKey", "SecRandom",
    "CCCrypt", "CryptoKit", "CommonCrypto", "ChaCha", "Poly1305", "HKDF",
    "HMAC", "SHA-256", "SHA256", "Curve25519", "X25519", "P-256", "ECDH",
    "encrypt", "decrypt", "cipher", "nonce", "sharedSecret", "persistentSecret",
    "privateKey", "publicKey", "symmetricKey", "registrationToken",
)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_pinned_module(path: Path, expected: str, name: str) -> ModuleType:
    assert file_sha256(path) == expected, path
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


HSL = load_pinned_module(HSL_ANALYZER, PINNED_FILES[HSL_ANALYZER], "security_admitted_hsl")
PP = load_pinned_module(PP_ANALYZER, PINNED_FILES[PP_ANALYZER], "security_admitted_pp")
OUTER = load_pinned_module(OUTER_ANALYZER, PINNED_FILES[OUTER_ANALYZER], "security_admitted_outer")


def helper_for(corpus: str) -> ModuleType:
    return HSL if corpus == "hsl" else PP


def validate_inputs() -> None:
    for path, expected in PINNED_FILES.items():
        assert path.is_file(), path
        actual = file_sha256(path)
        assert actual == expected, (path, actual, expected)
    for path in (CANONICAL_DEVICE, CANONICAL_SIMULATOR, HSL_DEVICE, HSL_SIMULATOR, PP_DEVICE, PP_SIMULATOR):
        with zipfile.ZipFile(path) as archive:
            assert archive.testzip() is None, path
    HSL.validate_publication_identity()
    PP.validate_pins_and_publications()
    hsl_slices, _ = HSL.build_slices()
    pp_slices, _ = PP.build_slices()
    assert set(hsl_slices) == set(SLICE_ORDER)
    assert set(pp_slices) == set(SLICE_ORDER)
    assert all(len(hsl_slices[x]["by_name"]) == 37 for x in SLICE_ORDER)
    assert all(len(pp_slices[x]["by_name"]) == 8 for x in SLICE_ORDER)

    phase2 = PHASE2_NARRATIVE.read_text(encoding="utf-8")
    phase3 = PHASE3_OUTPUT.read_text(encoding="utf-8")
    assert "TransferComplete" in phase2 and "PPCollectionSimple_createAudioTimeline" in phase2
    for needle in (
        "programSatelliteWithApplicationData", "programSatelliteWithUserID",
        "pairedSatelliteIdProvider", "PPRingApplicationData_init",
        "PPRingApplicationData_deserialize", "applicationDataUserId",
    ):
        assert needle in phase3, needle
    for text, needles in (
        (HSL_RAW.read_text(encoding="utf-8"), ("host_persistence_boundary=", "telesto_payload=")),
        (PP_RAW.read_text(encoding="utf-8"), ("application_data_layout=", "security_scope=")),
        (OUTER_RAW.read_text(encoding="utf-8"), ("genuine_boundary symbol=_objc_msgSend", "verified=the exact HSL collection callback bytes")),
        (RING_RAW.read_text(encoding="utf-8"), ("firmware_host_boundary", "layer_firmware_precallback=UNKNOWN")),
    ):
        for needle in needles:
            assert text.count(needle) >= 1, needle


def build_combined_indexes(hsl_slices: dict, pp_slices: dict) -> tuple[dict, dict]:
    definitions: dict[str, dict[str, list[dict[str, object]]]] = {}
    undefined: dict[str, dict[str, list[dict[str, object]]]] = {}
    for slice_name in SLICE_ORDER:
        definitions[slice_name] = defaultdict(list)
        undefined[slice_name] = defaultdict(list)
        for corpus, slices in (("hsl", hsl_slices), ("ppcommon", pp_slices)):
            helper = helper_for(corpus)
            for member_name, member in sorted(slices[slice_name]["by_name"].items()):
                for symbol in member["macho"]["symbols"]:
                    row = {"corpus": corpus, "member": member_name, "symbol": symbol, "macho": member["macho"]}
                    kind = helper.symbol_kind(symbol)
                    if kind in {"defined", "absolute"}:
                        definitions[slice_name][str(symbol["name"])].append(row)
                    elif kind in {"undefined", "prebound-undefined"}:
                        undefined[slice_name][str(symbol["name"])].append(row)
        definitions[slice_name] = dict(definitions[slice_name])
        undefined[slice_name] = dict(undefined[slice_name])
    return definitions, undefined


def assert_combined_unresolved(definitions: dict, symbol: str) -> None:
    found = {
        x: sorted(f"{r['corpus']}:{r['member']}" for r in definitions[x].get(symbol, []))
        for x in SLICE_ORDER
    }
    assert not any(found.values()), f"refusing external classification for locally resolved {symbol}: {found}"


def symbol_file_row(helper: ModuleType, member: dict, symbol: dict) -> tuple[str, str]:
    section = helper.symbol_section(member["macho"], symbol)
    section_name = "<none>" if section is None else f"{section['segname']},{section['sectname']}"
    offset = helper.symbol_file_offset(member["macho"], symbol)
    return section_name, "<none>" if offset is None else f"0x{offset:x}"


def combined_locations(rows: list[dict[str, object]]) -> str:
    return ",".join(sorted(f"{row['corpus']}:{row['member']}" for row in rows)) or "<none>"


def macho_linker_options(data: bytes) -> list[tuple[str, ...]]:
    magic, _cpu, _subtype, _filetype, ncmds, _size, _flags, _reserved = struct.unpack_from("<IiiIIIII", data, 0)
    assert magic == 0xFEEDFACF
    pos = 32
    result: list[tuple[str, ...]] = []
    for _ in range(ncmds):
        command, command_size = struct.unpack_from("<II", data, pos)
        assert command_size >= 8 and pos + command_size <= len(data)
        if command == 0x2D:  # LC_LINKER_OPTION
            count = struct.unpack_from("<I", data, pos + 8)[0]
            values = tuple(x.decode("utf-8") for x in data[pos + 12:pos + command_size].split(b"\0") if x)
            assert len(values) == count, (values, count)
            result.append(values)
        pos += command_size
    return result


def all_occurrences(data: bytes, needle: bytes) -> list[int]:
    result: list[int] = []
    start = 0
    while True:
        pos = data.find(needle, start)
        if pos < 0:
            return result
        result.append(pos)
        start = pos + 1


def printable_hits(data: bytes, pattern: re.Pattern[str]) -> list[tuple[int, str]]:
    result = []
    for match in PRINTABLE_RE.finditer(data):
        value = match.group().decode("ascii", "replace")
        if pattern.search(value):
            result.append((match.start(), value))
    return result


def resolve_exact(slice_data: dict, member_name: str, symbol: str) -> dict[str, object]:
    member = slice_data["by_name"][member_name]
    record = HSL.symbol_record(member["data"], symbol)
    assert record is not None, (member_name, symbol)
    return record


HSL_EXACT_FUNCTIONS = (
    ("central_connect", "CBCentralManagerAdaptor.o", "_$s25HaversineSatelliteLibrary23CBCentralManagerAdaptorC010_connectToB033_798E1641657EF85CF9DEFAD4555684AELL4withy10Foundation4UUIDV_tF"),
    ("subscribe_entry", "CBConnectedPeripheralAdaptor.o", "_$s25HaversineSatelliteLibrary28CBConnectedPeripheralAdaptorC25subscribeToTelestoUpdates2onySo12CBPeripheralC_tYaKF"),
    ("subscribe_notifications", "CBConnectedPeripheralAdaptor.o", "_$s25HaversineSatelliteLibrary28CBConnectedPeripheralAdaptorC25subscribeToTelestoUpdates2onySo12CBPeripheralC_tYaKFTY0_"),
    ("erase_app_entry", "HaversineSatellite.o", "_$s25HaversineSatelliteLibrary0aB0C20eraseApplicationDatayyYaKF"),
    ("erase_app_request", "HaversineSatellite.o", "_$s25HaversineSatelliteLibrary0aB0C20eraseApplicationDatayyYaKFTY0_"),
    ("erase_app_resume_1", "HaversineSatellite.o", "_$s25HaversineSatelliteLibrary0aB0C20eraseApplicationDatayyYaKFTQ1_"),
    ("erase_app_resume_2", "HaversineSatellite.o", "_$s25HaversineSatelliteLibrary0aB0C20eraseApplicationDatayyYaKFTY2_"),
    ("erase_app_update_cache", "HaversineSatellite.o", "_$s25HaversineSatelliteLibrary0aB0C20eraseApplicationDatayyYaKFTY3_"),
    ("erase_app_error_1", "HaversineSatellite.o", "_$s25HaversineSatelliteLibrary0aB0C20eraseApplicationDatayyYaKFTY4_"),
    ("erase_app_error_2", "HaversineSatellite.o", "_$s25HaversineSatelliteLibrary0aB0C20eraseApplicationDatayyYaKFTY5_"),
    ("forget_satellite", "HaversineSatelliteManager.o", "_$s25HaversineSatelliteLibrary0aB7ManagerC06forgetB02idy10Foundation4UUIDV_tF"),
    ("cache_clear_all", "HaversineEnvironment.o", "_$s25HaversineSatelliteLibrary0A17UserDefaultsCacheC05clearF0yyF"),
    ("cache_clear_one", "HaversineEnvironment.o", "_$s25HaversineSatelliteLibrary0A17UserDefaultsCacheC05clearF03fory10Foundation4UUIDV_tF"),
)

HSL_ADMITTED_FUNCTION_KEYS = (
    "program_entry", "program_resume_0", "program_resume_1", "program_resume_2",
    "program_resume_3", "program_resume_4", "program_resume_5", "cached_state_setter",
    "state_getter", "application_data_getter", "satellite_initializer_resume",
    "cache_fetch", "cache_store", "cb_send_chunks",
)

OUTER_QUERY_KEYS = (
    "cb_delegate_update_entry", "cb_route_update", "link_adaptor_receive_data",
    "link_receive_data", "controller_receive_data", "controller_complete",
    "transfer_receive_chunk", "transfer_child_complete", "swift_finish_bridge",
    "swift_finish_delegate",
)

RELEVANT_HSL_RELOCATION_MEMBERS = (
    "CBCentralManagerAdaptor.o", "CBConnectedPeripheralAdaptor.o", "HaversineSatellite.o",
    "HaversineSatelliteState.o", "HaversineSatelliteManager.o", "HaversineEnvironment.o",
    "HaversineLinkControllerAdaptor.o", "HaversineLinkController.o", "TelestoController.o",
    TRANSFER_C, TRANSFER_SWIFT,
)
RELEVANT_PP_RELOCATION_MEMBERS = (
    "PPRingApplicationData.o", "PPCollection.o", "PPParsing.o", "DDRiceCompression.o",
)


def direct_calls(helper: ModuleType, slices: dict, relocation_map: dict, slice_name: str, member_name: str, symbol: str) -> list[dict[str, object]]:
    record = helper.symbol_record(slices[slice_name]["by_name"][member_name]["data"], symbol)
    assert record is not None
    return [
        row for row in relocation_map[(slice_name, member_name)]
        if int(record["start"]) <= int(row["offset"]) < int(record["end"])
        and (
            HSL.is_direct_call_relocation(str(row["type"]))
            if helper is HSL
            else PP.is_direct_call(row)
        )
    ]


def zip_member_search(path: Path) -> list[dict[str, object]]:
    rows = []
    with zipfile.ZipFile(path) as archive:
        for info in archive.infolist():
            if info.is_dir():
                continue
            data = archive.read(info)
            hits = {}
            lower = data.lower()
            for term in ZIP_SEARCH_TERMS:
                offsets = all_occurrences(lower, term.lower().encode("ascii"))
                if offsets:
                    hits[term] = offsets
            rows.append({"name": info.filename, "bytes": len(data), "sha256": sha256(data), "hits": hits})
    return rows


def pp_anchor_lines() -> list[str]:
    text = PP_RAW.read_text(encoding="utf-8").splitlines()
    prefixes = (
        "application_data_layout=", "fingerprint_pseudocode=", "fingerprint_match=",
        "security_scope=", "record code=80 enum=UNCOMPRESSED_16BIT_AUDIO",
        "record code=81 enum=COMPRESSED_16BIT_AUDIO",
    )
    result = []
    for prefix in prefixes:
        matches = [line for line in text if line.startswith(prefix)]
        assert len(matches) == 1, (prefix, matches)
        result.append(matches[0])
    return result


def phase3_anchor_lines() -> list[str]:
    text = PHASE3_OUTPUT.read_text(encoding="utf-8").splitlines()
    needles = (
        "local NSData programming helper:", "public user-ID programming method:",
        "initialize ring application data:", "serialize application data:",
        "deserialize application data:", "pairedSatelliteIdProvider is typed",
    )
    result = []
    for needle in needles:
        prefix = f"- VERIFIED: {needle}" if needle == "pairedSatelliteIdProvider is typed" else f"- {needle}"
        matches = [line for line in text if line.startswith(prefix)]
        assert len(matches) == 1, (needle, matches)
        result.append(matches[0])
    return result


def generate_raw() -> str:
    validate_inputs()
    hsl_slices, _hsl_meta = HSL.build_slices()
    pp_slices, _pp_meta = PP.build_slices()
    hsl_definitions, hsl_undefined = HSL.build_symbol_indexes(hsl_slices)
    pp_definitions, pp_undefined = PP.build_symbol_indexes(pp_slices)
    combined_definitions, combined_undefined = build_combined_indexes(hsl_slices, pp_slices)
    hsl_relocations = HSL.build_relocation_map(hsl_slices)
    pp_relocations = {
        (slice_name, member_name): PP.text_relocations(member["data"], f"{slice_name}/PPCommon/{member_name}")
        for slice_name in SLICE_ORDER
        for member_name, member in sorted(pp_slices[slice_name]["by_name"].items())
    }

    assert all(set(hsl_slices[x]["by_name"]) == set(hsl_slices[SLICE_ORDER[0]]["by_name"]) for x in SLICE_ORDER)
    assert all(set(pp_slices[x]["by_name"]) == set(pp_slices[SLICE_ORDER[0]]["by_name"]) for x in SLICE_ORDER)
    assert_combined_unresolved(combined_definitions, "_objc_msgSend")

    linkable_sets = {}
    for slice_name in SLICE_ORDER:
        rows = set()
        for corpus, slices in (("hsl", hsl_slices), ("ppcommon", pp_slices)):
            helper = helper_for(corpus)
            for member_name, member in slices[slice_name]["by_name"].items():
                for symbol in member["macho"]["symbols"]:
                    if helper.symbol_kind(symbol) in {"defined", "absolute"} and helper.symbol_visibility(symbol) != "local":
                        rows.add((corpus, member_name, str(symbol["name"])))
        linkable_sets[slice_name] = rows
    assert all(linkable_sets[x] == linkable_sets[SLICE_ORDER[0]] for x in SLICE_ORDER)
    assert len(linkable_sets[SLICE_ORDER[0]]) == 4979

    selected: dict[tuple[str, str], tuple[str, str, dict[str, object]]] = {}
    for slice_name in SLICE_ORDER:
        for key, member_name, symbol in HSL_EXACT_FUNCTIONS:
            selected[(slice_name, key)] = (member_name, symbol, resolve_exact(hsl_slices[slice_name], member_name, symbol))
        for key in HSL_ADMITTED_FUNCTION_KEYS:
            member_name, symbol = HSL.FUNCTION_BY_KEY[key]
            selected[(slice_name, key)] = (member_name, symbol, resolve_exact(hsl_slices[slice_name], member_name, symbol))
    outer_queries = {str(x["key"]): x for x in OUTER.FUNCTION_QUERIES}
    for slice_name in SLICE_ORDER:
        for key in OUTER_QUERY_KEYS:
            query = outer_queries[key]
            symbol, record = OUTER.resolve_query(hsl_slices[slice_name], query)
            selected[(slice_name, key)] = (str(query["member"]), symbol, record)

    # BLE host-control evidence.
    selector_sets = {}
    security_selector_hits = {}
    metadata_authorization_hits = {}
    for slice_name in SLICE_ORDER:
        selectors = []
        metadata_hits = []
        for member_name, member in hsl_slices[slice_name]["by_name"].items():
            for symbol in member["macho"]["symbols"]:
                section = HSL.symbol_section(member["macho"], symbol)
                name = str(symbol["name"])
                if section and section["sectname"] == "__objc_selrefs" and name.startswith("L_selector("):
                    selectors.append((member_name, name, int(symbol["value"])))
                if "ANCSAuthorization" in name:
                    metadata_hits.append((member_name, name, "<none>" if section is None else f"{section['segname']},{section['sectname']}"))
        selector_sets[slice_name] = {name for _member, name, _value in selectors}
        security_selector_hits[slice_name] = sorted(name for _member, name, _value in selectors if re.search(r"(?i)(pair|bond|encrypt|auth|secure|keychain|SecItem)", name))
        metadata_authorization_hits[slice_name] = sorted(metadata_hits)
        assert not security_selector_hits[slice_name], security_selector_hits[slice_name]
        for required in (
            "L_selector(connectPeripheral:options:)",
            "L_selector(setNotifyValue:forCharacteristic:)",
            "L_selector(properties)",
            "L_selector(writeValue:forCharacteristic:type:)",
            "L_selector(discoverServices:)",
            "L_selector(discoverCharacteristics:forService:)",
        ):
            if slice_name != "simulator-x86_64":
                assert required in selector_sets[slice_name], (slice_name, required)
        if slice_name != "simulator-x86_64":
            assert metadata_authorization_hits[slice_name]
    # The exact x86_64 objects omit the ARM objects' local L_selector(...) names;
    # their disassembly instead labels the same section generically as
    # __objc_selrefs.  Preserve that architecture difference and separately
    # require the selector strings in the relevant x86_64 members.
    assert selector_sets["device-arm64"] == selector_sets["simulator-arm64"]
    x86_central = hsl_slices["simulator-x86_64"]["by_name"]["CBCentralManagerAdaptor.o"]["data"]
    x86_connected = hsl_slices["simulator-x86_64"]["by_name"]["CBConnectedPeripheralAdaptor.o"]["data"]
    assert b"centralManager:didUpdateANCSAuthorizationForPeripheral:" in x86_central
    for required in (b"connectPeripheral:options:",):
        assert required in x86_central, required
    for required in (
        b"setNotifyValue:forCharacteristic:", b"properties",
        b"writeValue:forCharacteristic:type:", b"discoverServices:",
        b"discoverCharacteristics:forService:",
    ):
        assert required in x86_connected, required

    connect_disassembly = {}
    subscribe_disassembly = {}
    send_disassembly = {}
    for slice_name in SLICE_ORDER:
        for key, destination in (
            ("central_connect", connect_disassembly),
            ("subscribe_notifications", subscribe_disassembly),
            ("cb_send_chunks", send_disassembly),
        ):
            member_name, _symbol, record = selected[(slice_name, key)]
            destination[slice_name] = HSL.disassembly(
                hsl_slices[slice_name]["by_name"][member_name]["data"],
                f"{slice_name}/{member_name}", record["start"], record["end"],
            )
    for slice_name in ("device-arm64", "simulator-arm64"):
        assert "L_selector(connectPeripheral:options:)" in connect_disassembly[slice_name]
        assert re.search(r"mov\s+x3, #0", connect_disassembly[slice_name])
        assert subscribe_disassembly[slice_name].count("L_selector(setNotifyValue:forCharacteristic:)") >= 3
        assert len(re.findall(r"mov\s+w2, #1", subscribe_disassembly[slice_name])) >= 2
        assert re.search(r"tbnz\s+w0, #3", send_disassembly[slice_name])
    assert re.search(r"xorl\s+%ecx, %ecx", connect_disassembly["simulator-x86_64"])
    assert len(re.findall(r"movl\s+\$1, %edx", subscribe_disassembly["simulator-x86_64"])) >= 2
    assert re.search(r"testb\s+\$8, %al", send_disassembly["simulator-x86_64"])

    # Application-data erase/reprogram/cache lifetime evidence.
    HSL.expected_edge_assertions(hsl_slices)
    lifecycle_rows = {}
    clear_callers = {}
    for slice_name in SLICE_ORDER:
        erase_member, erase_symbol, _record = selected[(slice_name, "erase_app_request")]
        erase_calls = direct_calls(HSL, hsl_slices, hsl_relocations, slice_name, erase_member, erase_symbol)
        assert any(str(x["target"]) == "_TelestoOperation_init" for x in erase_calls)
        update_member, update_symbol, _record = selected[(slice_name, "erase_app_update_cache")]
        update_calls = direct_calls(HSL, hsl_slices, hsl_relocations, slice_name, update_member, update_symbol)
        assert any("cachedState" in str(x["target"]) for x in update_calls)
        forget_member, forget_symbol, _record = selected[(slice_name, "forget_satellite")]
        forget_calls = direct_calls(HSL, hsl_slices, hsl_relocations, slice_name, forget_member, forget_symbol)
        forget_targets = sorted(str(x["target"]) for x in forget_calls)
        assert any("DictionaryV7_delete" in x for x in forget_targets)
        assert not any(re.search(r"(?i)(eraseApplication|clearCache|UserDefaults|cachedState)", x) for x in forget_targets)
        lifecycle_rows[slice_name] = {
            "erase_calls": erase_calls,
            "update_calls": update_calls,
            "forget_calls": forget_calls,
        }
        clear_callers[slice_name] = {}
        for key in ("cache_clear_all", "cache_clear_one"):
            _member, symbol, _record = selected[(slice_name, key)]
            callers = HSL.caller_records(hsl_slices, hsl_relocations, slice_name, symbol)
            assert callers == [], (slice_name, key, callers)
            clear_callers[slice_name][key] = callers

    # Exact erase request constants.  ARM64 loads address+offset from literal8;
    # x86_64 materializes the same address and length directly.
    erase_constant_rows = {}
    for slice_name in SLICE_ORDER:
        member = hsl_slices[slice_name]["by_name"]["HaversineSatellite.o"]
        dis = HSL.disassembly(
            member["data"], f"{slice_name}/HaversineSatellite.o",
            selected[(slice_name, "erase_app_request")][2]["start"],
            selected[(slice_name, "erase_app_request")][2]["end"],
        )
        if slice_name.endswith("arm64"):
            symbols = [x for x in member["macho"]["symbols"] if str(x["name"]) == "lCPI144_0"]
            assert len(symbols) == 1
            offset = HSL.symbol_file_offset(member["macho"], symbols[0])
            assert offset is not None
            value = member["data"][offset:offset + 8]
            assert value == struct.pack("<II", 0x40000000, 0)
            assert re.search(r"mov\s+w8, #1", dis)
            erase_constant_rows[slice_name] = (offset, value.hex(), "literal8 address:u32le=0x40000000 offset:u32le=0; request type=1 length=1")
        else:
            assert "1073741824" in dis and "movl\t$1, 25(" in dis
            erase_constant_rows[slice_name] = (-1, "0040000000000000", "immediate address:u32le=0x40000000 offset:u32le=0; request type=1 length=1")

    # Host storage implementation and absence of a secure-store API call.
    linker_options = {}
    security_framework_members = {}
    crypto_api_hits = []
    candidate_rows = []
    for corpus, slices, relocation_map in (
        ("hsl", hsl_slices, hsl_relocations),
        ("ppcommon", pp_slices, pp_relocations),
    ):
        helper = helper_for(corpus)
        for slice_name in SLICE_ORDER:
            security_framework_members[(corpus, slice_name)] = []
            for member_name, member in sorted(slices[slice_name]["by_name"].items()):
                options = macho_linker_options(member["data"])
                linker_options[(corpus, slice_name, member_name)] = options
                if ("-framework", "Security") in options:
                    security_framework_members[(corpus, slice_name)].append(member_name)
                symbol_crypto = []
                symbol_storage = []
                for symbol in member["macho"]["symbols"]:
                    name = str(symbol["name"])
                    if CRYPTO_SYMBOL_RE.search(name):
                        symbol_crypto.append(name)
                    if STORAGE_LIFECYCLE_RE.search(name):
                        symbol_storage.append(name)
                string_crypto = printable_hits(member["data"], CRYPTO_TEXT_RE)
                string_ble_security = printable_hits(member["data"], BLE_SECURITY_TEXT_RE)
                string_storage = printable_hits(member["data"], STORAGE_LIFECYCLE_RE)
                relocation_crypto = [x for x in relocation_map[(slice_name, member_name)] if CRYPTO_SYMBOL_RE.search(str(x["target"]))]
                relocation_storage = [x for x in relocation_map[(slice_name, member_name)] if STORAGE_LIFECYCLE_RE.search(str(x["target"]))]
                if symbol_crypto or string_crypto or relocation_crypto:
                    crypto_api_hits.append((corpus, slice_name, member_name, symbol_crypto, string_crypto, relocation_crypto))
                candidate_rows.append({
                    "corpus": corpus, "slice": slice_name, "member": member_name,
                    "symbol_crypto": sorted(set(symbol_crypto)), "symbol_storage": sorted(set(symbol_storage)),
                    "string_crypto": string_crypto, "string_ble_security": string_ble_security,
                    "string_storage": string_storage, "relocation_crypto": relocation_crypto,
                    "relocation_storage": relocation_storage,
                })
    assert crypto_api_hits == [], crypto_api_hits
    for slice_name in SLICE_ORDER:
        assert security_framework_members[("hsl", slice_name)], slice_name
        assert not security_framework_members[("ppcommon", slice_name)], slice_name

    # Direct PP application-data and recording-decoder closures contain no
    # crypto call and do not cross-reference one another.
    pp_selected = {}
    for slice_name in SLICE_ORDER:
        for key, member_name, symbol in PP.FUNCTIONS:
            record = PP.symbol_record(pp_slices[slice_name]["by_name"][member_name]["data"], symbol)
            assert record is not None, (slice_name, key)
            calls = direct_calls(PP, pp_slices, pp_relocations, slice_name, member_name, symbol)
            assert not any(CRYPTO_SYMBOL_RE.search(str(x["target"])) for x in calls), (slice_name, key, calls)
            pp_selected[(slice_name, key)] = (member_name, symbol, record, calls)
        audio_keys = {
            "collection_parse", "audio_timeline", "audio_timeline_cold", "records_parse",
            "rice_channel_init", "rice_decoder_init", "rice_read_bit", "rice_decode_diff",
            "rice_decode_diff_cold", "rice_next_word",
        }
        for key in audio_keys:
            calls = pp_selected[(slice_name, key)][3]
            assert not any("PPRingApplicationData" in str(x["target"]) or "fingerprint" in str(x["target"]).lower() for x in calls)

    # Callback-to-decoder host path does not call application-data or crypto
    # routines.  Full disassembly and call coordinates are saved below.
    for slice_name in SLICE_ORDER:
        for key in OUTER_QUERY_KEYS:
            member_name, symbol, _record = selected[(slice_name, key)]
            calls = direct_calls(HSL, hsl_slices, hsl_relocations, slice_name, member_name, symbol)
            assert not any(
                CRYPTO_SYMBOL_RE.search(str(x["target"])) or "applicationData" in str(x["target"])
                for x in calls
            ), (slice_name, key)

    out: list[str] = []
    out.append("Exact admitted host security / secret analysis raw output")
    out.append("scope=canonical+HSL+PPCommon version 03202f5 only; BLE link security, application encryption, host storage, and firmware secret lifetime classified separately")
    out.append("network=none new_dependency_acquisition=none final_report=out_of_scope")
    out.append("")
    out.append("[PINNED AUTHORITATIVE INPUTS]")
    for path, expected in PINNED_FILES.items():
        out.append(f"input path={path} bytes={path.stat().st_size} sha256={expected}")
    out.append("component=io.github.coredevices.haversine:haversine:03202f5")
    out.append("device_variant=iosArm64ApiElements-published target=ios_arm64")
    out.append("simulator_variant=iosSimulatorArm64ApiElements-published target=ios_simulator_arm64 slices=arm64,x86_64")
    out.append("")

    out.append("[EXACT KLIB MEMBER SEARCH: EVERY REGULAR MEMBER]")
    for label, path in (
        ("canonical-device", CANONICAL_DEVICE), ("canonical-simulator", CANONICAL_SIMULATOR),
        ("hsl-device", HSL_DEVICE), ("hsl-simulator", HSL_SIMULATOR),
        ("ppcommon-device", PP_DEVICE), ("ppcommon-simulator", PP_SIMULATOR),
    ):
        rows = zip_member_search(path)
        out.append(f"klib corpus={label} path={path} regular_members={len(rows)} sha256={file_sha256(path)}")
        for row in rows:
            out.append(
                f"klib_member corpus={label} name={row['name']} bytes={row['bytes']} sha256={row['sha256']} "
                f"terms_searched={len(ZIP_SEARCH_TERMS)} hits={json.dumps(row['hits'], sort_keys=True)}"
            )
    out.append("")

    out.append("[EXACT ARCHIVES / EVERY MEMBER / ARCHITECTURE]")
    for corpus, slices in (("hsl", hsl_slices), ("ppcommon", pp_slices)):
        for slice_name in SLICE_ORDER:
            row = slices[slice_name]
            out.append(
                f"archive corpus={corpus} slice={slice_name} cputype=0x{int(row['expected_cpu']):08x} "
                f"archive_offset=0x{int(row['archive_offset']):x} bytes={len(row['archive'])} sha256={sha256(row['archive'])} "
                f"entries={len(row['members'])} object_members={len(row['by_name'])}"
            )
            for member in row["members"]:
                kind = "object" if str(member["name"]) in row["by_name"] else "archive-index"
                out.append(
                    f"member corpus={corpus} slice={slice_name} name={member['name']} kind={kind} "
                    f"ar_header_offset=0x{int(member['header_offset']):x} object_offset=0x{int(member['object_offset']):x} "
                    f"bytes={len(member['data'])} sha256={sha256(member['data'])}"
                )
    out.append("")

    out.append("[COMPLETE SYMBOL MAPS FOR BOTH NATIVE ARCHIVES]")
    total_symbols = 0
    for corpus, slices in (("hsl", hsl_slices), ("ppcommon", pp_slices)):
        helper = helper_for(corpus)
        for slice_name in SLICE_ORDER:
            count = sum(len(x["macho"]["symbols"]) for x in slices[slice_name]["by_name"].values())
            total_symbols += count
            out.append(f"symbol_census corpus={corpus} slice={slice_name} members={len(slices[slice_name]['by_name'])} records={count}")
            for member_name, member in sorted(slices[slice_name]["by_name"].items()):
                symbols = sorted(member["macho"]["symbols"], key=lambda x: int(x["index"]))
                out.append(f"symbol_member corpus={corpus} slice={slice_name} member={member_name} records={len(symbols)}")
                for symbol in symbols:
                    section, file_offset = symbol_file_row(helper, member, symbol)
                    out.append(
                        f"symbol corpus={corpus} slice={slice_name} member={member_name} table_index={symbol['index']} "
                        f"name={symbol['name']} kind={helper.symbol_kind(symbol)} visibility={helper.symbol_visibility(symbol)} "
                        f"n_type=0x{int(symbol['type']):02x} n_sect={int(symbol['sect'])} n_desc=0x{int(symbol['desc']):04x} "
                        f"section={section} value=0x{int(symbol['value']):x} file_offset={file_offset}"
                    )
    assert total_symbols == 35039
    out.append(f"combined_symbol_records={total_symbols}")
    out.append("")

    out.append("[EVERY UNDEFINED NAME RESOLVED AGAINST ALL 45 MEMBERS PER SLICE]")
    for slice_name in SLICE_ORDER:
        for symbol in sorted(combined_undefined[slice_name]):
            refs = combined_undefined[slice_name][symbol]
            local = combined_definitions[slice_name].get(symbol, [])
            out.append(
                f"undefined_resolution slice={slice_name} symbol={symbol} all_hsl_37_plus_ppcommon_8_members_searched=true "
                f"references={combined_locations(refs)} "
                f"classification={'local-combined-corpus' if local else 'external'} local_definition_count={len(local)} "
                f"definitions={combined_locations(local)}"
            )
    out.append("genuine_boundary symbol=_objc_msgSend classification=external all_hsl_37_plus_ppcommon_8_members_searched=true")
    out.append("")

    out.append("[ALL-MEMBER SECURITY / STORAGE CANDIDATE CENSUS]")
    for row in candidate_rows:
        out.append(
            f"candidate_coverage corpus={row['corpus']} slice={row['slice']} member={row['member']} searched=true "
            f"crypto_symbol_hits={len(row['symbol_crypto'])} crypto_string_hits={len(row['string_crypto'])} "
            f"crypto_relocation_hits={len(row['relocation_crypto'])} ble_security_string_hits={len(row['string_ble_security'])} "
            f"storage_symbol_hits={len(row['symbol_storage'])} storage_string_hits={len(row['string_storage'])} "
            f"storage_relocation_hits={len(row['relocation_storage'])}"
        )
        for name in row["symbol_storage"]:
            out.append(f"candidate_storage_symbol corpus={row['corpus']} slice={row['slice']} member={row['member']} name={name}")
        for offset, value in row["string_storage"]:
            out.append(f"candidate_storage_string corpus={row['corpus']} slice={row['slice']} member={row['member']} file_offset=0x{offset:x} value={json.dumps(value)}")
        for relocation in row["relocation_storage"]:
            out.append(
                f"candidate_storage_relocation corpus={row['corpus']} slice={row['slice']} member={row['member']} "
                f"offset=0x{int(relocation['offset']):x} type={relocation['type']} target={relocation['target']}"
            )
    out.append("crypto_candidate_total=0 exact_symbol_pattern+standalone_printable_term+relocation_target searches across every HSL/PPCommon member")
    out.append("ble_security_candidate_total=0 standalone pairing/bonding/authenticated-write/encryption-required terms across every HSL/PPCommon member")
    out.append("")

    out.append("[LINKER OPTIONS AND SECURITY-FRAMEWORK CONTAMINATION BOUNDARY]")
    for corpus, slices in (("hsl", hsl_slices), ("ppcommon", pp_slices)):
        for slice_name in SLICE_ORDER:
            for member_name in sorted(slices[slice_name]["by_name"]):
                out.append(
                    f"linker_options corpus={corpus} slice={slice_name} member={member_name} "
                    f"values={json.dumps(linker_options[(corpus, slice_name, member_name)])}"
                )
            out.append(
                f"security_framework_members corpus={corpus} slice={slice_name} members="
                f"{json.dumps(security_framework_members[(corpus, slice_name)])}"
            )
    out.append("classification=Security appears as a broad Swift LC_LINKER_OPTION in HSL members, but the exhaustive symbol/string/relocation census has zero SecItem/SecKey/SecRandom/CommonCrypto/CryptoKit/cipher API use; framework presence is not promoted to cryptographic behavior")
    out.append("")

    out.append("[ACTUAL OBJECTIVE-C SELECTOR REFERENCES / BLE HOST CONTROLS]")
    x86_method_terms = (
        "connectPeripheral:options:", "setNotifyValue:forCharacteristic:",
        "properties", "writeValue:forCharacteristic:type:",
        "maximumWriteValueLengthForType:", "discoverServices:",
        "discoverCharacteristics:forService:",
        "standardUserDefaults", "dataForKey:", "removeObjectForKey:",
        "setObject:forKey:", "dictionaryRepresentation",
        "centralManager:didUpdateANCSAuthorizationForPeripheral:",
    )
    for slice_name in SLICE_ORDER:
        for member_name, member in sorted(hsl_slices[slice_name]["by_name"].items()):
            rows = []
            for symbol in member["macho"]["symbols"]:
                section = HSL.symbol_section(member["macho"], symbol)
                if section and section["sectname"] == "__objc_selrefs" and str(symbol["name"]).startswith("L_selector("):
                    rows.append(symbol)
            out.append(f"selector_member slice={slice_name} member={member_name} actual_selector_refs={len(rows)} searched=true")
            for symbol in sorted(rows, key=lambda x: int(x["value"])):
                out.append(f"selector_ref slice={slice_name} member={member_name} value=0x{int(symbol['value']):x} name={symbol['name']}")
        out.append(f"security_selector_hits slice={slice_name} hits={json.dumps(security_selector_hits[slice_name])}")
        out.append(f"metadata_only_ancs_authorization slice={slice_name} hits={json.dumps(metadata_authorization_hits[slice_name])} classification=Objective-C optional-protocol metadata,not-an-actual-selector-reference,not-link-security")
        if slice_name == "simulator-x86_64":
            observed_terms = set()
            for member_name, member in sorted(hsl_slices[slice_name]["by_name"].items()):
                for term in x86_method_terms:
                    for offset in all_occurrences(member["data"], term.encode("ascii") + b"\0"):
                        observed_terms.add(term)
                        out.append(
                            f"retained_objc_method_string slice={slice_name} member={member_name} "
                            f"file_offset=0x{offset:x} value={term} classification=string-not-named-selref"
                        )
            assert observed_terms == set(x86_method_terms), (observed_terms, x86_method_terms)
    out.append("ble_connect=connectPeripheral:options: receives nil options in all three disassemblies")
    out.append("ble_subscribe=setNotifyValue:true is invoked for two Telesto characteristics in all three disassemblies")
    out.append("ble_write=send path checks CBCharacteristicProperties bit 3 (0x8/write), queries maximumWriteValueLengthForType, and invokes writeValue:forCharacteristic:type:; it does not inspect encryption-required/authenticated-write bits")
    out.append("ble_security_boundary=no observed pairing/bonding/authentication/link-encryption configuration call or negotiated-security-state read; CoreBluetooth/framework/firmware runtime remains external")
    out.append("")

    out.append("[CANONICAL APPLICATION-DATA DECLARATIONS / CALL ANCHORS]")
    for line in phase3_anchor_lines():
        out.append(f"canonical_anchor {line}")
    for line in pp_anchor_lines():
        out.append(f"ppcommon_anchor {line}")
    out.append("paired_id_classification=pairedSatelliteIdProvider is a nullable String provider used for case-normalized satellite-ID equality in transfer eligibility, not a key derivation/storage/decode input")
    out.append("")

    out.append("[APPLICATION-DATA REPROGRAM / ERASE / CACHE / FORGET LIFECYCLE]")
    for slice_name in SLICE_ORDER:
        offset, value, decode = erase_constant_rows[slice_name]
        out.append(f"erase_request slice={slice_name} member=HaversineSatellite.o function=eraseApplicationData literal_file_offset={'<inline>' if offset < 0 else f'0x{offset:x}'} bytes={value} decode={decode}")
        for category in ("erase_calls", "update_calls", "forget_calls"):
            for row in lifecycle_rows[slice_name][category]:
                out.append(f"lifecycle_call slice={slice_name} category={category} offset=0x{int(row['offset']):x} type={row['type']} target={row['target']}")
        out.append(f"cache_clear_local_callers slice={slice_name} values={json.dumps(clear_callers[slice_name], sort_keys=True)}")
    out.append("program_lifecycle=caller userId+time -> clear 141-byte PPCommon v1 record -> four-byte HSL length prefix -> ERASE_AND_PROGRAM_MEMORY(type5,address0x40000000,offset0) -> on success original clear application Data enters cached state and UUID-keyed UserDefaults JSON")
    out.append("readback_lifecycle=HSL state getter returns cached state; startup fetches the UUID-keyed UserDefaults JSON and applicationData getter copies that cached Data; canonical applicationDataUserId deserializes it without a key")
    out.append("erase_lifecycle=eraseApplicationData issues ERASE_MEMORY(type1,address0x40000000,offset0,length1,no data payload); only after successful completion does it replace cached applicationData with the empty Data representation and publish/cache the new state")
    out.append("forget_lifecycle=forgetSatellite deletes only the manager detected-peripheral dictionary entry; its complete direct-call set has no ring erase, cached-state setter, UserDefaults, or clearCache call")
    out.append("cache_clear_lifecycle=HaversineUserDefaultsCache.clearCache() and clearCache(for:) remove prefix-selected/all or one UUID-keyed UserDefaults entries, but exhaustive archive relocation maps contain zero local callers; external API clients may call them")
    out.append("")

    out.append("[SELECTED HSL FUNCTION / CALL MAP]")
    all_hsl_keys = [x[0] for x in HSL_EXACT_FUNCTIONS] + list(HSL_ADMITTED_FUNCTION_KEYS) + list(OUTER_QUERY_KEYS)
    for slice_name in SLICE_ORDER:
        for key in all_hsl_keys:
            member_name, symbol, record = selected[(slice_name, key)]
            calls = direct_calls(HSL, hsl_slices, hsl_relocations, slice_name, member_name, symbol)
            out.append(
                f"hsl_function slice={slice_name} key={key} member={member_name} symbol={symbol} "
                f"start=0x{int(record['start']):x} end=0x{int(record['end']):x} size={record['size']} code_sha256={record['sha256']}"
            )
            for row in calls:
                local = combined_definitions[slice_name].get(str(row["target"]), [])
                out.append(
                    f"hsl_call slice={slice_name} key={key} member={member_name} offset=0x{int(row['offset']):x} "
                    f"type={row['type']} target={row['target']} classification={'local-combined-corpus' if local else 'external-runtime'} "
                    f"definitions={combined_locations(local)}"
                )
    out.append("")

    out.append("[PPCOMMON APPLICATION-DATA + RECORDING DECODER FUNCTION / CALL MAP]")
    for slice_name in SLICE_ORDER:
        for key, _member_name, _symbol in PP.FUNCTIONS:
            member_name, symbol, record, calls = pp_selected[(slice_name, key)]
            out.append(
                f"pp_function slice={slice_name} key={key} member={member_name} symbol={symbol} "
                f"start=0x{int(record['start']):x} end=0x{int(record['end']):x} size={record['size']} code_sha256={record['sha256']}"
            )
            for row in calls:
                local = combined_definitions[slice_name].get(str(row["target"]), [])
                out.append(
                    f"pp_call slice={slice_name} key={key} member={member_name} offset=0x{int(row['offset']):x} "
                    f"type={row['type']} target={row['target']} classification={'local-combined-corpus' if local else 'external-runtime'} "
                    f"definitions={combined_locations(local)}"
                )
    out.append("recording_key_dependency=the PP collection/audio parser and DD-Rice closure has no PPRingApplicationData, fingerprint, key-store, cipher, or crypto call in any slice")
    out.append("")

    out.append("[COMPLETE RAW RELOCATIONS FOR EVERY SECURITY-RELEVANT MEMBER]")
    for slice_name in SLICE_ORDER:
        for member_name in RELEVANT_HSL_RELOCATION_MEMBERS:
            member = hsl_slices[slice_name]["by_name"][member_name]
            out.append(f"--- relocation_output corpus=hsl slice={slice_name} member={member_name} complete=true ---")
            out.append(HSL.object_tool_output("llvm-objdump", ["-r"], member["data"], f"{slice_name}/HSL/{member_name}").rstrip())
        for member_name in RELEVANT_PP_RELOCATION_MEMBERS:
            member = pp_slices[slice_name]["by_name"][member_name]
            out.append(f"--- relocation_output corpus=ppcommon slice={slice_name} member={member_name} complete=true ---")
            out.append(PP.relocation_output(member["data"], f"{slice_name}/PPCommon/{member_name}").rstrip())
    out.append("")

    out.append("[SELECTED DISASSEMBLY: BLE, CALLBACK, APPLICATION DATA, STORAGE, LIFECYCLE, PPCOMMON]")
    for slice_name in SLICE_ORDER:
        for key in all_hsl_keys:
            member_name, symbol, record = selected[(slice_name, key)]
            out.append(f"--- disassembly corpus=hsl slice={slice_name} key={key} member={member_name} symbol={symbol} range=[0x{record['start']:x},0x{record['end']:x}) ---")
            out.append(HSL.disassembly(hsl_slices[slice_name]["by_name"][member_name]["data"], f"{slice_name}/HSL/{member_name}", record["start"], record["end"]).rstrip())
        for key, _member_name, _symbol in PP.FUNCTIONS:
            member_name, symbol, record, _calls = pp_selected[(slice_name, key)]
            out.append(f"--- disassembly corpus=ppcommon slice={slice_name} key={key} member={member_name} symbol={symbol} range=[0x{record['start']:x},0x{record['end']:x}) ---")
            out.append(PP.disassembly(pp_slices[slice_name]["by_name"][member_name]["data"], f"{slice_name}/PPCommon/{member_name}", record["start"], record["end"]).rstrip())
    out.append("")

    out.append("[CROSS-TARGET COMPARISON / SEPARATE SECURITY CLASSIFICATIONS]")
    out.append("coverage=device ARM64, simulator ARM64, and simulator x86_64; each exact slice searched across 37 HSL + 8 PPCommon members; 35039 symbols and every undefined-name resolution saved")
    out.append("comparison=all slices share the same 4979 linkable corpus/member/symbol definitions, relevant HSL/PP function set, field/constants, direct semantic edges, and bounded classifications; device/simulator ARM64 retain equal named Objective-C selector references, while simulator x86_64 strips those local names and is verified by retained selector strings plus generic __objc_selrefs disassembly")
    for key in all_hsl_keys:
        records = []
        for slice_name in SLICE_ORDER:
            member_name, symbol, record = selected[(slice_name, key)]
            calls = sorted(str(x["target"]) for x in direct_calls(HSL, hsl_slices, hsl_relocations, slice_name, member_name, symbol))
            records.append({"slice": slice_name, "member": member_name, "symbol": symbol, "size": record["size"], "sha256": record["sha256"], "direct_calls": calls})
        out.append(f"hsl_compare key={key} records={json.dumps(records, sort_keys=True)}")
    out.append("comparison=the ARM64 slices use equal constants/layouts/instructions for the material BLE/app-data/lifecycle operations where offsets permit; x86_64 has architecture-specific lowering/offsets but independently shows nil connect options, two notify subscriptions, write-property bit 0x8, identical Telesto application-data operations, UserDefaults APIs, and no crypto call")
    out.append("ble_link_security=UNRESOLVED negotiated pairing/bonding/encryption/authentication state; DIRECT negative finding is only that the admitted host code issues ordinary CoreBluetooth connect/discover/notify/write calls and contains no explicit security-control/state call")
    out.append("application_payload_encryption=REFUTED within the admitted host recording/app-data paths: HSL copies callback bytes unchanged, PPCommon parses/decodes them directly, the app-data record is clear/unkeyed, and no reached cipher/key call exists")
    out.append("host_local_storage_protection=REFUTED as an HSL-selected secure store: cached application bytes are JSON-encoded into standard UUID-keyed NSUserDefaults, with no Keychain/SecItem/key/cipher call; OS-level file/device protection is outside the artifacts")
    out.append("ring_storage_encryption=UNRESOLVED at the absent firmware boundary; unchanged host callback bytes do not reveal physical flash representation or firmware pre-callback transforms")
    out.append("persistent_shared_secret_hypothesis=REFUTED for the specific admitted host mechanism: no app secret is generated/received/exchanged/stored; the programmed 141-byte UID/time/fingerprint record is clear and unkeyed; recording decode has no dependency on it")
    out.append("firmware_persistent_secret=UNRESOLVED: unavailable ring firmware and no packet/device evidence prevent a claim about another firmware secret, Bluetooth bond material, lifetime, or transfer gating")
    out.append("lifecycle_implication=host erase/reprogram/cache/forget behavior does not demonstrate that old recordings become undecodable; host decoder remains keyless, while firmware-side access effects remain unresolved")

    return "\n".join(out) + "\n"


def validate_carrier(raw: str) -> str:
    assert RAW_OUTPUT.is_file() and RAW_OUTPUT.read_text(encoding="utf-8") == raw
    assert NARRATIVE.is_file(), NARRATIVE
    narrative = NARRATIVE.read_text(encoding="utf-8")
    if NARRATIVE_HASH is not None:
        assert file_sha256(NARRATIVE) == NARRATIVE_HASH
    for needle in (
        "BLE link security", "Application-layer payload encryption", "Local storage protection",
        "Persistent shared-secret hypothesis", "Firmware-side secret", "eraseApplicationData",
        "forgetSatellite", "UserDefaults", "device ARM64", "simulator ARM64",
        "simulator x86_64", "Unresolved", "Refuted", "CoreBluetooth",
    ):
        assert needle in narrative, needle
    carriers = sorted(p.resolve() for p in (WORKSPACE / "evidence").glob("security-secret-analysis-*") if p.is_dir())
    assert carriers == [CARRIER.resolve()], carriers
    files = {p.name for p in CARRIER.iterdir() if p.is_file()}
    required = {"analyze_security.py", "raw-output.txt", "SECURITY-EVIDENCE.md"}
    assert required <= files <= required | {"validation-output.txt"}, files
    assert not any(p.name == "__pycache__" or p.suffix in {".pyc", ".tmp", ".part"} for p in CARRIER.iterdir())
    progress = (WORKSPACE / "PROGRESS.md").read_text(encoding="utf-8")
    assert str(CARRIER) in progress
    for needle in ("BLE link security", "application-layer", "firmware-side", "final ten-section"):
        assert needle in progress, needle

    hsl_slices, _ = HSL.build_slices()
    pp_slices, _ = PP.build_slices()
    definitions, _ = build_combined_indexes(hsl_slices, pp_slices)
    false_boundaries = {
        symbol: {x: sorted(f"{r['corpus']}:{r['member']}" for r in definitions[x].get(symbol, [])) for x in SLICE_ORDER}
        for symbol in (
            "_$s25HaversineSatelliteLibrary0aB0C20eraseApplicationDatayyYaKF",
            "_PPRingApplicationData_init", "_PPCollection_createAudioTimeline",
        )
    }
    assert all(all(values for values in rows.values()) for rows in false_boundaries.values())
    assert_combined_unresolved(definitions, "_objc_msgSend")
    lines = [
        "Security / persistent-secret exact-host analysis validation: PASS",
        f"analyzer sha256={file_sha256(Path(__file__))}",
        f"raw-output bytes={len(raw.encode())} lines={len(raw.splitlines())} sha256={sha256(raw.encode())}",
        f"narrative bytes={NARRATIVE.stat().st_size} lines={len(narrative.splitlines())} sha256={file_sha256(NARRATIVE)}",
        "identity=brief, canonical KLIBs, exact HSL/PPCommon publications/artifacts/manifests/archives/slices, and admitted predecessor carriers revalidated",
        "coverage=3 slices x (37 HSL + 8 PPCommon members); 35039 symbols; every undefined name resolved against the combined map; every member searched for crypto/BLE/storage terms",
        "ble=actual selector inventory, nil connect options, two notification subscriptions, write property bit 0x8, callback boundary, and absence of explicit security-control/state APIs asserted",
        "application encryption=recording callback/PP decoder and clear PP application-data paths have no cipher/key call; Security autolink contamination separately classified",
        "storage=JSON+UUID-keyed standard NSUserDefaults store/fetch/clear paths and absence of Keychain/SecItem use asserted",
        "lifecycle=program, readback/cache, eraseApplicationData, forgetSatellite, and zero-local-caller cache-clear APIs disassembled across all slices",
        "classifications=BLE negotiation unresolved; admitted host payload encryption and shared-secret mechanism refuted; ring storage and firmware-secret lifetime unresolved",
        f"false-boundary regressions={json.dumps(false_boundaries, sort_keys=True)}",
        "genuine-boundary regression=_objc_msgSend accepted only after all 45 members per slice have zero definitions",
        "carrier uniqueness=one security-secret-analysis-* carrier with four intended files; PROGRESS.md contains the completed increment and outstanding final-report work",
        "network access=none; speculative dependency acquisition=none; final report not created",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write-raw", action="store_true")
    parser.add_argument("--write-validation", action="store_true")
    parser.add_argument("--verify-only", action="store_true")
    parser.add_argument("--check-unresolved")
    args = parser.parse_args()
    assert sum(bool(x) for x in (args.write_raw, args.write_validation, args.verify_only, args.check_unresolved)) <= 1

    if args.check_unresolved:
        validate_inputs()
        hsl_slices, _ = HSL.build_slices()
        pp_slices, _ = PP.build_slices()
        definitions, _ = build_combined_indexes(hsl_slices, pp_slices)
        found = {x: sorted(f"{r['corpus']}:{r['member']}" for r in definitions[x].get(args.check_unresolved, [])) for x in SLICE_ORDER}
        if any(found.values()):
            print(f"REJECT unresolved claim symbol={args.check_unresolved} local_definitions={found}")
            return 1
        print(f"ACCEPT unresolved claim symbol={args.check_unresolved} local_definitions={found}")
        return 0

    raw = generate_raw()
    if args.write_raw:
        RAW_OUTPUT.write_text(raw, encoding="utf-8")
        print(f"wrote {RAW_OUTPUT} bytes={len(raw.encode())} sha256={sha256(raw.encode())}")
        return 0
    if args.write_validation:
        validation = validate_carrier(raw)
        VALIDATION_OUTPUT.write_text(validation, encoding="utf-8")
        print(f"wrote {VALIDATION_OUTPUT} bytes={len(validation.encode())} sha256={sha256(validation.encode())}")
        return 0
    if args.verify_only:
        print(validate_carrier(raw), end="")
        return 0
    print(raw, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
