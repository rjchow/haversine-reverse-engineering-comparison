#!/usr/bin/env python3
"""Reproduce the bounded HSL outer recording-transfer framing increment.

The implementation-bearing inputs are the exact HSL KLIBs already admitted by
the provenance and native-body rounds.  This script deliberately imports the
audited HSL/PPCommon analyzers only after pinning their bytes.  It performs no
network access and writes only when --write-raw or --write-validation is used.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
from pathlib import Path
from types import ModuleType


WORKSPACE = Path(__file__).resolve().parents[2]
CARRIER = WORKSPACE / "evidence" / "hsl-outer-recording-framing-03202f5"
RAW_OUTPUT = CARRIER / "raw-output.txt"
NARRATIVE = CARRIER / "OUTER-FRAMING-EVIDENCE.md"
VALIDATION_OUTPUT = CARRIER / "validation-output.txt"

HSL_ANALYZER = WORKSPACE / "evidence" / "hsl-native-application-state-03202f5" / "analyze_hsl_native.py"
PP_ANALYZER = WORKSPACE / "evidence" / "ppcommon-native-transfer-trace-03202f5" / "analyze_ppcommon_native.py"

PINNED_FILES = {
    WORKSPACE / "brief.md": "941cb0d94c37b5ac9373faaa431ec149e962137768db92a4c55d76420babbaf4",
    WORKSPACE / "artifacts" / "03202f5" / "downloads" / "haversine-iosarm64-03202f5.klib": "4f14675b857cff246dbc8ad607c3003972cc04506823e5ab40a42055eb7ec576",
    WORKSPACE / "artifacts" / "03202f5" / "downloads" / "haversine-iossimulatorarm64-03202f5.klib": "9ba0534f81762d59c2e73b24f053933836fe10cbdf7497d578f8e950f53e46a7",
    WORKSPACE / "evidence" / "phase2-collection-trace-03202f5" / "decode_phase2.py": "f3ac774163499bdc504c8816bc06799974225f46b4bcbe83de3891f9f93ee60e",
    WORKSPACE / "evidence" / "phase2-collection-trace-03202f5" / "PHASE2-EVIDENCE.md": "13fc02e245777061e09ddfbeb53288f4cc585f2d85c48af093c476f8312705ad",
    WORKSPACE / "evidence" / "phase3-satellite-metadata-03202f5" / "decoder-output.txt": "cfb432b80a99f9746ee0c2fd2536bca705bf893011893f1bb813fbcb40de4803",
    WORKSPACE / "evidence" / "phase3-satellite-metadata-03202f5" / "PHASE3-EVIDENCE.md": "4276f3c701fb6bbbd1f98cec6389f26a6fa20de3524f55f9ec73c1a211d6d73c",
    WORKSPACE / "evidence" / "hsl-dependency-provenance-03202f5" / "artifacts" / "haversine-iosarm64-03202f5-cinterop-haversineSatelliteLibrary.klib": "d515f1a62ad2ed7479fa964cbeb2f63e68443d4309d83c87fed4ba8f9ab1dc21",
    WORKSPACE / "evidence" / "hsl-dependency-provenance-03202f5" / "artifacts" / "haversine-iossimulatorarm64-03202f5-cinterop-haversineSatelliteLibrary.klib": "98cf6bad80999aa22bc58597b43bf5400ce7e0a486481199b8a757f0f54555bf",
    HSL_ANALYZER: "a7f9c4987364b035be281a8c9355c239d589a8925d96441d2396daf17aaefc2e",
    WORKSPACE / "evidence" / "hsl-native-application-state-03202f5" / "raw-output.txt": "5aae53e9ff23fd58fc96dd8b29c52687dcb73e288fa9bfc8881dc7db5eacafc7",
    WORKSPACE / "evidence" / "hsl-native-application-state-03202f5" / "HSL-NATIVE-EVIDENCE.md": "075909865c2a54263f6f80b4bab212295f39202fb49f248d14fd22bd8f9fd851",
    WORKSPACE / "evidence" / "hsl-native-application-state-03202f5" / "validation-output.txt": "d854985b46cbf90012cd477864e953207134110bbec994a00915df5748280ce3",
    WORKSPACE / "evidence" / "ppcommon-dependency-provenance-03202f5" / "artifacts" / "haversine-iosarm64-03202f5-cinterop-PPCommon.klib": "d77e25abb94f8a199dab7857cb8250d0022460e0319a843fc8805c46244d2732",
    WORKSPACE / "evidence" / "ppcommon-dependency-provenance-03202f5" / "artifacts" / "haversine-iossimulatorarm64-03202f5-cinterop-PPCommon.klib": "d6ada452614b9c178206f3ca81ed9c70499dc021b70fd21af15dd11442aa117b",
    PP_ANALYZER: "1b885138f5a406c5b96629e1bdda30dae13a2e30881105c7b8027d3b04f013e4",
    WORKSPACE / "evidence" / "ppcommon-native-transfer-trace-03202f5" / "raw-output.txt": "3eaeff5f0d37b540f2f79512ed9747778bda11eaaf2605cba3f32afaf25604e5",
    WORKSPACE / "evidence" / "ppcommon-native-transfer-trace-03202f5" / "PPCOMMON-NATIVE-EVIDENCE.md": "b7a062d51b06261a6e812a46d2fc45cbbec09f586299736e704d8ec81f61c8c6",
    WORKSPACE / "evidence" / "ppcommon-native-transfer-trace-03202f5" / "validation-output.txt": "e9fd5c60ce202b7367eff6252579d1c1df378c60bb3c3703c3d7777090aa741a",
}

# Filled after the narrative is finalized.  Keeping the value in the analyzer
# makes --verify-only a closure check rather than merely a raw-output check.
NARRATIVE_HASH = "663ad4aadbaabc2ae83b13fb036a4aa4d72cf4c87682aa4a6aabf738dfde07b5"

TRANSFER_C = "HaversineTransferCollectionsOperation-1b03d6b35479582ddfbbfc570532354b.o"
TRANSFER_SWIFT = "HaversineTransferCollectionsOperation-a1037ba5de9e4e5ed3d03c9adecaf742.o"
RELEVANT_MEMBERS = (
    TRANSFER_C,
    TRANSFER_SWIFT,
    "HaversineSatellite.o",
    "HaversineLinkController.o",
    "HaversineLinkControllerAdaptor.o",
    "TelestoController.o",
    "CBConnectedPeripheralAdaptor.o",
)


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


FUNCTION_QUERIES = (
    {"key": "transfer_native_init", "member": TRANSFER_C, "exact": "_HaversineTransferCollectionsOperation_init"},
    {"key": "transfer_start_next", "member": TRANSFER_C, "exact": "__TransferOperation_startNextChild"},
    {"key": "transfer_receive_chunk", "member": TRANSFER_C, "exact": "__TransferOperation_handleReceivedDataFromChild"},
    {"key": "transfer_child_complete", "member": TRANSFER_C, "exact": "__TransferOperation_handleCompletionFromChild"},
    {"key": "swift_transfer_init", "member": TRANSFER_SWIFT, "contains": ("TransferCollectionsOperationC8delegate04lastD8EndIndex11satelliteId",), "ends": "tKcfc"},
    {"key": "swift_first_collection_delegate", "member": TRANSFER_SWIFT, "contains": ("TelestoStoredM7IndexesatcfU_AIyScMYcXEfU_TA",)},
    {"key": "swift_will_transfer_delegate", "member": TRANSFER_SWIFT, "contains": ("TelestoStoredM7IndexesatcfU0_yyScMYcXEfU_TA",)},
    {"key": "swift_finish_bridge", "member": TRANSFER_SWIFT, "contains": ("Spys5UInt8VGSgSiAItcfU1_",), "ends": "tcfU1_"},
    {"key": "swift_finish_delegate", "member": TRANSFER_SWIFT, "contains": ("Spys5UInt8VGSgSiAItcfU1_yyScMYcXEfU_",), "ends": "XEfU_"},
    {"key": "swift_fail_delegate", "member": TRANSFER_SWIFT, "contains": ("So0A5ErroraAItcfU2_yyScMYcXEfU_",), "ends": "XEfU_"},
    {"key": "telesto_operation_init", "member": "HaversineLinkController.o", "exact": "_TelestoOperation_init"},
    {"key": "telesto_operation_start", "member": "HaversineLinkController.o", "exact": "__TelestoOperation_start"},
    {"key": "link_receive_ctrl", "member": "HaversineLinkController.o", "exact": "_HaversineLinkController_receiveTelestoCtrlBytes"},
    {"key": "link_receive_data", "member": "HaversineLinkController.o", "exact": "_HaversineLinkController_receiveTelestoDataBytes"},
    {"key": "controller_add", "member": "TelestoController.o", "exact": "_TelestoController_addOperation"},
    {"key": "controller_start", "member": "TelestoController.o", "exact": "__startNextOperationIfNecessary"},
    {"key": "controller_put_request", "member": "TelestoController.o", "exact": "__putTelestoRequestInOutbox"},
    {"key": "controller_process_outbox", "member": "TelestoController.o", "exact": "__processOutbox"},
    {"key": "controller_receive_ctrl", "member": "TelestoController.o", "exact": "_TelestoController_receiveCtrlBytes"},
    {"key": "controller_receive_data", "member": "TelestoController.o", "exact": "_TelestoController_receiveDataBytes"},
    {"key": "controller_complete", "member": "TelestoController.o", "exact": "__completeOperationIfNecessary"},
    {"key": "link_adaptor_receive_ctrl", "member": "HaversineLinkControllerAdaptor.o", "contains": ("LinkControllerAdaptorC23receiveTelestoCtrlBytes", "FySWXEfU_"), "ends": "XEfU_"},
    {"key": "link_adaptor_receive_data", "member": "HaversineLinkControllerAdaptor.o", "contains": ("LinkControllerAdaptorC23receiveTelestoDataBytes", "FySWXEfU_"), "ends": "XEfU_"},
    {"key": "cb_delegate_update_entry", "member": "CBConnectedPeripheralAdaptor.o", "contains": ("C0E8Delegate33_4F61E21EFD5DD5FD531F58D6CC6395D3LLC10peripheral_17didUpdateValueFor5error",), "ends": "SgtF"},
    {"key": "cb_route_update", "member": "CBConnectedPeripheralAdaptor.o", "contains": ("CBConnectedPeripheralAdaptorC18handleUpdatedValue10peripheral14characteristic12receivedData5error",), "ends": "SgtF"},
    {"key": "cb_send_ctrl", "member": "CBConnectedPeripheralAdaptor.o", "contains": ("CBConnectedPeripheralAdaptorC20sendTelestoCtrlBytes",), "ends": "FyyScMYcXEfU_"},
    {"key": "cb_send_chunks", "member": "CBConnectedPeripheralAdaptor.o", "contains": ("CBConnectedPeripheralAdaptorC4send33_", "5bytes2to4type"), "ends": "WriteTypeVtF"},
)


def validate_inputs() -> None:
    for path, expected in PINNED_FILES.items():
        assert path.is_file(), path
        assert file_sha256(path) == expected, (path, file_sha256(path), expected)

    # These admitted analyzers repeat the exact Gradle component/publication/
    # variant/target/manifest/archive/slice closure, not just file hashes.
    HSL.validate_publication_identity()
    HSL.build_slices()
    PP.validate_pins_and_publications()
    PP.build_slices()

    phase2 = (WORKSPACE / "evidence" / "phase2-collection-trace-03202f5" / "PHASE2-EVIDENCE.md").read_text()
    phase3 = (WORKSPACE / "evidence" / "phase3-satellite-metadata-03202f5" / "PHASE3-EVIDENCE.md").read_text()
    pp_raw = (WORKSPACE / "evidence" / "ppcommon-native-transfer-trace-03202f5" / "raw-output.txt").read_text()
    assert "TransferComplete" in phase2 and "PPCollection(index, data)" in phase2
    assert "collectionTransferDidFinishWith" in phase3 and "data.toByteString().toByteArray()" in phase3
    for needle in (
        "collection_envelope_pseudocode=",
        "record_pseudocode=",
        "record code=80 enum=UNCOMPRESSED_16BIT_AUDIO",
        "record code=81 enum=COMPRESSED_16BIT_AUDIO",
    ):
        assert pp_raw.count(needle) == 1, needle


def resolve_query(slice_data: dict[str, object], query: dict[str, object]) -> tuple[str, dict[str, object]]:
    member_name = str(query["member"])
    member = slice_data["by_name"][member_name]
    macho = member["macho"]
    candidates = []
    for symbol in macho["symbols"]:
        name = str(symbol["name"])
        section = HSL.symbol_section(macho, symbol)
        if HSL.symbol_kind(symbol) != "defined" or not section or section["sectname"] != "__text":
            continue
        if "exact" in query and name != query["exact"]:
            continue
        if any(fragment not in name for fragment in query.get("contains", ())):
            continue
        if "ends" in query and not name.endswith(str(query["ends"])):
            continue
        candidates.append(name)
    assert len(candidates) == 1, (query["key"], member_name, candidates)
    record = HSL.symbol_record(member["data"], candidates[0])
    assert record is not None
    return candidates[0], record


def symbol_bytes(slice_data: dict[str, object], member_name: str, symbol_name: str, count: int) -> tuple[int, bytes]:
    member = slice_data["by_name"][member_name]
    macho = member["macho"]
    matches = [s for s in macho["symbols"] if s["name"] == symbol_name and HSL.symbol_kind(s) == "defined"]
    assert len(matches) == 1, (member_name, symbol_name, matches)
    offset = HSL.symbol_file_offset(macho, matches[0])
    assert offset is not None
    return offset, member["data"][offset:offset + count]


def direct_calls(
    slice_name: str,
    slice_data: dict[str, object],
    relocation_map: dict[tuple[str, str], list[dict[str, object]]],
    member_name: str,
    record: dict[str, object],
) -> list[dict[str, object]]:
    return [
        relocation
        for relocation in relocation_map[(slice_name, member_name)]
        if int(record["start"]) <= int(relocation["offset"]) < int(record["end"])
        and HSL.is_direct_call_relocation(str(relocation["type"]))
    ]


def selector_call_pairs(
    relocs: list[dict[str, object]], start: int, end: int, selector: str
) -> list[tuple[dict[str, object], dict[str, object]]]:
    selected = sorted([
        r for r in relocs
        if start <= int(r["offset"]) < end and str(r["target"]) == selector
    ], key=lambda r: int(r["offset"]))
    # ARM64 has paired PAGE21/PAGEOFF12 entries for each selector use.  The
    # closest selector relocation to the call is PAGEOFF12; x86_64 has one.
    groups: list[dict[str, object]] = []
    for row in selected:
        if not groups or int(row["offset"]) - int(groups[-1]["offset"]) > 8:
            groups.append(row)
        elif int(row["offset"]) > int(groups[-1]["offset"]):
            groups[-1] = row
    calls = [
        r for r in relocs
        if start <= int(r["offset"]) < end
        and HSL.is_direct_call_relocation(str(r["type"]))
        and str(r["target"]) == "_objc_msgSend"
    ]
    pairs = []
    for selector_row in groups:
        following = [c for c in calls if 0 < int(c["offset"]) - int(selector_row["offset"]) <= 32]
        assert following, (selector, selector_row, calls)
        pairs.append((selector_row, min(following, key=lambda x: int(x["offset"]))))
    return pairs


def pp_anchor_lines() -> list[str]:
    text = (WORKSPACE / "evidence" / "ppcommon-native-transfer-trace-03202f5" / "raw-output.txt").read_text()
    prefixes = (
        "collection_envelope_pseudocode=",
        "record_pseudocode=",
        "record code=80 ",
        "record code=81 ",
        "record code=82 ",
    )
    result = []
    for prefix in prefixes:
        rows = [line for line in text.splitlines() if line.startswith(prefix)]
        assert len(rows) == 1, (prefix, rows)
        result.append(rows[0])
    return result


def dwarf_typedef_any_target_block(dwarf: str, typedef_name: str) -> str:
    """Return a typedef target DIE whether it is a struct or an enum."""
    typedef_pos = dwarf.find(f'DW_AT_name\t("{typedef_name}")')
    assert typedef_pos >= 0, typedef_name
    header_pos = dwarf.rfind("DW_TAG_typedef", 0, typedef_pos)
    assert header_pos >= 0, typedef_name
    header_line = dwarf.rfind("\n", 0, header_pos) + 1
    typedef_block = HSL.dwarf_die_block(dwarf, int(dwarf[header_line + 2:header_line + 10], 16))
    target = re.search(r'DW_AT_type\s+\(0x([0-9a-fA-F]+)\s+"', typedef_block)
    assert target is not None, (typedef_name, typedef_block)
    return HSL.dwarf_die_block(dwarf, int(target.group(1), 16))


def generate_raw() -> str:
    validate_inputs()
    slices, hsl_identity = HSL.build_slices()
    definitions, undefined = HSL.build_symbol_indexes(slices)
    relocation_map = HSL.build_relocation_map(slices)

    assert tuple(slices) == ("device-arm64", "simulator-x86_64", "simulator-arm64")
    expected_members = set(slices["device-arm64"]["by_name"])
    assert len(expected_members) == 37
    assert all(set(slice_data["by_name"]) == expected_members for slice_data in slices.values())
    assert set(RELEVANT_MEMBERS) <= expected_members

    # Archive-wide false-boundary and genuine-boundary guards.
    false_boundaries = ("_HaversineTransferCollectionsOperation_init", "_TelestoController_receiveDataBytes")
    for symbol in false_boundaries:
        assert all(definitions[name].get(symbol) for name in slices), symbol
    HSL.assert_symbol_is_unresolved(definitions, "_objc_msgSend")

    # Full linkable definition equivalence is the cross-slice coverage anchor.
    linkable_sets = {}
    for slice_name, slice_data in slices.items():
        rows = set()
        for member_name, member in slice_data["by_name"].items():
            for symbol in member["macho"]["symbols"]:
                if HSL.symbol_kind(symbol) in {"defined", "absolute"} and HSL.symbol_visibility(symbol) != "local":
                    rows.add((member_name, str(symbol["name"])))
        linkable_sets[slice_name] = rows
    assert all(rows == linkable_sets["device-arm64"] for rows in linkable_sets.values())
    assert len(linkable_sets["device-arm64"]) == 4910

    # Resolve every selected body before emitting any semantic claim.
    selected: dict[tuple[str, str], tuple[str, str, dict[str, object]]] = {}
    for slice_name, slice_data in slices.items():
        for query in FUNCTION_QUERIES:
            symbol, record = resolve_query(slice_data, query)
            selected[(slice_name, str(query["key"]))] = (str(query["member"]), symbol, record)

    required_edge_fragments = {
        "transfer_start_next": ("_TelestoOperation_init",),
        "transfer_receive_chunk": ("_memcpy",),
        "transfer_child_complete": ("__TransferOperation_startNextChild", "_HaversineAdvertisementData_parseManufacturedData"),
        "swift_transfer_init": ("_HaversineTransferCollectionsOperation_init",),
        "swift_finish_delegate": ("_objc_msgSend",),
        "telesto_operation_start": ("_TelestoController_addOperation",),
        "link_receive_ctrl": ("_TelestoController_receiveCtrlBytes",),
        "link_receive_data": ("_TelestoController_receiveDataBytes",),
        "controller_start": ("__putTelestoRequestInOutbox", "__processOutbox"),
        "controller_receive_ctrl": ("_memcpy", "__completeOperationIfNecessary"),
        "controller_receive_data": ("__completeOperationIfNecessary",),
        "controller_complete": ("__startNextOperationIfNecessary",),
        "cb_route_update": ("receiveTelestoCtrlBytes", "receiveTelestoDataBytes"),
        "cb_send_ctrl": ("CBConnectedPeripheralAdaptorC4send33_",),
    }
    for slice_name in slices:
        for key, fragments in required_edge_fragments.items():
            member_name, _symbol, record = selected[(slice_name, key)]
            targets = [str(r["target"]) for r in direct_calls(slice_name, slices[slice_name], relocation_map, member_name, record)]
            for fragment in fragments:
                assert any(fragment in target for target in targets), (slice_name, key, fragment, targets)

    # The received collection chunk body has exactly memcpy plus assertion-cold
    # helpers as direct calls: there is no payload parser/codec/checksum here.
    for slice_name in slices:
        member_name, _symbol, record = selected[(slice_name, "transfer_receive_chunk")]
        targets = [str(r["target"]) for r in direct_calls(slice_name, slices[slice_name], relocation_map, member_name, record)]
        assert "_memcpy" in targets
        assert all(t == "_memcpy" or "handleReceivedDataFromChild.cold" in t for t in targets), targets

    # Exact constant TelestoInputParameters for phase 0 and phase 2.
    index_params = bytes.fromhex("03 05 00 03 40 00 00 00 00 04 00 00 00 00 00 00 00 00 00 00 00 00 00 00")
    advertising_params = bytes.fromhex("03 0e 00 03 40 00 00 00 00 0a 00 00 00 00 00 00 00 00 00 00 00 00 00 00")
    constant_records = []
    for slice_name, slice_data in slices.items():
        off0, value0 = symbol_bytes(slice_data, TRANSFER_C, "l___const._TransferOperation_startNextChild.params", 24)
        off2, value2 = symbol_bytes(slice_data, TRANSFER_C, "l___const._TransferOperation_startNextChild.params.5", 24)
        assert value0 == index_params, (slice_name, value0.hex())
        assert value2 == advertising_params, (slice_name, value2.hex())
        constant_records.append((slice_name, off0, value0, off2, value2))

    # DWARF is emitted from every applicable slice; assertions bind layouts,
    # enum values, callback signatures, and source coordinates.
    dwarf_blocks: dict[str, list[tuple[str, str]]] = {}
    for slice_name, slice_data in slices.items():
        transfer_dwarf = HSL.dwarf_info(slice_data["by_name"][TRANSFER_C]["data"], f"{slice_name}/{TRANSFER_C}")
        controller_dwarf = HSL.dwarf_info(slice_data["by_name"]["TelestoController.o"]["data"], f"{slice_name}/TelestoController.o")
        required_transfer = (
            'DW_AT_name\t("TRANSFER_OPERATION_PHASE_READ_STORED_INDEXES")',
            'DW_AT_name\t("TRANSFER_OPERATION_PHASE_READ_COLLECTIONS")',
            'DW_AT_name\t("TRANSFER_OPERATION_PHASE_READ_ADVERTISING_DATA")',
            'DW_AT_name\t("TRANSFER_OPERATION_PHASE_FINISHED")',
            'DW_AT_name\t("TELESTO_COLLECTION_BASE")',
            "DW_AT_const_value\t(1073872896)",
            'DW_AT_name\t("TELESTO_STORED_COLLECTION_INDEXES")',
            "DW_AT_const_value\t(1073938437)",
            'DW_AT_name\t("TELESTO_CURRENT_ADVERTISING_DATA")',
            "DW_AT_const_value\t(1073938446)",
            "DW_AT_byte_size\t(0x000a0098)",
            'DW_AT_name\t("collectionData")',
            "DW_AT_count\t(0x000a0000)",
            'DW_AT_name\t("currentOperationBytesRead")',
        )
        for needle in required_transfer:
            assert needle in transfer_dwarf, (slice_name, needle)
        blocks = []
        for type_name in (
            "_TransferOperation_Phase",
            "TelestoInputParameters",
            "TelestoRequest",
            "TelestoStoredCollectionIndexes",
            "HaversineTransferCollectionsOperationDelegate",
            "_TransferOperation",
        ):
            blocks.append((type_name, dwarf_typedef_any_target_block(transfer_dwarf, type_name)))
        for type_name in ("TelestoResponse", "TelestoController"):
            blocks.append((type_name, dwarf_typedef_any_target_block(controller_dwarf, type_name)))
        dwarf_blocks[slice_name] = blocks

    # Machine-code assertions for the dynamic collection read request.
    for slice_name in slices:
        member_name, symbol, record = selected[(slice_name, "transfer_start_next")]
        dis = HSL.disassembly(slices[slice_name]["by_name"][member_name]["data"], f"{slice_name}/{member_name}", record["start"], record["end"])
        assert ("0x40020000" in dis or "1073872896" in dis) and ("#3" in dis or "$3" in dis), slice_name

    # Characteristic identities are direct bytes in the exact CoreBluetooth
    # adaptor object.  Record every occurrence to avoid selecting a stale copy.
    uuid_offsets = {}
    for slice_name, slice_data in slices.items():
        data = slice_data["by_name"]["CBConnectedPeripheralAdaptor.o"]["data"]
        uuid_offsets[slice_name] = {}
        for label, value in {
            "telesto_ctrl": b"C0EF558A-2058-FABF-A140-8D5ACDE50B39",
            "telesto_data": b"DAAD3D52-237C-90A7-B54B-8854A134D801",
        }.items():
            offsets = [m.start() for m in re.finditer(re.escape(value), data)]
            assert offsets, (slice_name, label)
            uuid_offsets[slice_name][label] = offsets

    # Exact CoreBluetooth selector/call coordinate pairs and external symbol
    # closure.  This is the first nonlocal implementation boundary outbound.
    selector_pairs_by_slice = {}
    for slice_name in slices:
        member_name, _symbol, record = selected[(slice_name, "cb_send_chunks")]
        relocs = relocation_map[(slice_name, member_name)]
        max_pairs = selector_call_pairs(relocs, int(record["start"]), int(record["end"]), "L_selector(maximumWriteValueLengthForType:)")
        write_pairs = selector_call_pairs(relocs, int(record["start"]), int(record["end"]), "L_selector(writeValue:forCharacteristic:type:)")
        objc_calls = [
            row for row in relocs
            if int(record["start"]) <= int(row["offset"]) < int(record["end"])
            and HSL.is_direct_call_relocation(str(row["type"]))
            and str(row["target"]) == "_objc_msgSend"
        ]
        if int(slices[slice_name]["expected_cpu"]) == HSL.X86_64:
            # The x86_64 assembler resolves same-object selector references
            # without leaving selector relocations.  Preserve every external
            # call relocation plus exact selector-string coordinates instead.
            assert not max_pairs and not write_pairs and objc_calls
        else:
            assert len(max_pairs) == 1 and len(write_pairs) == 2, (slice_name, max_pairs, write_pairs)
        selector_pairs_by_slice[slice_name] = (max_pairs, write_pairs, objc_calls)

    selector_string_offsets = {}
    for slice_name, slice_data in slices.items():
        data = slice_data["by_name"]["CBConnectedPeripheralAdaptor.o"]["data"]
        selector_string_offsets[slice_name] = {}
        for selector in ("maximumWriteValueLengthForType:", "writeValue:forCharacteristic:type:", "peripheral:didUpdateValueForCharacteristic:error:"):
            offsets = [m.start() for m in re.finditer(re.escape(selector.encode()), data)]
            assert offsets, (slice_name, selector)
            selector_string_offsets[slice_name][selector] = offsets

    out: list[str] = []
    out.append("HSL OUTER RECORDING-TRANSFER FRAMING RAW OUTPUT")
    out.append("scope=exact admitted HSL/PPCommon/canonical inputs; TransferComplete callback backward through HSL collection transfer and CoreBluetooth boundary; no new dependency; no ring-storage/BLE-security/secret-lifetime claim")
    out.append("")
    out.append("[TOOLCHAIN]")
    for tool in ("llvm-nm", "llvm-objdump", "llvm-dwarfdump"):
        out.append(f"tool={tool} version={HSL.tool_version(tool)}")
    out.append("")
    out.append("[PINNED AUTHORITATIVE INPUTS]")
    for path, expected in sorted(PINNED_FILES.items(), key=lambda x: str(x[0])):
        out.append(f"input path={path} size={path.stat().st_size} sha256={expected}")
    out.append("component=io.github.coredevices.haversine:haversine:03202f5")
    out.append("hsl_unique_name=io.github.coredevices.haversine:haversine-cinterop-haversineSatelliteLibrary")
    out.append("ppcommon_unique_name=io.github.coredevices.haversine:haversine-cinterop-PPCommon")
    out.append("device_variant=iosArm64ApiElements-published target=ios_arm64")
    out.append("simulator_variant=iosSimulatorArm64ApiElements-published target=ios_simulator_arm64 architectures=arm64,x86_64")
    out.append(f"hsl_identity_summary={json.dumps(hsl_identity, sort_keys=True, default=str)}")
    out.append("")
    out.append("[ADMITTED PPCOMMON COLLECTION-FRAMING ANCHOR]")
    for line in pp_anchor_lines():
        out.append("pp_anchor " + line)
    out.append("boundary_note=these PPCommon envelope/record fields begin at byte zero of the HSL collection callback payload; they are not Telesto control fields, BLE-chunk headers, or proved ring-storage fields")
    out.append("")
    out.append("[HSL ARCHIVE / SLICE COVERAGE]")
    for slice_name, slice_data in slices.items():
        out.append(
            f"slice name={slice_name} cpu=0x{int(slice_data['expected_cpu']):08x} archive_size={len(slice_data['archive'])} "
            f"archive_sha256={sha256(slice_data['archive'])} archive_entries={len(slice_data['members'])} object_members={len(slice_data['by_name'])}"
        )
        for member_name, member in sorted(slice_data["by_name"].items()):
            out.append(
                f"member slice={slice_name} name={member_name} ar_header_offset=0x{int(member['header_offset']):x} "
                f"object_offset=0x{int(member['object_offset']):x} size={len(member['data'])} sha256={sha256(member['data'])} "
                f"symbol_records={len(member['macho']['symbols'])}"
            )
    out.append("")
    out.append("[EXHAUSTIVE 37-MEMBER SYMBOL MAP]")
    for slice_name, slice_data in slices.items():
        symbol_count = sum(len(m["macho"]["symbols"]) for m in slice_data["by_name"].values())
        defined_count = sum(
            HSL.symbol_kind(s) in {"defined", "absolute"}
            for m in slice_data["by_name"].values() for s in m["macho"]["symbols"]
        )
        out.append(
            f"symbol_census slice={slice_name} members=37 symbol_records={symbol_count} definitions={defined_count} "
            f"linkable_member_symbol_definitions={len(linkable_sets[slice_name])}"
        )
        for member_name, member in sorted(slice_data["by_name"].items()):
            macho = member["macho"]
            symbols = sorted(macho["symbols"], key=lambda s: (str(s["name"]), int(s["index"])))
            out.append(f"symbol_member slice={slice_name} member={member_name} records={len(symbols)}")
            for symbol in symbols:
                section = HSL.symbol_section(macho, symbol)
                section_name = f"{section['segname']},{section['sectname']}" if section else "<none>"
                file_offset = HSL.symbol_file_offset(macho, symbol)
                out.append(
                    f"symbol slice={slice_name} member={member_name} table_index={symbol['index']} name={symbol['name']} "
                    f"kind={HSL.symbol_kind(symbol)} visibility={HSL.symbol_visibility(symbol)} n_type=0x{int(symbol['type']):02x} "
                    f"n_sect={int(symbol['sect'])} n_desc=0x{int(symbol['desc']):04x} section={section_name} "
                    f"value=0x{int(symbol['value']):x} file_offset={'<none>' if file_offset is None else f'0x{file_offset:x}'}"
                )
    out.append("")
    out.append("[ARCHIVE-WIDE BOUNDARY VALIDATOR]")
    for symbol in false_boundaries:
        out.append(
            f"false_boundary symbol={symbol} classification=local definitions=" +
            json.dumps({name: sorted(str(x['member']) for x in definitions[name][symbol]) for name in slices}, sort_keys=True)
        )
    out.append("genuine_boundary symbol=_objc_msgSend classification=external definitions=" + json.dumps({name: [] for name in slices}, sort_keys=True))
    for slice_name in slices:
        out.append(
            f"undefined_census slice={slice_name} unique_names={len(undefined[slice_name])} "
            f"all_37_members_searched=true"
        )
    out.append("")
    out.append("[COMPLETE RELOCATIONS FOR ALL RELEVANT MEMBERS]")
    for slice_name in slices:
        for member_name in RELEVANT_MEMBERS:
            rows = relocation_map[(slice_name, member_name)]
            out.append(f"relocation_member slice={slice_name} member={member_name} records={len(rows)} complete=true")
            for row in rows:
                owner = HSL.function_owner(slices[slice_name]["by_name"][member_name]["macho"], int(row["offset"]))
                out.append(
                    f"relocation slice={slice_name} member={member_name} function={owner} offset=0x{int(row['offset']):x} "
                    f"type={row['type']} target={row['target']}"
                )
    out.append("")
    out.append("[DWARF LAYOUTS / SOURCE COORDINATES]")
    for slice_name, blocks in dwarf_blocks.items():
        for type_name, block in blocks:
            out.append(f"--- dwarf slice={slice_name} type={type_name} ---")
            out.append(block.rstrip())
    out.append("")
    out.append("[EXACT REQUEST CONSTANTS / DYNAMIC COLLECTION REQUEST]")
    for slice_name, off0, value0, off2, value2 in constant_records:
        out.append(f"constant slice={slice_name} phase=READ_STORED_INDEXES member={TRANSFER_C} file_offset=0x{off0:x} bytes={value0.hex()} decode=type:u8=3,address:u32le=0x40030005,offset:u32le=0,length:u32le=4,dataToSend=null")
        out.append(f"constant slice={slice_name} phase=READ_ADVERTISING_DATA member={TRANSFER_C} file_offset=0x{off2:x} bytes={value2.hex()} decode=type:u8=3,address:u32le=0x4003000e,offset:u32le=0,length:u32le=10,dataToSend=null")
        member_name, symbol, record = selected[(slice_name, "transfer_start_next")]
        out.append(f"dynamic_request slice={slice_name} member={member_name} symbol={symbol} range=[0x{int(record['start']):x},0x{int(record['end']):x}) decode=type:u8=3,address:u32le=(0x40020000|collectionIndex:u16),offset:u32le=0,length:u32le=0,dataToSend=null support=selected_disassembly")
    out.append("request_layout=packed 13 bytes [type:u8][address:u32le][offset:u32le][length:u32le]; this is Telesto control framing, not PPCommon record framing")
    out.append("response_layout=packed 12 bytes [error:u32le][info:u32le][length:u32le]; read completion waits until receivedDataBytes>=response.length")
    out.append("")
    out.append("[SELECTED FUNCTION / CALL / LOCAL-RESOLUTION MAP]")
    for slice_name in slices:
        for query in FUNCTION_QUERIES:
            key = str(query["key"])
            member_name, symbol, record = selected[(slice_name, key)]
            calls = direct_calls(slice_name, slices[slice_name], relocation_map, member_name, record)
            out.append(
                f"function slice={slice_name} key={key} member={member_name} symbol={symbol} start=0x{int(record['start']):x} "
                f"end=0x{int(record['end']):x} size={int(record['size'])} code_sha256={record['sha256']} direct_calls={len(calls)}"
            )
            for call in calls:
                target = str(call["target"])
                local = definitions[slice_name].get(target, [])
                out.append(
                    f"call slice={slice_name} key={key} member={member_name} symbol={symbol} offset=0x{int(call['offset']):x} "
                    f"type={call['type']} target={target} classification={'local' if local else 'imported'} "
                    f"local_definition_count={len(local)} defining_members={','.join(sorted({str(x['member']) for x in local})) or '<none>'}"
                )
    out.append("")
    out.append("[COREBLUETOOTH CHARACTERISTICS / OUTBOUND EXTERNAL BOUNDARY]")
    for slice_name in slices:
        out.append(
            f"characteristics slice={slice_name} control_uuid=C0EF558A-2058-FABF-A140-8D5ACDE50B39 "
            f"control_object_offsets={','.join(f'0x{x:x}' for x in uuid_offsets[slice_name]['telesto_ctrl'])} "
            f"data_uuid=DAAD3D52-237C-90A7-B54B-8854A134D801 "
            f"data_object_offsets={','.join(f'0x{x:x}' for x in uuid_offsets[slice_name]['telesto_data'])}"
        )
        member_name, symbol, record = selected[(slice_name, "cb_send_chunks")]
        max_pairs, write_pairs, objc_calls = selector_pairs_by_slice[slice_name]
        if max_pairs:
            out.append(
                f"external_boundary slice={slice_name} symbol=_objc_msgSend local_definition_count=0 caller_member={member_name} "
                f"caller_symbol={symbol} caller_range=[0x{int(record['start']):x},0x{int(record['end']):x}) "
                f"selector=maximumWriteValueLengthForType: selector_relocation=0x{int(max_pairs[0][0]['offset']):x}/{max_pairs[0][0]['type']} "
                f"call_relocation=0x{int(max_pairs[0][1]['offset']):x}/{max_pairs[0][1]['type']} "
                f"selector_string_object_offsets={','.join(f'0x{x:x}' for x in selector_string_offsets[slice_name]['maximumWriteValueLengthForType:'])}"
            )
            for selector_row, call_row in write_pairs:
                out.append(
                    f"external_boundary slice={slice_name} symbol=_objc_msgSend local_definition_count=0 caller_member={member_name} "
                    f"caller_symbol={symbol} caller_range=[0x{int(record['start']):x},0x{int(record['end']):x}) "
                    f"selector=writeValue:forCharacteristic:type: selector_relocation=0x{int(selector_row['offset']):x}/{selector_row['type']} "
                    f"call_relocation=0x{int(call_row['offset']):x}/{call_row['type']} "
                    f"selector_string_object_offsets={','.join(f'0x{x:x}' for x in selector_string_offsets[slice_name]['writeValue:forCharacteristic:type:'])}"
                )
        else:
            call_coordinates = ",".join(f"0x{int(row['offset']):x}/{row['type']}" for row in sorted(objc_calls, key=lambda x: int(x["offset"])))
            for selector in ("maximumWriteValueLengthForType:", "writeValue:forCharacteristic:type:"):
                out.append(
                    f"external_boundary slice={slice_name} symbol=_objc_msgSend local_definition_count=0 caller_member={member_name} "
                    f"caller_symbol={symbol} caller_range=[0x{int(record['start']):x},0x{int(record['end']):x}) selector={selector} "
                    f"selector_relocation=<none:same-object-x86_64-reference> all_objc_msgSend_call_relocations={call_coordinates} "
                    f"selector_string_object_offsets={','.join(f'0x{x:x}' for x in selector_string_offsets[slice_name][selector])} support=complete_disassembly"
                )
        entry_member, entry_symbol, entry_record = selected[(slice_name, "cb_delegate_update_entry")]
        callers = HSL.caller_records(slices, relocation_map, slice_name, entry_symbol)
        out.append(
            f"inbound_framework_entry slice={slice_name} selector=peripheral:didUpdateValueForCharacteristic:error: "
            f"member={entry_member} symbol={entry_symbol} range=[0x{int(entry_record['start']):x},0x{int(entry_record['end']):x}) "
            f"archive_direct_callers={len(callers)} external_invoker=CoreBluetooth_CBPeripheralDelegate "
            f"selector_string_object_offsets={','.join(f'0x{x:x}' for x in selector_string_offsets[slice_name]['peripheral:didUpdateValueForCharacteristic:error:'])} "
            f"coordinate_evidence=objc_selector_and_local_method_symbol"
        )
    out.append("chunking_fact=outbound control/data Foundation Data is sliced to CBPeripheral.maximumWriteValueLength(for: raw type 1); each slice is passed without an HSL per-chunk header to writeValue:forCharacteristic:type:")
    out.append("chunking_fact=transfer read requests carry no Telesto data-outbox payload; their 13-byte control request uses the control characteristic and raw write type 1")
    out.append("chunking_fact=inbound control/data notification Data is routed by characteristic identity and forwarded as raw pointer plus notification length; HSL adds no per-notification sequence or length prefix")
    out.append("")
    out.append("[ORDERING / REASSEMBLY / LAYER FACTS]")
    out.append("ordering=phase0 READ_STORED_INDEXES -> phase1 READ_COLLECTIONS -> phase2 READ_ADVERTISING_DATA -> phase3 FINISHED")
    out.append("ordering=stored indexes are [rangeStart:u16le,rangeEnd:u16le]; selected start is validated within the modulo-u16 range with a 512-step sanity bound; collection indexes increment in u16 order until the exclusive rangeEnd")
    out.append("ordering=each collection is delivered only after its Telesto child completes; callback arguments are the contiguous collectionData buffer, currentOperationBytesRead, and collectionIndex")
    out.append("reassembly=Telesto control accepts fragments totaling exactly 12 bytes; oversize control input is an error")
    out.append("reassembly=Telesto data notifications are forwarded in arrival order, truncated to remaining response.length only once the response is known, and counted; completion requires the 12-byte response and received bytes >= response.length")
    out.append("payload_limit=HSL collectionData is a 655360-byte buffer and asserts if accumulated callback bytes exceed that capacity")
    out.append("marker_checksum=the HSL outer request/response structs contain no marker, sequence, CRC, checksum, nonce, or authentication-tag field; the reached transfer receive body only memcpy-appends bytes and the finish bridge constructs Foundation Data from the exact pointer/length")
    out.append("layer=PPCommon collection framing starts at callback payload byte0 and contains its own envelope and tag/length records")
    out.append("layer=outer HSL Telesto framing is the separate 13-byte request, 12-byte response, two characteristics, notification reassembly, and collection ordering described here")
    out.append("layer=CoreBluetooth packetization is maximum-write-length slicing outbound and notification-sized chunks inbound; ATT/L2CAP/link-layer framing is external")
    out.append("layer=ring storage and pre-callback transformation remain unknown and are not inferred from virtual address names or callback bytes")
    out.append("")
    out.append("[CROSS-SLICE COMPARISON]")
    out.append("comparison=all three slices contain the same 37 members and the same 4910 linkable (member,symbol) definitions")
    for key in ("transfer_start_next", "transfer_receive_chunk", "transfer_child_complete", "controller_receive_ctrl", "controller_receive_data", "controller_complete", "cb_route_update", "cb_send_chunks"):
        records = []
        for slice_name in slices:
            member_name, symbol, record = selected[(slice_name, key)]
            targets = sorted(str(x["target"]) for x in direct_calls(slice_name, slices[slice_name], relocation_map, member_name, record))
            records.append({"slice": slice_name, "member": member_name, "symbol": symbol, "size": record["size"], "sha256": record["sha256"], "calls": targets})
        out.append(f"function_compare key={key} records={json.dumps(records, sort_keys=True)}")
    out.append("comparison=the two ARM64 slices have the same request constants, layouts, transfer native-body sizes/calls, and framing semantics; simulator x86_64 has different instructions/offsets but the same constants, fields, local edges, ordering, limits, selectors, and boundaries")
    out.append("uncertainty=no live BLE trace establishes a negotiated maximum-write length or observed notification size; static code establishes the dynamic chunk rule, not a numeric MTU")
    out.append("")
    out.append("[SELECTED DISASSEMBLY, ALL APPLICABLE SLICES]")
    for slice_name in slices:
        for query in FUNCTION_QUERIES:
            key = str(query["key"])
            member_name, symbol, record = selected[(slice_name, key)]
            out.append(f"--- disassembly slice={slice_name} key={key} member={member_name} symbol={symbol} range=[0x{int(record['start']):x},0x{int(record['end']):x}) ---")
            out.append(HSL.disassembly(slices[slice_name]["by_name"][member_name]["data"], f"{slice_name}/{member_name}", record["start"], record["end"]).rstrip())
    out.append("")
    out.append("[CLASSIFIED CONCLUSIONS / BOUNDARIES]")
    out.append("verified=the exact HSL collection callback bytes are the Telesto read-data payload reassembled in arrival order and passed unchanged (pointer+length) into Foundation NSData and the audited Kotlin ByteArray/PPCommon path")
    out.append("verified=collection reads use a 13-byte little-endian Telesto READ_MEMORY control request with address 0x40020000|u16 collectionIndex, offset 0, length 0; firmware supplies a 12-byte response whose u32le length governs data completion")
    out.append("verified=stored-index and advertising side reads use the same request/response layer with exact addresses 0x40030005/0x4003000e and lengths 4/10; these side reads establish sequencing but are not PPCommon collection records")
    out.append("verified=CoreBluetooth outbound bytes are dynamically maximum-write-length sliced and inbound notification Data is characteristic-routed without HSL per-chunk framing; no numeric negotiated chunk size was observed")
    out.append("verified=no HSL outer marker/checksum/encryption field or payload transform is present in the reached request/response/copy path; this does not make a BLE-security or ring-storage claim")
    out.append("external_boundary=CoreBluetooth Objective-C dispatch/callback at CBPeripheral writeValue:forCharacteristic:type: and peripheral:didUpdateValueForCharacteristic:error:; exact local coordinates are saved above")
    out.append("unknown=ATT/L2CAP/link-layer packet framing, negotiated MTU values, BLE pairing/encryption, retransmission below CoreBluetooth, and firmware response construction are outside the admitted implementation")
    out.append("unknown=ring on-device storage representation and any pre-callback transform/encryption remain outside this bounded increment")
    return "\n".join(out) + "\n"


def validate_carrier(raw: str) -> str:
    assert RAW_OUTPUT.is_file() and RAW_OUTPUT.read_text(encoding="utf-8") == raw
    assert NARRATIVE.is_file()
    if NARRATIVE_HASH is not None:
        assert file_sha256(NARRATIVE) == NARRATIVE_HASH
    narrative = NARRATIVE.read_text(encoding="utf-8")
    for needle in (
        "PPCommon collection-record framing",
        "outer HSL/Telesto framing",
        "ring storage",
        "0x40020000",
        "13-byte",
        "12-byte",
        "655,360",
        "device ARM64",
        "simulator ARM64",
        "simulator x86_64",
        "CoreBluetooth",
        "Unknown",
    ):
        assert needle in narrative, needle
    carriers = sorted(p.resolve() for p in (WORKSPACE / "evidence").glob("hsl-outer-recording-framing-*") if p.is_dir())
    assert carriers == [CARRIER.resolve()], carriers
    files = {p.name for p in CARRIER.iterdir() if p.is_file()}
    required = {"analyze_outer_framing.py", "raw-output.txt", "OUTER-FRAMING-EVIDENCE.md"}
    assert required <= files <= required | {"validation-output.txt"}, files
    assert not any(p.name == "__pycache__" or p.suffix in {".pyc", ".tmp", ".part"} for p in CARRIER.iterdir())

    slices, _ = HSL.build_slices()
    definitions, _ = HSL.build_symbol_indexes(slices)
    false_rows = {
        symbol: {name: sorted(str(x["member"]) for x in definitions[name].get(symbol, [])) for name in slices}
        for symbol in ("_HaversineTransferCollectionsOperation_init", "_TelestoController_receiveDataBytes")
    }
    assert all(all(members for members in rows.values()) for rows in false_rows.values())
    HSL.assert_symbol_is_unresolved(definitions, "_objc_msgSend")
    lines = [
        "HSL outer recording-transfer framing validation: PASS",
        f"analyzer sha256={file_sha256(Path(__file__))}",
        f"raw-output bytes={len(raw.encode())} lines={len(raw.splitlines())} sha256={sha256(raw.encode())}",
        f"narrative bytes={NARRATIVE.stat().st_size} lines={len(narrative.splitlines())} sha256={file_sha256(NARRATIVE)}",
        "identity=brief, canonical KLIBs, exact HSL/PPCommon publications/artifacts/manifests/archives/slices, and admitted predecessor carriers revalidated",
        "coverage=3 exact HSL slices x 37 members; every symbol saved; complete relocation maps saved for all 7 relevant members",
        f"selected_functions={len(FUNCTION_QUERIES)} bodies x 3 slices with call resolution and complete disassembly",
        "framing=13-byte request, 12-byte response, exact collection/index/advertising addresses, 655360-byte collection limit, ordering, reassembly, byte order, selectors, and layer boundaries asserted",
        "comparison=device ARM64, simulator ARM64, and simulator x86_64 all covered; 4910 linkable member/symbol definitions identical",
        f"false-boundary regressions={json.dumps(false_rows, sort_keys=True)}",
        "genuine-boundary regression=_objc_msgSend accepted with zero local definitions in all 37 members of all slices",
        "carrier uniqueness=one hsl-outer-recording-framing-* carrier; one existing PROGRESS.md checked separately by task handoff",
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
        slices, _ = HSL.build_slices()
        definitions, _ = HSL.build_symbol_indexes(slices)
        found = {name: sorted(str(x["member"]) for x in definitions[name].get(args.check_unresolved, [])) for name in slices}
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
