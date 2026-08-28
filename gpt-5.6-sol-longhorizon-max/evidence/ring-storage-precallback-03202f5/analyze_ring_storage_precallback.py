#!/usr/bin/env python3
"""Reproduce the bounded ring-storage / pre-callback boundary increment.

Only the already-admitted exact canonical, HSL, and PPCommon inputs are read.
No network access or dependency acquisition is performed.  The default and
verification paths are read-only; the two explicit write modes write only the
raw and validation files in this carrier.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
import importlib.util
import json
import re
import struct
import sys
from pathlib import Path
from types import ModuleType


sys.dont_write_bytecode = True

WORKSPACE = Path(__file__).resolve().parents[2]
CARRIER = WORKSPACE / "evidence" / "ring-storage-precallback-03202f5"
RAW_OUTPUT = CARRIER / "raw-output.txt"
NARRATIVE = CARRIER / "RING-STORAGE-PRECALLBACK-EVIDENCE.md"
VALIDATION_OUTPUT = CARRIER / "validation-output.txt"

HSL_ANALYZER = WORKSPACE / "evidence" / "hsl-native-application-state-03202f5" / "analyze_hsl_native.py"
PP_ANALYZER = WORKSPACE / "evidence" / "ppcommon-native-transfer-trace-03202f5" / "analyze_ppcommon_native.py"
OUTER_ANALYZER = WORKSPACE / "evidence" / "hsl-outer-recording-framing-03202f5" / "analyze_outer_framing.py"

PINNED_FILES = {
    WORKSPACE / "brief.md": "941cb0d94c37b5ac9373faaa431ec149e962137768db92a4c55d76420babbaf4",
    WORKSPACE / "artifacts" / "03202f5" / "downloads" / "haversine-iosarm64-03202f5.klib": "4f14675b857cff246dbc8ad607c3003972cc04506823e5ab40a42055eb7ec576",
    WORKSPACE / "artifacts" / "03202f5" / "downloads" / "haversine-iossimulatorarm64-03202f5.klib": "9ba0534f81762d59c2e73b24f053933836fe10cbdf7497d578f8e950f53e46a7",
    WORKSPACE / "evidence" / "phase1-transfercomplete-03202f5" / "decode_phase1.py": "b01360b225460ab65d1011976981b19788e510ad084d72733aa265bf8af78198",
    WORKSPACE / "evidence" / "phase1-transfercomplete-03202f5" / "PHASE1-EVIDENCE.md": "486d3c11c43b8acf5496287817a14b004843144bc2aa8712c1ab75be19ca9095",
    WORKSPACE / "evidence" / "phase2-collection-trace-03202f5" / "decode_phase2.py": "f3ac774163499bdc504c8816bc06799974225f46b4bcbe83de3891f9f93ee60e",
    WORKSPACE / "evidence" / "phase2-collection-trace-03202f5" / "PHASE2-EVIDENCE.md": "13fc02e245777061e09ddfbeb53288f4cc585f2d85c48af093c476f8312705ad",
    WORKSPACE / "evidence" / "phase3-satellite-metadata-03202f5" / "decoder-output.txt": "cfb432b80a99f9746ee0c2fd2536bca705bf893011893f1bb813fbcb40de4803",
    WORKSPACE / "evidence" / "phase3-satellite-metadata-03202f5" / "PHASE3-EVIDENCE.md": "4276f3c701fb6bbbd1f98cec6389f26a6fa20de3524f55f9ec73c1a211d6d73c",
    WORKSPACE / "evidence" / "hsl-dependency-provenance-03202f5" / "artifacts" / "haversine-iosarm64-03202f5-cinterop-haversineSatelliteLibrary.klib": "d515f1a62ad2ed7479fa964cbeb2f63e68443d4309d83c87fed4ba8f9ab1dc21",
    WORKSPACE / "evidence" / "hsl-dependency-provenance-03202f5" / "artifacts" / "haversine-iossimulatorarm64-03202f5-cinterop-haversineSatelliteLibrary.klib": "98cf6bad80999aa22bc58597b43bf5400ce7e0a486481199b8a757f0f54555bf",
    WORKSPACE / "evidence" / "ppcommon-dependency-provenance-03202f5" / "artifacts" / "haversine-iosarm64-03202f5-cinterop-PPCommon.klib": "d77e25abb94f8a199dab7857cb8250d0022460e0319a843fc8805c46244d2732",
    WORKSPACE / "evidence" / "ppcommon-dependency-provenance-03202f5" / "artifacts" / "haversine-iossimulatorarm64-03202f5-cinterop-PPCommon.klib": "d6ada452614b9c178206f3ca81ed9c70499dc021b70fd21af15dd11442aa117b",
    HSL_ANALYZER: "a7f9c4987364b035be281a8c9355c239d589a8925d96441d2396daf17aaefc2e",
    PP_ANALYZER: "1b885138f5a406c5b96629e1bdda30dae13a2e30881105c7b8027d3b04f013e4",
    OUTER_ANALYZER: "b9cec814902a32df9698e56b13f941d82b23e4918c10908429818e409ae21c77",
    WORKSPACE / "evidence" / "hsl-outer-recording-framing-03202f5" / "raw-output.txt": "ecd742c01ec1c96099d184802d466d3d73bca54a1715cdfd1ac8dcad06b82820",
    WORKSPACE / "evidence" / "hsl-outer-recording-framing-03202f5" / "OUTER-FRAMING-EVIDENCE.md": "663ad4aadbaabc2ae83b13fb036a4aa4d72cf4c87682aa4a6aabf738dfde07b5",
    WORKSPACE / "evidence" / "hsl-outer-recording-framing-03202f5" / "validation-output.txt": "d65da2b5bb135c4ced8c33297c2e013ec3e65f7b8786fd7024a3a7b2708c99f6",
    WORKSPACE / "evidence" / "ppcommon-native-transfer-trace-03202f5" / "raw-output.txt": "3eaeff5f0d37b540f2f79512ed9747778bda11eaaf2605cba3f32afaf25604e5",
    WORKSPACE / "evidence" / "ppcommon-native-transfer-trace-03202f5" / "PPCOMMON-NATIVE-EVIDENCE.md": "b7a062d51b06261a6e812a46d2fc45cbbec09f586299736e704d8ec81f61c8c6",
    WORKSPACE / "evidence" / "ppcommon-native-transfer-trace-03202f5" / "validation-output.txt": "e9fd5c60ce202b7367eff6252579d1c1df378c60bb3c3703c3d7777090aa741a",
}

# Filled after the narrative is finalized so --verify-only detects drift.
NARRATIVE_HASH: str | None = "c4386afc848bebf9e720d3ed90a2e773a18b0c3c599a60d018b7853857f044dd"

SLICE_ORDER = ("device-arm64", "simulator-arm64", "simulator-x86_64")
READLAST_MEMBER = "HaversineReadLastAudioSamplesOperation.o"
TRANSFER_C = "HaversineTransferCollectionsOperation-1b03d6b35479582ddfbbfc570532354b.o"
TRANSFER_SWIFT = "HaversineTransferCollectionsOperation-a1037ba5de9e4e5ed3d03c9adecaf742.o"

READLAST_FUNCTIONS = (
    ("readlast_init", "_HaversineReadLastAudioSamplesOperation_init"),
    ("readlast_start", "__ReadLastAudioSamplesOperation_start"),
    ("readlast_cancel", "__ReadLastAudioSamplesOperation_cancel"),
    ("readlast_free", "__ReadLastAudioSamplesOperation_free"),
    ("readlast_start_next", "__ReadLastAudioSamplesOperation_startNextChild"),
    ("readlast_receive", "__ReadLastAudioSamplesOperation_handleReceivedDataFromChild"),
    ("readlast_complete", "__ReadLastAudioSamplesOperation_handleCompletionFromChild"),
    ("readlast_append", "__appendDataToDestination"),
    ("readlast_process_collection", "__processAudioCollection"),
    ("readlast_start_next_cold", "__ReadLastAudioSamplesOperation_startNextChild.cold.1"),
    ("readlast_complete_cold_1", "__ReadLastAudioSamplesOperation_handleCompletionFromChild.cold.1"),
    ("readlast_complete_cold_2", "__ReadLastAudioSamplesOperation_handleCompletionFromChild.cold.2"),
    ("readlast_complete_cold_3", "__ReadLastAudioSamplesOperation_handleCompletionFromChild.cold.3"),
    ("readlast_append_cold", "__appendDataToDestination.cold.1"),
)

CALLBACK_QUERY_KEYS = (
    "cb_delegate_update_entry",
    "cb_route_update",
    "link_adaptor_receive_data",
    "link_receive_data",
    "controller_receive_data",
    "controller_complete",
    "transfer_receive_chunk",
    "transfer_child_complete",
    "swift_finish_bridge",
    "swift_finish_delegate",
)

PP_AUDIO_ROOTS = (
    ("PPCollection.o", "_PPCollection_createFromBinaryData"),
    ("PPCollection.o", "_PPCollection_createAudioTimeline"),
    ("PPCollection.o", "_PPCollection_free"),
    ("PPCollection.o", "_PPCollection_freeAudioTimeline"),
)

EXPECTED_PP_AUDIO_CLOSURE = {
    ("PPCollection.o", "_PPCollection_createFromBinaryData"),
    ("PPCollection.o", "_PPCollection_createAudioTimeline"),
    ("PPCollection.o", "_PPCollection_createAudioTimeline.cold.1"),
    ("PPCollection.o", "_PPCollection_free"),
    ("PPCollection.o", "_PPCollection_freeAudioTimeline"),
    ("PPParsing.o", "_GSParseRecordsInRawData"),
    ("DDRiceCompression.o", "_DDRiceDecompressionChannel_init"),
    ("DDRiceCompression.o", "_DDRiceDecompressionDecoder_init"),
    ("DDRiceCompression.o", "_DDRiceDecompressionDecoder_readBit"),
    ("DDRiceCompression.o", "_DDRiceDecompressionChannel_decodeDiff"),
    ("DDRiceCompression.o", "_DDRiceDecompressionChannel_decodeDiff.cold.1"),
    ("DDRiceCompression.o", "_DDRiceDecompressionChannel_nextWord"),
}

HSL_RELOCATION_MEMBERS = (
    "CBConnectedPeripheralAdaptor.o",
    "HaversineLinkControllerAdaptor.o",
    "HaversineLinkController.o",
    "TelestoController.o",
    TRANSFER_C,
    TRANSFER_SWIFT,
    READLAST_MEMBER,
    "HaversineSatellite.o",
)
PP_RELOCATION_MEMBERS = ("PPCollection.o", "PPParsing.o", "DDRiceCompression.o")

PP_CROSS_LIBRARY_TARGETS = (
    "_PPCollection_createFromBinaryData",
    "_PPCollection_createAudioTimeline",
    "_PPCollection_free",
    "_PPCollection_freeAudioTimeline",
)

FALSE_BOUNDARIES = (
    "_HaversineReadLastAudioSamplesOperation_init",
    "_TelestoController_receiveDataBytes",
    "_PPCollection_createFromBinaryData",
    "_PPCollection_createAudioTimeline",
    "_GSParseRecordsInRawData",
    "_DDRiceDecompressionChannel_decodeDiff",
)
GENUINE_BOUNDARY = "_objc_msgSend"

SEARCH_TERMS = (
    "audio", "collection", "record", "ring", "stored", "storage", "memory",
    "sample", "decode", "decompress", "compress", "transfer", "receive",
    "callback", "telesto", "readlast", "multipart",
)
SEARCH_RE = re.compile("|".join(re.escape(x) for x in SEARCH_TERMS), re.IGNORECASE)
PRINTABLE_RE = re.compile(rb"[ -~]{4,}")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_pinned_module(path: Path, expected: str, name: str) -> ModuleType:
    assert file_sha256(path) == expected, path
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


HSL = load_pinned_module(HSL_ANALYZER, PINNED_FILES[HSL_ANALYZER], "admitted_hsl_analyzer")
PP = load_pinned_module(PP_ANALYZER, PINNED_FILES[PP_ANALYZER], "admitted_pp_analyzer")
OUTER = load_pinned_module(OUTER_ANALYZER, PINNED_FILES[OUTER_ANALYZER], "admitted_outer_analyzer")


def validate_inputs() -> None:
    for path, expected in PINNED_FILES.items():
        assert path.is_file(), path
        actual = file_sha256(path)
        assert actual == expected, (path, actual, expected)

    # These admitted validators close exact component/publication/variant/
    # target/manifest/archive/slice identities, not merely local filenames.
    HSL.validate_publication_identity()
    PP.validate_pins_and_publications()
    OUTER.validate_inputs()

    phase1 = (WORKSPACE / "evidence" / "phase1-transfercomplete-03202f5" / "PHASE1-EVIDENCE.md").read_text()
    phase2 = (WORKSPACE / "evidence" / "phase2-collection-trace-03202f5" / "PHASE2-EVIDENCE.md").read_text()
    phase3 = (WORKSPACE / "evidence" / "phase3-satellite-metadata-03202f5" / "PHASE3-EVIDENCE.md").read_text()
    outer = (WORKSPACE / "evidence" / "hsl-outer-recording-framing-03202f5" / "raw-output.txt").read_text()
    pp = (WORKSPACE / "evidence" / "ppcommon-native-transfer-trace-03202f5" / "raw-output.txt").read_text()
    assert "TransferStatus.TransferComplete" in phase1
    assert "PPCollection(index, data)" in phase2
    assert "collectionTransferDidFinishWith" in phase3
    for needle in (
        "dynamic_request slice=device-arm64",
        "genuine_boundary symbol=_objc_msgSend",
        "layer=ring storage and pre-callback transformation remain unknown",
    ):
        assert outer.count(needle) == 1, needle
    for needle in (
        "record code=80 enum=UNCOMPRESSED_16BIT_AUDIO",
        "record code=81 enum=COMPRESSED_16BIT_AUDIO",
        "record code=82 enum=COLLECTION_MULTI_PART_INFO",
    ):
        assert pp.count(needle) == 1, needle


def symbol_helpers(archive: str) -> ModuleType:
    return HSL if archive == "hsl" else PP


def build_combined_indexes(hsl_slices: dict, pp_slices: dict) -> tuple[dict, dict]:
    definitions: dict[str, dict[str, list[dict[str, object]]]] = {}
    undefined: dict[str, dict[str, list[dict[str, object]]]] = {}
    for slice_name in SLICE_ORDER:
        definitions[slice_name] = defaultdict(list)
        undefined[slice_name] = defaultdict(list)
        for archive, slices in (("hsl", hsl_slices), ("ppcommon", pp_slices)):
            helper = symbol_helpers(archive)
            for member_name, member in sorted(slices[slice_name]["by_name"].items()):
                for symbol in member["macho"]["symbols"]:
                    item = {
                        "archive": archive,
                        "member": member_name,
                        "symbol": symbol,
                        "macho": member["macho"],
                    }
                    kind = helper.symbol_kind(symbol)
                    if kind in {"defined", "absolute"}:
                        definitions[slice_name][str(symbol["name"])].append(item)
                    elif kind in {"undefined", "prebound-undefined"}:
                        undefined[slice_name][str(symbol["name"])].append(item)
        definitions[slice_name] = dict(definitions[slice_name])
        undefined[slice_name] = dict(undefined[slice_name])
    return definitions, undefined


def combined_resolution(definitions: dict, slice_name: str, target: str) -> list[dict[str, object]]:
    return definitions[slice_name].get(target, [])


def assert_combined_unresolved(definitions: dict, symbol: str) -> None:
    found = {
        slice_name: [f"{x['archive']}:{x['member']}" for x in definitions[slice_name].get(symbol, [])]
        for slice_name in SLICE_ORDER
    }
    assert not any(found.values()), f"refusing external classification for locally resolved {symbol}: {found}"


def hsl_direct_calls(hsl_slices: dict, relocation_map: dict, slice_name: str, member: str, symbol: str) -> list[dict[str, object]]:
    return HSL.direct_callees(relocation_map, hsl_slices, slice_name, member, symbol)


def symbol_file_row(helper: ModuleType, member: dict, symbol: dict) -> tuple[str, str]:
    section = helper.symbol_section(member["macho"], symbol)
    section_name = "<none>" if section is None else f"{section['segname']},{section['sectname']}"
    offset = helper.symbol_file_offset(member["macho"], symbol)
    return section_name, "<none>" if offset is None else f"0x{offset:x}"


def all_occurrences(data: bytes, needle: bytes) -> list[int]:
    out = []
    start = 0
    while True:
        pos = data.find(needle, start)
        if pos < 0:
            return out
        out.append(pos)
        start = pos + 1


def symbol_bytes(helper: ModuleType, member: dict, name: str, count: int) -> tuple[int, bytes]:
    matches = [
        x for x in member["macho"]["symbols"]
        if str(x["name"]) == name and helper.symbol_kind(x) == "defined"
    ]
    assert len(matches) == 1, (name, matches)
    offset = helper.symbol_file_offset(member["macho"], matches[0])
    assert offset is not None
    return offset, member["data"][offset:offset + count]


def named_die_block(dwarf: str, name: str) -> str:
    matches = list(re.finditer(rf'DW_AT_name\s+\("{re.escape(name)}"\)', dwarf))
    for match in matches:
        prefix = dwarf[:match.start()]
        line_start = prefix.rfind("\n0x") + 1
        line_end = dwarf.find("\n", line_start)
        if "DW_TAG_subprogram" in dwarf[line_start:line_end]:
            offset_match = re.match(r"0x([0-9a-f]+):", dwarf[line_start:line_end])
            assert offset_match is not None
            return HSL.dwarf_die_block(dwarf, int(offset_match.group(1), 16))
    raise AssertionError((name, len(matches)))


def enum_typedef_block(dwarf: str, typedef_name: str) -> str:
    match = re.search(rf'DW_AT_name\s+\("{re.escape(typedef_name)}"\)', dwarf)
    assert match is not None, typedef_name
    prefix = dwarf[:match.start()]
    line_start = prefix.rfind("\n0x") + 1
    next_die = dwarf.find("\n0x", match.end())
    block = dwarf[line_start:next_die]
    target = re.search(r"DW_AT_type\s+\(0x([0-9a-f]+)", block)
    assert target is not None, block
    return HSL.dwarf_die_block(dwarf, int(target.group(1), 16))


def pp_audio_closure(pp_slices: dict, pp_definitions: dict, slice_name: str) -> dict[str, object]:
    reached: set[tuple[str, str]] = set()
    pending = list(PP_AUDIO_ROOTS)
    local_edges = []
    external_edges = []
    while pending:
        member, symbol = pending.pop(0)
        if (member, symbol) in reached:
            continue
        reached.add((member, symbol))
        for row in PP.direct_callees(pp_slices, slice_name, member, symbol):
            target = str(row["target"])
            local = pp_definitions[slice_name].get(target, [])
            if local:
                assert len(local) == 1, (slice_name, target, local)
                pair = (str(local[0]["member"]), target)
                local_edges.append({
                    "caller_member": member,
                    "caller": symbol,
                    "offset": int(row["offset"]),
                    "type": str(row["type"]),
                    "target_member": pair[0],
                    "target": pair[1],
                })
                if pair not in reached:
                    pending.append(pair)
            else:
                PP.assert_symbol_unresolved(pp_definitions, target)
                external_edges.append({
                    "caller_member": member,
                    "caller": symbol,
                    "offset": int(row["offset"]),
                    "type": str(row["type"]),
                    "target": target,
                })
    assert reached == EXPECTED_PP_AUDIO_CLOSURE, (slice_name, reached ^ EXPECTED_PP_AUDIO_CLOSURE)
    return {
        "reached": sorted(reached),
        "local_edges": sorted(local_edges, key=lambda x: (x["caller_member"], x["caller"], x["offset"], x["target"])),
        "external_edges": sorted(external_edges, key=lambda x: (x["caller_member"], x["caller"], x["offset"], x["target"])),
    }


def linker_option_block(private_headers: str, value: str) -> str:
    blocks = private_headers.split("Load command ")
    matches = ["Load command " + block.strip() for block in blocks if value in block]
    assert len(matches) == 1, (value, len(matches))
    return matches[0]


def generate_raw() -> str:
    validate_inputs()
    hsl_slices, hsl_meta = HSL.build_slices()
    pp_slices, pp_meta = PP.build_slices()
    assert set(hsl_slices) == set(SLICE_ORDER)
    assert set(pp_slices) == set(SLICE_ORDER)

    hsl_definitions, hsl_undefined = HSL.build_symbol_indexes(hsl_slices)
    pp_definitions, pp_undefined = PP.build_symbol_indexes(pp_slices)
    combined_definitions, combined_undefined = build_combined_indexes(hsl_slices, pp_slices)
    hsl_relocations = HSL.build_relocation_map(hsl_slices)
    pp_relocations = {
        (slice_name, member_name): PP.text_relocations(member["data"], f"{slice_name}/PPCommon/{member_name}")
        for slice_name in SLICE_ORDER
        for member_name, member in sorted(pp_slices[slice_name]["by_name"].items())
    }

    assert all(len(hsl_slices[x]["by_name"]) == 37 for x in SLICE_ORDER)
    assert all(len(pp_slices[x]["by_name"]) == 8 for x in SLICE_ORDER)
    assert all(set(hsl_slices[x]["by_name"]) == set(hsl_slices["device-arm64"]["by_name"]) for x in SLICE_ORDER)
    assert all(set(pp_slices[x]["by_name"]) == set(pp_slices["device-arm64"]["by_name"]) for x in SLICE_ORDER)

    for symbol in FALSE_BOUNDARIES:
        assert all(combined_definitions[x].get(symbol) for x in SLICE_ORDER), symbol
    assert_combined_unresolved(combined_definitions, GENUINE_BOUNDARY)

    # Cross-target linkable definition coverage includes both static archives.
    linkable_sets = {}
    for slice_name in SLICE_ORDER:
        rows = set()
        for archive, slices in (("hsl", hsl_slices), ("ppcommon", pp_slices)):
            helper = symbol_helpers(archive)
            for member_name, member in slices[slice_name]["by_name"].items():
                for symbol in member["macho"]["symbols"]:
                    if helper.symbol_kind(symbol) in {"defined", "absolute"} and helper.symbol_visibility(symbol) != "local":
                        rows.add((archive, member_name, str(symbol["name"])))
        linkable_sets[slice_name] = rows
    assert all(linkable_sets[x] == linkable_sets["device-arm64"] for x in SLICE_ORDER)
    assert len(linkable_sets["device-arm64"]) == 4979

    # Resolve callback boundary bodies from the admitted outer analyzer.
    outer_queries = {str(q["key"]): q for q in OUTER.FUNCTION_QUERIES}
    callback_selected = {}
    for slice_name in SLICE_ORDER:
        for key in CALLBACK_QUERY_KEYS:
            query = outer_queries[key]
            symbol, record = OUTER.resolve_query(hsl_slices[slice_name], query)
            callback_selected[(slice_name, key)] = (str(query["member"]), symbol, record)

    # Every function in the complete read-last C member is explicitly selected.
    readlast_selected = {}
    for slice_name in SLICE_ORDER:
        member = hsl_slices[slice_name]["by_name"][READLAST_MEMBER]
        for key, symbol in READLAST_FUNCTIONS:
            record = HSL.symbol_record(member["data"], symbol)
            assert record is not None, (slice_name, symbol)
            readlast_selected[(slice_name, key)] = (READLAST_MEMBER, symbol, record)

    # The public Swift API has exactly two archive callers of the C operation.
    public_readlast_callers = {}
    for slice_name in SLICE_ORDER:
        callers = HSL.caller_records(
            hsl_slices, hsl_relocations, slice_name, "_HaversineReadLastAudioSamplesOperation_init"
        )
        assert len(callers) == 2, (slice_name, callers)
        assert {x["member"] for x in callers} == {"HaversineSatellite.o"}
        assert any("readLastAudioSamplesAndRunDiagnostics" in str(x["function"]) for x in callers)
        assert any("readLastAudioSamplesSays6UInt16" in str(x["function"]) for x in callers)
        public_readlast_callers[slice_name] = sorted(callers, key=lambda x: (str(x["function"]), int(x["offset"])))

    # Only this HSL member directly uses the four PPCollection APIs.  Resolve
    # each target against the complete combined HSL+PPCommon definition map.
    cross_library_calls = {}
    for slice_name in SLICE_ORDER:
        rows = []
        for target in PP_CROSS_LIBRARY_TARGETS:
            callers = HSL.caller_records(hsl_slices, hsl_relocations, slice_name, target)
            assert callers, (slice_name, target)
            assert {x["member"] for x in callers} == {READLAST_MEMBER}, (slice_name, target, callers)
            local = combined_resolution(combined_definitions, slice_name, target)
            assert len(local) == 1 and local[0]["archive"] == "ppcommon", (slice_name, target, local)
            rows.extend({"target": target, **x} for x in callers)
        cross_library_calls[slice_name] = sorted(rows, key=lambda x: (x["target"], int(x["offset"])))

    pp_closures = {x: pp_audio_closure(pp_slices, pp_definitions, x) for x in SLICE_ORDER}

    # Exact read-last request constants and DWARF state/data layouts.
    request_constants = {}
    dwarf_blocks = {}
    mean_constant_rows = {}
    for slice_name in SLICE_ORDER:
        member = hsl_slices[slice_name]["by_name"][READLAST_MEMBER]
        constants = []
        for phase, symbol, expected in (
            ("READ_BATTERY_VOLTAGE", "l___const._ReadLastAudioSamplesOperation_startNextChild.params", bytes.fromhex("030300034000000000020000000000000000000000000000")),
            ("READ_COLLECTION_COUNT", "l___const._ReadLastAudioSamplesOperation_startNextChild.params.6", bytes.fromhex("030000034000000000020000000000000000000000000000")),
        ):
            offset, value = symbol_bytes(HSL, member, symbol, 24)
            assert value == expected, (slice_name, phase, value.hex())
            constants.append((phase, symbol, offset, value))
        request_constants[slice_name] = constants

        dwarf = HSL.dwarf_info(member["data"], f"{slice_name}/{READLAST_MEMBER}")
        blocks = {
            "phase_enum": enum_typedef_block(dwarf, "_ReadLastAudioSamplesOperation_Phase"),
            "operation": HSL.dwarf_typedef_target_block(dwarf, "_ReadLastAudioSamplesOperation"),
            "result": HSL.dwarf_typedef_target_block(dwarf, "HaversineReadLastAudioSamplesResult"),
            "is_multipart_inline": named_die_block(dwarf, "_isCollectionMultipart"),
            "finish_audio_inline": named_die_block(dwarf, "_finishAudioProcessing"),
        }
        required = (
            'DW_AT_name\t("PHASE_READ_CACHED_STATE")',
            'DW_AT_name\t("PHASE_READ_COLLECTION_COUNT")',
            'DW_AT_name\t("PHASE_READ_LAST_COLLECTION")',
            'DW_AT_name\t("PHASE_READ_MULTIPART_COLLECTIONS")',
            'DW_AT_name\t("PHASE_FINISHED")',
            "DW_AT_byte_size\t(0x50c0)",
            'DW_AT_name\t("lastCollectionBuffer")',
            'DW_AT_name\t("finalCollectionBuffer")',
            'DW_AT_name\t("combinedSamples")',
            'DW_AT_name\t("combinedSampleCount")',
            "DW_AT_byte_size\t(0x1040)",
            'DW_AT_name\t("sampleRateHz")',
            'DW_AT_name\t("collectionsRead")',
        )
        joined = "\n".join(blocks.values())
        for needle in required:
            assert needle in joined, (slice_name, needle)
        dwarf_blocks[slice_name] = blocks

        start_dis = HSL.disassembly(
            member["data"], f"{slice_name}/{READLAST_MEMBER}",
            readlast_selected[(slice_name, "readlast_start_next")][2]["start"],
            readlast_selected[(slice_name, "readlast_start_next")][2]["end"],
        )
        assert "0x40020000" in start_dis or "1073872896" in start_dis, slice_name
        complete_dis = HSL.disassembly(
            member["data"], f"{slice_name}/{READLAST_MEMBER}",
            readlast_selected[(slice_name, "readlast_complete")][2]["start"],
            readlast_selected[(slice_name, "readlast_complete")][2]["end"],
        )
        assert "4160" in complete_dis or "0x1040" in complete_dis, slice_name
        if slice_name.endswith("arm64"):
            assert all(x in complete_dis for x in ("fsub", "fadd", "fcsel")), slice_name
            assert "4674736413210574848" in complete_dis, slice_name
        else:
            assert all(x in complete_dis for x in ("subsd", "addsd", "maxsd", "minsd")), slice_name
        mean_value = struct.pack("<d", 32768.0)
        max_value = struct.pack("<d", 65535.0)
        mean_offsets = all_occurrences(member["data"], mean_value)
        max_offsets = all_occurrences(member["data"], max_value)
        assert max_offsets, (slice_name, max_offsets)
        if slice_name.endswith("arm64"):
            assert not mean_offsets
            mean_support = "arm64-immediate-0x40e0000000000000"
        else:
            assert mean_offsets
            mean_support = "x86_64-literal8"
        mean_constant_rows[slice_name] = (mean_offsets, max_offsets, mean_support)

    # The local inbound CoreBluetooth `value` dispatch is the first exact host
    # coordinate after the absent firmware/framework implementation.
    inbound_boundaries = {}
    corebluetooth_options = {}
    for slice_name in SLICE_ORDER:
        member_name, symbol, record = callback_selected[(slice_name, "cb_delegate_update_entry")]
        member = hsl_slices[slice_name]["by_name"][member_name]
        rows = [
            x for x in hsl_relocations[(slice_name, member_name)]
            if int(record["start"]) <= int(x["offset"]) < int(record["end"])
        ]
        calls = [x for x in rows if str(x["target"]) == GENUINE_BOUNDARY and HSL.is_direct_call_relocation(str(x["type"]))]
        assert len(calls) == 1, (slice_name, calls)
        selector_symbols = [x for x in member["macho"]["symbols"] if str(x["name"]) == "L_selector_data(value)"]
        if selector_symbols:
            assert len(selector_symbols) == 1, (slice_name, selector_symbols)
            selector_file_offset = HSL.symbol_file_offset(member["macho"], selector_symbols[0])
            assert selector_file_offset is not None
            selector_string_file_offsets = [selector_file_offset]
        else:
            # x86_64 resolves the local selector-string label and retains only
            # a same-object __objc_selrefs relocation.  Preserve every exact
            # `value\0` occurrence rather than inventing a stripped label.
            assert slice_name == "simulator-x86_64"
            selector_string_file_offsets = all_occurrences(member["data"], b"value\0")
            assert selector_string_file_offsets
        assert all(member["data"][x:x + 6] == b"value\0" for x in selector_string_file_offsets)
        selector_relocs = [x for x in rows if str(x["target"]) in {"L_selector(value)", "__objc_selrefs"}]
        assert selector_relocs, (slice_name, rows)
        inbound_boundaries[slice_name] = {
            "member": member_name,
            "symbol": symbol,
            "record": record,
            "call": calls[0],
            "selector_relocs": selector_relocs,
            "selector_string_file_offsets": selector_string_file_offsets,
        }
        headers = HSL.object_tool_output(
            "llvm-objdump", ["--macho", "--private-headers"], member["data"], f"{slice_name}/{member_name}"
        )
        block = linker_option_block(headers, "CoreBluetooth")
        assert "LC_LINKER_OPTION" in block and "-framework" in block and "CoreBluetooth" in block
        corebluetooth_options[slice_name] = block

    # Internal target sets are architecture invariant for the complete
    # read-last member.  Relocation multiplicity may differ when equivalent
    # cleanup branches are merged by the x86_64 optimizer.
    readlast_internal_calls = {}
    for key, symbol in READLAST_FUNCTIONS:
        for slice_name in SLICE_ORDER:
            calls = hsl_direct_calls(hsl_slices, hsl_relocations, slice_name, READLAST_MEMBER, symbol)
            readlast_internal_calls[(slice_name, key)] = sorted(
                str(x["target"]) for x in calls if combined_resolution(combined_definitions, slice_name, str(x["target"]))
            )
        baseline = readlast_internal_calls[("device-arm64", key)]
        assert readlast_internal_calls[("simulator-arm64", key)] == baseline, key
        assert set(readlast_internal_calls[("simulator-x86_64", key)]) == set(baseline), key

    out: list[str] = []
    out.append("Ring storage / pre-callback exact-corpus boundary raw output")
    out.append("scope=exact admitted canonical+HSL+PPCommon version 03202f5 only")
    out.append("network=none new_dependency_acquisition=none security_increment=out_of_scope final_report=out_of_scope")
    out.append("")
    out.append("[PINNED AUTHORITATIVE INPUTS]")
    for path, expected in PINNED_FILES.items():
        out.append(f"input path={path} bytes={path.stat().st_size} sha256={expected}")
    out.append("component=io.github.coredevices.haversine:haversine:03202f5")
    out.append("hsl_dependency=io.github.coredevices.haversine:haversine-cinterop-haversineSatelliteLibrary")
    out.append("ppcommon_dependency=io.github.coredevices.haversine:haversine-cinterop-PPCommon")
    out.append("device_variant=iosArm64ApiElements-published target=ios_arm64")
    out.append("simulator_variant=iosSimulatorArm64ApiElements-published target=ios_simulator_arm64 slices=arm64,x86_64")
    out.append("")

    out.append("[EXACT ARCHIVES / EVERY MEMBER / ARCHITECTURE]")
    for archive, slices in (("hsl", hsl_slices), ("ppcommon", pp_slices)):
        for slice_name in SLICE_ORDER:
            row = slices[slice_name]
            out.append(
                f"archive corpus={archive} slice={slice_name} cputype=0x{int(row['expected_cpu']):08x} "
                f"archive_offset=0x{int(row['archive_offset']):x} bytes={len(row['archive'])} "
                f"sha256={sha256(row['archive'])} entries={len(row['members'])} object_members={len(row['by_name'])}"
            )
            for member in row["members"]:
                kind = "object" if str(member["name"]) in row["by_name"] else "archive-index"
                cputype = "<none>" if kind != "object" else f"0x{int(row['by_name'][member['name']]['macho']['cputype']):08x}"
                out.append(
                    f"member corpus={archive} slice={slice_name} name={member['name']} kind={kind} "
                    f"ar_header_offset=0x{int(member['header_offset']):x} object_offset=0x{int(member['object_offset']):x} "
                    f"bytes={len(member['data'])} sha256={sha256(member['data'])} cputype={cputype}"
                )
    out.append("")

    out.append("[COMPLETE SYMBOL MAPS FOR BOTH ARCHIVES]")
    total_symbol_records = 0
    for archive, slices in (("hsl", hsl_slices), ("ppcommon", pp_slices)):
        helper = symbol_helpers(archive)
        for slice_name in SLICE_ORDER:
            count = sum(len(x["macho"]["symbols"]) for x in slices[slice_name]["by_name"].values())
            total_symbol_records += count
            out.append(f"symbol_census corpus={archive} slice={slice_name} members={len(slices[slice_name]['by_name'])} records={count}")
            for member_name, member in sorted(slices[slice_name]["by_name"].items()):
                symbols = sorted(member["macho"]["symbols"], key=lambda x: int(x["index"]))
                out.append(f"symbol_member corpus={archive} slice={slice_name} member={member_name} records={len(symbols)}")
                for symbol in symbols:
                    section, file_offset = symbol_file_row(helper, member, symbol)
                    out.append(
                        f"symbol corpus={archive} slice={slice_name} member={member_name} table_index={symbol['index']} "
                        f"name={symbol['name']} kind={helper.symbol_kind(symbol)} visibility={helper.symbol_visibility(symbol)} "
                        f"n_type=0x{int(symbol['type']):02x} n_sect={int(symbol['sect'])} n_desc=0x{int(symbol['desc']):04x} "
                        f"section={section} value=0x{int(symbol['value']):x} file_offset={file_offset}"
                    )
    assert total_symbol_records == 35039, total_symbol_records
    out.append(f"combined_symbol_records={total_symbol_records}")
    out.append("")

    out.append("[EVERY UNDEFINED NAME RESOLVED AGAINST ALL 45 MEMBERS PER SLICE]")
    for slice_name in SLICE_ORDER:
        for symbol in sorted(combined_undefined[slice_name]):
            refs = combined_undefined[slice_name][symbol]
            local = combined_resolution(combined_definitions, slice_name, symbol)
            ref_names = ",".join(sorted(f"{x['archive']}:{x['member']}" for x in refs))
            local_names = ",".join(sorted(f"{x['archive']}:{x['member']}" for x in local)) or "<none>"
            out.append(
                f"undefined_resolution slice={slice_name} symbol={symbol} all_hsl_37_plus_ppcommon_8_members_searched=true "
                f"references={ref_names} "
                f"classification={'local-combined-corpus' if local else 'external'} local_definition_count={len(local)} "
                f"definitions={local_names}"
            )
    for symbol in FALSE_BOUNDARIES:
        out.append(
            f"false_boundary symbol={symbol} classification=local-combined-corpus definitions="
            + json.dumps({x: sorted(f"{r['archive']}:{r['member']}" for r in combined_definitions[x][symbol]) for x in SLICE_ORDER}, sort_keys=True)
        )
    out.append(
        f"genuine_boundary symbol={GENUINE_BOUNDARY} classification=external definitions="
        + json.dumps({x: [] for x in SLICE_ORDER}, sort_keys=True)
        + " all_hsl_37_plus_ppcommon_8_members_searched=true"
    )
    out.append("")

    out.append("[EXHAUSTIVE RECORDING/STORAGE/PRE-CALLBACK CANDIDATE CENSUS]")
    for archive, slices, relocation_map in (
        ("hsl", hsl_slices, hsl_relocations),
        ("ppcommon", pp_slices, pp_relocations),
    ):
        helper = symbol_helpers(archive)
        for slice_name in SLICE_ORDER:
            for member_name, member in sorted(slices[slice_name]["by_name"].items()):
                symbol_hits = []
                for symbol in member["macho"]["symbols"]:
                    section = helper.symbol_section(member["macho"], symbol)
                    if (
                        helper.symbol_kind(symbol) == "defined"
                        and section is not None and section["sectname"] == "__text"
                        and SEARCH_RE.search(str(symbol["name"]))
                    ):
                        symbol_hits.append(symbol)
                string_hits = []
                for match in PRINTABLE_RE.finditer(member["data"]):
                    value = match.group().decode("ascii", "replace")
                    if SEARCH_RE.search(value):
                        string_hits.append((match.start(), value))
                relocation_hits = [x for x in relocation_map[(slice_name, member_name)] if SEARCH_RE.search(str(x["target"]))]
                out.append(
                    f"candidate_coverage corpus={archive} slice={slice_name} member={member_name} "
                    f"symbol_hits={len(symbol_hits)} printable_string_hits={len(string_hits)} text_relocation_hits={len(relocation_hits)} searched=true"
                )
                for symbol in sorted(symbol_hits, key=lambda x: (int(x["value"]), str(x["name"]))):
                    section, file_offset = symbol_file_row(helper, member, symbol)
                    out.append(
                        f"candidate_symbol corpus={archive} slice={slice_name} member={member_name} name={symbol['name']} "
                        f"address=0x{int(symbol['value']):x} section={section} file_offset={file_offset}"
                    )
                for offset, value in string_hits:
                    out.append(
                        f"candidate_string corpus={archive} slice={slice_name} member={member_name} "
                        f"file_offset=0x{offset:x} value={json.dumps(value)}"
                    )
                for row in relocation_hits:
                    owner = helper.function_owner(member["macho"], int(row["offset"]))
                    out.append(
                        f"candidate_relocation corpus={archive} slice={slice_name} member={member_name} "
                        f"function={owner} offset=0x{int(row['offset']):x} type={row['type']} target={row['target']}"
                    )
    out.append("candidate_classification=HaversineTransferCollectionsOperation is the audited collection callback path")
    out.append("candidate_classification=HaversineReadLastAudioSamplesOperation is a separate diagnostic/public API and the only HSL member with direct PPCollection parser/audio-timeline calls")
    out.append("candidate_classification=HaversineSensorStreamOperation is a separate live sensor/stationary-data path and has no PPCollection/audio-timeline call")
    out.append("")

    out.append("[PUBLIC READ-LAST ENTRY AND COMPLETE CROSS-LIBRARY PP CALL SITES]")
    for slice_name in SLICE_ORDER:
        for caller in public_readlast_callers[slice_name]:
            out.append(
                f"public_entry slice={slice_name} member={caller['member']} function={caller['function']} "
                f"relocation_offset=0x{int(caller['offset']):x} type={caller['type']} "
                f"target=_HaversineReadLastAudioSamplesOperation_init"
            )
        for row in cross_library_calls[slice_name]:
            local = combined_resolution(combined_definitions, slice_name, row["target"])
            definition = local[0]
            symbol = definition["symbol"]
            section = PP.symbol_section(definition["macho"], symbol)
            file_offset = PP.symbol_file_offset(definition["macho"], symbol)
            assert section is not None and file_offset is not None
            out.append(
                f"cross_library_call slice={slice_name} caller_corpus=hsl caller_member={row['member']} "
                f"caller_function={row['function']} relocation_offset=0x{int(row['offset']):x} type={row['type']} "
                f"target={row['target']} classification=local-combined-corpus defining_corpus=ppcommon "
                f"defining_member={definition['member']} defining_section={section['segname']},{section['sectname']} "
                f"defining_address=0x{int(symbol['value']):x} defining_file_offset=0x{file_offset:x}"
            )
    out.append("")

    out.append("[READ-LAST PHASES, REQUESTS, BUFFERS, AND DIRECT TRANSFORM]")
    for slice_name in SLICE_ORDER:
        for phase, symbol, offset, value in request_constants[slice_name]:
            address = struct.unpack_from("<I", value, 1)[0]
            length = struct.unpack_from("<I", value, 9)[0]
            out.append(
                f"request_constant slice={slice_name} member={READLAST_MEMBER} phase={phase} symbol={symbol} "
                f"file_offset=0x{offset:x} bytes={value.hex()} decode=type:u8=3,address:u32le=0x{address:08x},offset:u32le=0,length:u32le={length},dataToSend=null"
            )
        out.append(
            f"dynamic_collection_request slice={slice_name} member={READLAST_MEMBER} "
            f"symbol=__ReadLastAudioSamplesOperation_startNextChild decode=type:u8=3,address:u32le=(0x40020000|index:u16),offset:u32le=0,length:u32le=0 "
            f"uses=lastCollectionIndex_then_currentMultipartIndex support=complete_disassembly"
        )
        mean_offsets, max_offsets, mean_support = mean_constant_rows[slice_name]
        mean_offset_text = ",".join(f"0x{x:x}" for x in mean_offsets) or "<none>"
        out.append(
            f"centering_constants slice={slice_name} member={READLAST_MEMBER} mean_bias_double=32768.0 "
            f"object_offsets={mean_offset_text} mean_support={mean_support} clamp_max_double=65535.0 "
            f"object_offsets={','.join(f'0x{x:x}' for x in max_offsets)}"
        )
        for label, block in dwarf_blocks[slice_name].items():
            out.append(f"--- dwarf slice={slice_name} member={READLAST_MEMBER} block={label} ---")
            out.append(block.rstrip())
    out.append("phase_order=READ_CACHED_STATE(0)->READ_RX_RSSI(1)->READ_BATTERY_VOLTAGE(2)->READ_COLLECTION_COUNT(3)->READ_LAST_COLLECTION(4)->READ_MULTIPART_COLLECTIONS(5)->FINISHED(6)")
    out.append("buffering=lastCollectionBuffer and finalCollectionBuffer are each uint8[8192]; received bytes are memcpy/appendDataToDestination copied before PPCommon parsing")
    out.append("readlast_transform=each selected collection response is passed as the exact pointer+length to PPCollection_createFromBinaryData then PPCollection_createAudioTimeline; decoded uint16 samples are concatenated in collection order")
    out.append("readlast_transform=after concatenation, if sampleCount>0: mean=sum(uint16 samples)/sampleCount; each output=uint16(clamp(sample-mean+32768.0,0.0,65535.0)); sampleRateHz is assigned from a decoded timeline whenever the result field is still zero; the buffer/count/rate field are delivered in HaversineReadLastAudioSamplesResult")
    out.append("readlast_transform_scope=this is a separate readLastAudioSamples diagnostic/public result path, not collectionTransferDidFinishWith and not TransferComplete")
    out.append("")

    out.append("[COMPLETE READ-LAST MEMBER FUNCTION/CALL MAP]")
    for slice_name in SLICE_ORDER:
        for key, _symbol in READLAST_FUNCTIONS:
            member_name, symbol, record = readlast_selected[(slice_name, key)]
            calls = hsl_direct_calls(hsl_slices, hsl_relocations, slice_name, member_name, symbol)
            out.append(
                f"function slice={slice_name} key={key} corpus=hsl member={member_name} symbol={symbol} "
                f"start=0x{int(record['start']):x} end=0x{int(record['end']):x} size={record['size']} "
                f"code_sha256={record['sha256']} internal_direct_calls={','.join(readlast_internal_calls[(slice_name,key)]) or '<none>'}"
            )
            for row in calls:
                target = str(row["target"])
                local = combined_resolution(combined_definitions, slice_name, target)
                local_names = ",".join(sorted(f"{x['archive']}:{x['member']}" for x in local)) or "<none>"
                out.append(
                    f"call slice={slice_name} key={key} member={member_name} symbol={symbol} "
                    f"offset=0x{int(row['offset']):x} type={row['type']} target={target} "
                    f"classification={'local-combined-corpus' if local else 'external-runtime'} local_definition_count={len(local)} "
                    f"definitions={local_names}"
                )
    out.append("")

    out.append("[RECURSIVE PPCOMMON COLLECTION/AUDIO CLOSURE]")
    for slice_name in SLICE_ORDER:
        closure = pp_closures[slice_name]
        out.append(
            f"pp_audio_closure slice={slice_name} roots={len(PP_AUDIO_ROOTS)} reached_functions={len(closure['reached'])} "
            f"all_8_members_searched=true"
        )
        for member, symbol in closure["reached"]:
            record = PP.symbol_record(pp_slices[slice_name]["by_name"][member]["data"], symbol)
            assert record is not None
            out.append(
                f"pp_closure_function slice={slice_name} member={member} symbol={symbol} start=0x{record['start']:x} "
                f"end=0x{record['end']:x} size={record['size']} code_sha256={record['sha256']}"
            )
        for edge in closure["local_edges"]:
            out.append(
                f"pp_closure_edge slice={slice_name} caller={edge['caller_member']}::{edge['caller']} "
                f"offset=0x{edge['offset']:x} type={edge['type']} target={edge['target_member']}::{edge['target']} classification=local"
            )
        for edge in closure["external_edges"]:
            out.append(
                f"pp_closure_edge slice={slice_name} caller={edge['caller_member']}::{edge['caller']} "
                f"offset=0x{edge['offset']:x} type={edge['type']} target={edge['target']} classification=external-runtime"
            )
    pp_raw_lines = (WORKSPACE / "evidence" / "ppcommon-native-transfer-trace-03202f5" / "raw-output.txt").read_text().splitlines()
    for prefix in (
        "collection_envelope_pseudocode=",
        "record_pseudocode=",
        "record code=80 enum=UNCOMPRESSED_16BIT_AUDIO",
        "record code=81 enum=COMPRESSED_16BIT_AUDIO",
        "record code=82 enum=COLLECTION_MULTI_PART_INFO",
        "type_string name=audio_result",
    ):
        matches = [x for x in pp_raw_lines if x.startswith(prefix)]
        assert len(matches) == 1, prefix
        out.append(f"admitted_ppcommon_anchor {matches[0]}")
    out.append("")

    out.append("[AUDITED CALLBACK LINK AND EXACT EXTERNAL COORDINATE]")
    for slice_name in SLICE_ORDER:
        for key in CALLBACK_QUERY_KEYS:
            member_name, symbol, record = callback_selected[(slice_name, key)]
            calls = hsl_direct_calls(hsl_slices, hsl_relocations, slice_name, member_name, symbol)
            out.append(
                f"callback_function slice={slice_name} key={key} member={member_name} symbol={symbol} "
                f"start=0x{int(record['start']):x} end=0x{int(record['end']):x} size={record['size']} code_sha256={record['sha256']}"
            )
            for row in calls:
                target = str(row["target"])
                local = combined_resolution(combined_definitions, slice_name, target)
                out.append(
                    f"callback_call slice={slice_name} key={key} member={member_name} offset=0x{int(row['offset']):x} "
                    f"type={row['type']} target={target} classification={'local-combined-corpus' if local else 'external'} "
                    f"local_definition_count={len(local)}"
                )
        boundary = inbound_boundaries[slice_name]
        selector_relocations = ",".join(
            f"0x{int(x['offset']):x}/{x['type']}/{x['target']}" for x in boundary["selector_relocs"]
        )
        selector_string_offsets = ",".join(f"0x{int(x):x}" for x in boundary["selector_string_file_offsets"])
        out.append(
            f"firmware_host_boundary slice={slice_name} unresolved_symbol={GENUINE_BOUNDARY} local_definition_count=0 "
            f"calling_member={boundary['member']} calling_symbol={boundary['symbol']} "
            f"calling_range=[0x{int(boundary['record']['start']):x},0x{int(boundary['record']['end']):x}) "
            f"section=__TEXT,__text selector=value selector_string_file_offsets={selector_string_offsets} "
            f"selector_relocations={selector_relocations} "
            f"call_site=0x{int(boundary['call']['offset']):x}/{boundary['call']['type']} all_45_members_searched=true"
        )
        out.append(f"--- dependency_identity slice={slice_name} member={boundary['member']} ---")
        out.append(corebluetooth_options[slice_name])
    out.append("external_identity=the exact HSL object declares LC_LINKER_OPTION -framework CoreBluetooth in every slice; no admitted manifest/module/native object exposes a ring-firmware implementation artifact identity")
    out.append("callback_chain=CoreBluetooth CBCharacteristic.value -> Foundation Data -> handleUpdatedValue -> receiveTelestoDataBytes -> TelestoController_receiveDataBytes -> TransferOperation_handleReceivedDataFromChild -> memcpy accumulation -> TransferOperation completion -> Swift pointer/length Data bridge -> collectionTransferDidFinishWith")
    out.append("callback_transform=on the audited collectionTransferDidFinishWith path HSL only concatenates/copies bytes; both adjacent Swift finish bridge bodies are selected and disassembled below")
    out.append("")

    out.append("[COMPLETE RAW RELOCATIONS FOR EVERY RELEVANT MEMBER]")
    for slice_name in SLICE_ORDER:
        for member_name in HSL_RELOCATION_MEMBERS:
            member = hsl_slices[slice_name]["by_name"][member_name]
            out.append(f"--- relocation_output corpus=hsl slice={slice_name} member={member_name} complete=true ---")
            out.append(HSL.object_tool_output("llvm-objdump", ["-r"], member["data"], f"{slice_name}/HSL/{member_name}").rstrip())
        for member_name in PP_RELOCATION_MEMBERS:
            member = pp_slices[slice_name]["by_name"][member_name]
            out.append(f"--- relocation_output corpus=ppcommon slice={slice_name} member={member_name} complete=true ---")
            out.append(PP.relocation_output(member["data"], f"{slice_name}/PPCommon/{member_name}").rstrip())
    out.append("")

    out.append("[SELECTED DISASSEMBLY: CALLBACK, COMPLETE READ-LAST MEMBER, AND FULL PP AUDIO CLOSURE]")
    for slice_name in SLICE_ORDER:
        for key in CALLBACK_QUERY_KEYS:
            member_name, symbol, record = callback_selected[(slice_name, key)]
            out.append(f"--- disassembly corpus=hsl slice={slice_name} key={key} member={member_name} symbol={symbol} range=[0x{record['start']:x},0x{record['end']:x}) ---")
            out.append(HSL.disassembly(hsl_slices[slice_name]["by_name"][member_name]["data"], f"{slice_name}/HSL/{member_name}", record["start"], record["end"]).rstrip())
        for key, _symbol in READLAST_FUNCTIONS:
            member_name, symbol, record = readlast_selected[(slice_name, key)]
            out.append(f"--- disassembly corpus=hsl slice={slice_name} key={key} member={member_name} symbol={symbol} range=[0x{record['start']:x},0x{record['end']:x}) ---")
            out.append(HSL.disassembly(hsl_slices[slice_name]["by_name"][member_name]["data"], f"{slice_name}/HSL/{member_name}", record["start"], record["end"]).rstrip())
        for member_name, symbol in pp_closures[slice_name]["reached"]:
            record = PP.symbol_record(pp_slices[slice_name]["by_name"][member_name]["data"], symbol)
            assert record is not None
            out.append(f"--- disassembly corpus=ppcommon slice={slice_name} member={member_name} symbol={symbol} range=[0x{record['start']:x},0x{record['end']:x}) ---")
            out.append(PP.disassembly(pp_slices[slice_name]["by_name"][member_name]["data"], f"{slice_name}/PPCommon/{member_name}", record["start"], record["end"]).rstrip())
    out.append("")

    out.append("[CROSS-TARGET COMPARISON AND LAYER CLASSIFICATION]")
    out.append("coverage=device ARM64, simulator ARM64, and simulator x86_64 each contain 37 HSL plus 8 PPCommon members; all 35039 symbol records and every relevant relocation are saved")
    out.append("comparison=all three slices have the same 4979 linkable corpus/member/symbol definitions and the same 12-function PP collection/audio closure")
    for key, _symbol in READLAST_FUNCTIONS:
        records = []
        for slice_name in SLICE_ORDER:
            member_name, symbol, record = readlast_selected[(slice_name, key)]
            records.append({
                "slice": slice_name,
                "member": member_name,
                "symbol": symbol,
                "size": record["size"],
                "sha256": record["sha256"],
                "internal_calls": readlast_internal_calls[(slice_name, key)],
            })
        out.append(f"readlast_function_compare key={key} records={json.dumps(records, sort_keys=True)}")
    out.append("comparison=the two ARM64 slices share request bytes, state/data layouts, constants, local call multisets, and semantics; most read-last bodies are byte-identical, while receive/completion differ in code hash without a material field/call/control-flow difference")
    out.append("comparison=simulator x86_64 has different instructions, offsets, body sizes, and one merged duplicate PP cleanup call, but independently contains the same internal target sets, phase order, requests, buffers, PP calls/closure, multipart handling, concatenation, mean-centering constants, callback boundary, and result layout")
    out.append("layer_stored_bytes=UNKNOWN: the admitted host artifacts do not show flash writes or firmware storage reads; virtual-address names and firmware-exposed response bytes do not prove at-rest representation")
    out.append("layer_firmware_precallback=UNKNOWN: no ring firmware body is present; any transform/decrypt/materialization between persistent storage and CoreBluetooth characteristic value remains outside the admitted corpus")
    out.append("layer_hsl_collection_callback=DIRECT: characteristic Data is routed, concatenated, memcpy-copied, and bridged by exact pointer+length without a codec/crypto/payload transform before collectionTransferDidFinishWith")
    out.append("layer_readlast_diagnostic=DIRECT: separate API parses PPCommon collections, expands audio through the admitted PP decoder, concatenates multipart samples, and mean-centers uint16 output before its own result callback")
    out.append("layer_ppcommon_records=DIRECT PREDECESSOR: callback/read-last response bytes are parsed as the admitted envelope plus tags 80/81/82; this is host-consumed transfer representation, not proof of ring-at-rest bytes")
    out.append("layer_outer_transport=DIRECT PREDECESSOR: 13-byte Telesto request, 12-byte response, data-characteristic notifications, and HSL reassembly remain separate from PPCommon records and ring storage")
    out.append("excluded=no inference of a numeric sample rate, ring codec/storage codec, encryption, BLE security, key/secret lifetime, storage capacity, or collection-count limit")
    out.append("boundary=CoreBluetooth value dispatch/callback is exact external host coordinate; firmware construction and storage are not resolved by any current authoritative dependency identity")

    return "\n".join(out) + "\n"


def validate_carrier(raw: str) -> str:
    assert RAW_OUTPUT.is_file() and RAW_OUTPUT.read_text(encoding="utf-8") == raw
    assert NARRATIVE.is_file(), NARRATIVE
    narrative = NARRATIVE.read_text(encoding="utf-8")
    if NARRATIVE_HASH is not None:
        assert file_sha256(NARRATIVE) == NARRATIVE_HASH
    for needle in (
        "Stored bytes",
        "Firmware-side pre-callback transformation",
        "PPCommon collection records",
        "Outer transport framing",
        "device ARM64",
        "simulator ARM64",
        "simulator x86_64",
        "Unknown",
        "readLastAudioSamples",
        "CoreBluetooth",
        "numeric sample rate",
        "BLE security",
    ):
        assert needle in narrative, needle

    carriers = sorted(p.resolve() for p in (WORKSPACE / "evidence").glob("ring-storage-precallback-*") if p.is_dir())
    assert carriers == [CARRIER.resolve()], carriers
    files = {p.name for p in CARRIER.iterdir() if p.is_file()}
    required = {"analyze_ring_storage_precallback.py", "raw-output.txt", "RING-STORAGE-PRECALLBACK-EVIDENCE.md"}
    assert required <= files <= required | {"validation-output.txt"}, files
    assert not any(p.name == "__pycache__" or p.suffix in {".pyc", ".tmp", ".part"} for p in CARRIER.iterdir())

    progress = (WORKSPACE / "PROGRESS.md").read_text(encoding="utf-8")
    assert "evidence/ring-storage-precallback-03202f5/" in progress
    assert "firmware-side" in progress and "BLE security" in progress

    hsl_slices, _ = HSL.build_slices()
    pp_slices, _ = PP.build_slices()
    definitions, _ = build_combined_indexes(hsl_slices, pp_slices)
    false_rows = {
        symbol: {x: sorted(f"{r['archive']}:{r['member']}" for r in definitions[x].get(symbol, [])) for x in SLICE_ORDER}
        for symbol in FALSE_BOUNDARIES
    }
    assert all(all(members for members in rows.values()) for rows in false_rows.values())
    assert_combined_unresolved(definitions, GENUINE_BOUNDARY)
    lines = [
        "Ring storage / pre-callback boundary validation: PASS",
        f"analyzer sha256={file_sha256(Path(__file__))}",
        f"raw-output bytes={len(raw.encode())} lines={len(raw.splitlines())} sha256={sha256(raw.encode())}",
        f"narrative bytes={NARRATIVE.stat().st_size} lines={len(narrative.splitlines())} sha256={file_sha256(NARRATIVE)}",
        "identity=brief, canonical KLIBs, exact HSL/PPCommon publications/artifacts/manifests/archives/slices, and admitted predecessor carriers revalidated",
        "coverage=3 slices x (37 HSL + 8 PPCommon members); 35039 symbol records; every undefined name resolved against the combined 45-member slice",
        "candidate search=every member symbol table, printable byte strings, and text relocations searched with saved per-member coverage/results",
        "trace=10 callback boundary bodies + complete 14-function read-last C member + exact 12-function PP collection/audio closure, all disassembled across 3 slices",
        "relocations=complete llvm-objdump relocation output saved for 8 relevant HSL and 3 relevant PPCommon members per slice",
        "boundary=_objc_msgSend/value/CoreBluetooth accepted only after zero definitions in all 45 members of all slices",
        f"false-boundary regressions={json.dumps(false_rows, sort_keys=True)}",
        "layers=stored bytes, firmware pre-callback behavior, HSL callback copying, read-last diagnostic transform, PPCommon records, and outer transport separately classified",
        "comparison=device ARM64, simulator ARM64, and simulator x86_64 coverage/similarities/differences/uncertainty asserted",
        "carrier uniqueness=one ring-storage-precallback-* carrier; existing PROGRESS.md contains final increment and outstanding security/report work",
        "network access=none; new dependency acquisition=none",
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
        found = {
            x: sorted(f"{r['archive']}:{r['member']}" for r in definitions[x].get(args.check_unresolved, []))
            for x in SLICE_ORDER
        }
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
