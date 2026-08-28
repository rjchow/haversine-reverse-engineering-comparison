#!/usr/bin/env python3
"""Reproduce the exact PPCommon native transfer/application-data analysis.

The default and ``--verify-only`` paths are read-only.  Exact KLIB archive
members and universal slices are decoded in memory; LLVM tools receive only
temporary copies that are deleted before exit.  The two write switches write
only the generated files in this carrier.
"""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
import zipfile


sys.dont_write_bytecode = True

CARRIER = Path(__file__).resolve().parent
WORKSPACE = CARRIER.parents[1]
PROVENANCE = WORKSPACE / "evidence" / "ppcommon-dependency-provenance-03202f5"
PHASE2 = WORKSPACE / "evidence" / "phase2-collection-trace-03202f5"
PHASE3 = WORKSPACE / "evidence" / "phase3-satellite-metadata-03202f5"
HSL_NATIVE = WORKSPACE / "evidence" / "hsl-native-application-state-03202f5"
PHASE2_DECODER = PHASE2 / "decode_phase2.py"

BRIEF = WORKSPACE / "brief.md"
CANONICAL_DEVICE_KLIB = WORKSPACE / "artifacts" / "03202f5" / "downloads" / "haversine-iosarm64-03202f5.klib"
CANONICAL_SIMULATOR_KLIB = WORKSPACE / "artifacts" / "03202f5" / "downloads" / "haversine-iossimulatorarm64-03202f5.klib"
CANONICAL_DEVICE_EXTRACTED = WORKSPACE / "artifacts" / "03202f5" / "extracted" / "iosarm64" / "default"
CANONICAL_SIMULATOR_EXTRACTED = WORKSPACE / "artifacts" / "03202f5" / "extracted" / "iossimulatorarm64" / "default"
DEVICE_KLIB = PROVENANCE / "artifacts" / "haversine-iosarm64-03202f5-cinterop-PPCommon.klib"
SIMULATOR_KLIB = PROVENANCE / "artifacts" / "haversine-iossimulatorarm64-03202f5-cinterop-PPCommon.klib"
ROOT_MODULE = PROVENANCE / "metadata" / "haversine-03202f5.module"
DEVICE_MODULE = PROVENANCE / "metadata" / "haversine-iosarm64-03202f5.module"
SIMULATOR_MODULE = PROVENANCE / "metadata" / "haversine-iossimulatorarm64-03202f5.module"

RAW_OUTPUT = CARRIER / "raw-output.txt"
NARRATIVE = CARRIER / "PPCOMMON-NATIVE-EVIDENCE.md"
VALIDATION_OUTPUT = CARRIER / "validation-output.txt"

PINNED_FILES = {
    BRIEF: "941cb0d94c37b5ac9373faaa431ec149e962137768db92a4c55d76420babbaf4",
    CANONICAL_DEVICE_KLIB: "4f14675b857cff246dbc8ad607c3003972cc04506823e5ab40a42055eb7ec576",
    CANONICAL_SIMULATOR_KLIB: "9ba0534f81762d59c2e73b24f053933836fe10cbdf7497d578f8e950f53e46a7",
    DEVICE_KLIB: "d77e25abb94f8a199dab7857cb8250d0022460e0319a843fc8805c46244d2732",
    SIMULATOR_KLIB: "d6ada452614b9c178206f3ca81ed9c70499dc021b70fd21af15dd11442aa117b",
    ROOT_MODULE: "fbec57094ef8dd94a9eecdfb342e355c6ba67001c8ec78165ae97c34dd13c65d",
    DEVICE_MODULE: "0843b1791445ab65fa537c76aede94b1d4c660a6b86acfd9c5d40b959501c6b7",
    SIMULATOR_MODULE: "c875d15237509df26c0f3b460cf70fcc2da1c95f958c9418a967a9422beb5b00",
    PROVENANCE / "acquire_validate_ppcommon.py": "56478333825592b7916c7a3e5f5961846bec2e9a2794dcdc0f9dc512e8da83c7",
    PROVENANCE / "PPCOMMON-DEPENDENCY-EVIDENCE.md": "941a3d21f38483465d447021dd5097b31f660cff2930e51ddab5472666e40445",
    PROVENANCE / "retrieval-record.txt": "960fceadb0e8d8842a3333132d14ef8c1c7495b26c9e9eca4446b3d19b029b83",
    PROVENANCE / "validation-output.txt": "0ccbffdf211ec2747a8e83b69d94f8e92c2d4ea5aa13125c3122d4386fd06ccc",
    PHASE2_DECODER: "f3ac774163499bdc504c8816bc06799974225f46b4bcbe83de3891f9f93ee60e",
    PHASE2 / "PHASE2-EVIDENCE.md": "13fc02e245777061e09ddfbeb53288f4cc585f2d85c48af093c476f8312705ad",
    PHASE3 / "decoder-output.txt": "cfb432b80a99f9746ee0c2fd2536bca705bf893011893f1bb813fbcb40de4803",
    PHASE3 / "PHASE3-EVIDENCE.md": "4276f3c701fb6bbbd1f98cec6389f26a6fa20de3524f55f9ec73c1a211d6d73c",
    HSL_NATIVE / "raw-output.txt": "5aae53e9ff23fd58fc96dd8b29c52687dcb73e288fa9bfc8881dc7db5eacafc7",
    HSL_NATIVE / "HSL-NATIVE-EVIDENCE.md": "075909865c2a54263f6f80b4bab212295f39202fb49f248d14fd22bd8f9fd851",
}

# Final narrative identity; closure validation rejects narrative drift.  This
# is filled only after the reconciled narrative has been finalized.
NARRATIVE_HASH: str | None = "b7a062d51b06261a6e812a46d2fc45cbbec09f586299736e704d8ec81f61c8c6"

ROOT_COMPONENT = {
    "group": "io.github.coredevices.haversine",
    "module": "haversine",
    "version": "03202f5",
}
DEPENDENCY_UNIQUE_NAME = "io.github.coredevices.haversine:haversine-cinterop-PPCommon"
DEVICE_VARIANT = "iosArm64ApiElements-published"
SIMULATOR_VARIANT = "iosSimulatorArm64ApiElements-published"
DEVICE_TARGET = "ios_arm64"
SIMULATOR_TARGET = "ios_simulator_arm64"
DEVICE_FILENAME = "haversine-iosarm64-03202f5-cinterop-PPCommon.klib"
SIMULATOR_FILENAME = "haversine-iossimulatorarm64-03202f5-cinterop-PPCommon.klib"
DEVICE_ARCHIVE_MEMBER = "default/targets/ios_arm64/included/libPPCommon_static.a"
SIMULATOR_ARCHIVE_MEMBER = "default/targets/ios_simulator_arm64/included/libPPCommon_static.a"
DEVICE_CSTUB_MEMBER = "default/targets/ios_arm64/native/cstubs.bc"
SIMULATOR_CSTUB_MEMBER = "default/targets/ios_simulator_arm64/native/cstubs.bc"
DEVICE_ARCHIVE_HASH = "83101cb5c59856f54c9f76e366ce58a324bb5f76abf17f11219efb7760fe56fb"
SIMULATOR_FAT_HASH = "d2942e9155e33550a74f383604648dc2bb120a734c8619f4769acec2f247c6ca"
SIMULATOR_X86_HASH = "f889bfb4f09675695631474742db80fb4dd6f16f0ce1b6f57334fd196af1fd97"
SIMULATOR_ARM_HASH = "f5789e06931706267924012aa0382a9cd71b3d2cd9b3378d9ce2e6d05e3a0a03"
DEVICE_CSTUB_HASH = "68c4774db60fa32c6042ecd6a53d7a0fb05363c8f26fb276ab86cf5ad67563c4"
SIMULATOR_CSTUB_HASH = "a7f056ab159a858601f55b85d631aa9094ea01278aea3e77039b66207ec81c04"

ARM64 = 0x0100000C
X86_64 = 0x01000007
OBJECT_NAMES = {
    "DDRiceCompression.o",
    "PPSatelliteEvents.o",
    "PPParsing.o",
    "PPRebootReasons.o",
    "PPBluetoothUtils.o",
    "PPTypes.o",
    "PPRingApplicationData.o",
    "PPCollection.o",
}

TRACE_REFERENCES = [
    ("phase2.collection_parse", "PPCommon.PPCollection_createFromBinaryData", "PPCollection.o", "_PPCollection_createFromBinaryData"),
    ("phase2.unix_time", "PPCommon.PPCollectionSimple_unixTime", "PPCollection.o", "_PPCollection_unixTime"),
    ("phase2.button_sequence", "PPCommon.PPCollectionSimple_buttonPressSequenceString", "PPCollection.o", "_PPCollection_buttonPressSequenceString"),
    ("phase2.lifetime_count", "PPCommon.PPCollectionSimple_lifetimeCollectionCount", "PPCollection.o", "_PPCollection_lifetimeCollectionCount"),
    ("phase2.audio_timeline", "PPCommon.PPCollectionSimple_createAudioTimeline", "PPCollection.o", "_PPCollection_createAudioTimeline"),
    ("phase2.audio_free", "PPCommon.PPCollection_freeAudioTimeline", "PPCollection.o", "_PPCollection_freeAudioTimeline"),
    ("phase2.collection_free", "PPCommon.PPCollection_free", "PPCollection.o", "_PPCollection_free"),
    ("phase3.ring_user", "PPCommon.PPRingUser_init", "PPRingApplicationData.o", "_PPRingUser_init"),
    ("phase3.app_init", "PPCommon.PPRingApplicationData_init", "PPRingApplicationData.o", "_PPRingApplicationData_init"),
    ("phase3.app_size", "PPCommon.PPRingApplicationData_serializedSize", "PPRingApplicationData.o", "_PPRingApplicationData_serializedSize"),
    ("phase3.app_serialize", "PPCommon.PPRingApplicationData_serialize", "PPRingApplicationData.o", "_PPRingApplicationData_serialize"),
    ("phase3.app_deserialize", "PPCommon.PPRingApplicationData_deserialize", "PPRingApplicationData.o", "_PPRingApplicationData_deserialize"),
    ("phase3.user_fingerprint", "PPCommon.PPRingApplicationData_fingerprintMatchesUserId", "PPRingApplicationData.o", "_PPRingApplicationData_fingerprintMatchesUserId"),
    ("phase3.failsafe_fingerprint", "PPCommon.PPRingApplicationData_fingerprintMatchesFailsafe", "PPRingApplicationData.o", "_PPRingApplicationData_fingerprintMatchesFailsafe"),
]

# Exact cinterop bridge chain.  Each tuple is
# (trace key, knifunptr number, bitcode wrapper, optional simple helper,
# native C declaration, device LLVM relative-current-value ID).  The simulator
# module has one additional module value, so its current ID is device + 1.
CSTUB_BRIDGES = [
    ("phase2.collection_parse", 33, "PPCommon_PPCollection_createFromBinaryData_wrapper33", None, "PPCollection_createFromBinaryData", 228),
    ("phase2.collection_free", 34, "PPCommon_PPCollection_free_wrapper34", None, "PPCollection_free", 226),
    ("phase2.audio_free", 41, "PPCommon_PPCollection_freeAudioTimeline_wrapper41", None, "PPCollection_freeAudioTimeline", 229),
    ("phase3.ring_user", 48, "PPCommon_PPRingUser_init_wrapper48", None, "PPRingUser_init", 227),
    ("phase3.app_init", 49, "PPCommon_PPRingApplicationData_init_wrapper49", None, "PPRingApplicationData_init", 230),
    ("phase3.user_fingerprint", 50, "PPCommon_PPRingApplicationData_fingerprintMatchesUserId_wrapper50", None, "PPRingApplicationData_fingerprintMatchesUserId", 227),
    ("phase3.failsafe_fingerprint", 52, "PPCommon_PPRingApplicationData_fingerprintMatchesFailsafe_wrapper52", None, "PPRingApplicationData_fingerprintMatchesFailsafe", 226),
    ("phase3.app_size", 54, "PPCommon_PPRingApplicationData_serializedSize_wrapper54", None, "PPRingApplicationData_serializedSize", 229),
    ("phase3.app_serialize", 55, "PPCommon_PPRingApplicationData_serialize_wrapper55", None, "PPRingApplicationData_serialize", 231),
    ("phase3.app_deserialize", 56, "PPCommon_PPRingApplicationData_deserialize_wrapper56", None, "PPRingApplicationData_deserialize", 228),
    ("phase2.unix_time", 58, "PPCommon_PPCollectionSimple_unixTime_wrapper58", "PPCollectionSimple_unixTime", "PPCollection_unixTime", 231),
    ("phase2.button_sequence", 59, "PPCommon_PPCollectionSimple_buttonPressSequenceString_wrapper59", "PPCollectionSimple_buttonPressSequenceString", "PPCollection_buttonPressSequenceString", 231),
    ("phase2.lifetime_count", 60, "PPCommon_PPCollectionSimple_lifetimeCollectionCount_wrapper60", "PPCollectionSimple_lifetimeCollectionCount", "PPCollection_lifetimeCollectionCount", 231),
    ("phase2.audio_timeline", 61, "PPCommon_PPCollectionSimple_createAudioTimeline_wrapper61", "PPCollectionSimple_createAudioTimeline", "PPCollection_createAudioTimeline", 232),
]

FUNCTIONS = [
    ("collection_parse", "PPCollection.o", "_PPCollection_createFromBinaryData"),
    ("collection_free", "PPCollection.o", "_PPCollection_free"),
    ("collection_unix_time", "PPCollection.o", "_PPCollection_unixTime"),
    ("button_sequence", "PPCollection.o", "_PPCollection_buttonPressSequenceString"),
    ("lifetime_count", "PPCollection.o", "_PPCollection_lifetimeCollectionCount"),
    ("audio_timeline", "PPCollection.o", "_PPCollection_createAudioTimeline"),
    ("audio_timeline_cold", "PPCollection.o", "_PPCollection_createAudioTimeline.cold.1"),
    ("audio_free", "PPCollection.o", "_PPCollection_freeAudioTimeline"),
    ("records_parse", "PPParsing.o", "_GSParseRecordsInRawData"),
    ("app_record_extract", "PPParsing.o", "_PPGetApplicationDataFromCollectionData"),
    ("rice_channel_init", "DDRiceCompression.o", "_DDRiceDecompressionChannel_init"),
    ("rice_decoder_init", "DDRiceCompression.o", "_DDRiceDecompressionDecoder_init"),
    ("rice_read_bit", "DDRiceCompression.o", "_DDRiceDecompressionDecoder_readBit"),
    ("rice_decode_diff", "DDRiceCompression.o", "_DDRiceDecompressionChannel_decodeDiff"),
    ("rice_decode_diff_cold", "DDRiceCompression.o", "_DDRiceDecompressionChannel_decodeDiff.cold.1"),
    ("rice_next_word", "DDRiceCompression.o", "_DDRiceDecompressionChannel_nextWord"),
    ("mix_bits", "PPRingApplicationData.o", "_mixBits32"),
    ("fingerprint", "PPRingApplicationData.o", "__fingerprint"),
    ("fingerprint_cold", "PPRingApplicationData.o", "__fingerprint.cold.1"),
    ("fingerprint_user", "PPRingApplicationData.o", "_PPRingApplicationData_fingerprintMatchesUserId"),
    ("fingerprint_no_user", "PPRingApplicationData.o", "_PPRingApplicationData_fingerprintMatchesNoUser"),
    ("fingerprint_failsafe", "PPRingApplicationData.o", "_PPRingApplicationData_fingerprintMatchesFailsafe"),
    ("app_has_user", "PPRingApplicationData.o", "_PPRingApplicationData_hasUser"),
    ("app_init", "PPRingApplicationData.o", "_PPRingApplicationData_init"),
    ("ring_user_init", "PPRingApplicationData.o", "_PPRingUser_init"),
    ("serialize_v1", "PPRingApplicationData.o", "__serialize_v1"),
    ("deserialize_v1", "PPRingApplicationData.o", "__deserialize_v1"),
    ("app_serialized_size", "PPRingApplicationData.o", "_PPRingApplicationData_serializedSize"),
    ("app_serialize", "PPRingApplicationData.o", "_PPRingApplicationData_serialize"),
    ("app_serialize_cold", "PPRingApplicationData.o", "_PPRingApplicationData_serialize.cold.1"),
    ("app_deserialize", "PPRingApplicationData.o", "_PPRingApplicationData_deserialize"),
    ("app_deserialize_collection", "PPRingApplicationData.o", "_PPRingApplicationData_deserializeFromCollectionData"),
]
FUNCTION_BY_KEY = {key: (member, symbol) for key, member, symbol in FUNCTIONS}

# These functions are directly relevant corroborating/adjacent bodies but are
# not reached by a branch relocation from the fourteen canonical trace roots:
# mixBits32 is inlined into __fingerprint, while the other four are neighboring
# application-data APIs retained to bound the secret/application-data question.
ADJACENT_FUNCTION_KEYS = {
    "app_record_extract",
    "mix_bits",
    "fingerprint_no_user",
    "app_has_user",
    "app_deserialize_collection",
}

# These are all runtime imports classified external anywhere in the exhaustive
# slice maps.  Every one is checked against every member of every slice before
# it is classified external.
CLAIMED_UNRESOLVED = {
    "___memcpy_chk",
    "_calloc",
    "_malloc",
    "_memcpy",
    "_memset",
    "_bzero",
    "_realloc",
    "_free",
    "_strlen",
    "_strncpy",
    "_printf",
    "_snprintf",
    "_sprintf",
    "___assert_rtn",
    "___stack_chk_fail",
    "___stack_chk_guard",
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def run(args: list[str]) -> str:
    proc = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if proc.returncode != 0:
        raise AssertionError(
            f"command failed ({proc.returncode}): {' '.join(args)}\n"
            + proc.stderr.decode("utf-8", "replace")
        )
    return proc.stdout.decode("utf-8", "replace")


def tool_version(tool: str) -> str:
    lines = run([tool, "--version"]).splitlines()
    return lines[0].strip() if lines else "<no version line>"


def temporary_tool_output(tool: str, args: list[str], data: bytes, label: str, suffix: str) -> str:
    with tempfile.TemporaryDirectory(prefix="ppcommon-native-analysis-") as td:
        path = Path(td) / ("input" + suffix)
        path.write_bytes(data)
        output = run([tool, *args, str(path)])
    return output.replace(str(path), label)


def zip_member(path: Path, name: str) -> tuple[bytes, zipfile.ZipInfo]:
    with zipfile.ZipFile(path) as zf:
        assert zf.testzip() is None, path
        assert zf.namelist().count(name) == 1, (path, name)
        info = zf.getinfo(name)
        return zf.read(info), info


def parse_manifest(data: bytes) -> dict[str, str]:
    result: dict[str, str] = {}
    for line in data.decode("utf-8").splitlines():
        if line:
            key, value = line.split("=", 1)
            assert key not in result
            result[key] = value.replace("\\:", ":")
    return result


def read_protobuf_varint(data: bytes, pos: int, end: int) -> tuple[int, int]:
    value = 0
    shift = 0
    start = pos
    while pos < end and pos - start < 10:
        byte = data[pos]
        pos += 1
        value |= (byte & 0x7F) << shift
        if byte < 0x80:
            return value, pos
        shift += 7
    raise AssertionError(f"invalid protobuf varint at byte {start}")


def protobuf_fields(data: bytes, base: int = 0) -> list[dict[str, object]]:
    """Parse the bounded wire types used by PPCommon KLIB linkdata."""
    result: list[dict[str, object]] = []
    pos = 0
    while pos < len(data):
        key_offset = pos
        key, pos = read_protobuf_varint(data, pos, len(data))
        number, wire = key >> 3, key & 7
        assert number > 0 and wire in {0, 1, 2, 5}, (base + key_offset, key)
        if wire == 0:
            value_offset = pos
            value, pos = read_protobuf_varint(data, pos, len(data))
        elif wire == 1:
            value_offset = pos
            assert pos + 8 <= len(data)
            value = int.from_bytes(data[pos:pos + 8], "little")
            pos += 8
        elif wire == 5:
            value_offset = pos
            assert pos + 4 <= len(data)
            value = int.from_bytes(data[pos:pos + 4], "little")
            pos += 4
        else:
            size, pos = read_protobuf_varint(data, pos, len(data))
            value_offset = pos
            assert pos + size <= len(data)
            value = data[pos:pos + size]
            pos += size
        result.append({
            "number": number,
            "wire": wire,
            "value": value,
            "key_offset": base + key_offset,
            "value_offset": base + value_offset,
            "end_offset": base + pos,
        })
    return result


def protobuf_one(fields: list[dict[str, object]], number: int, wire: int) -> dict[str, object]:
    found = [field for field in fields if field["number"] == number and field["wire"] == wire]
    assert len(found) == 1, (number, wire, len(found))
    return found[0]


def parse_fat(data: bytes) -> list[dict[str, int]]:
    magic, count = struct.unpack_from(">II", data, 0)
    assert magic == 0xCAFEBABE and count == 2
    result = []
    cursor = 8
    for _ in range(count):
        cputype, cpusubtype, offset, size, align = struct.unpack_from(">iiIII", data, cursor)
        assert offset + size <= len(data)
        result.append({
            "cputype": cputype & 0xFFFFFFFF,
            "cpusubtype": cpusubtype & 0xFFFFFFFF,
            "offset": offset,
            "size": size,
            "align": align,
        })
        cursor += 20
    assert {x["cputype"] for x in result} == {ARM64, X86_64}
    return result


def parse_ar(data: bytes) -> list[dict[str, object]]:
    assert data.startswith(b"!<arch>\n")
    result: list[dict[str, object]] = []
    cursor = 8
    while cursor < len(data):
        assert cursor + 60 <= len(data)
        header_offset = cursor
        header = data[cursor:cursor + 60]
        assert header[58:60] == b"`\n"
        raw_name = header[:16].decode("ascii").rstrip()
        stored_size = int(header[48:58].decode("ascii").strip())
        payload_offset = cursor + 60
        payload_end = payload_offset + stored_size
        assert payload_end <= len(data)
        payload = data[payload_offset:payload_end]
        object_offset = payload_offset
        if raw_name.startswith("#1/"):
            name_length = int(raw_name[3:])
            name = payload[:name_length].rstrip(b"\x00").decode("utf-8")
            payload = payload[name_length:]
            object_offset += name_length
        else:
            name = raw_name[:-1] if raw_name.endswith("/") else raw_name
        result.append({
            "name": name,
            "header_offset": header_offset,
            "object_offset": object_offset,
            "stored_size": stored_size,
            "data": payload,
        })
        cursor = payload_end + (stored_size & 1)
    assert cursor == len(data)
    return result


def parse_macho64(data: bytes) -> dict[str, object]:
    magic, cputype, cpusubtype, filetype, ncmds, sizeofcmds, flags, _reserved = struct.unpack_from(
        "<IiiIIIII", data, 0
    )
    assert magic == 0xFEEDFACF and filetype == 1
    sections: list[dict[str, object]] = []
    symtab: tuple[int, int, int, int] | None = None
    text: dict[str, object] | None = None
    cursor = 32
    for _ in range(ncmds):
        cmd, cmdsize = struct.unpack_from("<II", data, cursor)
        assert cmdsize >= 8 and cursor + cmdsize <= len(data)
        if cmd == 0x19:
            nsects = struct.unpack_from("<I", data, cursor + 64)[0]
            section_cursor = cursor + 72
            for _section in range(nsects):
                sectname = data[section_cursor:section_cursor + 16].split(b"\0", 1)[0].decode("ascii")
                segname = data[section_cursor + 16:section_cursor + 32].split(b"\0", 1)[0].decode("ascii")
                addr, size = struct.unpack_from("<QQ", data, section_cursor + 32)
                offset, align, reloff, nreloc, section_flags = struct.unpack_from(
                    "<IIIII", data, section_cursor + 48
                )
                section = {
                    "index": len(sections) + 1,
                    "sectname": sectname,
                    "segname": segname,
                    "addr": addr,
                    "size": size,
                    "offset": offset,
                    "align": align,
                    "reloff": reloff,
                    "nreloc": nreloc,
                    "flags": section_flags,
                }
                sections.append(section)
                if (segname, sectname) == ("__TEXT", "__text"):
                    text = section
                section_cursor += 80
        elif cmd == 0x2:
            symtab = struct.unpack_from("<IIII", data, cursor + 8)
        cursor += cmdsize
    assert cursor == 32 + sizeofcmds and text is not None and symtab is not None
    symoff, nsyms, stroff, strsize = symtab
    strings = data[stroff:stroff + strsize]
    symbols: list[dict[str, object]] = []
    for index in range(nsyms):
        n_strx, n_type, n_sect, n_desc, n_value = struct.unpack_from("<IBBHQ", data, symoff + 16 * index)
        end = strings.find(b"\0", n_strx) if n_strx < len(strings) else -1
        if end < 0:
            end = len(strings)
        name = strings[n_strx:end].decode("utf-8", "replace") if n_strx < len(strings) else "<bad-string-index>"
        symbols.append({
            "index": index,
            "name": name,
            "type": n_type,
            "sect": n_sect,
            "desc": n_desc,
            "value": n_value,
        })
    text_start = int(text["addr"])
    text_end = text_start + int(text["size"])
    function_addresses = sorted({
        int(s["value"])
        for s in symbols
        if text_start <= int(s["value"]) < text_end and str(s["name"]).startswith("_")
    })
    return {
        "cputype": cputype & 0xFFFFFFFF,
        "cpusubtype": cpusubtype & 0xFFFFFFFF,
        "flags": flags,
        "sections": sections,
        "text": text,
        "symbols": symbols,
        "function_symbol_addresses": function_addresses,
    }


def symbol_kind(symbol: dict[str, object]) -> str:
    n_type = int(symbol["type"])
    base = n_type & 0x0E
    if n_type & 0xE0:
        return "debug"
    return {
        0x00: "undefined",
        0x02: "absolute",
        0x0A: "indirect",
        0x0C: "prebound-undefined",
        0x0E: "defined",
    }.get(base, f"other-0x{base:x}")


def symbol_visibility(symbol: dict[str, object]) -> str:
    n_type = int(symbol["type"])
    if not n_type & 1:
        return "local"
    return "private-external" if n_type & 0x10 else "external"


def symbol_section(macho: dict[str, object], symbol: dict[str, object]) -> dict[str, object] | None:
    index = int(symbol["sect"])
    if index == 0:
        return None
    assert 1 <= index <= len(macho["sections"])
    return macho["sections"][index - 1]


def symbol_file_offset(macho: dict[str, object], symbol: dict[str, object]) -> int | None:
    section = symbol_section(macho, symbol)
    if section is None:
        return None
    return int(section["offset"]) + int(symbol["value"]) - int(section["addr"])


def symbol_record(data: bytes, symbol_name: str) -> dict[str, object] | None:
    macho = parse_macho64(data)
    candidates = [s for s in macho["symbols"] if s["name"] == symbol_name and int(s["sect"]) != 0]
    if not candidates:
        return None
    assert len(candidates) == 1, (symbol_name, candidates)
    start = int(candidates[0]["value"])
    text = macho["text"]
    text_end = int(text["addr"]) + int(text["size"])
    later = [x for x in macho["function_symbol_addresses"] if x > start]
    end = min(later) if later else text_end
    file_start = int(text["offset"]) + start - int(text["addr"])
    code = data[file_start:file_start + end - start]
    return {"start": start, "end": end, "size": end - start, "sha256": sha256(code), "code": code}


def function_owner(macho: dict[str, object], offset: int) -> str:
    candidates = [
        s for s in macho["symbols"]
        if int(s["sect"]) == int(macho["text"]["index"])
        and str(s["name"]).startswith("_")
        and int(s["value"]) <= offset
    ]
    assert candidates, offset
    start = max(int(s["value"]) for s in candidates)
    same = [s for s in candidates if int(s["value"]) == start]
    same.sort(key=lambda s: (symbol_visibility(s) == "local", str(s["name"])))
    return str(same[0]["name"])


def disassembly(data: bytes, label: str, start: int, end: int) -> str:
    output = temporary_tool_output(
        "llvm-objdump",
        ["-dr", f"--start-address=0x{start:x}", f"--stop-address=0x{end:x}"],
        data,
        label,
        ".o",
    )
    lines = output.splitlines()
    while lines and not lines[0].startswith("Disassembly of section"):
        lines.pop(0)
    return "\n".join(lines).rstrip() + "\n"


def relocation_output(data: bytes, label: str) -> str:
    return temporary_tool_output("llvm-objdump", ["-r"], data, label, ".o")


def text_relocations(data: bytes, label: str) -> list[dict[str, object]]:
    output = relocation_output(data, label)
    records: list[dict[str, object]] = []
    in_text = False
    for line in output.splitlines():
        if line.startswith("RELOCATION RECORDS FOR ["):
            in_text = line == "RELOCATION RECORDS FOR [__text]:"
            continue
        if not in_text:
            continue
        match = re.match(r"^([0-9a-fA-F]{8,16})\s+(\S+)\s+(.+)$", line)
        if match:
            records.append({
                "offset": int(match.group(1), 16),
                "type": match.group(2),
                "target": match.group(3).strip(),
            })
    return records


def is_direct_call(record: dict[str, object]) -> bool:
    return record["type"] in {"ARM64_RELOC_BRANCH26", "X86_64_RELOC_BRANCH"}


def function_relocations(data: bytes, symbol: str, label: str) -> list[dict[str, object]]:
    record = symbol_record(data, symbol)
    assert record is not None
    return [
        r for r in text_relocations(data, label)
        if int(record["start"]) <= int(r["offset"]) < int(record["end"])
    ]


def unique_variant(module: dict[str, object], name: str) -> dict[str, object]:
    rows = [v for v in module["variants"] if v["name"] == name]
    assert len(rows) == 1, (name, len(rows))
    return rows[0]


def validate_pins_and_publications() -> None:
    for path, expected in PINNED_FILES.items():
        assert file_sha256(path) == expected, path

    assert set(p.name for p in (PROVENANCE / "artifacts").iterdir() if p.is_file()) == {
        DEVICE_FILENAME,
        SIMULATOR_FILENAME,
    }
    root = json.loads(ROOT_MODULE.read_text(encoding="utf-8"))
    device = json.loads(DEVICE_MODULE.read_text(encoding="utf-8"))
    simulator = json.loads(SIMULATOR_MODULE.read_text(encoding="utf-8"))
    assert {k: root["component"][k] for k in ROOT_COMPONENT} == ROOT_COMPONENT
    selections = [
        (device, DEVICE_VARIANT, DEVICE_TARGET, DEVICE_FILENAME, PINNED_FILES[DEVICE_KLIB]),
        (simulator, SIMULATOR_VARIANT, SIMULATOR_TARGET, SIMULATOR_FILENAME, PINNED_FILES[SIMULATOR_KLIB]),
    ]
    for model, variant_name, target, filename, digest in selections:
        assert {k: model["component"][k] for k in ROOT_COMPONENT} == ROOT_COMPONENT
        variant = unique_variant(model, variant_name)
        assert variant["attributes"]["org.jetbrains.kotlin.native.target"] == target
        pp_files = [f for f in variant["files"] if "cinterop-PPCommon" in f["url"]]
        assert len(pp_files) == 1 and pp_files[0]["url"] == filename
        assert pp_files[0]["sha256"] == digest


def build_slices() -> tuple[dict[str, dict[str, object]], dict[str, object]]:
    validate_pins_and_publications()
    device_archive, device_info = zip_member(DEVICE_KLIB, DEVICE_ARCHIVE_MEMBER)
    simulator_fat, simulator_info = zip_member(SIMULATOR_KLIB, SIMULATOR_ARCHIVE_MEMBER)
    device_cstub, _ = zip_member(DEVICE_KLIB, DEVICE_CSTUB_MEMBER)
    simulator_cstub, _ = zip_member(SIMULATOR_KLIB, SIMULATOR_CSTUB_MEMBER)
    assert sha256(device_archive) == DEVICE_ARCHIVE_HASH
    assert sha256(simulator_fat) == SIMULATOR_FAT_HASH
    assert sha256(device_cstub) == DEVICE_CSTUB_HASH
    assert sha256(simulator_cstub) == SIMULATOR_CSTUB_HASH

    with zipfile.ZipFile(DEVICE_KLIB) as zf:
        device_manifest = parse_manifest(zf.read("default/manifest"))
        device_knm = [zf.read(f"default/linkdata/package_PPCommon/{i}_PPCommon.knm") for i in range(6)]
        assert len(zf.infolist()) == 18
    with zipfile.ZipFile(SIMULATOR_KLIB) as zf:
        simulator_manifest = parse_manifest(zf.read("default/manifest"))
        simulator_knm = [zf.read(f"default/linkdata/package_PPCommon/{i}_PPCommon.knm") for i in range(6)]
        assert len(zf.infolist()) == 18
    for manifest, target in [(device_manifest, DEVICE_TARGET), (simulator_manifest, SIMULATOR_TARGET)]:
        assert manifest["unique_name"] == DEPENDENCY_UNIQUE_NAME
        assert manifest["native_targets"] == target
        assert manifest["compiler_version"] == "2.2.20"
        assert manifest["staticLibraries"] == "libPPCommon_static.a"
    assert device_knm == simulator_knm

    fat = parse_fat(simulator_fat)
    fat_by_cpu = {x["cputype"]: x for x in fat}
    simulator_x86 = simulator_fat[
        fat_by_cpu[X86_64]["offset"]:fat_by_cpu[X86_64]["offset"] + fat_by_cpu[X86_64]["size"]
    ]
    simulator_arm = simulator_fat[
        fat_by_cpu[ARM64]["offset"]:fat_by_cpu[ARM64]["offset"] + fat_by_cpu[ARM64]["size"]
    ]
    assert sha256(simulator_x86) == SIMULATOR_X86_HASH
    assert sha256(simulator_arm) == SIMULATOR_ARM_HASH

    slices: dict[str, dict[str, object]] = {
        "device-arm64": {"archive": device_archive, "archive_offset": 0, "expected_cpu": ARM64},
        "simulator-arm64": {
            "archive": simulator_arm,
            "archive_offset": fat_by_cpu[ARM64]["offset"],
            "expected_cpu": ARM64,
        },
        "simulator-x86_64": {
            "archive": simulator_x86,
            "archive_offset": fat_by_cpu[X86_64]["offset"],
            "expected_cpu": X86_64,
        },
    }
    for slice_name, row in slices.items():
        members = parse_ar(row["archive"])
        assert len(members) == 9
        objects = [m for m in members if not str(m["name"]).startswith("__.SYMDEF")]
        assert {str(m["name"]) for m in objects} == OBJECT_NAMES
        by_name: dict[str, dict[str, object]] = {}
        for member in objects:
            macho = parse_macho64(member["data"])
            assert macho["cputype"] == row["expected_cpu"], (slice_name, member["name"])
            enriched = dict(member)
            enriched["macho"] = macho
            by_name[str(member["name"])] = enriched
        row["members"] = members
        row["by_name"] = by_name

    return slices, {
        "device_info": device_info,
        "simulator_info": simulator_info,
        "fat": fat,
        "device_cstub": device_cstub,
        "simulator_cstub": simulator_cstub,
        "knm": device_knm,
    }


def build_symbol_indexes(slices: dict[str, dict[str, object]]) -> tuple[dict, dict]:
    definitions: dict[str, dict[str, list[dict[str, object]]]] = {}
    undefined: dict[str, dict[str, list[dict[str, object]]]] = {}
    for slice_name, row in slices.items():
        definitions[slice_name] = {}
        undefined[slice_name] = {}
        for member_name, member in sorted(row["by_name"].items()):
            for symbol in member["macho"]["symbols"]:
                item = {"member": member_name, "symbol": symbol, "macho": member["macho"]}
                kind = symbol_kind(symbol)
                if kind in {"defined", "absolute"}:
                    definitions[slice_name].setdefault(str(symbol["name"]), []).append(item)
                elif kind in {"undefined", "prebound-undefined"}:
                    undefined[slice_name].setdefault(str(symbol["name"]), []).append(item)
    return definitions, undefined


def assert_symbol_unresolved(definitions: dict, symbol: str) -> None:
    found = {
        slice_name: [x["member"] for x in per_slice.get(symbol, [])]
        for slice_name, per_slice in definitions.items()
    }
    if any(found.values()):
        raise AssertionError(
            f"refusing unresolved/external classification for locally resolvable symbol {symbol}: {found}"
        )


def caller_records(slices: dict, slice_name: str, target: str) -> list[dict[str, object]]:
    result = []
    for member_name, member in sorted(slices[slice_name]["by_name"].items()):
        for relocation in text_relocations(member["data"], f"{slice_name}/{member_name}"):
            if relocation["target"] == target and is_direct_call(relocation):
                result.append({
                    "member": member_name,
                    "function": function_owner(member["macho"], int(relocation["offset"])),
                    **relocation,
                })
    return result


def direct_callees(slices: dict, slice_name: str, member_name: str, symbol: str) -> list[dict[str, object]]:
    member = slices[slice_name]["by_name"][member_name]
    return [
        r for r in function_relocations(member["data"], symbol, f"{slice_name}/{member_name}")
        if is_direct_call(r)
    ]


def all_occurrences(data: bytes, needle: bytes) -> list[int]:
    result = []
    start = 0
    while True:
        pos = data.find(needle, start)
        if pos < 0:
            return result
        result.append(pos)
        start = pos + 1


def bitcode_call_records(block: str) -> list[dict[str, int]]:
    return [
        {"type": int(type_id), "delta": int(delta)}
        for type_id, delta in re.findall(r"<INST_CALL .*? op2=(\d+) op3=(\d+) ", block)
    ]


def bitcode_evidence(data: bytes, label: str) -> dict[str, object]:
    dump = temporary_tool_output("llvm-bcanalyzer", ["-dump"], data, label, ".bc")
    rows = []
    for line in dump.splitlines():
        match = re.match(r"^  <FUNCTION op0=(\d+) op1=(\d+) op2=(\d+) op3=\d+ op4=(\d+) ", line)
        if match:
            rows.append({
                "offset": int(match.group(1)),
                "length": int(match.group(2)),
                "type": int(match.group(3)),
                "prototype": int(match.group(4)),
                "raw": line.strip(),
            })
    assert len(rows) == 114
    first_expected = b"PPCollectionSimple_unixTime"
    candidates = []
    for pos in all_occurrences(data, first_expected):
        base = pos - rows[0]["offset"]
        if base < 0:
            continue
        names = []
        okay = True
        for row in rows:
            part = data[base + row["offset"]:base + row["offset"] + row["length"]]
            try:
                name = part.decode("ascii")
            except UnicodeDecodeError:
                okay = False
                break
            if not name or any(ord(c) < 32 for c in name):
                okay = False
                break
            names.append(name)
        if okay and names[10] == "PPCollection_createAudioTimeline" and names[110].endswith("wrapper61"):
            candidates.append((base, names))
    assert len(candidates) == 1, (label, [hex(x[0]) for x in candidates])
    base, names = candidates[0]
    first_id_match = re.search(r"^    <FNENTRY abbrevid=8 op0=(\d+) ", dump, re.MULTILINE)
    assert first_id_match and int(first_id_match.group(1)) == 78
    for index, (row, name) in enumerate(zip(rows, names)):
        row["name"] = name
        row["value_id"] = 78 + index

    blocks = []
    lines = dump.splitlines()
    active: list[str] | None = None
    for line in lines:
        if line.startswith("  <FUNCTION_BLOCK"):
            assert active is None
            active = [line]
        elif active is not None:
            active.append(line)
            if line == "  </FUNCTION_BLOCK>":
                blocks.append("\n".join(active))
                active = None
    definitions = [row for row in rows if row["prototype"] == 0]
    assert len(blocks) == len(definitions)
    block_by_name = {row["name"]: block for row, block in zip(definitions, blocks)}
    assert len(block_by_name) == len(definitions)
    row_by_name = {str(row["name"]): row for row in rows}
    assert len(row_by_name) == len(rows)

    is_device = label.startswith("device-")
    relevant_names: set[str] = set()
    bridge_records: list[dict[str, object]] = []
    for key, number, wrapper, helper, native, device_current in CSTUB_BRIDGES:
        target = row_by_name[native]
        assert target["prototype"] == 1, (label, native)
        expected_current = device_current + (0 if is_device else 1)
        knifunptr = f"knifunptr_PPCommon{number}_{helper or native}"
        for role, caller in [("knifunptr-wrapper", wrapper)] + (
            [("simple-helper", helper)] if helper is not None else []
        ):
            caller_row = row_by_name[caller]
            assert caller_row["prototype"] == 0, (label, caller)
            block = block_by_name[caller]
            expected_delta = expected_current - int(target["value_id"])
            matches = [
                call for call in bitcode_call_records(block)
                if call["type"] == int(target["type"]) and call["delta"] == expected_delta
            ]
            assert len(matches) == 1, (label, caller, native, matches)
            bridge_records.append({
                "key": key,
                "number": number,
                "knifunptr": knifunptr,
                "role": role,
                "caller": caller,
                "caller_value_id": int(caller_row["value_id"]),
                "target": native,
                "target_value_id": int(target["value_id"]),
                "target_type": int(target["type"]),
                "current_value_id": expected_current,
                "encoded_delta": expected_delta,
                "block": block,
            })
            relevant_names.add(caller)
        relevant_names.add(native)
    relevant_rows = [row for row in rows if row["name"] in relevant_names]
    assert {row["name"] for row in relevant_rows} == relevant_names
    return {
        "dump": dump,
        "strtab_base": base,
        "rows": rows,
        "relevant_rows": relevant_rows,
        "bridge_records": bridge_records,
    }


def canonical_phase2_call_evidence() -> dict[str, object]:
    """Re-read the exact canonical PPCollection bodies at the trace boundary.

    The audited Phase-2 decoder is used as a read-only wire-format library.
    Before it sees an extracted file, every required IR file is compared to
    the corresponding member of each pinned canonical KLIB, and the two target
    members are required to be byte-identical.
    """
    module_name = "ppcommon_reconciled_phase2_decoder"
    spec = importlib.util.spec_from_file_location(module_name, PHASE2_DECODER)
    assert spec is not None and spec.loader is not None
    phase2 = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = phase2
    try:
        spec.loader.exec_module(phase2)
    finally:
        sys.modules.pop(module_name, None)

    per_target: dict[str, dict[str, bytes]] = {}
    selections = [
        ("device", CANONICAL_DEVICE_KLIB, CANONICAL_DEVICE_EXTRACTED),
        ("simulator", CANONICAL_SIMULATOR_KLIB, CANONICAL_SIMULATOR_EXTRACTED),
    ]
    for target, klib, extracted in selections:
        members: dict[str, bytes] = {}
        with zipfile.ZipFile(klib) as zf:
            assert zf.testzip() is None
            for relative in phase2.RELEVANT_FILES:
                member_name = "default/" + relative
                assert zf.namelist().count(member_name) == 1
                member = zf.read(member_name)
                extracted_member = extracted / relative
                assert extracted_member.is_file()
                assert extracted_member.read_bytes() == member
                members[relative] = member
        per_target[target] = members
    assert per_target["device"] == per_target["simulator"]

    ir_root = CANONICAL_DEVICE_EXTRACTED / "ir"
    resolver, _signatures, _functions, _properties, _anonymous, _records = phase2.declaration_catalog(ir_root, 27)
    expected = [
        ("phase2.collection_parse", 7, "PPCommon.PPCollection_createFromBinaryData", 137694),
        ("phase2.audio_free", 12, "PPCommon.PPCollection_freeAudioTimeline", 139972),
        ("phase2.unix_time", 13, "PPCommon.PPCollectionSimple_unixTime", 140635),
        ("phase2.button_sequence", 13, "PPCommon.PPCollectionSimple_buttonPressSequenceString", 140816),
        ("phase2.lifetime_count", 13, "PPCommon.PPCollectionSimple_lifetimeCollectionCount", 141010),
        ("phase2.audio_timeline", 13, "PPCommon.PPCollectionSimple_createAudioTimeline", 141211),
        ("phase2.collection_free", 13, "PPCommon.PPCollection_free", 141662),
    ]
    results: dict[str, dict[str, object]] = {}
    body_cache: dict[int, tuple[object, object, list[object]]] = {}
    for key, body_id, signature, expected_offset in expected:
        if body_id not in body_cache:
            blob, root = phase2.body(ir_root, 27, body_id)
            body_cache[body_id] = (blob, root, phase2.calls(root, resolver))
        blob, _root, call_rows = body_cache[body_id]
        call = phase2.one_call(call_rows, signature, expected_offset)
        results[key] = {
            "body_id": body_id,
            "body_start": int(blob.offset),
            "body_end": int(blob.end),
            "signature": signature,
            "call_start": int(call.offset),
            "call_end": int(call.end_offset),
        }
    assert set(results) == {row[0] for row in TRACE_REFERENCES if row[0].startswith("phase2.")}
    assert {
        body_id: (int(blob.offset), int(blob.end))
        for body_id, (blob, _root, _calls) in body_cache.items()
    } == {
        7: (137576, 137920),
        12: (139371, 140109),
        13: (140109, 141713),
    }
    return {
        "calls": results,
        "member_hashes": {
            relative: sha256(data) for relative, data in sorted(per_target["device"].items())
        },
    }


def mix_bits32(value: int) -> int:
    mask = 0xFFFFFFFF
    value = (value + ((value << 12) & mask) + 0x7ED55D16) & mask
    value ^= value >> 19
    value ^= 0xC761C23C
    value = (value + ((value << 5) & mask)) & mask
    left = (value + 0xE9F8CC1D) & mask
    right = (0xACCF6200 + ((value << 9) & mask)) & mask
    value = left ^ right
    value = (value + ((value << 3) & mask) + 0xFD7046C5) & mask
    value ^= value >> 16
    value ^= 0xB55A4F09
    return value & mask


def user_fingerprint(uid: bytes) -> int:
    assert len(uid) <= 132
    scratch = (uid + b"\0" * 132)[:132]
    value = 0
    for offset in range(0, 132, 4):
        value ^= mix_bits32(int.from_bytes(scratch[offset:offset + 4], "little"))
    return value


def serialize_application_data(uid: bytes, timestamp: int) -> bytes:
    assert len(uid) <= 128 and 0 <= timestamp <= 0xFFFFFFFF
    user = (uid + b"\0" * 129)[:129]
    return struct.pack("<III129s", 1, user_fingerprint(user.split(b"\0", 1)[0]), timestamp, user)


def find_unique(data: bytes, needle: bytes, label: str) -> int:
    offsets = all_occurrences(data, needle)
    assert len(offsets) == 1, (label, offsets)
    return offsets[0]


def find_first_of(data: bytes, needle: bytes, label: str, expected_count: int) -> int:
    offsets = all_occurrences(data, needle)
    assert len(offsets) == expected_count, (label, offsets)
    return offsets[0]


def semantic_assertions(
    slices: dict,
    meta: dict,
    definitions: dict,
    undefined: dict,
    bitcode: dict[str, dict[str, object]],
    canonical_phase2: dict[str, object],
) -> dict[str, object]:
    for symbol in CLAIMED_UNRESOLVED:
        assert_symbol_unresolved(definitions, symbol)

    # Exhaustive unresolved-name closure: the fixed set is not a hand-picked
    # call list.  It must equal the union obtained after resolving every
    # undefined name against all eight members in each exact slice.
    external_by_slice = {
        slice_name: {
            symbol for symbol in per_slice
            if not definitions[slice_name].get(symbol)
        }
        for slice_name, per_slice in undefined.items()
    }
    assert set().union(*external_by_slice.values()) == CLAIMED_UNRESOLVED
    assert external_by_slice["device-arm64"] == CLAIMED_UNRESOLVED - {"_memset"}
    assert external_by_slice["simulator-arm64"] == CLAIMED_UNRESOLVED - {"_memset"}
    assert external_by_slice["simulator-x86_64"] == CLAIMED_UNRESOLVED - {"_bzero"}

    # Every trace reference resolves exactly once per complete slice map.
    for _key, _canonical, expected_member, symbol in TRACE_REFERENCES:
        for slice_name in slices:
            found = definitions[slice_name].get(symbol, [])
            assert len(found) == 1 and found[0]["member"] == expected_member, (slice_name, symbol, found)

    # Canonical call sites, KLIB knifunptr identities, cstub relative-value
    # calls, and Mach-O ABI symbols form one explicit bridge for every root.
    trace_by_key = {key: (canonical, member, symbol) for key, canonical, member, symbol in TRACE_REFERENCES}
    assert len(trace_by_key) == len(TRACE_REFERENCES) == len(CSTUB_BRIDGES)
    bridge_offsets: dict[str, int] = {}
    knm3 = meta["knm"][3]
    for key, number, _wrapper, helper, native, _device_current in CSTUB_BRIDGES:
        canonical, _member, macho_symbol = trace_by_key[key]
        assert macho_symbol == "_" + native
        api = helper or native
        literal = f"knifunptr_PPCommon{number}_{api}"
        offset = find_unique(knm3, literal.encode(), literal)
        bridge_offsets[key] = offset
        assert canonical.rsplit(".", 1)[-1] == api
    assert len(bridge_offsets) == len(CSTUB_BRIDGES)
    for target, evidence in bitcode.items():
        records = evidence["bridge_records"]
        by_key: dict[str, list[dict[str, object]]] = {}
        for record in records:
            by_key.setdefault(str(record["key"]), []).append(record)
        assert set(by_key) == set(trace_by_key), (target, set(by_key) ^ set(trace_by_key))
        for key, number, wrapper, helper, native, device_current in CSTUB_BRIDGES:
            rows = by_key[key]
            assert {str(row["caller"]) for row in rows} == ({wrapper, helper} if helper else {wrapper})
            assert {str(row["target"]) for row in rows} == {native}
            expected_current = device_current + (0 if target == "device" else 1)
            assert {int(row["current_value_id"]) for row in rows} == {expected_current}
            assert {int(row["number"]) for row in rows} == {number}

    assert set(canonical_phase2["calls"]) == {
        key for key in trace_by_key if key.startswith("phase2.")
    }
    for key, call in canonical_phase2["calls"].items():
        assert call["signature"] == trace_by_key[key][0]

    # Every selected implementation/helper is present in all slices.
    for _key, member, symbol in FUNCTIONS:
        for slice_name in slices:
            assert symbol_record(slices[slice_name]["by_name"][member]["data"], symbol) is not None

    # Starting from all fourteen canonical native roots, recurse across every
    # direct branch relocation that resolves in the complete slice map.  The
    # exact 27-function closure includes all four cold assertion helpers.  Five
    # additional selected functions are explicitly adjacent/inlined rather
    # than mislabeled as branch-reachable.
    expected_closure = {
        FUNCTION_BY_KEY[key] for key in FUNCTION_BY_KEY if key not in ADJACENT_FUNCTION_KEYS
    }
    trace_closure: dict[str, dict[str, object]] = {}
    roots = {(member, symbol) for _key, _canonical, member, symbol in TRACE_REFERENCES}
    for slice_name in slices:
        reached: set[tuple[str, str]] = set()
        pending = sorted(roots)
        local_edges: list[dict[str, object]] = []
        external_edges: list[dict[str, object]] = []
        while pending:
            member, symbol = pending.pop(0)
            if (member, symbol) in reached:
                continue
            reached.add((member, symbol))
            for relocation in direct_callees(slices, slice_name, member, symbol):
                target = str(relocation["target"])
                local = definitions[slice_name].get(target, [])
                if local:
                    assert len(local) == 1, (slice_name, target, local)
                    target_pair = (str(local[0]["member"]), target)
                    local_edges.append({
                        "caller_member": member,
                        "caller": symbol,
                        "offset": int(relocation["offset"]),
                        "type": str(relocation["type"]),
                        "target_member": target_pair[0],
                        "target": target,
                    })
                    if target_pair not in reached:
                        pending.append(target_pair)
                else:
                    assert target in CLAIMED_UNRESOLVED, (slice_name, member, symbol, target)
                    assert_symbol_unresolved(definitions, target)
                    external_edges.append({
                        "caller_member": member,
                        "caller": symbol,
                        "offset": int(relocation["offset"]),
                        "type": str(relocation["type"]),
                        "target": target,
                    })
        assert reached == expected_closure, (
            slice_name,
            sorted(expected_closure - reached),
            sorted(reached - expected_closure),
        )
        trace_closure[slice_name] = {
            "reached": sorted(reached),
            "local_edges": sorted(local_edges, key=lambda x: (
                str(x["caller_member"]), str(x["caller"]), int(x["offset"]), str(x["target"])
            )),
            "external_edges": sorted(external_edges, key=lambda x: (
                str(x["caller_member"]), str(x["caller"]), int(x["offset"]), str(x["target"])
            )),
        }

    # The selected internal call multiset is architecture invariant.  Runtime
    # lowering may differ (for example bzero vs memset or vector copy vs memcpy).
    internal_calls: dict[tuple[str, str], list[str]] = {}
    for key, member, symbol in FUNCTIONS:
        for slice_name in slices:
            calls = direct_callees(slices, slice_name, member, symbol)
            internal_calls[(slice_name, key)] = sorted(
                str(r["target"]) for r in calls if definitions[slice_name].get(str(r["target"]))
            )
        baseline = internal_calls[("device-arm64", key)]
        assert internal_calls[("simulator-arm64", key)] == baseline, key
        assert internal_calls[("simulator-x86_64", key)] == baseline, key

    # Direct record-dispatch evidence: lJTI0_0 has one byte per code 1..84.
    parsing = slices["device-arm64"]["by_name"]["PPParsing.o"]
    jump = next(s for s in parsing["macho"]["symbols"] if s["name"] == "lJTI0_0")
    jump_section = symbol_section(parsing["macho"], jump)
    assert jump_section is not None and jump_section["sectname"] == "__const"
    jump_offset = symbol_file_offset(parsing["macho"], jump)
    assert jump_offset is not None
    table = parsing["data"][jump_offset:jump_offset + 84]
    assert len(table) == 84
    cases = {code: 0x1C8 + table[code - 1] * 4 for code in range(1, 85)}
    assert {code: cases[code] for code in (2, 53, 80, 81, 82, 83, 84)} == {
        2: 0x1D8,
        53: 0x3B8,
        80: 0x3C8,
        81: 0x3D8,
        82: 0x3E8,
        83: 0x3F8,
        84: 0x408,
    }
    parser_record = symbol_record(parsing["data"], "_GSParseRecordsInRawData")
    assert parser_record is not None
    parser_text = disassembly(
        parsing["data"], "device-arm64/PPParsing.o", parser_record["start"], parser_record["end"]
    )
    for needle in [
        "subs\tx8, x2, #3",
        "ldrb\tw9, [x1, #3]",
        "lsl\tx9, x9, #16",
        "ldurh\tw9, [x1, #1]",
        "ldrb\tw8, [x10], #1",
        "sub\tw7, w8, #1",
        "cmp\tw7, #83",
        "ldr\tw8, [x10]",
        "ldrh\tw8, [x10]",
    ]:
        assert needle in parser_text, needle

    # Pin the exact cinterop structure declarations used to interpret the
    # disassembly.  Linkdata is identical between target publications.
    knm0, knm1, knm3 = meta["knm"][0], meta["knm"][1], meta["knm"][3]
    structures = {
        "multipart": b"struct  { unsigned short size; unsigned int startIndex; unsigned char isMultiPart; unsigned char isFinalPart; } __attribute__((packed))",
        "ring_user": b"struct  { char uid[129]; }",
        "ring_application": b"struct  { unsigned int fingerprint; unsigned int timestamp; struct  { char uid[129]; } user; }",
        "audio_result": b"struct  { unsigned int collectionStartIndex; unsigned int sampleRateHz; unsigned long sampleCount; void* samples; char isMultiPart; char isFinalPart; }",
        "raw_records_audio_tail": b"void* buttonPressSequence; void* uncompressedAudioData; void* compressedAudioData; void* collectionMultiPartInfo; void* lifetimeCollectionCount;",
        "utc": b"struct  { unsigned short size; unsigned int seconds; unsigned char padding[2]; } __attribute__((packed))",
        "swing_time_correction": b"struct  { unsigned short size; unsigned int diff; } __attribute__((packed))",
        "button_sequence": b"struct  { unsigned short size; unsigned int sequence; unsigned int count; } __attribute__((packed))",
        "lifetime_count": b"struct  { unsigned short size; unsigned int count; } __attribute__((packed))",
    }
    structure_locations = {
        "multipart": (0, find_unique(knm0, structures["multipart"], "multipart")),
        "ring_user": (1, find_first_of(knm1, structures["ring_user"], "ring_user", 2)),
        "ring_application": (1, find_unique(knm1, structures["ring_application"], "ring_application")),
        "audio_result": (1, find_first_of(knm1, structures["audio_result"], "audio_result", 2)),
        "raw_records_audio_tail": (0, find_unique(knm0, structures["raw_records_audio_tail"], "raw_records_audio_tail")),
        "utc": (0, find_unique(knm0, structures["utc"], "utc")),
        "swing_time_correction": (0, find_unique(knm0, structures["swing_time_correction"], "swing_time_correction")),
        "button_sequence": (0, find_unique(knm0, structures["button_sequence"], "button_sequence")),
        "lifetime_count": (0, find_unique(knm0, structures["lifetime_count"], "lifetime_count")),
    }

    # Decode the top-level constants that name the exact native parser cases
    # used by the continued trace.  Extension field 173 contains a signed
    # scalar in field 2; Kotlin metadata encodes it with protobuf ZigZag.
    top_fields = protobuf_fields(knm3)
    string_table_field = protobuf_one(top_fields, 1, 2)
    package_field = protobuf_one(top_fields, 3, 2)
    string_fields = [
        field for field in protobuf_fields(
            string_table_field["value"], int(string_table_field["value_offset"])
        )
        if field["number"] == 1 and field["wire"] == 2
    ]
    properties = [
        field for field in protobuf_fields(package_field["value"], int(package_field["value_offset"]))
        if field["number"] == 4 and field["wire"] == 2
    ]
    wanted_enums = {
        "SWING_UTC": 2,
        "SWING_TIME_CORRECTION": 53,
        "UNCOMPRESSED_16BIT_AUDIO": 80,
        "COMPRESSED_16BIT_AUDIO": 81,
        "COLLECTION_MULTI_PART_INFO": 82,
        "BUTTON_PRESS_SEQUENCE": 83,
        "LIFETIME_COLLECTION_COUNT": 84,
    }
    enum_metadata: dict[int, dict[str, object]] = {}
    for property_field in properties:
        property_fields = protobuf_fields(property_field["value"], int(property_field["value_offset"]))
        name_id_field = protobuf_one(property_fields, 2, 0)
        name_id = int(name_id_field["value"])
        assert 0 <= name_id < len(string_fields)
        name_field = string_fields[name_id]
        name = name_field["value"].decode("utf-8")
        if name not in wanted_enums:
            continue
        extension = protobuf_one(property_fields, 173, 2)
        extension_fields = protobuf_fields(extension["value"], int(extension["value_offset"]))
        encoded_field = protobuf_one(extension_fields, 2, 0)
        encoded = int(encoded_field["value"])
        signed_value = (encoded >> 1) ^ -(encoded & 1)
        code = wanted_enums[name]
        assert signed_value == code, (name, encoded, signed_value)
        enum_metadata[code] = {
            "name": name,
            "name_id": name_id,
            "name_offset": name_field["value_offset"],
            "property_offset": property_field["value_offset"],
            "property_end": property_field["end_offset"],
            "encoded_value": encoded,
        }
    assert set(enum_metadata) == {2, 53, 80, 81, 82, 83, 84}

    # Constants and field accesses are asserted against actual disassembly.
    arm_audio_data = slices["device-arm64"]["by_name"]["PPCollection.o"]["data"]
    assert find_unique(arm_audio_data, struct.pack("<d", 1000.0), "device time divisor") >= 0
    assert find_unique(arm_audio_data, b"long \0", "device long token") >= 0
    assert find_unique(arm_audio_data, b"short \0", "device short token") >= 0
    arm_collection_checks = {
        "_PPCollection_unixTime": [
            "ldur\tx8, [x0, #41]",
            "cmp\tw9, #4",
            "ldur\ts0, [x8, #2]",
            "ldur\tw8, [x8, #2]",
            "rev\tw8, w8",
            "fdiv\td0, d0, d1",
            "ldur\tx8, [x0, #249]",
            "add\tw9, w8, #1",
            "mov\tw8, #64679",
            "movk\tw8, #20033, lsl #16",
        ],
        "_PPCollection_buttonPressSequenceString": [
            "add\tx8, x0, #257",
            "ldur\tw20, [x8, #2]",
            "ldur\tw21, [x8, #6]",
            "lsl\tw9, w24, w9",
            "ands\tw9, w9, w20",
            "csel\tx1, x27, x26, eq",
        ],
        "_PPCollection_lifetimeCollectionCount": [
            "add\tx8, x0, #289",
            "ldur\tw8, [x20, #2]",
            "str\tw8, [x19, #8]",
        ],
    }
    for symbol, needles in arm_collection_checks.items():
        record = symbol_record(arm_audio_data, symbol)
        assert record is not None
        text = disassembly(arm_audio_data, "device-arm64/PPCollection.o", record["start"], record["end"])
        for needle in needles:
            assert needle in text, (symbol, needle)

    arm_audio_rec = symbol_record(arm_audio_data, "_PPCollection_createAudioTimeline")
    assert arm_audio_rec is not None
    arm_audio = disassembly(arm_audio_data, "device-arm64/PPCollection.o", arm_audio_rec["start"], arm_audio_rec["end"])
    for needle in [
        "add\tx8, x20, #265",
        "ldr\tx25, [x8]",
        "ldr\tx25, [x8, #8]",
        "ldur\tw2, [x25, #5]",
        "sub\tx8, x8, #72",
        "add\tx1, x25, #13",
        "ldur\tw8, [x25, #9]",
        "cmp\tw0, #3",
        "mov\tw0, #3392",
        "movk\tw0, #3, lsl #16",
    ]:
        assert needle in arm_audio, needle

    x86_audio_data = slices["simulator-x86_64"]["by_name"]["PPCollection.o"]["data"]
    assert find_unique(x86_audio_data, struct.pack("<d", 1000.0), "x86 time divisor") >= 0
    assert find_unique(x86_audio_data, b"long \0", "x86 long token") >= 0
    assert find_unique(x86_audio_data, b"short \0", "x86 short token") >= 0
    x86_collection_checks = {
        "_PPCollection_unixTime": [
            "41(%rsi)",
            "cmpw\t$4, (%rcx)",
            "bswapl\t%ecx",
            "divsd",
            "249(%rsi)",
            "$1312947367",
        ],
        "_PPCollection_buttonPressSequenceString": [
            "257(%rdi)",
            "2(%rax)",
            "6(%rax)",
            "cmoveq",
        ],
        "_PPCollection_lifetimeCollectionCount": [
            "289(%rsi)",
            "2(%r14)",
            "8(%rbx)",
        ],
    }
    for symbol, needles in x86_collection_checks.items():
        record = symbol_record(x86_audio_data, symbol)
        assert record is not None
        text = disassembly(x86_audio_data, "simulator-x86_64/PPCollection.o", record["start"], record["end"])
        for needle in needles:
            assert needle in text, (symbol, needle)
    x86_audio_rec = symbol_record(x86_audio_data, "_PPCollection_createAudioTimeline")
    assert x86_audio_rec is not None
    x86_audio = disassembly(x86_audio_data, "simulator-x86_64/PPCollection.o", x86_audio_rec["start"], x86_audio_rec["end"])
    for needle in ["281(%r14)", "265(%r14)", "273(%r14)", "5(%rsi)", "13", "$200000", "$100000"]:
        assert needle in x86_audio, needle

    # Guard the DD-Rice interpretation with the exact device instructions for
    # MSB-first bit reading, high/low parameter nibbles, status 3, and the two
    # 16-bit accumulators used to reconstruct each output sample.
    rice_data = slices["device-arm64"]["by_name"]["DDRiceCompression.o"]["data"]
    rice_checks = {
        "_DDRiceDecompressionDecoder_readBit": [
            "mov\tw10, #7",
            "sub\tw10, w10, w11",
            "lsr\tw8, w9, w10",
            "and\tw0, w8, #0x1",
            "mov\tw0, #255",
        ],
        "_DDRiceDecompressionChannel_decodeDiff": [
            "cmp\tw23, w8, lsr #4",
            "and\tx8, x8, #0xf",
            "mov\tw9, #16",
            "sub\tw24, w9, w8",
            "mov\tw0, #3",
        ],
        "_DDRiceDecompressionChannel_nextWord": [
            "ldrh\tw8, [x0, #18]",
            "strh\tw8, [x0, #18]",
            "ldrh\tw9, [x0, #16]",
            "strh\tw8, [x0, #16]",
            "and\tx9, x9, #0xf",
            "lsl\tw8, w8, w9",
            "and\tw0, w8, #0xffff",
        ],
    }
    for symbol, needles in rice_checks.items():
        record = symbol_record(rice_data, symbol)
        assert record is not None
        text = disassembly(rice_data, "device-arm64/DDRiceCompression.o", record["start"], record["end"])
        for needle in needles:
            assert needle in text, (symbol, needle)

    x86_rice_data = slices["simulator-x86_64"]["by_name"]["DDRiceCompression.o"]["data"]
    x86_rice_checks = {
        "_DDRiceDecompressionDecoder_readBit": [
            "movb\t$7, %sil",
            "subb\t%cl, %sil",
            "btl\t%eax, %edx",
            "movb\t$-1, %dl",
        ],
        "_DDRiceDecompressionChannel_decodeDiff": [
            "shrb\t$4, %al",
            "andl\t$15, %r14d",
            "movl\t$16, %r13d",
            "movl\t$3, %ecx",
        ],
        "_DDRiceDecompressionChannel_nextWord": [
            "addw\t18(%rdi), %si",
            "movw\t%si, 18(%rdi)",
            "addw\t16(%rdi), %si",
            "movw\t%si, 16(%rdi)",
            "andb\t$15, %cl",
            "shll\t%cl, %esi",
        ],
    }
    for symbol, needles in x86_rice_checks.items():
        record = symbol_record(x86_rice_data, symbol)
        assert record is not None
        text = disassembly(x86_rice_data, "simulator-x86_64/DDRiceCompression.o", record["start"], record["end"])
        for needle in needles:
            assert needle in text, (symbol, needle)

    ring_data = slices["device-arm64"]["by_name"]["PPRingApplicationData.o"]["data"]
    mix_record = symbol_record(ring_data, "_mixBits32")
    assert mix_record is not None
    mix_text = disassembly(ring_data, "device-arm64/PPRingApplicationData.o", mix_record["start"], mix_record["end"])
    for needle in [
        "add\tw8, w0, w0, lsl #12",
        "mov\tw9, #23830",
        "movk\tw9, #32469, lsl #16",
        "mov\tw9, #49724",
        "movk\tw9, #51041, lsl #16",
        "add\tw8, w8, w8, lsl #5",
        "mov\tw9, #52253",
        "movk\tw9, #59896, lsl #16",
        "mov\tw10, #25088",
        "movk\tw10, #44239, lsl #16",
        "add\tw8, w10, w8, lsl #9",
        "add\tw8, w8, w8, lsl #3",
        "mov\tw9, #18117",
        "movk\tw9, #64880, lsl #16",
        "eor\tw8, w8, w8, lsr #16",
        "mov\tw9, #20233",
        "movk\tw9, #46426, lsl #16",
    ]:
        assert needle in mix_text, needle
    ring_checks = {
        "__fingerprint": ["mov\tw2, #132", "cmp\tx8, #132"],
        "_PPRingApplicationData_serializedSize": ["mov\tw0, #141"],
        "_PPRingApplicationData_fingerprintMatchesUserId": ["tst\tw8, #0xffff"],
        "_PPRingApplicationData_fingerprintMatchesFailsafe": ["#57005"],
        "_PPRingApplicationData_hasUser": ["mov\tw0, #1"],
        "_PPRingApplicationData_init": ["stp\tw0, w19, [x21]", "strb\tw8, [x21, #136]"],
        "_PPRingUser_init": ["mov\tw2, #129"],
        "__serialize_v1": [
            "mov\tw8, #1",
            "str\tw8, [sp, #8]",
            "ldr\td0, [x21], #8",
            "stur\td0, [sp, #12]",
            "cmp\tx8, #141",
            "mov\tw2, #129",
        ],
        "__deserialize_v1": [
            "cmp\tx2, #141",
            "cmp\tw8, #1",
            "ldur\td0, [x1, #4]",
            "add\tx1, x1, #12",
            "mov\tw2, #129",
        ],
    }
    for symbol, needles in ring_checks.items():
        record = symbol_record(ring_data, symbol)
        assert record is not None
        text = disassembly(ring_data, "device-arm64/PPRingApplicationData.o", record["start"], record["end"])
        for needle in needles:
            assert needle in text, (symbol, needle)

    x86_ring_data = slices["simulator-x86_64"]["by_name"]["PPRingApplicationData.o"]["data"]
    x86_ring_checks = {
        "_mixBits32": [
            "$2127912214",
            "$3345072700",
            "$3925396509",
            "$2899272192",
            "$4251993797",
            "$3042594569",
        ],
        "__serialize_v1": [
            "movl\t$1, -184(%rbp)",
            "cmpq\t$128, %rax",
            "movl\t$129, %edx",
            "cmpq\t$141, (%rbx)",
            "movl\t$141, %edx",
        ],
        "__deserialize_v1": [
            "cmpq\t$141, %rdx",
            "cmpl\t$1, (%rsi)",
            "movq\t4(%rsi), %rax",
            "addq\t$12, %rsi",
            "movl\t$129, %edx",
        ],
    }
    for symbol, needles in x86_ring_checks.items():
        record = symbol_record(x86_ring_data, symbol)
        assert record is not None
        text = disassembly(x86_ring_data, "simulator-x86_64/PPRingApplicationData.o", record["start"], record["end"])
        for needle in needles:
            assert needle in text, (symbol, needle)

    # Derived pseudocode tests guard the mechanically transcribed constants and
    # serialized byte layout; they are not native execution.
    vectors = {
        "empty": user_fingerprint(b""),
        "user": user_fingerprint(b"user"),
        "example-user": user_fingerprint(b"example-user"),
    }
    assert vectors == {
        "empty": 0x6B4ED927,
        "user": 0x87D324EB,
        "example-user": 0x4083AA75,
    }
    example = serialize_application_data(b"example-user", 0x12345678)
    assert len(example) == 141
    assert struct.unpack_from("<I", example, 0)[0] == 1
    assert struct.unpack_from("<I", example, 4)[0] == vectors["example-user"]
    assert struct.unpack_from("<I", example, 8)[0] == 0x12345678
    assert example[12:24] == b"example-user"
    assert sha256(example) == "129b8749533ebeb9860f1705a0202fb39eeabcc265a396a9cd703ca92d9708e7"

    return {
        "jump_table": table,
        "jump_cases": cases,
        "structure_locations": structure_locations,
        "structures": structures,
        "enum_metadata": enum_metadata,
        "bridge_offsets": bridge_offsets,
        "external_by_slice": external_by_slice,
        "trace_closure": trace_closure,
        "internal_calls": internal_calls,
        "fingerprint_vectors": vectors,
        "serialized_example": example,
    }


def generate_raw() -> str:
    slices, meta = build_slices()
    definitions, undefined = build_symbol_indexes(slices)
    bitcode = {
        "device": bitcode_evidence(meta["device_cstub"], "device-arm64/cstubs.bc"),
        "simulator": bitcode_evidence(meta["simulator_cstub"], "simulator-arm64/cstubs.bc"),
    }
    canonical_phase2 = canonical_phase2_call_evidence()
    semantic = semantic_assertions(
        slices,
        meta,
        definitions,
        undefined,
        bitcode,
        canonical_phase2,
    )

    out: list[str] = []
    out.append("PPCommon exact native semantic analysis raw output")
    out.append("scope=round_011 exact PPCommon device ARM64 and simulator ARM64/x86_64 only")
    out.append("trace=audited TransferComplete <- Phase2 PPCollection plus Phase3 registration/application-data references")
    out.append("network=none alternate_inputs=none final_report=out_of_scope")
    out.append("")
    out.append("== toolchain ==")
    out.append(f"python={run(['python3', '--version']).strip()}")
    out.append(f"llvm-objdump={tool_version('llvm-objdump')}")
    out.append(f"llvm-bcanalyzer={tool_version('llvm-bcanalyzer')}")
    out.append("")
    out.append("== pinned authoritative inputs ==")
    for path, expected in PINNED_FILES.items():
        out.append(f"input path={path} bytes={path.stat().st_size} sha256={expected}")
    out.append(f"component={ROOT_COMPONENT['group']}:{ROOT_COMPONENT['module']}:{ROOT_COMPONENT['version']}")
    out.append(f"dependency_unique_name={DEPENDENCY_UNIQUE_NAME}")
    out.append(f"device variant={DEVICE_VARIANT} target={DEVICE_TARGET} file={DEVICE_FILENAME}")
    out.append(f"simulator variant={SIMULATOR_VARIANT} target={SIMULATOR_TARGET} file={SIMULATOR_FILENAME}")
    out.append("")
    out.append("== exact archives and every member ==")
    for slice_name, row in slices.items():
        out.append(
            f"archive slice={slice_name} archive_offset=0x{int(row['archive_offset']):x} "
            f"bytes={len(row['archive'])} sha256={sha256(row['archive'])} "
            f"entries={len(row['members'])} object_members={len(row['by_name'])}"
        )
        for member in row["members"]:
            if str(member["name"]).startswith("__.SYMDEF"):
                out.append(
                    f"member slice={slice_name} name={member['name']} ar_header_offset=0x{int(member['header_offset']):x} "
                    f"object_offset=0x{int(member['object_offset']):x} bytes={len(member['data'])} "
                    f"sha256={sha256(member['data'])} kind=archive-index"
                )
                continue
            macho = row["by_name"][member["name"]]["macho"]
            text = macho["text"]
            out.append(
                f"member slice={slice_name} name={member['name']} ar_header_offset=0x{int(member['header_offset']):x} "
                f"object_offset=0x{int(member['object_offset']):x} bytes={len(member['data'])} "
                f"sha256={sha256(member['data'])} cputype=0x{int(macho['cputype']):08x} "
                f"text_address=0x{int(text['addr']):x} text_file_offset=0x{int(text['offset']):x} "
                f"text_size={int(text['size'])} text_reloc_offset=0x{int(text['reloff']):x} "
                f"text_reloc_count={int(text['nreloc'])}"
            )
    out.append("")
    out.append("== complete symbol maps ==")
    for slice_name, row in slices.items():
        total = sum(len(member["macho"]["symbols"]) for member in row["by_name"].values())
        out.append(
            f"symbol_census slice={slice_name} members=8 symbol_records={total} "
            f"definition_records={sum(len(v) for v in definitions[slice_name].values())} "
            f"unique_defined_names={len(definitions[slice_name])} "
            f"undefined_records={sum(len(v) for v in undefined[slice_name].values())} "
            f"unique_undefined_names={len(undefined[slice_name])}"
        )
        for member_name, member in sorted(row["by_name"].items()):
            out.append(f"symbol_member slice={slice_name} member={member_name} records={len(member['macho']['symbols'])}")
            for symbol in sorted(member["macho"]["symbols"], key=lambda s: int(s["index"])):
                section = symbol_section(member["macho"], symbol)
                section_name = "<none>" if section is None else f"{section['segname']},{section['sectname']}"
                file_offset = symbol_file_offset(member["macho"], symbol)
                out.append(
                    f"symbol slice={slice_name} member={member_name} table_index={symbol['index']} "
                    f"name={symbol['name']} kind={symbol_kind(symbol)} visibility={symbol_visibility(symbol)} "
                    f"n_type=0x{int(symbol['type']):02x} n_sect={int(symbol['sect'])} "
                    f"n_desc=0x{int(symbol['desc']):04x} section={section_name} "
                    f"value=0x{int(symbol['value']):x} file_offset="
                    + ("<none>" if file_offset is None else f"0x{file_offset:x}")
                )
    out.append("")
    out.append("== every undefined symbol resolved against each complete slice map ==")
    for slice_name in slices:
        for symbol in sorted(undefined[slice_name]):
            local = definitions[slice_name].get(symbol, [])
            out.append(
                f"undefined_resolution slice={slice_name} symbol={symbol} "
                f"referencing_members={','.join(sorted(x['member'] for x in undefined[slice_name][symbol]))} "
                f"classification={'local' if local else 'external'} local_definition_count={len(local)} "
                f"defining_members={','.join(sorted(x['member'] for x in local)) if local else '<none>'}"
            )
    out.append("")
    out.append("== audited trace anchors and cinterop-to-native mapping ==")
    for label, path in [
        ("phase2", PHASE2 / "PHASE2-EVIDENCE.md"),
        ("phase3", PHASE3 / "PHASE3-EVIDENCE.md"),
        ("hsl_native", HSL_NATIVE / "HSL-NATIVE-EVIDENCE.md"),
    ]:
        lines = path.read_text(encoding="utf-8").splitlines()
        for line_number, line in enumerate(lines, 1):
            if any(term in line for term in [
                "PPCollection_createFromBinaryData",
                "PPCollectionSimple_unixTime",
                "PPCollectionSimple_buttonPressSequenceString",
                "PPCollectionSimple_lifetimeCollectionCount",
                "PPCollectionSimple_createAudioTimeline",
                "PPRingUser_init",
                "PPRingApplicationData_init",
                "PPRingApplicationData_serializedSize",
                "PPRingApplicationData_serialize",
                "PPRingApplicationData_deserialize",
                "fingerprintMatchesUserId",
                "fingerprintMatchesFailsafe",
                "applicationDataUserId",
            ]):
                out.append(f"anchor source={label} path={path} line={line_number} text={line}")
    for relative, digest in canonical_phase2["member_hashes"].items():
        out.append(
            f"canonical_ir_member targets=device,simulator member=default/{relative} "
            f"byte_identical=true sha256={digest}"
        )
    for key, call in canonical_phase2["calls"].items():
        out.append(
            f"canonical_call key={key} source_index=27 "
            f"body_id={call['body_id']} body_bytes=[{call['body_start']},{call['body_end']}) "
            f"call_bytes=[{call['call_start']},{call['call_end']}) signature={call['signature']}"
        )
    for key, offset in sorted(semantic["bridge_offsets"].items()):
        bridge = next(row for row in CSTUB_BRIDGES if row[0] == key)
        _key, number, _wrapper, helper, native, _current = bridge
        out.append(
            f"knifunptr key={key} member=default/linkdata/package_PPCommon/3_PPCommon.knm "
            f"byte_offset=0x{offset:x} value=knifunptr_PPCommon{number}_{helper or native}"
        )
    for target, evidence in bitcode.items():
        cstub_hash = DEVICE_CSTUB_HASH if target == "device" else SIMULATOR_CSTUB_HASH
        out.append(
            f"cstub target={target} sha256={cstub_hash} "
            f"module_strtab_file_offset=0x{int(evidence['strtab_base']):x} function_records={len(evidence['rows'])}"
        )
        for row in evidence["relevant_rows"]:
            out.append(
                f"cstub_function target={target} value_id={row['value_id']} name={row['name']} "
                f"strtab_offset=0x{row['offset']:x} length={row['length']} llvm_type={row['type']} "
                f"is_declaration={str(row['prototype'] == 1).lower()} raw={row['raw']}"
            )
        for call in evidence["bridge_records"]:
            out.append(
                f"cstub_call_resolution target={target} key={call['key']} role={call['role']} "
                f"caller={call['caller']} caller_value_id={call['caller_value_id']} "
                f"relative_current_value_id={call['current_value_id']} encoded_delta={call['encoded_delta']} "
                f"callee_value_id={call['target_value_id']} callee={call['target']} "
                f"llvm_type={call['target_type']}"
            )
            out.append(
                f"--- cstub target={target} key={call['key']} role={call['role']} "
                f"function={call['caller']} complete block ---"
            )
            out.append(str(call["block"]))
    out.append("")
    out.append("== trace reference resolutions, callers, callees, sections, and offsets ==")
    for key, canonical, expected_member, symbol in TRACE_REFERENCES:
        for slice_name in slices:
            definition = definitions[slice_name][symbol][0]
            symbol_row = definition["symbol"]
            section = symbol_section(definition["macho"], symbol_row)
            record = symbol_record(slices[slice_name]["by_name"][expected_member]["data"], symbol)
            assert section is not None and record is not None
            callers = caller_records(slices, slice_name, symbol)
            out.append(
                f"trace_resolution slice={slice_name} key={key} canonical={canonical} native={symbol} "
                f"classification=local definition_count=1 member={expected_member} "
                f"section={section['segname']},{section['sectname']} symbol_address=0x{int(symbol_row['value']):x} "
                f"object_file_offset=0x{int(symbol_file_offset(definition['macho'], symbol_row)):x} "
                f"function_end=0x{int(record['end']):x} function_size={record['size']} "
                f"function_sha256={record['sha256']} archive_caller_count={len(callers)}"
            )
            for caller in callers:
                out.append(
                    f"trace_caller slice={slice_name} target={symbol} member={caller['member']} "
                    f"function={caller['function']} relocation_offset=0x{int(caller['offset']):x} type={caller['type']}"
                )
            for relocation in direct_callees(slices, slice_name, expected_member, symbol):
                target = str(relocation["target"])
                local = definitions[slice_name].get(target, [])
                out.append(
                    f"trace_callee slice={slice_name} caller={symbol} relocation_offset=0x{int(relocation['offset']):x} "
                    f"type={relocation['type']} target={target} classification={'local' if local else 'external'} "
                    f"definition_count={len(local)} defining_members="
                    f"{','.join(sorted(x['member'] for x in local)) if local else '<none>'}"
                )
    out.append("")
    out.append("== locally continued helper chain ==")
    for slice_name, closure in semantic["trace_closure"].items():
        out.append(
            f"trace_closure slice={slice_name} canonical_roots={len(set((m, s) for _k, _c, m, s in TRACE_REFERENCES))} "
            f"reachable_functions={len(closure['reached'])} selected_relevant_functions={len(FUNCTIONS)} "
            f"adjacent_or_inlined_functions={len(ADJACENT_FUNCTION_KEYS)}"
        )
        for edge in closure["local_edges"]:
            out.append(
                f"closure_edge slice={slice_name} caller={edge['caller_member']}::{edge['caller']} "
                f"relocation_offset=0x{int(edge['offset']):x} type={edge['type']} "
                f"target={edge['target_member']}::{edge['target']} classification=local"
            )
        for edge in closure["external_edges"]:
            out.append(
                f"closure_edge slice={slice_name} caller={edge['caller_member']}::{edge['caller']} "
                f"relocation_offset=0x{int(edge['offset']):x} type={edge['type']} "
                f"target={edge['target']} classification=external archive_definition_count=0"
            )
    for key, member, symbol in FUNCTIONS:
        for slice_name in slices:
            record = symbol_record(slices[slice_name]["by_name"][member]["data"], symbol)
            assert record is not None
            callers = caller_records(slices, slice_name, symbol)
            out.append(
                f"function slice={slice_name} key={key} member={member} symbol={symbol} "
                f"start=0x{record['start']:x} end=0x{record['end']:x} size={record['size']} "
                f"code_sha256={record['sha256']} callers={len(callers)} "
                f"internal_direct_calls={','.join(semantic['internal_calls'][(slice_name, key)]) or '<none>'}"
            )
            for caller in callers:
                out.append(
                    f"function_caller slice={slice_name} target={symbol} member={caller['member']} "
                    f"function={caller['function']} offset=0x{int(caller['offset']):x} type={caller['type']}"
                )
    out.append("")
    out.append("== framing, audio-record, and codec facts ==")
    for code, row in sorted(semantic["enum_metadata"].items()):
        out.append(
            f"enum_constant code={code} name={row['name']} member=default/linkdata/package_PPCommon/3_PPCommon.knm "
            f"name_id={row['name_id']} name_byte=0x{int(row['name_offset']):x} "
            f"property_bytes=[0x{int(row['property_offset']):x},0x{int(row['property_end']):x}) "
            f"protobuf_zigzag_encoded={row['encoded_value']}"
        )
    out.append(
        "collection_envelope_pseudocode=if len<3 error; if len>3 and byte[3]==0 require "
        "little_endian_u24(byte[0:3])==len and records begin at byte4; otherwise records begin at byte3 "
        "and require either big_endian_u24(byte[0:3])==len-3 or, when byte0==0xff, "
        "little_endian_u16(byte[1:3])==len-3"
    )
    out.append(
        "record_pseudocode=tag:u8; tags 1..84 use little_endian_u16 payloadLength except tags80/81 "
        "use little_endian_u32 payloadLength; stored pointer addresses the length field; cursor advances "
        "1+lengthFieldBytes+payloadLength"
    )
    out.append(
        "record code=2 enum=SWING_UTC parsed_field=GSRawDataRecords.UTC "
        "declared_layout=[payloadLength:u16le][seconds:u32le][padding:u8[2]]; when payloadLength==4 "
        "or both padding bytes are zero unixTime uses seconds, otherwise bytes2..7 are interpreted "
        "as u48be milliseconds and divided by 1000"
    )
    out.append(
        "record code=53 enum=SWING_TIME_CORRECTION parsed_field=GSRawDataRecords.swingTimeCorrection "
        "layout=[payloadLength:u16le][diff:u32le]; when present unixTime adds diff+1; final unixTime "
        "must be greater than 0x4e41fca7"
    )
    out.append(
        "record code=80 enum=UNCOMPRESSED_16BIT_AUDIO parsed_field=GSRawDataRecords.uncompressedAudioData "
        "layout=[payloadLength:u32le][sampleRateHz:u32le][samples:s16le[payloadLength-4]] "
        "result_sampleCount=(payloadLength-4)/2 behavior=direct_copy"
    )
    out.append(
        "record code=81 enum=COMPRESSED_16BIT_AUDIO parsed_field=GSRawDataRecords.compressedAudioData "
        "layout=[payloadLength:u32le][ddRiceParameters:u8][compressedBitCount:u32le]"
        "[sampleRateHz:u32le][msb_first_bitstream:ceil(compressedBitCount/8)] "
        "validation=(payloadLength-9)*8>=compressedBitCount"
    )
    out.append(
        "record code=82 enum=COLLECTION_MULTI_PART_INFO parsed_field=GSRawDataRecords.collectionMultiPartInfo "
        "layout=[payloadLength:u16le][startIndex:u32le][isMultiPart:u8][isFinalPart:u8]"
    )
    out.append(
        "record code=83 enum=BUTTON_PRESS_SEQUENCE parsed_field=GSRawDataRecords.buttonPressSequence "
        "layout=[payloadLength:u16le][sequence:u32le][count:u32le]"
    )
    out.append(
        "record code=84 enum=LIFETIME_COLLECTION_COUNT parsed_field=GSRawDataRecords.lifetimeCollectionCount "
        "layout=[payloadLength:u16le][count:u32le]"
    )
    out.append(
        "button_sequence_behavior=for count low-order bits of sequence, append 'long ' when the bit is 1 "
        "and 'short ' when it is 0, then NUL-terminate; the canonical PPCollection initializer converts "
        "the allocated C string and frees it"
    )
    out.append(
        "canonical_property_flow=PPCollection initializer invokes unixTime, buttonPressSequenceString, "
        "lifetimeCollectionCount, and createAudioTimeline on every successful native collection; the audited "
        "MultipartCollection.addPart consumes unixTime and buttonPressSequence plus the timeline, while the "
        "lifetime count property is initialized but is not an input to that TransferComplete aggregation path"
    )
    out.append(
        "ddrice_pseudocode=parameter lowNibble removes that many sample LSBs; highNibble is unary escape "
        "threshold; decoder reads bits MSB-first, emits a signed/modulo second difference, accumulates "
        "previousDifference+=diff then quantizedWord+=previousDifference, and returns "
        "uint16(quantizedWord<<lowNibble); status3 is end-of-bitstream"
    )
    out.append(
        "allocation_behavior=compressed path begins with 100000-sample/200000-byte buffer, doubles sample "
        "capacity after exhaustion, and returns the decoded uint16_t buffer plus sampleRateHz"
    )
    out.append(
        "jump_table code80_case=0x3c8 code81_case=0x3d8 code82_case=0x3e8 "
        "code83_case=0x3f8 code84_case=0x408 table_sha256=" + sha256(semantic["jump_table"])
    )
    out.append("")
    out.append("== cinterop type evidence and application-data semantics ==")
    for name, (knm_index, offset) in semantic["structure_locations"].items():
        out.append(
            f"type_string name={name} member=default/linkdata/package_PPCommon/{knm_index}_PPCommon.knm "
            f"byte_offset=0x{offset:x} value={semantic['structures'][name].decode('ascii')}"
        )
    out.append(
        "application_data_layout=in_memory [fingerprint:u32][timestamp:u32][uid:char[129]] bytes=137; "
        "serialized_v1 [version:u32le=1][fingerprint:u32le][timestamp:u32le][uid:char[129]] bytes=141"
    )
    out.append(
        "fingerprint_pseudocode=zero-pad/copy uid into 132 bytes, load 33 little-endian u32 words, "
        "apply mixBits32 constants 0x7ed55d16,0xc761c23c,0xe9f8cc1d,0xaccf6200,"
        "0xfd7046c5,0xb55a4f09 to each word, XOR-fold all 33 results"
    )
    out.append(
        "mixbits32_pseudocode=u32 arithmetic: x=x+(x<<12)+0x7ed55d16; x^=x>>19; "
        "x^=0xc761c23c; t=x+(x<<5); x=(t+0xe9f8cc1d)^(0xaccf6200+(t<<9)); "
        "x=x+(x<<3)+0xfd7046c5; x^=x>>16; x^=0xb55a4f09"
    )
    out.append(
        "fingerprint_match=user-id compares only low16(computedFingerprint) to low16(advertisedFingerprint); "
        "no-user tests low16==0xffff; failsafe tests exact u32==0xdeaddead; hasUser returns true"
    )
    for name, value in semantic["fingerprint_vectors"].items():
        out.append(f"derived_model_vector uid={name} fingerprint=0x{value:08x}")
    out.append(
        f"derived_serialization_vector uid=example-user timestamp=0x12345678 bytes={len(semantic['serialized_example'])} "
        f"sha256={sha256(semantic['serialized_example'])} hex={semantic['serialized_example'].hex()}"
    )
    out.append(
        "security_scope=selected application-data functions are transparent copy/version/hash helpers; "
        "their complete direct-call graphs contain no cipher, encryption, decryption, key, random, or key-store call"
    )
    out.append("")
    out.append("== bounded crypto/secret vocabulary search ==")
    terms = ["aes", "chacha", "cipher", "encrypt", "decrypt", "crypt", "secret", "keychain", "cccrypt", "cryptokit"]
    for slice_name, row in slices.items():
        corpus = b"".join(member["data"] for member in row["by_name"].values())
        symbol_text = "\n".join(
            str(s["name"]) for member in row["by_name"].values() for s in member["macho"]["symbols"]
        ).encode()
        for term in terms:
            hits = corpus.lower().count(term.encode()) + symbol_text.lower().count(term.encode())
            assert hits == 0
            out.append(
                f"zero_result slice={slice_name} term={term} scope=all_8_object_bytes_and_complete_symbol_map hits={hits}"
            )
    metadata_corpus = b"".join(meta["knm"]) + meta["device_cstub"] + meta["simulator_cstub"]
    for term in terms:
        hits = metadata_corpus.lower().count(term.encode())
        assert hits == 0
        out.append(f"zero_result target=both term={term} scope=all_linkdata_and_both_cstubs hits={hits}")
    out.append("")
    out.append("== cross-slice comparison ==")
    linkable_sets = {}
    all_definition_sets = {}
    undefined_sets = {}
    for slice_name, row in slices.items():
        linkable_sets[slice_name] = {
            (member_name, str(symbol["name"]))
            for member_name, member in row["by_name"].items()
            for symbol in member["macho"]["symbols"]
            if symbol_kind(symbol) in {"defined", "absolute"} and symbol_visibility(symbol) != "local"
        }
        all_definition_sets[slice_name] = {
            (member_name, str(symbol["name"]))
            for member_name, member in row["by_name"].items()
            for symbol in member["macho"]["symbols"]
            if symbol_kind(symbol) in {"defined", "absolute"}
        }
        undefined_sets[slice_name] = {
            (member_name, str(symbol["name"]))
            for member_name, member in row["by_name"].items()
            for symbol in member["macho"]["symbols"]
            if symbol_kind(symbol) in {"undefined", "prebound-undefined"}
        }
    assert linkable_sets["device-arm64"] == linkable_sets["simulator-arm64"] == linkable_sets["simulator-x86_64"]
    assert all_definition_sets["device-arm64"] == all_definition_sets["simulator-arm64"]
    assert undefined_sets["device-arm64"] == undefined_sets["simulator-arm64"]
    arm_only = sorted(undefined_sets["device-arm64"] - undefined_sets["simulator-x86_64"])
    x86_only = sorted(undefined_sets["simulator-x86_64"] - undefined_sets["device-arm64"])
    out.append(
        f"archive_compare member_names_identical=true members=8 linkable_definition_member_name_set_identical=true "
        f"linkable_records={len(linkable_sets['device-arm64'])}"
    )
    out.append(
        f"archive_compare device_vs_simulator_arm64 all_definition_set_identical=true "
        f"definition_records={len(all_definition_sets['device-arm64'])} undefined_set_identical=true"
    )
    out.append(
        f"archive_compare simulator_x86_64 linkable_definitions_identical=true local_definition_layout_identical=false "
        f"arm_only_undefined={arm_only} x86_only_undefined={x86_only}"
    )
    for key, member, symbol in FUNCTIONS:
        calls = {
            slice_name: sorted(str(r["target"]) for r in direct_callees(slices, slice_name, member, symbol))
            for slice_name in slices
        }
        normalized = {
            slice_name: sorted("<zero-fill>" if x in {"_bzero", "_memset"} else x for x in values)
            for slice_name, values in calls.items()
        }
        out.append(
            f"function_compare key={key} symbol={symbol} present_all_slices=true "
            f"internal_direct_call_multiset_identical=true normalized_all_call_multiset_identical="
            f"{str(len({tuple(v) for v in normalized.values()}) == 1).lower()} "
            f"device_calls={calls['device-arm64']} simulator_arm64_calls={calls['simulator-arm64']} "
            f"simulator_x86_64_calls={calls['simulator-x86_64']}"
        )
    out.append("")
    out.append("== complete LLVM relocation output for every object ==")
    for slice_name, row in slices.items():
        for member_name, member in sorted(row["by_name"].items()):
            out.append(f"--- relocations slice={slice_name} member={member_name} ---")
            out.append(relocation_output(member["data"], f"{slice_name}/{member_name}").rstrip())
    out.append("")
    out.append("== relevant complete function disassembly in every slice ==")
    for slice_name, row in slices.items():
        for key, member_name, symbol in FUNCTIONS:
            member = row["by_name"][member_name]
            record = symbol_record(member["data"], symbol)
            assert record is not None
            out.append(
                f"--- disassembly slice={slice_name} key={key} member={member_name} symbol={symbol} "
                f"start=0x{record['start']:x} end=0x{record['end']:x} ---"
            )
            out.append(disassembly(member["data"], f"{slice_name}/{member_name}", record["start"], record["end"]).rstrip())
    out.append("")
    out.append("== classified conclusions and boundaries ==")
    out.append("verified=the callback ByteArray is copied unchanged, envelope/record parsed locally, and tag80 or tag81 becomes the samples/sampleRate carried through the audited TransferComplete path")
    out.append("verified=the same canonical PPCollection initializer maps tag2/tag53 time, tag83 button sequence, tag84 lifetime count, and the audio timeline through exact knifunptr/cstub/native bridges; unix time and button sequence feed the audited multipart aggregation while lifetime count does not")
    out.append("verified=tag80 is direct little-endian 16-bit sample data; tag81 is locally decoded differential Rice-family data with explicit bit count and sample rate; no codec dependency remains unresolved on this selected path")
    out.append("verified=registration application data is versioned clear structure plus deterministic unkeyed fingerprint; this PPCommon construction is not a shared secret and performs no encryption")
    out.append(f"verified={len(TRACE_REFERENCES)} canonical roots expand to an exhaustive 27-function locally resolved closure in each exact slice; {len(FUNCTIONS)} functions including five explicitly adjacent/inlined bodies have complete saved disassembly")
    out.append("external_runtime_boundary=only libc/compiler support calls listed above; none supplies protocol, codec, framing, or cryptographic semantics")
    out.append("unknown=whether the ring stores the same collection representation or transforms/encrypts it before HSL delivery")
    out.append("unknown=BLE link-layer pairing/encryption and outer HSL/CoreBluetooth transfer packetization remain outside PPCommon")
    out.append("unknown=no claim is made about firmware-side secret state or mechanisms outside these exact host artifacts")
    return "\n".join(out) + "\n"


def validate_carrier(raw: str) -> str:
    assert RAW_OUTPUT.is_file() and RAW_OUTPUT.read_text(encoding="utf-8") == raw
    assert NARRATIVE.is_file()
    if NARRATIVE_HASH is not None:
        assert file_sha256(NARRATIVE) == NARRATIVE_HASH
    narrative = NARRATIVE.read_text(encoding="utf-8")
    required = [
        "TransferComplete",
        "device ARM64",
        "simulator ARM64",
        "simulator x86_64",
        "SWING_UTC",
        "SWING_TIME_CORRECTION",
        "UNCOMPRESSED_16BIT_AUDIO",
        "COMPRESSED_16BIT_AUDIO",
        "141",
        "0xDEADDEAD",
        "BLE link encryption",
        "on-device storage",
        "not a shared secret",
        "Unknown",
    ]
    for needle in required:
        assert needle in narrative, needle
    native_carriers = sorted(p.resolve() for p in (WORKSPACE / "evidence").glob("ppcommon-native-*-03202f5"))
    assert native_carriers == [CARRIER.resolve()], native_carriers
    files = {p.name for p in CARRIER.iterdir() if p.is_file()}
    required_files = {"analyze_ppcommon_native.py", "raw-output.txt", "PPCOMMON-NATIVE-EVIDENCE.md"}
    allowed_files = required_files | {"validation-output.txt"}
    assert required_files <= files <= allowed_files
    assert not any(p.name in {"__pycache__"} or p.suffix in {".pyc", ".tmp", ".part"} for p in CARRIER.iterdir())

    slices, _ = build_slices()
    definitions, _ = build_symbol_indexes(slices)
    false_boundary = "_GSParseRecordsInRawData"
    false_rows = {name: [x["member"] for x in rows[false_boundary]] for name, rows in definitions.items()}
    assert all(value == ["PPParsing.o"] for value in false_rows.values())
    cold_boundary = "_PPCollection_createAudioTimeline.cold.1"
    cold_rows = {name: [x["member"] for x in rows[cold_boundary]] for name, rows in definitions.items()}
    assert all(value == ["PPCollection.o"] for value in cold_rows.values())
    assert_symbol_unresolved(definitions, "_malloc")

    lines = [
        "PPCommon native analysis validation: PASS",
        f"analyzer sha256={file_sha256(Path(__file__))}",
        f"device-klib sha256={PINNED_FILES[DEVICE_KLIB]}",
        f"simulator-klib sha256={PINNED_FILES[SIMULATOR_KLIB]}",
        f"raw-output bytes={len(raw.encode())} lines={len(raw.splitlines())} sha256={sha256(raw.encode())}",
        f"narrative bytes={NARRATIVE.stat().st_size} lines={len(narrative.splitlines())} sha256={file_sha256(NARRATIVE)}",
        "archive coverage=3 exact slices x 8 implementation objects; complete symbols and complete llvm-objdump relocations saved",
        f"trace coverage={len(TRACE_REFERENCES)} canonical PPCommon references, all exact knifunptr/cstub/native bridges, 27-function recursive local closure, and {len(FUNCTIONS)} selected relevant functions in all slices",
        "framing/codec=KLIB constants and native cases 2/53/80/81/82/83/84, envelope/field offsets, property flow, and local DD-Rice instruction assertions passed",
        "application-data=137-byte in-memory and 141-byte v1 serialization/fingerprint assertions passed",
        "comparison=69 linkable (member,symbol) definitions identical across device ARM64, simulator ARM64, simulator x86_64",
        f"false-boundary regression={false_boundary} rejected with {false_rows}",
        f"cold-helper regression={cold_boundary} rejected with {cold_rows}",
        "genuine-unresolved regression=_malloc accepted with zero local definitions in all slices",
        "carrier uniqueness=one ppcommon-native-*-03202f5 carrier",
        "network access=none; alternate acquisition=none",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write-raw", action="store_true")
    parser.add_argument("--write-validation", action="store_true")
    parser.add_argument("--verify-only", action="store_true")
    parser.add_argument("--check-unresolved")
    args = parser.parse_args()
    assert sum(bool(x) for x in [args.write_raw, args.write_validation, args.verify_only, args.check_unresolved]) <= 1

    if args.check_unresolved:
        slices, _ = build_slices()
        definitions, _ = build_symbol_indexes(slices)
        found = {
            name: [x["member"] for x in rows.get(args.check_unresolved, [])]
            for name, rows in definitions.items()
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
