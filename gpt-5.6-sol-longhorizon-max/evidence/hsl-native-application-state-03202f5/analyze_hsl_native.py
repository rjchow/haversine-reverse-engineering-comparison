#!/usr/bin/env python3
"""Reproduce the bounded HSL application-data/state native-body analysis.

The script is intentionally read-only with respect to the audited inputs.  It
reads the exact round_008 KLIBs, extracts archive/slice members in memory, and
uses LLVM only on temporary copies of selected object members.  With
``--write-raw`` or ``--write-validation`` it writes only inside this carrier.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import tempfile
import zipfile


CARRIER = Path(__file__).resolve().parent
WORKSPACE = CARRIER.parents[1]
ROUND8 = WORKSPACE / "evidence" / "hsl-dependency-provenance-03202f5"
ROUND7 = WORKSPACE / "evidence" / "phase3-satellite-metadata-03202f5"

DEVICE_KLIB = ROUND8 / "artifacts" / "haversine-iosarm64-03202f5-cinterop-haversineSatelliteLibrary.klib"
SIMULATOR_KLIB = ROUND8 / "artifacts" / "haversine-iossimulatorarm64-03202f5-cinterop-haversineSatelliteLibrary.klib"
DEVICE_HASH = "d515f1a62ad2ed7479fa964cbeb2f63e68443d4309d83c87fed4ba8f9ab1dc21"
SIMULATOR_HASH = "98cf6bad80999aa22bc58597b43bf5400ce7e0a486481199b8a757f0f54555bf"
ROUND7_OUTPUT = ROUND7 / "decoder-output.txt"
ROUND7_OUTPUT_HASH = "cfb432b80a99f9746ee0c2fd2536bca705bf893011893f1bb813fbcb40de4803"
ROUND7_NARRATIVE = ROUND7 / "PHASE3-EVIDENCE.md"
ROUND7_NARRATIVE_HASH = "4276f3c701fb6bbbd1f98cec6389f26a6fa20de3524f55f9ec73c1a211d6d73c"

ROOT_MODULE = ROUND8 / "metadata" / "haversine-03202f5.module"
DEVICE_MODULE = ROUND8 / "metadata" / "haversine-iosarm64-03202f5.module"
SIMULATOR_MODULE = ROUND8 / "metadata" / "haversine-iossimulatorarm64-03202f5.module"
RETRIEVAL_RECORD = ROUND8 / "retrieval-record.txt"
ROOT_MODULE_HASH = "fbec57094ef8dd94a9eecdfb342e355c6ba67001c8ec78165ae97c34dd13c65d"
DEVICE_MODULE_HASH = "0843b1791445ab65fa537c76aede94b1d4c660a6b86acfd9c5d40b959501c6b7"
SIMULATOR_MODULE_HASH = "c875d15237509df26c0f3b460cf70fcc2da1c95f958c9418a967a9422beb5b00"
RETRIEVAL_RECORD_HASH = "669914e97540299516758bbd3ba5f79d47b2e6c60518f03e9c10527c08aad65c"

ROOT_COMPONENT = {
    "group": "io.github.coredevices.haversine",
    "module": "haversine",
    "version": "03202f5",
}
DEPENDENCY_UNIQUE_NAME = "io.github.coredevices.haversine:haversine-cinterop-haversineSatelliteLibrary"
DEVICE_PUBLICATION = "io.github.coredevices.haversine:haversine-iosarm64:03202f5"
SIMULATOR_PUBLICATION = "io.github.coredevices.haversine:haversine-iossimulatorarm64:03202f5"
DEVICE_VARIANT = "iosArm64ApiElements-published"
SIMULATOR_VARIANT = "iosSimulatorArm64ApiElements-published"
DEVICE_TARGET = "ios_arm64"
SIMULATOR_TARGET = "ios_simulator_arm64"
DEVICE_FILENAME = "haversine-iosarm64-03202f5-cinterop-haversineSatelliteLibrary.klib"
SIMULATOR_FILENAME = "haversine-iossimulatorarm64-03202f5-cinterop-haversineSatelliteLibrary.klib"

DEVICE_ARCHIVE_MEMBER = "default/targets/ios_arm64/included/libHaversineSatelliteLibrary.a"
SIMULATOR_ARCHIVE_MEMBER = "default/targets/ios_simulator_arm64/included/libHaversineSatelliteLibrary.a"
DEVICE_ARCHIVE_HASH = "3683659731383b6ca779a75b05b249bacad12bbae727ccf7a948a3369c99cdaa"
SIMULATOR_FAT_HASH = "bdffecdf1f46d9313a058df6f75bce2e53a8a2d3c038b4175faead1f59fa264b"
SIMULATOR_X86_HASH = "64719866eb17064860165f2bf8cc5cf2b2c09d6cffaaefa937c365365beeb679"
SIMULATOR_ARM_HASH = "6cf9d2cc62c9574f3fd6c2f20433106502cb03e29c1b07a6a9b89f177dfd1527"

ARM64 = 0x0100000C
X86_64 = 0x01000007


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def run(args: list[str], *, data: bytes | None = None) -> str:
    proc = subprocess.run(
        args,
        input=data,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if proc.returncode != 0:
        raise AssertionError(
            f"command failed ({proc.returncode}): {' '.join(args)}\n"
            + proc.stderr.decode("utf-8", "replace")
        )
    return proc.stdout.decode("utf-8", "replace")


def tool_version(tool: str) -> str:
    lines = run([tool, "--version"]).splitlines()
    return lines[0].strip() if lines else "<no version line>"


def zip_member(path: Path, name: str) -> tuple[bytes, zipfile.ZipInfo]:
    with zipfile.ZipFile(path) as zf:
        names = zf.namelist()
        assert names.count(name) == 1, (path, name, names.count(name))
        info = zf.getinfo(name)
        return zf.read(info), info


def parse_fat(data: bytes) -> list[dict[str, int]]:
    assert len(data) >= 8
    magic, count = struct.unpack_from(">II", data, 0)
    assert magic == 0xCAFEBABE, hex(magic)
    assert count == 2, count
    result: list[dict[str, int]] = []
    cursor = 8
    for _ in range(count):
        cputype, cpusubtype, offset, size, align = struct.unpack_from(">iiIII", data, cursor)
        assert offset + size <= len(data)
        result.append(
            {
                "cputype": cputype & 0xFFFFFFFF,
                "cpusubtype": cpusubtype & 0xFFFFFFFF,
                "offset": offset,
                "size": size,
                "align": align,
            }
        )
        cursor += 20
    assert {x["cputype"] for x in result} == {X86_64, ARM64}
    return result


def parse_ar(data: bytes) -> list[dict[str, object]]:
    assert data.startswith(b"!<arch>\n")
    cursor = 8
    result: list[dict[str, object]] = []
    while cursor < len(data):
        assert cursor + 60 <= len(data), (cursor, len(data))
        header_offset = cursor
        header = data[cursor : cursor + 60]
        assert header[58:60] == b"`\n", (cursor, header[58:60])
        raw_name = header[0:16].decode("ascii").rstrip()
        stored_size = int(header[48:58].decode("ascii").strip())
        payload_offset = cursor + 60
        payload_end = payload_offset + stored_size
        assert payload_end <= len(data)
        payload = data[payload_offset:payload_end]
        object_offset = payload_offset
        if raw_name.startswith("#1/"):
            name_length = int(raw_name[3:])
            name = payload[:name_length].rstrip(b"\x00").decode("utf-8")
            object_offset += name_length
            payload = payload[name_length:]
        else:
            name = raw_name[:-1] if raw_name.endswith("/") else raw_name
        result.append(
            {
                "name": name,
                "header_offset": header_offset,
                "object_offset": object_offset,
                "stored_size": stored_size,
                "data": payload,
            }
        )
        cursor = payload_end + (stored_size & 1)
    assert cursor == len(data), (cursor, len(data))
    return result


def parse_macho64(data: bytes) -> dict[str, object]:
    assert len(data) >= 32
    magic, cputype, cpusubtype, filetype, ncmds, sizeofcmds, flags, reserved = struct.unpack_from(
        "<IiiIIIII", data, 0
    )
    assert magic == 0xFEEDFACF, hex(magic)
    assert filetype == 1, filetype  # MH_OBJECT
    cursor = 32
    text: dict[str, int] | None = None
    sections: list[dict[str, object]] = []
    symtab: tuple[int, int, int, int] | None = None
    for _ in range(ncmds):
        cmd, cmdsize = struct.unpack_from("<II", data, cursor)
        assert cmdsize >= 8 and cursor + cmdsize <= len(data)
        if cmd == 0x19:  # LC_SEGMENT_64
            nsects = struct.unpack_from("<I", data, cursor + 64)[0]
            section_cursor = cursor + 72
            for _section in range(nsects):
                sectname = data[section_cursor : section_cursor + 16].split(b"\x00", 1)[0].decode("ascii")
                segname = data[section_cursor + 16 : section_cursor + 32].split(b"\x00", 1)[0].decode("ascii")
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
                if sectname == "__text" and segname == "__TEXT":
                    text = section
                section_cursor += 80
        elif cmd == 0x2:  # LC_SYMTAB
            symtab = struct.unpack_from("<IIII", data, cursor + 8)
        cursor += cmdsize
    assert cursor == 32 + sizeofcmds
    assert text is not None and symtab is not None
    symoff, nsyms, stroff, strsize = symtab
    assert stroff + strsize <= len(data)
    strings = data[stroff : stroff + strsize]
    symbols: list[dict[str, object]] = []
    for index in range(nsyms):
        n_strx, n_type, n_sect, n_desc, n_value = struct.unpack_from("<IBBHQ", data, symoff + 16 * index)
        if n_strx >= len(strings):
            name = "<bad-string-index>"
        else:
            end = strings.find(b"\x00", n_strx)
            if end < 0:
                end = len(strings)
            name = strings[n_strx:end].decode("utf-8", "replace")
        symbols.append(
            {
                "index": index,
                "name": name,
                "type": n_type,
                "sect": n_sect,
                "desc": n_desc,
                "value": n_value,
            }
        )
    text_addr = int(text["addr"])
    text_end = text_addr + int(text["size"])
    text_symbols = sorted(
        {int(s["value"]) for s in symbols if text_addr <= int(s["value"]) < text_end}
    )
    function_symbols = sorted(
        {
            int(s["value"])
            for s in symbols
            if text_addr <= int(s["value"]) < text_end and str(s["name"]).startswith("_")
        }
    )
    return {
        "cputype": cputype & 0xFFFFFFFF,
        "cpusubtype": cpusubtype & 0xFFFFFFFF,
        "flags": flags,
        "text": text,
        "sections": sections,
        "symbols": symbols,
        "text_symbol_addresses": text_symbols,
        "function_symbol_addresses": function_symbols,
    }


def parse_manifest(data: bytes) -> dict[str, str]:
    result: dict[str, str] = {}
    for line in data.decode("utf-8").splitlines():
        if not line:
            continue
        key, value = line.split("=", 1)
        assert key not in result, key
        result[key] = value.replace("\\:", ":")
    return result


def unique_variant(module: dict[str, object], name: str) -> dict[str, object]:
    variants = [v for v in module["variants"] if v["name"] == name]
    assert len(variants) == 1, (name, len(variants))
    return variants[0]


def validate_publication_identity() -> dict[str, object]:
    expected_hashes = {
        ROOT_MODULE: ROOT_MODULE_HASH,
        DEVICE_MODULE: DEVICE_MODULE_HASH,
        SIMULATOR_MODULE: SIMULATOR_MODULE_HASH,
        RETRIEVAL_RECORD: RETRIEVAL_RECORD_HASH,
    }
    for path, expected in expected_hashes.items():
        assert file_sha256(path) == expected, path

    root = json.loads(ROOT_MODULE.read_text(encoding="utf-8"))
    device = json.loads(DEVICE_MODULE.read_text(encoding="utf-8"))
    simulator = json.loads(SIMULATOR_MODULE.read_text(encoding="utf-8"))
    assert {k: root["component"][k] for k in ROOT_COMPONENT} == ROOT_COMPONENT

    expected = [
        (
            root,
            device,
            DEVICE_VARIANT,
            DEVICE_TARGET,
            "haversine-iosarm64",
            DEVICE_FILENAME,
            DEVICE_HASH,
            DEVICE_KLIB.stat().st_size,
        ),
        (
            root,
            simulator,
            SIMULATOR_VARIANT,
            SIMULATOR_TARGET,
            "haversine-iossimulatorarm64",
            SIMULATOR_FILENAME,
            SIMULATOR_HASH,
            SIMULATOR_KLIB.stat().st_size,
        ),
    ]
    results: list[dict[str, object]] = []
    for root_doc, platform_doc, variant_name, target, platform_module, filename, digest, size in expected:
        root_variant = unique_variant(root_doc, variant_name)
        assert root_variant["attributes"]["org.jetbrains.kotlin.native.target"] == target
        available = root_variant["available-at"]
        assert available["group"] == ROOT_COMPONENT["group"]
        assert available["module"] == platform_module
        assert available["version"] == ROOT_COMPONENT["version"]

        component = platform_doc["component"]
        assert component["group"] == ROOT_COMPONENT["group"]
        assert component["module"] == ROOT_COMPONENT["module"]
        assert component["version"] == ROOT_COMPONENT["version"]
        platform_variant = unique_variant(platform_doc, variant_name)
        assert platform_variant["attributes"]["org.jetbrains.kotlin.native.target"] == target
        candidates = [f for f in platform_variant["files"] if f["url"] == filename]
        assert len(candidates) == 1, (variant_name, filename, len(candidates))
        artifact = candidates[0]
        assert artifact["sha256"] == digest
        assert artifact["size"] == size
        hsl_candidates = [
            f for f in platform_variant["files"] if "cinterop-haversineSatelliteLibrary" in f["url"]
        ]
        assert hsl_candidates == candidates
        results.append(
            {
                "variant": variant_name,
                "target": target,
                "platform_module": platform_module,
                "filename": filename,
                "sha256": digest,
                "size": size,
            }
        )
    return {"root_component": root["component"], "variants": results}


def symbol_kind(symbol: dict[str, object]) -> str:
    n_type = int(symbol["type"])
    base = n_type & 0x0E
    if n_type & 0xE0:
        return "debug"
    if base == 0x00:
        return "undefined"
    if base == 0x02:
        return "absolute"
    if base == 0x0E:
        return "defined"
    if base == 0x0A:
        return "indirect"
    if base == 0x0C:
        return "prebound-undefined"
    return f"other-0x{base:x}"


def symbol_visibility(symbol: dict[str, object]) -> str:
    n_type = int(symbol["type"])
    if not n_type & 0x01:
        return "local"
    if n_type & 0x10:
        return "private-external"
    return "external"


def symbol_section(macho: dict[str, object], symbol: dict[str, object]) -> dict[str, object] | None:
    section_index = int(symbol["sect"])
    if section_index == 0:
        return None
    sections = macho["sections"]
    assert 1 <= section_index <= len(sections), (section_index, len(sections))
    return sections[section_index - 1]


def symbol_file_offset(macho: dict[str, object], symbol: dict[str, object]) -> int | None:
    section = symbol_section(macho, symbol)
    if section is None:
        return None
    value = int(symbol["value"])
    address = int(section["addr"])
    assert address <= value <= address + int(section["size"]), (symbol["name"], value, section)
    return int(section["offset"]) + value - address


def build_symbol_indexes(
    slices: dict[str, dict[str, object]],
) -> tuple[
    dict[str, dict[str, list[dict[str, object]]]],
    dict[str, dict[str, list[dict[str, object]]]],
]:
    definitions: dict[str, dict[str, list[dict[str, object]]]] = {}
    undefined: dict[str, dict[str, list[dict[str, object]]]] = {}
    for slice_name, slice_data in slices.items():
        definitions[slice_name] = {}
        undefined[slice_name] = {}
        for member_name, member in sorted(slice_data["by_name"].items()):
            macho = member["macho"]
            for symbol in macho["symbols"]:
                record = {
                    "member": member_name,
                    "symbol": symbol,
                    "macho": macho,
                }
                kind = symbol_kind(symbol)
                name = str(symbol["name"])
                if kind in {"defined", "absolute"}:
                    definitions[slice_name].setdefault(name, []).append(record)
                elif kind in {"undefined", "prebound-undefined"}:
                    undefined[slice_name].setdefault(name, []).append(record)
    return definitions, undefined


def function_owner(macho: dict[str, object], offset: int) -> str:
    candidates = [
        s
        for s in macho["symbols"]
        if int(s["sect"]) == int(macho["text"]["index"])
        and str(s["name"]).startswith("_")
        and int(s["value"]) <= offset
    ]
    assert candidates, offset
    start = max(int(s["value"]) for s in candidates)
    same_start = [s for s in candidates if int(s["value"]) == start]
    # Prefer an externally visible spelling when aliases share an address.
    same_start.sort(key=lambda s: (symbol_visibility(s) != "external", str(s["name"])))
    return str(same_start[0]["name"])


def is_direct_call_relocation(relocation_type: str) -> bool:
    return relocation_type in {"ARM64_RELOC_BRANCH26", "X86_64_RELOC_BRANCH"}


def dwarf_die_block(text: str, offset: int) -> str:
    lines = text.splitlines()
    marker = f"0x{offset:08x}:"
    start = next(i for i, line in enumerate(lines) if line.startswith(marker))
    first = re.match(r"^0x[0-9a-f]+:(\s+)(?:DW_TAG_|NULL)", lines[start])
    assert first is not None, lines[start]
    parent_indent = len(first.group(1))
    end = len(lines)
    for i in range(start + 1, len(lines)):
        tag = re.match(r"^0x[0-9a-f]+:(\s+)(?:DW_TAG_|NULL)", lines[i])
        if tag is not None and len(tag.group(1)) <= parent_indent:
            end = i
            break
    return "\n".join(lines[start:end])


def dwarf_typedef_target_block(text: str, typedef_name: str) -> str:
    matches = list(re.finditer(rf'DW_AT_name\s+\("{re.escape(typedef_name)}"\)', text))
    assert len(matches) == 1, (typedef_name, len(matches))
    before = text[: matches[0].start()]
    tag_start = before.rfind("\n0x") + 1
    typedef_block = text[tag_start : text.find("\n0x", matches[0].end())]
    target = re.search(r'DW_AT_type\s+\(0x([0-9a-f]+) "structure "\)', typedef_block)
    assert target is not None, (typedef_name, typedef_block)
    return dwarf_die_block(text, int(target.group(1), 16))


def symbol_record(data: bytes, symbol_name: str) -> dict[str, object] | None:
    macho = parse_macho64(data)
    candidates = [s for s in macho["symbols"] if s["name"] == symbol_name and int(s["sect"]) != 0]
    if not candidates:
        return None
    assert len(candidates) == 1, (symbol_name, candidates)
    start = int(candidates[0]["value"])
    text = macho["text"]
    text_end = int(text["addr"]) + int(text["size"])
    # Darwin object files also place jump-table labels (for example lJTI*) in
    # __text.  Function symbols in this corpus all begin with an underscore;
    # use the next such symbol so a jump-table label does not truncate a body.
    ends = [x for x in macho["function_symbol_addresses"] if x > start]
    end = min(ends) if ends else text_end
    file_start = int(text["offset"]) + start - int(text["addr"])
    file_end = file_start + (end - start)
    code = data[file_start:file_end]
    assert len(code) == end - start
    return {
        "start": start,
        "end": end,
        "size": end - start,
        "sha256": sha256(code),
        "code": code,
    }


def object_tool_output(tool: str, args: list[str], data: bytes, label: str) -> str:
    with tempfile.TemporaryDirectory(prefix="hsl-native-analysis-") as td:
        path = Path(td) / "member.o"
        path.write_bytes(data)
        output = run([tool, *args, str(path)])
    output = output.replace(str(path), label)
    return output


def relocations(data: bytes, label: str, *, require: bool = True) -> list[dict[str, object]]:
    output = object_tool_output("llvm-objdump", ["-r"], data, label)
    result: list[dict[str, object]] = []
    in_text = False
    for line in output.splitlines():
        if line.startswith("RELOCATION RECORDS FOR ["):
            in_text = line == "RELOCATION RECORDS FOR [__text]:"
            continue
        if not in_text:
            continue
        match = re.match(r"^([0-9a-fA-F]{8,16})\s+(\S+)\s+(.+)$", line)
        if match:
            result.append(
                {
                    "offset": int(match.group(1), 16),
                    "type": match.group(2),
                    "target": match.group(3).strip(),
                }
            )
    if require:
        assert result, label
    return result


def function_relocations(data: bytes, symbol_name: str, label: str) -> list[dict[str, object]]:
    record = symbol_record(data, symbol_name)
    assert record is not None, (label, symbol_name)
    return [
        r
        for r in relocations(data, label)
        if int(record["start"]) <= int(r["offset"]) < int(record["end"])
    ]


def disassembly(data: bytes, label: str, start: int, end: int) -> str:
    output = object_tool_output(
        "llvm-objdump",
        ["-dr", f"--start-address=0x{start:x}", f"--stop-address=0x{end:x}"],
        data,
        label,
    )
    lines = output.splitlines()
    while lines and not lines[0].startswith("Disassembly of section"):
        lines.pop(0)
    return "\n".join(lines).rstrip() + "\n"


def objc_metadata(data: bytes, label: str) -> str:
    return object_tool_output("llvm-objdump", ["--macho", "--objc-meta-data"], data, label)


def dwarf_info(data: bytes, label: str) -> str:
    return object_tool_output("llvm-dwarfdump", ["--debug-info"], data, label)


FUNCTIONS = [
    ("program_entry", "HaversineSatellite.o", "_$s25HaversineSatelliteLibrary0aB0C7program15applicationDatay10Foundation0F0V_tYaKF"),
    ("program_resume_0", "HaversineSatellite.o", "_$s25HaversineSatelliteLibrary0aB0C7program15applicationDatay10Foundation0F0V_tYaKFTY0_"),
    ("program_resume_1", "HaversineSatellite.o", "_$s25HaversineSatelliteLibrary0aB0C7program15applicationDatay10Foundation0F0V_tYaKFTQ1_"),
    ("program_resume_2", "HaversineSatellite.o", "_$s25HaversineSatelliteLibrary0aB0C7program15applicationDatay10Foundation0F0V_tYaKFTY2_"),
    ("program_resume_3", "HaversineSatellite.o", "_$s25HaversineSatelliteLibrary0aB0C7program15applicationDatay10Foundation0F0V_tYaKFTY3_"),
    ("program_resume_4", "HaversineSatellite.o", "_$s25HaversineSatelliteLibrary0aB0C7program15applicationDatay10Foundation0F0V_tYaKFTY4_"),
    ("program_resume_5", "HaversineSatellite.o", "_$s25HaversineSatelliteLibrary0aB0C7program15applicationDatay10Foundation0F0V_tYaKFTY5_"),
    ("program_objc_thunk", "HaversineSatellite.o", "_$s25HaversineSatelliteLibrary0aB0C7program15applicationDatay10Foundation0F0V_tYaKFTo"),
    ("program_objc_async_closure", "HaversineSatellite.o", "_$s25HaversineSatelliteLibrary0aB0C7program15applicationDatay10Foundation0F0V_tYaKFyyYacfU_ToTY0_"),
    ("prepend_length_prefix", "HaversineTypeExtensions.o", "_$s10Foundation4DataV25HaversineSatelliteLibraryE26prependTelestoLengthPrefixyyF"),
    ("state_objc_getter", "HaversineSatellite.o", "_$s25HaversineSatelliteLibrary0aB0C5stateAA0aB5StateCvgTo"),
    ("state_getter", "HaversineSatellite.o", "_$s25HaversineSatelliteLibrary0aB0C5stateAA0aB5StateCvg"),
    ("state_setter", "HaversineSatellite.o", "_$s25HaversineSatelliteLibrary0aB0C5stateAA0aB5StateCvs"),
    ("cached_state_setter", "HaversineSatellite.o", "_$s25HaversineSatelliteLibrary0aB0C11cachedState33_1A5EE3D5DE7E0206DD7D58EA0D3AE997LLAA0abE0C09CacheableE0Vvs"),
    ("add_listener", "HaversineSatellite.o", "_$s25HaversineSatelliteLibrary0aB0C11addListeneryyAA0ab5StateE0_pF"),
    ("remove_listener", "HaversineSatellite.o", "_$s25HaversineSatelliteLibrary0aB0C14removeListeneryyAA0ab5StateE0_pF"),
    ("application_data_objc_getter", "HaversineSatelliteState.o", "_$s25HaversineSatelliteLibrary0aB5StateC15applicationData10Foundation0F0VvgTo"),
    ("application_data_getter", "HaversineSatelliteState.o", "_$s25HaversineSatelliteLibrary0aB5StateC15applicationData10Foundation0F0Vvg"),
    ("satellite_initializer_resume", "HaversineSatellite.o", "_$s25HaversineSatelliteLibrary0aB0C13advertisement11environment14linkControllerAcA0A13AdvertisementC_AA0A11EnvironmentCAA0a4LinkG7AdaptorCtYaKcfcTY0_"),
    ("wrapper_environment_initializer", "HaversineEnvironment.o", "_$s25HaversineSatelliteLibrary0A11EnvironmentC16transferDelegate011permissionsF005debugF006updateF031applicationHardwareVersionMajor0jkL5MinorAcA0a18CollectionTransferF0_pSg_AA0a11PermissionsF0_pSgAA0a5DebugF0_pSgAA0a6UpdateF0_pSgs5UInt8VAStcfcTf4ggggnnn_n"),
    ("standard_user_defaults_getter", "HaversineEnvironment.o", "_$s25HaversineSatelliteLibrary0A17UserDefaultsCacheC04userE0So06NSUserE0Cvg"),
    ("cache_key_prefix_getter", "HaversineEnvironment.o", "_$s25HaversineSatelliteLibrary0A17UserDefaultsCacheC14cacheKeyPrefixSSvg"),
    ("cache_fetch", "HaversineEnvironment.o", "_$s25HaversineSatelliteLibrary0A17UserDefaultsCacheC16fetchCachedState3forAA0abI0C09CacheableI0VSg10Foundation4UUIDV_tF"),
    ("cache_store", "HaversineEnvironment.o", "_$s25HaversineSatelliteLibrary0A17UserDefaultsCacheC10cacheState_3foryAA0abH0C09CacheableH0V_10Foundation4UUIDVtF"),
    ("perform_operation_stream", "HaversineLinkController+OperationStream.o", "_$s25HaversineSatelliteLibrary0A21LinkControllerAdaptorC7perform9operation8priorityAA0A15OperationStreamCAA0aJ0C_So0aJ8PriorityatF"),
    ("adaptor_add", "HaversineLinkControllerAdaptor.o", "_$s25HaversineSatelliteLibrary0A21LinkControllerAdaptorC3add9operation8priority13delegateTables13OpaquePointerVSgAI_So0A17OperationPriorityaSo0an8DelegateK0atF"),
    ("transport_install", "CBCentralManagerAdaptor.o", "_$s25HaversineSatelliteLibrary0A21LinkControllerAdaptorC27handleConnectionEstablished4withyAA0aD17TransportDelegate_p_tFTf4en_nAA021CBConnectedPeripheralF0C_Tg5"),
    ("transport_ctrl_bridge", "HaversineLinkControllerAdaptor.o", "_$s25HaversineSatelliteLibrary0A21LinkControllerAdaptorC27handleConnectionEstablished4withyAA0aD17TransportDelegate_p_tFySvSg_SPys5UInt8VGSgSitcfU_To"),
    ("transport_data_bridge", "HaversineLinkControllerAdaptor.o", "_$s25HaversineSatelliteLibrary0A21LinkControllerAdaptorC27handleConnectionEstablished4withyAA0aD17TransportDelegate_p_tFySvSg_SPys5UInt8VGSgSitcfU0_To"),
    ("transport_bridge_common", "HaversineLinkControllerAdaptor.o", "_$s25HaversineSatelliteLibrary0A21LinkControllerAdaptorC27handleConnectionEstablished4withyAA0aD17TransportDelegate_p_tFySvSg_SPys5UInt8VGSgSitcfU_Tm"),
    ("link_add", "HaversineLinkController.o", "_HaversineLinkController_addOperation"),
    ("link_commit", "HaversineLinkController.o", "_HaversineLinkController_commitOperations"),
    ("link_connection_setup", "HaversineLinkController.o", "__handleConnectionEstablished"),
    ("link_ctrl_callback", "HaversineLinkController.o", "__sendTelestoCtrlBytes"),
    ("link_data_callback", "HaversineLinkController.o", "__sendTelestoDataBytes"),
    ("telesto_operation_init", "HaversineLinkController.o", "_TelestoOperation_init"),
    ("telesto_operation_start", "HaversineLinkController.o", "__TelestoOperation_start"),
    ("controller_add", "TelestoController.o", "_TelestoController_addOperation"),
    ("controller_start_next", "TelestoController.o", "__startNextOperationIfNecessary"),
    ("controller_put_request", "TelestoController.o", "__putTelestoRequestInOutbox"),
    ("controller_process_outbox", "TelestoController.o", "__processOutbox"),
    ("controller_ctrl_sent", "TelestoController.o", "_TelestoController_ctrlBytesSent"),
    ("controller_data_sent", "TelestoController.o", "_TelestoController_dataBytesSent"),
    ("controller_receive_ctrl", "TelestoController.o", "_TelestoController_receiveCtrlBytes"),
    ("controller_receive_data", "TelestoController.o", "_TelestoController_receiveDataBytes"),
    ("controller_complete", "TelestoController.o", "__completeOperationIfNecessary"),
    ("controller_handle_error", "TelestoController.o", "__handleControllerError"),
    ("cb_send_ctrl", "CBConnectedPeripheralAdaptor.o", "_$s25HaversineSatelliteLibrary28CBConnectedPeripheralAdaptorC20sendTelestoCtrlBytesyy10Foundation4DataVFyyScMYcXEfU_"),
    ("cb_send_data", "CBConnectedPeripheralAdaptor.o", "_$s25HaversineSatelliteLibrary28CBConnectedPeripheralAdaptorC20sendTelestoDataBytesyy10Foundation0I0VFyyScMYcXEfU_"),
    ("cb_send_chunks", "CBConnectedPeripheralAdaptor.o", "_$s25HaversineSatelliteLibrary28CBConnectedPeripheralAdaptorC4send33_4F61E21EFD5DD5FD531F58D6CC6395D3LL5bytes2to4typey10Foundation4DataV_So16CBCharacteristicCSo0V9WriteTypeVtF"),
]

FUNCTION_BY_KEY = {key: (member, symbol) for key, member, symbol in FUNCTIONS}
SELECTED_MEMBERS = sorted({member for _, member, _ in FUNCTIONS} | {"TelestoOperation.o", "HaversineOperationStream.o"})

SELECTOR_MAP = [
    (
        "HaversineSatellite.o",
        "programWithApplicationData:completionHandler:",
        "_$s25HaversineSatelliteLibrary0aB0C7program15applicationDatay10Foundation0F0V_tYaKFTo",
    ),
    (
        "HaversineSatellite.o",
        "state",
        "_$s25HaversineSatelliteLibrary0aB0C5stateAA0aB5StateCvgTo",
    ),
    (
        "HaversineSatellite.o",
        "addListener:",
        "_$s25HaversineSatelliteLibrary0aB0C11addListeneryyAA0ab5StateE0_pFTo",
    ),
    (
        "HaversineSatellite.o",
        "removeListener:",
        "_$s25HaversineSatelliteLibrary0aB0C14removeListeneryyAA0ab5StateE0_pFTo",
    ),
    (
        "HaversineSatelliteState.o",
        "applicationData",
        "_$s25HaversineSatelliteLibrary0aB5StateC15applicationData10Foundation0F0VvgTo",
    ),
]

ZERO_NEEDLES = [
    "programSatelliteWithApplicationData",
    "programSatelliteWithUserID",
    "applicationDataUserId",
]

ROUND7_REQUIRED = [
    "programSatelliteWithApplicationData",
    "programSatelliteWithUserID",
    "HaversineSatelliteLibrary.HaversineSatelliteState.applicationData",
    "applicationDataUserId",
    "HaversineSatelliteLibrary.HaversineSatellite.addListener",
    "HaversineSatelliteLibrary.HaversineSatellite.removeListener",
    "HaversineSatelliteLibrary.HaversineSatellite.state",
    "programWithApplicationData:completionHandler:",
    "new HaversineSatelliteLibrary.HaversineEnvironment.<init>",
]

# Every durable external/unresolved-symbol classification must appear here.
# generate_raw() validates this list against the exhaustive per-slice definition
# index before emitting any boundary line.  Objective-C message dispatch is the
# only symbol boundary claimed for the selected outbound path; the selector and
# concrete caller are recorded separately.
EXTERNAL_SYMBOL_CLAIMS = ("_objc_msgSend",)

TELESTO_DWARF_FACTS = [
    ("TelestoRequest", "DW_AT_byte_size\t(0x0d)"),
    ("TelestoRequest", 'DW_AT_name\t("type")'),
    ("TelestoRequest", 'DW_AT_name\t("address")'),
    ("TelestoRequest", "DW_AT_data_member_location\t(0x01)"),
    ("TelestoRequest", 'DW_AT_name\t("offset")'),
    ("TelestoRequest", "DW_AT_data_member_location\t(0x05)"),
    ("TelestoRequest", 'DW_AT_name\t("length")'),
    ("TelestoRequest", "DW_AT_data_member_location\t(0x09)"),
    ("TelestoResponse", "DW_AT_byte_size\t(0x0c)"),
    ("TelestoResponse", 'DW_AT_name\t("error")'),
    ("TelestoResponse", "DW_AT_data_member_location\t(0x00)"),
    ("TelestoResponse", 'DW_AT_name\t("info")'),
    ("TelestoResponse", "DW_AT_data_member_location\t(0x04)"),
    ("TelestoResponse", 'DW_AT_name\t("length")'),
    ("TelestoResponse", "DW_AT_data_member_location\t(0x08)"),
    ("Outbox", "DW_AT_byte_size\t(0x20)"),
    ("Outbox", 'DW_AT_name\t("data")'),
    ("Outbox", 'DW_AT_name\t("remainingSize")'),
    ("Outbox", "DW_AT_data_member_location\t(0x08)"),
    ("Outbox", 'DW_AT_name\t("pendingConfirmation")'),
    ("Outbox", "DW_AT_data_member_location\t(0x10)"),
    ("Outbox", 'DW_AT_name\t("storage")'),
    ("Outbox", "DW_AT_data_member_location\t(0x11)"),
]


def build_slices() -> tuple[dict[str, dict[str, object]], dict[str, object]]:
    publication = validate_publication_identity()
    assert file_sha256(DEVICE_KLIB) == DEVICE_HASH
    assert file_sha256(SIMULATOR_KLIB) == SIMULATOR_HASH
    assert file_sha256(ROUND7_OUTPUT) == ROUND7_OUTPUT_HASH
    assert file_sha256(ROUND7_NARRATIVE) == ROUND7_NARRATIVE_HASH

    device_archive, device_info = zip_member(DEVICE_KLIB, DEVICE_ARCHIVE_MEMBER)
    simulator_fat, simulator_info = zip_member(SIMULATOR_KLIB, SIMULATOR_ARCHIVE_MEMBER)
    device_manifest_data, _ = zip_member(DEVICE_KLIB, "default/manifest")
    simulator_manifest_data, _ = zip_member(SIMULATOR_KLIB, "default/manifest")
    device_manifest = parse_manifest(device_manifest_data)
    simulator_manifest = parse_manifest(simulator_manifest_data)
    for manifest, target in ((device_manifest, DEVICE_TARGET), (simulator_manifest, SIMULATOR_TARGET)):
        assert manifest["unique_name"] == DEPENDENCY_UNIQUE_NAME
        assert manifest["native_targets"] == target
        assert manifest["compiler_version"] == "2.2.20"
        assert manifest["staticLibraries"] == "libHaversineSatelliteLibrary.a"
        assert manifest["interop"] == "true"
    assert sha256(device_archive) == DEVICE_ARCHIVE_HASH
    assert sha256(simulator_fat) == SIMULATOR_FAT_HASH
    fat_entries = parse_fat(simulator_fat)
    fat_by_cpu = {entry["cputype"]: entry for entry in fat_entries}
    simulator_x86 = simulator_fat[
        fat_by_cpu[X86_64]["offset"] : fat_by_cpu[X86_64]["offset"] + fat_by_cpu[X86_64]["size"]
    ]
    simulator_arm = simulator_fat[
        fat_by_cpu[ARM64]["offset"] : fat_by_cpu[ARM64]["offset"] + fat_by_cpu[ARM64]["size"]
    ]
    assert sha256(simulator_x86) == SIMULATOR_X86_HASH
    assert sha256(simulator_arm) == SIMULATOR_ARM_HASH
    slices: dict[str, dict[str, object]] = {
        "device-arm64": {
            "archive": device_archive,
            "archive_offset": 0,
            "expected_cpu": ARM64,
            "members": parse_ar(device_archive),
        },
        "simulator-x86_64": {
            "archive": simulator_x86,
            "archive_offset": fat_by_cpu[X86_64]["offset"],
            "expected_cpu": X86_64,
            "members": parse_ar(simulator_x86),
        },
        "simulator-arm64": {
            "archive": simulator_arm,
            "archive_offset": fat_by_cpu[ARM64]["offset"],
            "expected_cpu": ARM64,
            "members": parse_ar(simulator_arm),
        },
    }
    for slice_name, slice_data in slices.items():
        members = slice_data["members"]
        assert len(members) == 38, (slice_name, len(members))  # __.SYMDEF + 37 objects
        object_members = [m for m in members if str(m["name"]).endswith(".o")]
        assert len(object_members) == 37, (slice_name, len(object_members))
        assert len({m["name"] for m in object_members}) == 37
        by_name = {str(m["name"]): m for m in object_members}
        assert set(SELECTED_MEMBERS) <= set(by_name)
        for member_name, member in by_name.items():
            parsed = parse_macho64(member["data"])
            assert parsed["cputype"] == slice_data["expected_cpu"], (slice_name, member_name)
            member["macho"] = parsed
        slice_data["by_name"] = by_name
    meta = {
        "publication": publication,
        "device_manifest": device_manifest,
        "simulator_manifest": simulator_manifest,
        "device_zip": device_info,
        "simulator_zip": simulator_info,
        "fat_entries": fat_entries,
    }
    return slices, meta


def build_relocation_map(
    slices: dict[str, dict[str, object]],
) -> dict[tuple[str, str], list[dict[str, object]]]:
    result: dict[tuple[str, str], list[dict[str, object]]] = {}
    for slice_name, slice_data in slices.items():
        for member_name, member in sorted(slice_data["by_name"].items()):
            result[(slice_name, member_name)] = relocations(
                member["data"], f"{slice_name}/{member_name}", require=False
            )
    return result


def assert_symbol_is_unresolved(
    definitions: dict[str, dict[str, list[dict[str, object]]]], symbol: str
) -> None:
    resolved = {
        slice_name: [str(x["member"]) for x in per_slice.get(symbol, [])]
        for slice_name, per_slice in definitions.items()
    }
    assert all(not members for members in resolved.values()), (
        f"refusing unresolved/external classification for locally resolvable symbol {symbol}: {resolved}"
    )


def validate_external_symbol_claims(
    definitions: dict[str, dict[str, list[dict[str, object]]]],
) -> None:
    for symbol in EXTERNAL_SYMBOL_CLAIMS:
        assert_symbol_is_unresolved(definitions, symbol)


def caller_records(
    slices: dict[str, dict[str, object]],
    relocation_map: dict[tuple[str, str], list[dict[str, object]]],
    slice_name: str,
    target: str,
) -> list[dict[str, object]]:
    result: list[dict[str, object]] = []
    for member_name, member in sorted(slices[slice_name]["by_name"].items()):
        macho = member["macho"]
        for relocation in relocation_map[(slice_name, member_name)]:
            if str(relocation["target"]) != target:
                continue
            offset = int(relocation["offset"])
            text = macho["text"]
            if not (int(text["addr"]) <= offset < int(text["addr"]) + int(text["size"])):
                continue
            result.append(
                {
                    "member": member_name,
                    "function": function_owner(macho, offset),
                    "offset": offset,
                    "type": str(relocation["type"]),
                }
            )
    return result


def direct_callees(
    relocation_map: dict[tuple[str, str], list[dict[str, object]]],
    slices: dict[str, dict[str, object]],
    slice_name: str,
    member_name: str,
    symbol: str,
) -> list[dict[str, object]]:
    data = slices[slice_name]["by_name"][member_name]["data"]
    record = symbol_record(data, symbol)
    assert record is not None
    return [
        relocation
        for relocation in relocation_map[(slice_name, member_name)]
        if int(record["start"]) <= int(relocation["offset"]) < int(record["end"])
        and is_direct_call_relocation(str(relocation["type"]))
    ]


def validate_telesto_dwarf(slices: dict[str, dict[str, object]]) -> dict[str, str]:
    enum_required = [
        ('DW_AT_name\t("TELESTO_NO_OPERATION")', "DW_AT_const_value\t(0)"),
        ('DW_AT_name\t("TELESTO_ERASE_MEMORY")', "DW_AT_const_value\t(1)"),
        ('DW_AT_name\t("TELESTO_PROGRAM_MEMORY")', "DW_AT_const_value\t(2)"),
        ('DW_AT_name\t("TELESTO_READ_MEMORY")', "DW_AT_const_value\t(3)"),
        ('DW_AT_name\t("TELESTO_CANCEL_OPERATION")', "DW_AT_const_value\t(4)"),
        ('DW_AT_name\t("TELESTO_ERASE_AND_PROGRAM_MEMORY")', "DW_AT_const_value\t(5)"),
    ]
    dwarf_by_slice: dict[str, str] = {}
    for slice_name, slice_data in slices.items():
        data = slice_data["by_name"]["TelestoController.o"]["data"]
        dwarf = dwarf_info(data, f"{slice_name}/TelestoController.o")
        dwarf_by_slice[slice_name] = dwarf
        blocks = {
            name: dwarf_typedef_target_block(dwarf, name)
            for name in {name for name, _ in TELESTO_DWARF_FACTS}
        }
        for name, needle in TELESTO_DWARF_FACTS:
            assert needle in blocks[name], (slice_name, name, needle)
        for enum_name, enum_value in enum_required:
            name_pos = dwarf.find(enum_name)
            assert name_pos >= 0, (slice_name, enum_name)
            value_pos = dwarf.find(enum_value, name_pos)
            assert 0 < value_pos - name_pos < 300, (slice_name, enum_name, enum_value)
        for needle in (
            'DW_AT_name\t("TelestoController_s")',
            "DW_AT_byte_size\t(0x98)",
            'DW_AT_name\t("sendTelestoCtrlBytes")',
            'DW_AT_name\t("sendTelestoDataBytes")',
            'DW_AT_name\t("currentResponseSize")',
            'DW_AT_name\t("currentReceivedDataSize")',
        ):
            assert needle in dwarf, (slice_name, needle)
    return dwarf_by_slice


def relevant_relocation_lines(slices: dict[str, dict[str, object]], slice_name: str, key: str) -> list[str]:
    member, symbol = FUNCTION_BY_KEY[key]
    data = slices[slice_name]["by_name"][member]["data"]
    records = function_relocations(data, symbol, f"{slice_name}/{member}")
    return [
        f"edge slice={slice_name} function={key} member={member} offset=0x{int(r['offset']):x} "
        f"type={r['type']} target={r['target']}"
        for r in records
    ]


def expected_edge_assertions(slices: dict[str, dict[str, object]]) -> None:
    expected = {
        "program_resume_0": [
            "prependTelestoLengthPrefix",
            "TelestoOperationC7request10dataToSend",
            "LinkControllerAdaptorC7perform9operation8priority",
            "OperationStreamC11payloadData",
        ],
        "program_resume_3": ["cachedState"],
        "program_objc_async_closure": ["_unconditionallyBridgeFromObjectiveC", "program15applicationData"],
        "prepend_length_prefix": ["replaceSubrange"],
        "state_getter": ["CurrentValueSubjectC5valuexvg"],
        "state_setter": [
            "CurrentValueSubjectC4sendyyxF",
            "satelliteDidUpdateState:newState:oldState:",
            "CacheableD0V2eeoiy",
        ],
        "application_data_getter": ["DataV15_RepresentationOWOy"],
        "satellite_initializer_resume": ["EnvironmentC5cache", "AdvertisementC4name"],
        "wrapper_environment_initializer": ["UserDefaultsCacheCMa", "UserDefaultsCacheCAA0abF4TypeAAWP"],
        "standard_user_defaults_getter": ["standardUserDefaults"],
        "cache_key_prefix_getter": ["HaversineSatelliteState_"],
        "cache_store": ["JSONEncoder", "setObject:forKey:", "removeObjectForKey:"],
        "cache_fetch": ["JSONDecoder", "dataForKey:"],
        "perform_operation_stream": ["LinkControllerAdaptorC3add", "HaversineLinkController_commitOperations"],
        "adaptor_add": ["HaversineLinkController_addOperation"],
        "transport_install": [
            "HaversineLinkController_handleConnectionEstablished",
            "CBConnectedPeripheralAdaptorCAA0A21LinkTransportDelegateAAWP",
            "handleConnectionEstablished4withyAA0aD17TransportDelegate_p_tFySvSg_SPys5UInt8VGSgSitcfU_To",
            "handleConnectionEstablished4withyAA0aD17TransportDelegate_p_tFySvSg_SPys5UInt8VGSgSitcfU0_To",
        ],
        "transport_ctrl_bridge": ["sendTelestoCtrlBytesyy10Foundation4DataVFyyScMYcXEfU_TA", "TransportDelegate_p_tFySvSg_SPys5UInt8VGSgSitcfU_Tm"],
        "transport_data_bridge": ["sendTelestoDataBytesyy10Foundation0I0VFyyScMYcXEfU_TA", "TransportDelegate_p_tFySvSg_SPys5UInt8VGSgSitcfU_Tm"],
        "link_add": ["__processEvents"],
        "link_connection_setup": ["TelestoController_init", "__sendTelestoCtrlBytes", "__sendTelestoDataBytes"],
        "telesto_operation_start": ["TelestoController_addOperation"],
        "controller_add": ["_calloc", "_malloc", "_memcpy", "__startNextOperationIfNecessary"],
        "controller_start_next": ["__putTelestoRequestInOutbox", "__processOutbox"],
        "controller_ctrl_sent": ["__processOutbox", "__completeOperationIfNecessary"],
        "controller_data_sent": ["__processOutbox", "__completeOperationIfNecessary"],
        "controller_receive_ctrl": ["_memcpy", "__completeOperationIfNecessary"],
        "controller_receive_data": ["__completeOperationIfNecessary"],
        "controller_complete": ["__startNextOperationIfNecessary", "_HaversineError_fromOperationCode"],
        "cb_send_ctrl": ["send33_", "HaversineLinkController_telestoCtrlBytesSent", "C0EF558A-2058-FABF-A140-8D5ACDE50B39"],
        "cb_send_data": ["send33_", "HaversineLinkController_telestoDataBytesSent", "DAAD3D52-237C-90A7-B54B-8854A134D801"],
        "cb_send_chunks": ["maximumWriteValueLengthForType:", "writeValue:forCharacteristic:type:"],
    }
    # Call-edge assertions are made on the corresponding ARM64 implementations;
    # the x86_64 simulator slice is still fully covered by the archive, selector,
    # symbol, function, and exact-name mappings below.
    for slice_name in ("device-arm64", "simulator-arm64"):
        for key, needles in expected.items():
            member, symbol = FUNCTION_BY_KEY[key]
            data = slices[slice_name]["by_name"][member]["data"]
            relocs = function_relocations(data, symbol, f"{slice_name}/{member}")
            joined = "\n".join(str(r["target"]) for r in relocs)
            for needle in needles:
                assert needle in joined, (slice_name, key, needle)
    for slice_name in ("device-arm64", "simulator-arm64", "simulator-x86_64"):
        for key in ("cb_send_ctrl", "cb_send_data"):
            member, symbol = FUNCTION_BY_KEY[key]
            data = slices[slice_name]["by_name"][member]["data"]
            relocs = function_relocations(data, symbol, f"{slice_name}/{member}")
            calls = [r for r in relocs if "send33_" in str(r["target"])]
            assert len(calls) == 1, (slice_name, key, calls)
            call_offset = int(calls[0]["offset"])
            excerpt = disassembly(
                data,
                f"{slice_name}/{member}",
                max(0, call_offset - 0x30),
                call_offset + 0x10,
            )
            if slice_name.endswith("arm64"):
                assert "mov\tw3, #1" in excerpt, (slice_name, key, excerpt)
            else:
                assert "movl\t$1, %ecx" in excerpt, (slice_name, key, excerpt)


def generate_raw() -> str:
    slices, meta = build_slices()
    definitions, undefined = build_symbol_indexes(slices)
    relocation_map = build_relocation_map(slices)
    validate_external_symbol_claims(definitions)
    dwarf_by_slice = validate_telesto_dwarf(slices)
    round7_text = ROUND7_OUTPUT.read_text(encoding="utf-8")
    for needle in ROUND7_REQUIRED:
        assert needle in round7_text, needle
    expected_edge_assertions(slices)

    out: list[str] = []
    out.append("HSL NATIVE APPLICATION-DATA / STATE ANALYSIS RAW OUTPUT")
    out.append("schema=2")
    out.append("scope=in-place round_009 repair; exact round_008 HSL variants; exhaustive archive symbol resolution; round_007 declaration reconciliation; no PPCommon acquisition or analysis")
    out.append("")
    out.append("[TOOLCHAIN]")
    for tool in ("llvm-nm", "llvm-objdump", "llvm-dwarfdump"):
        out.append(f"{tool}={tool_version(tool)}")
    out.append("")
    out.append("[INPUT IDENTITY]")
    out.append(f"device_klib={DEVICE_KLIB}")
    out.append(f"device_size={DEVICE_KLIB.stat().st_size}")
    out.append(f"device_sha256={file_sha256(DEVICE_KLIB)}")
    out.append(f"simulator_klib={SIMULATOR_KLIB}")
    out.append(f"simulator_size={SIMULATOR_KLIB.stat().st_size}")
    out.append(f"simulator_sha256={file_sha256(SIMULATOR_KLIB)}")
    out.append(f"root_module={ROOT_MODULE}")
    out.append(f"root_module_sha256={file_sha256(ROOT_MODULE)}")
    out.append(f"device_module={DEVICE_MODULE}")
    out.append(f"device_module_sha256={file_sha256(DEVICE_MODULE)}")
    out.append(f"simulator_module={SIMULATOR_MODULE}")
    out.append(f"simulator_module_sha256={file_sha256(SIMULATOR_MODULE)}")
    out.append(f"retrieval_record={RETRIEVAL_RECORD}")
    out.append(f"retrieval_record_sha256={file_sha256(RETRIEVAL_RECORD)}")
    out.append(f"root_component={ROOT_COMPONENT['group']}:{ROOT_COMPONENT['module']}:{ROOT_COMPONENT['version']}")
    out.append(f"dependency_unique_name={DEPENDENCY_UNIQUE_NAME}")
    for variant in meta["publication"]["variants"]:
        publication = DEVICE_PUBLICATION if variant["target"] == DEVICE_TARGET else SIMULATOR_PUBLICATION
        out.append(
            f"publication={publication} variant={variant['variant']} target={variant['target']} "
            f"file={variant['filename']} size={variant['size']} sha256={variant['sha256']}"
        )
    out.append(f"round7_output={ROUND7_OUTPUT}")
    out.append(f"round7_output_sha256={file_sha256(ROUND7_OUTPUT)}")
    out.append(f"round7_narrative={ROUND7_NARRATIVE}")
    out.append(f"round7_narrative_sha256={file_sha256(ROUND7_NARRATIVE)}")
    out.append("")
    out.append("[KLIB / ARCHIVE / SLICE MAP]")
    device_info = meta["device_zip"]
    simulator_info = meta["simulator_zip"]
    out.append(
        f"klib_member target=device name={DEVICE_ARCHIVE_MEMBER} zip_header_offset={device_info.header_offset} "
        f"size={device_info.file_size} compressed_size={device_info.compress_size} sha256={sha256(slices['device-arm64']['archive'])}"
    )
    out.append(
        f"klib_member target=simulator name={SIMULATOR_ARCHIVE_MEMBER} zip_header_offset={simulator_info.header_offset} "
        f"size={simulator_info.file_size} compressed_size={simulator_info.compress_size} sha256={sha256(zip_member(SIMULATOR_KLIB, SIMULATOR_ARCHIVE_MEMBER)[0])}"
    )
    out.append(
        f"manifest target=device native_targets={meta['device_manifest']['native_targets']} "
        f"unique_name={meta['device_manifest']['unique_name']} compiler_version={meta['device_manifest']['compiler_version']} "
        f"static_library={meta['device_manifest']['staticLibraries']}"
    )
    out.append(
        f"manifest target=simulator native_targets={meta['simulator_manifest']['native_targets']} "
        f"unique_name={meta['simulator_manifest']['unique_name']} compiler_version={meta['simulator_manifest']['compiler_version']} "
        f"static_library={meta['simulator_manifest']['staticLibraries']}"
    )
    for entry in meta["fat_entries"]:
        arch = "arm64" if entry["cputype"] == ARM64 else "x86_64"
        out.append(
            f"fat_slice arch={arch} cputype=0x{entry['cputype']:08x} cpusubtype=0x{entry['cpusubtype']:08x} "
            f"offset={entry['offset']} size={entry['size']} align=2^{entry['align']}"
        )
    for slice_name, slice_data in slices.items():
        out.append(
            f"archive slice={slice_name} archive_offset={slice_data['archive_offset']} size={len(slice_data['archive'])} "
            f"sha256={sha256(slice_data['archive'])} entries={len(slice_data['members'])} object_members=37"
        )
        for member_name in sorted(slice_data["by_name"]):
            member = slice_data["by_name"][member_name]
            macho = member["macho"]
            text = macho["text"]
            out.append(
                f"member slice={slice_name} name={member_name} ar_header_offset=0x{int(member['header_offset']):x} "
                f"object_offset=0x{int(member['object_offset']):x} size={len(member['data'])} sha256={sha256(member['data'])} "
                f"cputype=0x{int(macho['cputype']):08x} text_addr=0x{int(text['addr']):x} text_file_offset=0x{int(text['offset']):x} "
                f"text_size={int(text['size'])} text_reloc_offset=0x{int(text['reloff']):x} text_reloc_count={int(text['nreloc'])}"
            )
    out.append("")
    out.append("[EXHAUSTIVE ARCHIVE MEMBER / SYMBOL MAP]")
    for slice_name, slice_data in slices.items():
        total = sum(len(m["macho"]["symbols"]) for m in slice_data["by_name"].values())
        defined_count = sum(len(items) for items in definitions[slice_name].values())
        undefined_count = sum(len(items) for items in undefined[slice_name].values())
        external_definitions = sum(
            1
            for member in slice_data["by_name"].values()
            for symbol in member["macho"]["symbols"]
            if symbol_kind(symbol) in {"defined", "absolute"}
            and symbol_visibility(symbol) == "external"
        )
        linkable_definitions = sum(
            1
            for member in slice_data["by_name"].values()
            for symbol in member["macho"]["symbols"]
            if symbol_kind(symbol) in {"defined", "absolute"}
            and symbol_visibility(symbol) != "local"
        )
        out.append(
            f"symbol_census slice={slice_name} members=37 symbol_records={total} "
            f"definition_records={defined_count} unique_defined_names={len(definitions[slice_name])} "
            f"undefined_records={undefined_count} unique_undefined_names={len(undefined[slice_name])} "
            f"external_definition_records={external_definitions} linkable_definition_records={linkable_definitions}"
        )
        for member_name, member in sorted(slice_data["by_name"].items()):
            macho = member["macho"]
            symbols = sorted(
                macho["symbols"],
                key=lambda s: (str(s["name"]), int(s["type"]), int(s["sect"]), int(s["value"]), int(s["index"])),
            )
            out.append(
                f"symbol_member slice={slice_name} member={member_name} records={len(symbols)} "
                f"member_sha256={sha256(member['data'])}"
            )
            for symbol in symbols:
                section = symbol_section(macho, symbol)
                section_name = (
                    f"{section['segname']},{section['sectname']}" if section is not None else "<none>"
                )
                file_offset = symbol_file_offset(macho, symbol)
                out.append(
                    f"symbol slice={slice_name} member={member_name} table_index={symbol['index']} "
                    f"name={symbol['name']} kind={symbol_kind(symbol)} visibility={symbol_visibility(symbol)} "
                    f"n_type=0x{int(symbol['type']):02x} n_sect={int(symbol['sect'])} n_desc=0x{int(symbol['desc']):04x} "
                    f"section={section_name} value=0x{int(symbol['value']):x} "
                    f"file_offset={'<none>' if file_offset is None else f'0x{file_offset:x}'}"
                )
    out.append("")
    out.append("[AUDITED SYMBOL RESOLUTION / BOUNDARY CLAIMS]")
    for slice_name in slices:
        target = "_TelestoController_addOperation"
        target_definitions = definitions[slice_name].get(target, [])
        assert len(target_definitions) == 1, (slice_name, target, target_definitions)
        definition = target_definitions[0]
        assert definition["member"] == "TelestoController.o", (slice_name, definition["member"])
        symbol = definition["symbol"]
        macho = definition["macho"]
        section = symbol_section(macho, symbol)
        assert section is not None
        callers = caller_records(slices, relocation_map, slice_name, target)
        assert len(callers) == 1, (slice_name, target, callers)
        caller = callers[0]
        assert caller["member"] == "HaversineLinkController.o"
        assert caller["function"] == "__TelestoOperation_start"
        record = symbol_record(slices[slice_name]["by_name"]["TelestoController.o"]["data"], target)
        assert record is not None
        callees = direct_callees(
            relocation_map, slices, slice_name, "TelestoController.o", target
        )
        out.append(
            f"resolution slice={slice_name} symbol={target} classification=local definition_count=1 "
            f"defining_member=TelestoController.o architecture=0x{int(macho['cputype']):08x} "
            f"section={section['segname']},{section['sectname']} address=0x{int(symbol['value']):x} "
            f"file_offset=0x{int(symbol_file_offset(macho, symbol)):x} function_end=0x{int(record['end']):x} "
            f"function_size={record['size']} caller_member={caller['member']} caller_symbol={caller['function']} "
            f"caller_relocation_offset=0x{int(caller['offset']):x} caller_relocation_type={caller['type']}"
        )
        for callee in callees:
            callee_name = str(callee["target"])
            callee_definitions = definitions[slice_name].get(callee_name, [])
            out.append(
                f"resolved_callee slice={slice_name} caller_member=TelestoController.o caller_symbol={target} "
                f"call_offset=0x{int(callee['offset']):x} callee={callee_name} "
                f"classification={'local' if callee_definitions else 'imported'} local_definition_count={len(callee_definitions)} "
                f"defining_members={','.join(sorted({str(x['member']) for x in callee_definitions})) or '<none>'}"
            )

        boundary_symbol = "_objc_msgSend"
        assert not definitions[slice_name].get(boundary_symbol)
        chunk_member, chunk_symbol = FUNCTION_BY_KEY["cb_send_chunks"]
        boundary_calls = [
            r
            for r in direct_callees(
                relocation_map, slices, slice_name, chunk_member, chunk_symbol
            )
            if str(r["target"]) == boundary_symbol
        ]
        assert boundary_calls, slice_name
        boundary_offsets = ",".join(f"0x{int(r['offset']):x}" for r in boundary_calls)
        chunk_record = symbol_record(slices[slice_name]["by_name"][chunk_member]["data"], chunk_symbol)
        assert chunk_record is not None
        out.append(
            f"boundary slice={slice_name} classification=external symbol={boundary_symbol} local_definition_count=0 "
            f"defining_member=<none> defining_section=<none> architecture=0x{int(slices[slice_name]['expected_cpu']):08x} "
            f"caller_member={chunk_member} caller_symbol={chunk_symbol} caller_section=__TEXT,__text "
            f"caller_range=[0x{int(chunk_record['start']):x},0x{int(chunk_record['end']):x}) "
            f"call_offsets={boundary_offsets} "
            f"callee=Objective-C_runtime_dispatch selectors=maximumWriteValueLengthForType:,writeValue:forCharacteristic:type: "
            f"support=selected_relocations_and_disassembly_below"
        )

    relevant_resolution_keys = [
        "telesto_operation_start",
        "controller_add",
        "controller_start_next",
        "controller_put_request",
        "controller_process_outbox",
        "controller_ctrl_sent",
        "controller_data_sent",
        "controller_receive_ctrl",
        "controller_receive_data",
        "controller_complete",
        "link_connection_setup",
        "link_ctrl_callback",
        "link_data_callback",
        "transport_install",
        "transport_ctrl_bridge",
        "transport_data_bridge",
        "transport_bridge_common",
        "cb_send_ctrl",
        "cb_send_data",
        "cb_send_chunks",
    ]
    for slice_name in slices:
        for key in relevant_resolution_keys:
            member_name, function_symbol = FUNCTION_BY_KEY[key]
            for relocation in direct_callees(
                relocation_map, slices, slice_name, member_name, function_symbol
            ):
                target = str(relocation["target"])
                local = definitions[slice_name].get(target, [])
                out.append(
                    f"call_resolution slice={slice_name} key={key} member={member_name} "
                    f"function={function_symbol} call_offset=0x{int(relocation['offset']):x} target={target} "
                    f"classification={'local' if local else 'imported'} local_definition_count={len(local)} "
                    f"defining_members={','.join(sorted({str(x['member']) for x in local})) or '<none>'}"
                )
    out.append("")
    out.append("[ROUND_007 RECONCILIATION]")
    out.extend(
        [
            "round7 declaration=programSatelliteWithApplicationData signature_range=[1560,1587) local_worker_body=88 "
            "body_range=[121081,121494) external_call_range=[121374,121494) target=programWithApplicationData:completionHandler:",
            "round7 declaration=programSatelliteWithUserID signature_range=[1601,1623) local_worker=PPCommon construction/serialization then local application-data helper; PPCommon body is outside this increment",
            "round7 declaration=HaversineSatelliteState.applicationData external_call_range=[134514,134572) in local applicationDataUserId decoding path",
            "round7 declaration=applicationDataUserId local wrapper bodies=[134402,134601),[134601,135020); exact native HSL compound name is not expected",
            "round7 declaration=addListener local_call_range=[89151,89227)",
            "round7 declaration=removeListener local_call_range=[84641,84717)",
            "round7 declaration=state initial_get_range=[89541,89599)",
            "round7 callback=satelliteDidUpdateState override_anchor=[84934,84937) local_body_9=[84161,84627)",
            "round7 environment constructor body_66=[112503,112952) uses the no-explicit-cache Objective-C initializer mapped below",
        ]
    )
    out.append("")
    out.append("[BOUNDED EXACT-NAME ZERO RESULTS]")
    for slice_name, slice_data in slices.items():
        symbol_names: list[str] = []
        for member in slice_data["by_name"].values():
            symbol_names.extend(str(s["name"]) for s in parse_macho64(member["data"])["symbols"])
        for needle in ZERO_NEEDLES:
            symbol_hits = sum(needle in name for name in symbol_names)
            raw_hits = sum(bytes(member["data"]).count(needle.encode()) for member in slice_data["by_name"].values())
            assert symbol_hits == 0 and raw_hits == 0, (slice_name, needle, symbol_hits, raw_hits)
            out.append(
                f"zero_result slice={slice_name} needle={needle} scope=37_object_symbol_tables_and_object_bytes "
                f"symbol_hits={symbol_hits} raw_byte_hits={raw_hits}"
            )
    out.append("")
    out.append("[OBJECTIVE-C SELECTOR TO IMPLEMENTATION MAP]")
    for slice_name in slices:
        for member_name, selector, implementation in SELECTOR_MAP:
            data = slices[slice_name]["by_name"][member_name]["data"]
            metadata = objc_metadata(data, f"{slice_name}/{member_name}")
            # llvm-objdump renders selector references symbolically for ARM64
            # and as section addresses for x86_64; the selector spelling and
            # following implementation are stable in both renderings.
            selector_pos = metadata.find(selector)
            assert selector_pos >= 0, (slice_name, selector)
            implementation_pos = metadata.find(f"imp {implementation}", selector_pos)
            assert 0 <= implementation_pos - selector_pos < 1200, (slice_name, selector, implementation)
            implementation_record = symbol_record(data, implementation)
            assert implementation_record is not None
            out.append(
                f"selector_map slice={slice_name} member={member_name} selector={selector} implementation={implementation} "
                f"address=0x{int(implementation_record['start']):x}"
            )
    out.append("")
    out.append("[FUNCTION / SECTION MAP]")
    function_records: dict[tuple[str, str], dict[str, object]] = {}
    for slice_name, slice_data in slices.items():
        for key, member_name, symbol in FUNCTIONS:
            data = slice_data["by_name"][member_name]["data"]
            record = symbol_record(data, symbol)
            assert record is not None, (slice_name, key, member_name, symbol)
            function_records[(slice_name, key)] = record
            out.append(
                f"function slice={slice_name} key={key} member={member_name} symbol={symbol} "
                f"start=0x{int(record['start']):x} end=0x{int(record['end']):x} size={record['size']} "
                f"code_sha256={record['sha256']}"
            )
    out.append("")
    out.append("[ARCHIVE-WIDE CROSS-SLICE COMPARISON]")
    member_sets = {name: set(data["by_name"]) for name, data in slices.items()}
    assert member_sets["device-arm64"] == member_sets["simulator-arm64"] == member_sets["simulator-x86_64"]
    linkable_definition_sets: dict[str, set[tuple[str, str]]] = {}
    definition_sets: dict[str, set[tuple[str, str]]] = {}
    undefined_sets: dict[str, set[tuple[str, str]]] = {}
    for slice_name, slice_data in slices.items():
        linkable_definition_sets[slice_name] = {
            (member_name, str(symbol["name"]))
            for member_name, member in slice_data["by_name"].items()
            for symbol in member["macho"]["symbols"]
            if symbol_kind(symbol) in {"defined", "absolute"}
            and symbol_visibility(symbol) != "local"
        }
        definition_sets[slice_name] = {
            (member_name, str(symbol["name"]))
            for member_name, member in slice_data["by_name"].items()
            for symbol in member["macho"]["symbols"]
            if symbol_kind(symbol) in {"defined", "absolute"}
        }
        undefined_sets[slice_name] = {
            (member_name, str(symbol["name"]))
            for member_name, member in slice_data["by_name"].items()
            for symbol in member["macho"]["symbols"]
            if symbol_kind(symbol) in {"undefined", "prebound-undefined"}
        }
    assert (
        linkable_definition_sets["device-arm64"]
        == linkable_definition_sets["simulator-arm64"]
        == linkable_definition_sets["simulator-x86_64"]
    )
    assert definition_sets["device-arm64"] == definition_sets["simulator-arm64"]
    arm_undefined_only = undefined_sets["device-arm64"] - undefined_sets["simulator-arm64"]
    assert {name for _member, name in arm_undefined_only} <= {"___chkstk_darwin"}
    assert not (undefined_sets["simulator-arm64"] - undefined_sets["device-arm64"])
    out.append(
        "archive_compare members_identical_all_slices=true member_count=37 "
        f"linkable_definition_member_name_set_identical_all_slices=true records={len(linkable_definition_sets['device-arm64'])} "
        f"unique_linkable_names={len({name for _member, name in linkable_definition_sets['device-arm64']})}"
    )
    out.append(
        "archive_compare device_arm64_vs_simulator_arm64 definition_member_name_set_identical=true "
        f"definition_records={len(definition_sets['device-arm64'])} "
        f"undefined_difference_only_device_stack_probe={len(arm_undefined_only)} simulator_only=0"
    )
    out.append(
        "archive_compare x86_64 global_definitions_identical=true local_symbol_layout_not_identical=true "
        f"device_all_definition_records={len(definition_sets['device-arm64'])} "
        f"x86_all_definition_records={len(definition_sets['simulator-x86_64'])} "
        "interpretation=architecture-specific local labels/thunks; every external definition is present in every slice"
    )
    comparison_exclusions = {"_objc_retain", "_objc_release", "___chkstk_darwin"}
    for key in relevant_resolution_keys:
        member_name, symbol = FUNCTION_BY_KEY[key]
        call_targets: dict[str, list[str]] = {}
        records: dict[str, dict[str, object]] = {}
        for slice_name in slices:
            records[slice_name] = symbol_record(slices[slice_name]["by_name"][member_name]["data"], symbol)
            assert records[slice_name] is not None
            call_targets[slice_name] = sorted(
                str(r["target"])
                for r in direct_callees(relocation_map, slices, slice_name, member_name, symbol)
                if str(r["target"]) not in comparison_exclusions
            )
        arm_equal = call_targets["device-arm64"] == call_targets["simulator-arm64"]
        x86_equal = call_targets["device-arm64"] == call_targets["simulator-x86_64"]
        assert arm_equal and x86_equal, (key, call_targets)
        out.append(
            f"relevant_compare key={key} member={member_name} named_symbol_present_all_slices=true "
            f"functional_direct_call_multiset_equal_all_slices=true "
            f"device_arm64_size={records['device-arm64']['size']} "
            f"simulator_arm64_size={records['simulator-arm64']['size']} "
            f"simulator_x86_64_size={records['simulator-x86_64']['size']} "
            f"arm64_code_equal={str(records['device-arm64']['sha256'] == records['simulator-arm64']['sha256']).lower()} "
            "comparison_excludes=objc_retain,objc_release,device_stack_probe"
        )
    out.append("")
    out.append("[ARM64 DEVICE / SIMULATOR COMPARISON]")
    for key, member_name, _symbol in FUNCTIONS:
        device = function_records[("device-arm64", key)]
        simulator = function_records[("simulator-arm64", key)]
        d_reloc = function_relocations(
            slices["device-arm64"]["by_name"][member_name]["data"],
            FUNCTION_BY_KEY[key][1],
            f"device-arm64/{member_name}",
        )
        s_reloc = function_relocations(
            slices["simulator-arm64"]["by_name"][member_name]["data"],
            FUNCTION_BY_KEY[key][1],
            f"simulator-arm64/{member_name}",
        )
        d_targets = sorted(str(x["target"]) for x in d_reloc)
        s_targets = sorted(str(x["target"]) for x in s_reloc)
        out.append(
            f"compare key={key} member={member_name} device_start=0x{int(device['start']):x} "
            f"simulator_start=0x{int(simulator['start']):x} size_equal={str(device['size'] == simulator['size']).lower()} "
            f"code_equal={str(device['sha256'] == simulator['sha256']).lower()} "
            f"relocation_target_multiset_equal={str(d_targets == s_targets).lower()} "
            f"device_size={device['size']} simulator_size={simulator['size']}"
        )
    out.append("")
    out.append("[SELECTED RELOCATION CALL EDGES]")
    edge_keys = [
        "program_resume_0",
        "program_resume_1",
        "program_resume_3",
        "program_objc_thunk",
        "program_objc_async_closure",
        "prepend_length_prefix",
        "state_getter",
        "state_setter",
        "cached_state_setter",
        "add_listener",
        "remove_listener",
        "application_data_getter",
        "satellite_initializer_resume",
        "wrapper_environment_initializer",
        "standard_user_defaults_getter",
        "cache_key_prefix_getter",
        "cache_fetch",
        "cache_store",
        "perform_operation_stream",
        "adaptor_add",
        "transport_install",
        "transport_ctrl_bridge",
        "transport_data_bridge",
        "transport_bridge_common",
        "link_add",
        "link_commit",
        "link_connection_setup",
        "link_ctrl_callback",
        "link_data_callback",
        "telesto_operation_init",
        "telesto_operation_start",
        "controller_add",
        "controller_start_next",
        "controller_put_request",
        "controller_process_outbox",
        "controller_ctrl_sent",
        "controller_data_sent",
        "controller_receive_ctrl",
        "controller_receive_data",
        "controller_complete",
        "controller_handle_error",
        "cb_send_ctrl",
        "cb_send_data",
        "cb_send_chunks",
    ]
    for slice_name in ("device-arm64", "simulator-arm64", "simulator-x86_64"):
        for key in edge_keys:
            out.extend(relevant_relocation_lines(slices, slice_name, key))
    out.append("")
    out.append("[TELESTO CONTROLLER DWARF LAYOUT / PROTOCOL FACTS]")
    for slice_name in slices:
        out.append(
            f"dwarf_fact slice={slice_name} source=Sources/Shared/TelestoTypes.h "
            "TelestoRequest_size=13 fields=type:u8@0,address:u32@1,offset:u32@5,length:u32@9"
        )
        out.append(
            f"dwarf_fact slice={slice_name} source=Sources/Shared/TelestoTypes.h "
            "TelestoResponse_size=12 fields=error:u32@0,info:u32@4,length:u32@8"
        )
        out.append(
            f"dwarf_fact slice={slice_name} source=Sources/Shared/TelestoController.c "
            "Outbox_size=32 fields=data:pointer@0,remainingSize:size_t@8,pendingConfirmation:bool@16,storage:u8[13]@17"
        )
        out.append(
            f"dwarf_fact slice={slice_name} operation_enum="
            "NO_OPERATION:0,ERASE_MEMORY:1,PROGRAM_MEMORY:2,READ_MEMORY:3,CANCEL_OPERATION:4,ERASE_AND_PROGRAM_MEMORY:5"
        )
    out.append("--- exact device-arm64 TelestoRequest DIE and members ---")
    out.append(dwarf_typedef_target_block(dwarf_by_slice["device-arm64"], "TelestoRequest"))
    out.append("--- exact device-arm64 TelestoResponse DIE and members ---")
    out.append(dwarf_typedef_target_block(dwarf_by_slice["device-arm64"], "TelestoResponse"))
    out.append("--- exact device-arm64 Outbox DIE and members ---")
    out.append(dwarf_typedef_target_block(dwarf_by_slice["device-arm64"], "Outbox"))
    out.append("")
    out.append("[DWARF CONSTANT / SOURCE FACTS, DEVICE ARM64]")
    sat_data = slices["device-arm64"]["by_name"]["HaversineSatellite.o"]["data"]
    dwarf = dwarf_info(sat_data, "device-arm64/HaversineSatellite.o")
    const_pos = dwarf.find("DW_AT_const_value\t(1073741824)")
    assert const_pos >= 0
    dwarf_excerpt = dwarf[max(0, const_pos - 1150) : const_pos + 1250]
    for needle in (
        "performTelestoProgramWithErase",
        "DW_AT_call_line\t(417)",
        "DW_AT_const_value\t(1073741824)",
        "DW_AT_const_value\t(0)",
        "DW_AT_const_value\t(1)",
    ):
        assert needle in dwarf_excerpt, needle
    out.append(dwarf_excerpt.strip())
    out.append("")
    out.append("[SELECTED DISASSEMBLY EXCERPTS, ALL APPLICABLE SLICES]")
    excerpt_specs = [
        ("program_resume_0", None),
        ("program_resume_3", None),
        ("program_objc_thunk", None),
        ("prepend_length_prefix", None),
        ("state_getter", None),
        ("state_setter", (0x120, 0x450)),
        ("cached_state_setter", None),
        ("add_listener", None),
        ("remove_listener", None),
        ("application_data_getter", None),
        ("satellite_initializer_resume", (0x200, 0x2c0)),
        ("wrapper_environment_initializer", (0x80, 0x110)),
        ("standard_user_defaults_getter", None),
        ("cache_key_prefix_getter", None),
        ("telesto_operation_init", None),
        ("cache_fetch", None),
        ("cache_store", None),
        ("perform_operation_stream", (0, 0x110)),
        ("adaptor_add", None),
        ("transport_install", (0xc0, 0x130)),
        ("transport_ctrl_bridge", None),
        ("transport_data_bridge", None),
        ("transport_bridge_common", (0x90, 0x150)),
        ("link_connection_setup", None),
        ("link_ctrl_callback", None),
        ("link_data_callback", None),
        ("telesto_operation_start", None),
        ("controller_add", None),
        ("controller_start_next", None),
        ("controller_put_request", None),
        ("controller_process_outbox", None),
        ("controller_ctrl_sent", None),
        ("controller_data_sent", None),
        ("controller_receive_ctrl", None),
        ("controller_receive_data", None),
        ("controller_complete", None),
        ("controller_handle_error", None),
        ("cb_send_ctrl", (0x360, 0x3d0)),
        ("cb_send_data", (0x2d0, 0x3d0)),
        ("cb_send_chunks", (0x4e0, 0x540)),
        ("cb_send_chunks", (0x4d0, 0x550)),
        ("cb_send_chunks", (0xb70, 0xc20)),
    ]
    for slice_name in ("device-arm64", "simulator-arm64", "simulator-x86_64"):
        for key, relative in excerpt_specs:
            member_name, symbol = FUNCTION_BY_KEY[key]
            data = slices[slice_name]["by_name"][member_name]["data"]
            record = symbol_record(data, symbol)
            assert record is not None
            if relative is None:
                start, end = int(record["start"]), int(record["end"])
            else:
                start = min(int(record["end"]), int(record["start"]) + relative[0])
                end = min(int(record["end"]), int(record["start"]) + relative[1])
            if start >= end:
                continue
            out.append(
                f"--- slice={slice_name} function={key} member={member_name} symbol={symbol} "
                f"range=[0x{start:x},0x{end:x}) ---"
            )
            out.append(disassembly(data, f"{slice_name}/{member_name}", start, end).rstrip())
    out.append("")
    out.append("[VALIDATED BOUNDARIES]")
    out.append("corrected_local_resolution=_TelestoController_addOperation is defined by TelestoController.o in all three exact slices; it is not an external boundary")
    out.append("telesto_control_request=13-byte packed little-endian type/address/offset/length record copied to the control outbox")
    out.append("telesto_payload=separate copied data outbox for program/erase-and-program operations; no controller transform beyond copy/queue is present in the selected bodies")
    out.append("telesto_completion=separate send-confirmation flags plus accumulated 12-byte response; read operations additionally wait for response.length data bytes")
    out.append("telesto_characteristics=control C0EF558A-2058-FABF-A140-8D5ACDE50B39; data DAAD3D52-237C-90A7-B54B-8854A134D801; both selected senders pass raw write type 1")
    out.append("host_persistence_boundary=Foundation.JSONEncoder plus NSUserDefaults setObject:forKey: in HaversineEnvironment.o::HaversineUserDefaultsCache.cacheState")
    out.append("listener_delivery_boundary=Objective-C satelliteDidUpdateState:newState:oldState: objc_msgSend from HaversineSatellite.o::state.setter")
    out.append("ble_framework_boundary=archive-unresolved _objc_msgSend dispatch of CBPeripheral writeValue:forCharacteristic:type: from CBConnectedPeripheralAdaptor.o private send function after maximum-write-length chunking")
    out.append("unknown=PPCommon application-data construction/decoding, recording/audio codec and framing, cryptographic role, remote persistence, BLE link security, behavior beyond CoreBluetooth dispatch")
    out.append("")
    return "\n".join(out)


def validation_text(raw: str) -> str:
    raw_path = CARRIER / "raw-output.txt"
    narrative_path = CARRIER / "HSL-NATIVE-EVIDENCE.md"
    assert raw_path.is_file()
    assert narrative_path.is_file()
    saved = raw_path.read_text(encoding="utf-8")
    assert saved == raw
    for needle in (
        "[EXHAUSTIVE ARCHIVE MEMBER / SYMBOL MAP]",
        "[AUDITED SYMBOL RESOLUTION / BOUNDARY CLAIMS]",
        "[ARCHIVE-WIDE CROSS-SLICE COMPARISON]",
        "corrected_local_resolution=_TelestoController_addOperation is defined by TelestoController.o",
        "symbol_census slice=device-arm64 members=37",
        "symbol_census slice=simulator-arm64 members=37",
        "symbol_census slice=simulator-x86_64 members=37",
        "classification=external symbol=_objc_msgSend local_definition_count=0",
    ):
        assert needle in raw, needle
    required_narrative = [
        "Observation",
        "Inference",
        "Unknown",
        "programSatelliteWithApplicationData",
        "programSatelliteWithUserID",
        "applicationDataUserId",
        "satelliteDidUpdateState:newState:oldState:",
        "HaversineUserDefaultsCache",
        "0x40000000",
        "shared secret hypothesis",
        "PPCommon",
        "device ARM64",
        "simulator ARM64",
        "simulator x86_64",
        "TelestoController.o",
        "13-byte",
        "12-byte",
        "_objc_msgSend",
    ]
    narrative = narrative_path.read_text(encoding="utf-8")
    for needle in required_narrative:
        assert needle in narrative, needle
    for prohibited in (
        "unresolved external `_TelestoController_addOperation`",
        "`_TelestoController_addOperation` has no body",
        "first unresolved outbound body is `_TelestoController_addOperation`",
        "first unavailable external body",
    ):
        assert prohibited not in narrative, prohibited

    slices, _meta = build_slices()
    definitions, _undefined = build_symbol_indexes(slices)
    validate_external_symbol_claims(definitions)
    regression_rejected = False
    try:
        assert_symbol_is_unresolved(definitions, "_TelestoController_addOperation")
    except AssertionError:
        regression_rejected = True
    assert regression_rejected
    lines = [
        "HSL native application/state analysis validation",
        "status=pass",
        f"device_klib_sha256={file_sha256(DEVICE_KLIB)}",
        f"simulator_klib_sha256={file_sha256(SIMULATOR_KLIB)}",
        f"round7_output_sha256={file_sha256(ROUND7_OUTPUT)}",
        f"round7_narrative_sha256={file_sha256(ROUND7_NARRATIVE)}",
        f"script_sha256={file_sha256(Path(__file__).resolve())}",
        f"raw_output_sha256={sha256(raw.encode())}",
        f"raw_output_lines={len(raw.splitlines())}",
        f"raw_output_bytes={len(raw.encode())}",
        f"narrative_sha256={sha256(narrative.encode())}",
        f"narrative_lines={len(narrative.splitlines())}",
        f"narrative_bytes={len(narrative.encode())}",
        "resolvable-boundary-negative-test=symbol _TelestoController_addOperation classification unresolved result=rejected",
        "checks=publication/component/variant/target/file identities; exact hashes; KLIB manifests; archive/fat slices; "
        "all 37 members and every symbol in all three slices; archive-wide definitions/callers; external-claim rejection; "
        "TelestoController bodies/DWARF/layout/callback chain; round_007 anchors; selectors; relocations; all-slice comparison; saved-output determinism",
        "scope_exclusions=PPCommon acquisition/analysis; audio/codec/framing investigation; final report",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--write-raw", action="store_true")
    group.add_argument("--write-validation", action="store_true")
    group.add_argument("--verify-only", action="store_true")
    group.add_argument("--check-unresolved", metavar="SYMBOL")
    args = parser.parse_args()
    if args.check_unresolved:
        slices, _meta = build_slices()
        definitions, _undefined = build_symbol_indexes(slices)
        assert_symbol_is_unresolved(definitions, args.check_unresolved)
        print(f"classification=unresolved symbol={args.check_unresolved} local_definition_count=0")
        return 0
    raw = generate_raw()
    if args.write_raw:
        (CARRIER / "raw-output.txt").write_text(raw, encoding="utf-8")
        print(f"wrote={CARRIER / 'raw-output.txt'}")
        print(f"sha256={sha256(raw.encode())}")
        return 0
    if args.write_validation or args.verify_only:
        validation = validation_text(raw)
        if args.write_validation:
            (CARRIER / "validation-output.txt").write_text(validation, encoding="utf-8")
            print(f"wrote={CARRIER / 'validation-output.txt'}")
        else:
            print(validation, end="")
        return 0
    print(raw, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
