#!/usr/bin/env python3
"""Acquire and validate only the exact HSL cinterop KLIBs for haversine 03202f5.

The authoritative linkage is the Gradle module metadata published beside the two
canonical Apple KLIBs on Maven Central.  This script deliberately does not fetch
the separately listed PPCommon cinterop artifacts.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import struct
import tempfile
import urllib.request
import xml.etree.ElementTree as ET
import zipfile


HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[1]
ARTIFACTS = HERE / "artifacts"
METADATA = HERE / "metadata"
RESPONSES = HERE / "responses"
INVENTORIES = HERE / "inventories"
EXTRACTED = HERE / "extracted"

BASE = "https://repo1.maven.org/maven2/io/github/coredevices/haversine"
GROUP = "io.github.coredevices.haversine"
COMPONENT = "haversine"
VERSION = "03202f5"
DEPENDENCY_UNIQUE_NAME = (
    "io.github.coredevices.haversine:haversine-cinterop-haversineSatelliteLibrary"
)

BRIEF = WORKSPACE / "brief.md"
BRIEF_SHA256 = "941cb0d94c37b5ac9373faaa431ec149e962137768db92a4c55d76420babbaf4"
PHASE3 = WORKSPACE / "evidence" / "phase3-satellite-metadata-03202f5"
PHASE3_IDENTITIES = {
    "decode_phase3.py": "e1424ec3839f9aabe9334eaa952cbccfe6b2e1c164f60c78209a5880eaaa1018",
    "decoder-output.txt": "cfb432b80a99f9746ee0c2fd2536bca705bf893011893f1bb813fbcb40de4803",
    "PHASE3-EVIDENCE.md": "4276f3c701fb6bbbd1f98cec6389f26a6fa20de3524f55f9ec73c1a211d6d73c",
}
PREDECESSOR_IDENTITIES = {
    WORKSPACE / "evidence/phase1-transfercomplete-03202f5/decode_phase1.py":
        "b01360b225460ab65d1011976981b19788e510ad084d72733aa265bf8af78198",
    WORKSPACE / "evidence/phase1-transfercomplete-03202f5/PHASE1-EVIDENCE.md":
        "486d3c11c43b8acf5496287817a14b004843144bc2aa8712c1ab75be19ca9095",
    WORKSPACE / "evidence/phase2-collection-trace-03202f5/decode_phase2.py":
        "f3ac774163499bdc504c8816bc06799974225f46b4bcbe83de3891f9f93ee60e",
    WORKSPACE / "evidence/phase2-collection-trace-03202f5/PHASE2-EVIDENCE.md":
        "13fc02e245777061e09ddfbeb53288f4cc585f2d85c48af093c476f8312705ad",
}

TARGETS = {
    "iosarm64": {
        "canonical": WORKSPACE
        / "artifacts/03202f5/downloads/haversine-iosarm64-03202f5.klib",
        "canonical_sha256": "4f14675b857cff246dbc8ad607c3003972cc04506823e5ab40a42055eb7ec576",
        "canonical_manifest": WORKSPACE
        / "artifacts/03202f5/extracted/iosarm64/default/manifest",
        "module": "haversine-iosarm64",
        "variant": "iosArm64ApiElements-published",
        "native_target": "ios_arm64",
    },
    "iossimulatorarm64": {
        "canonical": WORKSPACE
        / "artifacts/03202f5/downloads/haversine-iossimulatorarm64-03202f5.klib",
        "canonical_sha256": "9ba0534f81762d59c2e73b24f053933836fe10cbdf7497d578f8e950f53e46a7",
        "canonical_manifest": WORKSPACE
        / "artifacts/03202f5/extracted/iossimulatorarm64/default/manifest",
        "module": "haversine-iossimulatorarm64",
        "variant": "iosSimulatorArm64ApiElements-published",
        "native_target": "ios_simulator_arm64",
    },
}


def digest(data: bytes, algorithm: str = "sha256") -> str:
    return hashlib.new(algorithm, data).hexdigest()


def file_digest(path: Path, algorithm: str = "sha256") -> str:
    h = hashlib.new(algorithm)
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def ensure_bytes(path: Path, data: bytes) -> None:
    """Create a durable file without replacing a differing candidate."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_bytes() != data:
            raise AssertionError(f"refusing to replace differing existing file: {path}")
        return
    with tempfile.NamedTemporaryFile(
        prefix=f".{path.name}.", suffix=".tmp", dir=path.parent, delete=False
    ) as stream:
        temp_path = Path(stream.name)
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temp_path, path)


def ensure_text(path: Path, text: str) -> None:
    ensure_bytes(path, text.encode("utf-8"))


def replace_bytes(path: Path, data: bytes) -> None:
    """Atomically regenerate a named derived-evidence file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_bytes() == data:
        return
    with tempfile.NamedTemporaryFile(
        prefix=f".{path.name}.", suffix=".tmp", dir=path.parent, delete=False
    ) as stream:
        temp_path = Path(stream.name)
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temp_path, path)


def replace_text(path: Path, text: str) -> None:
    replace_bytes(path, text.encode("utf-8"))


def manifest_values(data: bytes) -> dict[str, str]:
    result: dict[str, str] = {}
    for line in data.decode("utf-8").splitlines():
        if not line:
            continue
        key, value = line.split("=", 1)
        result[key] = value.replace(r"\:", ":")
    return result


def pom_identity(data: bytes) -> tuple[str, str, str, str | None, str | None]:
    root = ET.fromstring(data)
    ns = {"m": "http://maven.apache.org/POM/4.0.0"}

    def value(name: str) -> str | None:
        node = root.find(f"m:{name}", ns)
        return node.text if node is not None else None

    scm = root.find("m:scm/m:url", ns)
    return (
        value("groupId") or "",
        value("artifactId") or "",
        value("version") or "",
        value("url"),
        scm.text if scm is not None else None,
    )


class Retrieved:
    def __init__(
        self,
        label: str,
        requested: str,
        effective: str,
        status: int,
        data: bytes,
        headers: list[tuple[str, str]],
    ) -> None:
        self.label = label
        self.requested = requested
        self.effective = effective
        self.status = status
        self.data = data
        self.headers = headers


def fetch(label: str, url: str) -> Retrieved:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "LongHorizon-HSL-provenance/1.0"},
        method="GET",
    )
    with urllib.request.urlopen(request, timeout=90) as response:
        status = int(response.status)
        effective = response.geturl()
        data = response.read()
        headers = list(response.headers.items())
    if status != 200:
        raise AssertionError(f"{label}: expected HTTP 200, got {status}")
    if effective != url:
        raise AssertionError(f"{label}: unexpected redirect to {effective}")
    return Retrieved(label, url, effective, status, data, headers)


def response_text(item: Retrieved) -> str:
    lines = [
        f"label: {item.label}",
        f"requested-url: {item.requested}",
        f"http-status: {item.status}",
        f"effective-url: {item.effective}",
        f"payload-bytes: {len(item.data)}",
        f"payload-sha256: {digest(item.data)}",
        "response-headers:",
    ]
    lines.extend(f"  {key}: {value}" for key, value in item.headers)
    return "\n".join(lines) + "\n"


def parse_ar(data: bytes) -> list[tuple[str, bytes]]:
    if not data.startswith(b"!<arch>\n"):
        return []
    offset = 8
    string_table = b""
    result: list[tuple[str, bytes]] = []
    while offset < len(data):
        if offset + 60 > len(data):
            raise AssertionError(f"truncated ar header at {offset}")
        header = data[offset : offset + 60]
        if header[58:60] != b"`\n":
            raise AssertionError(f"bad ar trailer at {offset}")
        raw_name = header[:16].decode("ascii", "replace").rstrip()
        size = int(header[48:58].decode("ascii").strip())
        payload_start = offset + 60
        payload_end = payload_start + size
        if payload_end > len(data):
            raise AssertionError(f"truncated ar payload at {offset}")
        payload = data[payload_start:payload_end]
        name = raw_name.rstrip("/")
        member = payload
        if raw_name.startswith("#1/"):
            name_size = int(raw_name[3:])
            name = payload[:name_size].rstrip(b"\x00").decode("utf-8", "replace")
            member = payload[name_size:]
        elif raw_name == "//":
            string_table = payload
            name = "//"
        elif raw_name.startswith("/") and raw_name[1:].isdigit() and string_table:
            name_offset = int(raw_name[1:])
            terminator = string_table.find(b"/\n", name_offset)
            if terminator < 0:
                terminator = len(string_table)
            name = string_table[name_offset:terminator].decode("utf-8", "replace")
        if name not in {"", "/", "//", "__.SYMDEF", "__.SYMDEF SORTED"}:
            result.append((name, member))
        offset = payload_end + (size & 1)
    if offset != len(data):
        raise AssertionError("ar archive has trailing or misaligned data")
    return result


MACHO_MAGICS = {
    b"\xfe\xed\xfa\xce": "Mach-O 32-bit big-endian",
    b"\xce\xfa\xed\xfe": "Mach-O 32-bit little-endian",
    b"\xfe\xed\xfa\xcf": "Mach-O 64-bit big-endian",
    b"\xcf\xfa\xed\xfe": "Mach-O 64-bit little-endian",
    b"\xca\xfe\xba\xbe": "Mach-O universal/fat big-endian",
    b"\xbe\xba\xfe\xca": "Mach-O universal/fat little-endian",
    b"\xca\xfe\xba\xbf": "Mach-O universal/fat64 big-endian",
    b"\xbf\xba\xfe\xca": "Mach-O universal/fat64 little-endian",
}

CPU_TYPES = {
    7: "x86",
    12: "arm",
    0x01000007: "x86_64",
    0x0100000C: "arm64",
}


def parse_fat(data: bytes) -> list[tuple[str, int, int, bytes]]:
    """Return architecture, cpu type, subtype, and bytes for a Mach-O fat file."""
    magic = data[:4]
    formats = {
        b"\xca\xfe\xba\xbe": (">", False),
        b"\xbe\xba\xfe\xca": ("<", False),
        b"\xca\xfe\xba\xbf": (">", True),
        b"\xbf\xba\xfe\xca": ("<", True),
    }
    if magic not in formats:
        return []
    endian, is_64 = formats[magic]
    count = struct.unpack_from(endian + "I", data, 4)[0]
    entry_size = 32 if is_64 else 20
    header_size = 8 + count * entry_size
    if header_size > len(data):
        raise AssertionError("truncated Mach-O fat architecture table")
    result: list[tuple[str, int, int, bytes]] = []
    for index in range(count):
        offset = 8 + index * entry_size
        if is_64:
            cpu_type, cpu_subtype, slice_offset, slice_size, _align, _reserved = (
                struct.unpack_from(endian + "IIQQII", data, offset)
            )
        else:
            cpu_type, cpu_subtype, slice_offset, slice_size, _align = struct.unpack_from(
                endian + "IIIII", data, offset
            )
        end = slice_offset + slice_size
        if slice_offset < header_size or end > len(data):
            raise AssertionError("invalid Mach-O fat slice bounds")
        architecture = CPU_TYPES.get(cpu_type, f"cpu-{cpu_type:#x}")
        result.append((architecture, cpu_type, cpu_subtype, data[slice_offset:end]))
    return result


def payload_kind(data: bytes) -> str:
    if data[:4] in MACHO_MAGICS:
        return MACHO_MAGICS[data[:4]]
    if data.startswith(b"!<arch>\n"):
        return "Unix ar archive"
    if data.startswith(b"BC\xc0\xde"):
        return "LLVM bitcode"
    if data.startswith(b"\xde\xc0\x17\x0b") and b"BC\xc0\xde" in data[:64]:
        return "LLVM bitcode wrapper"
    if data.startswith(b"PK\x03\x04"):
        return "ZIP data"
    if data.startswith(b"\x7fELF"):
        return "ELF data"
    if not data:
        return "empty"
    try:
        data.decode("utf-8")
        return "UTF-8 text"
    except UnicodeDecodeError:
        return "binary/serialized data"


def macho_code_summary(data: bytes) -> tuple[str, int, int, int]:
    """Return architecture, Mach-O filetype, code-section count, and code bytes."""
    magic = data[:4]
    thin_formats = {
        b"\xfe\xed\xfa\xce": (">", False),
        b"\xce\xfa\xed\xfe": ("<", False),
        b"\xfe\xed\xfa\xcf": (">", True),
        b"\xcf\xfa\xed\xfe": ("<", True),
    }
    if magic not in thin_formats:
        return ("-", 0, 0, 0)
    endian, is_64 = thin_formats[magic]
    header_format = endian + ("IiiIIIII" if is_64 else "IiiIIII")
    header_size = struct.calcsize(header_format)
    if len(data) < header_size:
        raise AssertionError("truncated Mach-O header")
    values = struct.unpack_from(header_format, data, 0)
    cpu_type = values[1] & 0xFFFFFFFF
    file_type = values[3]
    command_count = values[4]
    command_bytes = values[5]
    if header_size + command_bytes > len(data):
        raise AssertionError("truncated Mach-O load-command region")
    command_offset = header_size
    code_sections = 0
    code_bytes = 0
    for _ in range(command_count):
        if command_offset + 8 > len(data):
            raise AssertionError("truncated Mach-O load command")
        command, command_size = struct.unpack_from(endian + "II", data, command_offset)
        if command_size < 8 or command_offset + command_size > len(data):
            raise AssertionError("invalid Mach-O load-command size")
        if is_64 and command == 0x19:
            if command_size < 72:
                raise AssertionError("short LC_SEGMENT_64")
            section_count = struct.unpack_from(endian + "I", data, command_offset + 64)[0]
            if 72 + section_count * 80 > command_size:
                raise AssertionError("short Mach-O 64-bit section table")
            for section_index in range(section_count):
                section_offset = command_offset + 72 + section_index * 80
                section_name = (
                    data[section_offset : section_offset + 16]
                    .split(b"\x00", 1)[0]
                    .decode("ascii", "replace")
                )
                section_size = struct.unpack_from(
                    endian + "Q", data, section_offset + 40
                )[0]
                flags = struct.unpack_from(endian + "I", data, section_offset + 64)[0]
                is_code = (
                    section_name == "__text"
                    or bool(flags & 0x80000000)
                    or bool(flags & 0x00000400)
                )
                if is_code and section_size:
                    code_sections += 1
                    code_bytes += section_size
        command_offset += command_size
    return (CPU_TYPES.get(cpu_type, f"cpu-{cpu_type:#x}"), file_type, code_sections, code_bytes)


def safe_member(name: str) -> bool:
    path = PurePosixPath(name)
    return not path.is_absolute() and ".." not in path.parts


def acquire() -> None:
    retrievals: list[Retrieved] = []

    def get_and_save(label: str, url: str, path: Path) -> bytes:
        item = fetch(label, url)
        retrievals.append(item)
        ensure_bytes(path, item.data)
        ensure_text(RESPONSES / f"{label}-response.txt", response_text(item))
        return item.data

    root_module_url = f"{BASE}/{COMPONENT}/{VERSION}/{COMPONENT}-{VERSION}.module"
    root_pom_url = f"{BASE}/{COMPONENT}/{VERSION}/{COMPONENT}-{VERSION}.pom"
    get_and_save(
        "root-module",
        root_module_url,
        METADATA / f"{COMPONENT}-{VERSION}.module",
    )
    get_and_save(
        "root-pom",
        root_pom_url,
        METADATA / f"{COMPONENT}-{VERSION}.pom",
    )

    for key, spec in TARGETS.items():
        module = str(spec["module"])
        module_url = f"{BASE}/{module}/{VERSION}/{module}-{VERSION}.module"
        pom_url = f"{BASE}/{module}/{VERSION}/{module}-{VERSION}.pom"
        module_data = get_and_save(
            f"{key}-module", module_url, METADATA / f"{module}-{VERSION}.module"
        )
        get_and_save(f"{key}-pom", pom_url, METADATA / f"{module}-{VERSION}.pom")

        model = json.loads(module_data)
        matching_variants = [
            variant
            for variant in model["variants"]
            if variant.get("name") == spec["variant"]
            and variant.get("attributes", {}).get("org.jetbrains.kotlin.native.target")
            == spec["native_target"]
        ]
        if len(matching_variants) != 1:
            raise AssertionError(f"{key}: exact Apple API variant was not unique")
        hsl_files = [
            item
            for item in matching_variants[0].get("files", [])
            if item.get("url", "").endswith(
                "-cinterop-haversineSatelliteLibrary.klib"
            )
        ]
        if len(hsl_files) != 1:
            raise AssertionError(f"{key}: exact HSL cinterop file was not unique")
        selected = hsl_files[0]
        filename = selected["url"]
        artifact_url = f"{BASE}/{module}/{VERSION}/{filename}"
        artifact_data = get_and_save(
            f"{key}-hsl-klib", artifact_url, ARTIFACTS / filename
        )
        sidecar_data = get_and_save(
            f"{key}-hsl-sha256",
            artifact_url + ".sha256",
            METADATA / f"{filename}.sha256",
        )
        if sidecar_data.decode("ascii").strip().split()[0] != selected["sha256"]:
            raise AssertionError(f"{key}: repository SHA-256 sidecar disagrees with module")
        if digest(artifact_data) != selected["sha256"]:
            raise AssertionError(f"{key}: downloaded artifact SHA-256 mismatch")

    retrieved_at = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace(
        "+00:00", "Z"
    )
    lines = [
        "HSL dependency retrieval record",
        f"retrieved-at-utc: {retrieved_at}",
        "source-boundary: exact Maven Central publication metadata and files only",
        "PPCommon-artifact-requests: 0",
        "",
        "label\thttp\tbytes\tsha256\tredirects\trequested/effective URL",
    ]
    for item in retrievals:
        lines.append(
            "\t".join(
                [
                    item.label,
                    str(item.status),
                    str(len(item.data)),
                    digest(item.data),
                    "0" if item.requested == item.effective else "unexpected",
                    item.requested,
                ]
            )
        )
    lines.extend(
        [
            "",
            "The root POM names https://github.com/coredevices/haversine-kmp as project/SCM URL.",
            "No source-repository query was needed because the exact target-specific HSL",
            "cinterop files were available and hash-pinned in the canonical publication metadata.",
            "No PPCommon artifact or checksum endpoint was requested.",
        ]
    )
    ensure_text(HERE / "retrieval-record.txt", "\n".join(lines) + "\n")


def verify_remote() -> str:
    """Re-fetch the exact bounded endpoint set and compare it to saved bytes."""
    checks: list[tuple[str, str, Path]] = [
        (
            "root-module",
            f"{BASE}/{COMPONENT}/{VERSION}/{COMPONENT}-{VERSION}.module",
            METADATA / f"{COMPONENT}-{VERSION}.module",
        ),
        (
            "root-pom",
            f"{BASE}/{COMPONENT}/{VERSION}/{COMPONENT}-{VERSION}.pom",
            METADATA / f"{COMPONENT}-{VERSION}.pom",
        ),
    ]
    for key, spec in TARGETS.items():
        module = str(spec["module"])
        module_path = METADATA / f"{module}-{VERSION}.module"
        model = json.loads(module_path.read_bytes())
        variant = next(
            variant
            for variant in model["variants"]
            if variant.get("name") == spec["variant"]
        )
        hsl_files = [
            item
            for item in variant["files"]
            if item.get("url", "").endswith(
                "-cinterop-haversineSatelliteLibrary.klib"
            )
        ]
        if len(hsl_files) != 1:
            raise AssertionError(f"{key}: saved exact HSL mapping is no longer unique")
        filename = hsl_files[0]["url"]
        prefix = f"{BASE}/{module}/{VERSION}"
        checks.extend(
            [
                (
                    f"{key}-module",
                    f"{prefix}/{module}-{VERSION}.module",
                    module_path,
                ),
                (
                    f"{key}-pom",
                    f"{prefix}/{module}-{VERSION}.pom",
                    METADATA / f"{module}-{VERSION}.pom",
                ),
                (f"{key}-hsl-klib", f"{prefix}/{filename}", ARTIFACTS / filename),
                (
                    f"{key}-hsl-sha256",
                    f"{prefix}/{filename}.sha256",
                    METADATA / f"{filename}.sha256",
                ),
            ]
        )
    lines = [
        "Remote identity verification (exact Maven Central endpoint set; no writes)",
        "PPCommon artifact/checksum requests: 0",
    ]
    for label, url, saved_path in checks:
        item = fetch(label, url)
        saved = saved_path.read_bytes()
        if item.data != saved:
            raise AssertionError(f"{label}: remote bytes differ from saved evidence")
        lines.append(
            f"PASS {label} HTTP={item.status} redirects=0 bytes={len(item.data)} "
            f"sha256={digest(item.data)} URL={url}"
        )
    return "\n".join(lines) + "\n"


def validate(write_derived: bool) -> str:
    lines: list[str] = []

    if file_digest(BRIEF) != BRIEF_SHA256:
        raise AssertionError("authoritative brief hash changed")
    lines.append(f"PASS brief SHA-256 {BRIEF_SHA256}")
    for name, expected in PHASE3_IDENTITIES.items():
        actual = file_digest(PHASE3 / name)
        if actual != expected:
            raise AssertionError(f"Phase 3 identity changed: {name}")
    lines.append("PASS audited Phase 3 carrier identities unchanged (3 files)")
    for path, expected in PREDECESSOR_IDENTITIES.items():
        if file_digest(path) != expected:
            raise AssertionError(f"audited predecessor identity changed: {path}")
    lines.append("PASS audited Phase 1-2 carrier identities unchanged (4 files)")

    for key in TARGETS:
        inventory_path = (
            WORKSPACE / "evidence/acquisition" / f"{key}-extracted-sha256.txt"
        )
        checked = 0
        for line in inventory_path.read_text("utf-8").splitlines():
            expected, absolute_name = line.split(maxsplit=1)
            path = Path(absolute_name)
            if file_digest(path) != expected:
                raise AssertionError(f"canonical extracted-tree member changed: {path}")
            checked += 1
        if checked != 40:
            raise AssertionError(f"{key}: expected 40 canonical extracted-tree files")
    lines.append("PASS both canonical extracted-tree inventories unchanged (40 files each)")

    root_module_data = (METADATA / f"{COMPONENT}-{VERSION}.module").read_bytes()
    root_model = json.loads(root_module_data)
    expected_component = {"group": GROUP, "module": COMPONENT, "version": VERSION}
    for key, value in expected_component.items():
        if root_model.get("component", {}).get(key) != value:
            raise AssertionError(f"root component {key} mismatch")
    root_pom = (METADATA / f"{COMPONENT}-{VERSION}.pom").read_bytes()
    root_pom_identity = pom_identity(root_pom)
    if root_pom_identity[:3] != (GROUP, COMPONENT, VERSION):
        raise AssertionError("root POM identity mismatch")
    lines.append(
        f"PASS authoritative component {GROUP}:{COMPONENT}:{VERSION} metadata/POM identity"
    )

    for key, spec in TARGETS.items():
        if file_digest(Path(spec["canonical"])) != spec["canonical_sha256"]:
            raise AssertionError(f"{key}: canonical archive hash changed")
        canonical_manifest = manifest_values(Path(spec["canonical_manifest"]).read_bytes())
        dependencies = canonical_manifest.get("depends", "").split()
        if DEPENDENCY_UNIQUE_NAME not in dependencies:
            raise AssertionError(f"{key}: canonical manifest lacks exact HSL dependency")
        if canonical_manifest.get("native_targets") != spec["native_target"]:
            raise AssertionError(f"{key}: canonical manifest target mismatch")

        module = str(spec["module"])
        module_path = METADATA / f"{module}-{VERSION}.module"
        model = json.loads(module_path.read_bytes())
        component = model.get("component", {})
        if component.get("group") != GROUP or component.get("module") != COMPONENT:
            raise AssertionError(f"{key}: platform metadata component mismatch")
        if component.get("version") != VERSION:
            raise AssertionError(f"{key}: platform metadata version mismatch")
        if component.get("url") != f"../../{COMPONENT}/{VERSION}/{COMPONENT}-{VERSION}.module":
            raise AssertionError(f"{key}: platform-to-root component URL mismatch")
        platform_pom_identity = pom_identity(
            (METADATA / f"{module}-{VERSION}.pom").read_bytes()
        )
        if platform_pom_identity[:3] != (GROUP, module, VERSION):
            raise AssertionError(f"{key}: platform POM identity mismatch")

        variants = [
            variant
            for variant in model.get("variants", [])
            if variant.get("name") == spec["variant"]
        ]
        if len(variants) != 1:
            raise AssertionError(f"{key}: variant name not unique")
        variant = variants[0]
        attrs = variant.get("attributes", {})
        expected_attrs = {
            "artifactType": "org.jetbrains.kotlin.klib",
            "org.gradle.category": "library",
            "org.gradle.usage": "kotlin-api",
            "org.jetbrains.kotlin.native.target": spec["native_target"],
            "org.jetbrains.kotlin.platform.type": "native",
        }
        for attr, expected in expected_attrs.items():
            if attrs.get(attr) != expected:
                raise AssertionError(f"{key}: variant attribute {attr} mismatch")

        hsl_files = [
            item
            for item in variant.get("files", [])
            if item.get("url", "").endswith(
                "-cinterop-haversineSatelliteLibrary.klib"
            )
        ]
        if len(hsl_files) != 1:
            raise AssertionError(f"{key}: exact HSL artifact mapping not unique")
        selected = hsl_files[0]
        filename = selected["url"]
        expected_name_fragment = (
            f"Cinterop-haversineSatelliteLibraryMain-{VERSION}.klib"
        )
        if not selected.get("name", "").endswith(expected_name_fragment):
            raise AssertionError(f"{key}: logical HSL cinterop filename mismatch")
        artifact_path = ARTIFACTS / filename
        artifact_data = artifact_path.read_bytes()
        if len(artifact_data) != selected["size"]:
            raise AssertionError(f"{key}: artifact size mismatch")
        for algorithm in ("sha512", "sha256", "sha1", "md5"):
            if digest(artifact_data, algorithm) != selected[algorithm]:
                raise AssertionError(f"{key}: artifact {algorithm} mismatch")
        sidecar = (METADATA / f"{filename}.sha256").read_text("ascii").strip().split()[0]
        if sidecar != selected["sha256"]:
            raise AssertionError(f"{key}: saved SHA-256 sidecar mismatch")

        with zipfile.ZipFile(artifact_path) as archive:
            entries = archive.infolist()
            names = [entry.filename for entry in entries]
            if len(names) != len(set(names)):
                raise AssertionError(f"{key}: duplicate ZIP member")
            if not all(safe_member(name) for name in names):
                raise AssertionError(f"{key}: unsafe ZIP member path")
            bad_member = archive.testzip()
            if bad_member is not None:
                raise AssertionError(f"{key}: CRC failure at {bad_member}")
            manifest_names = [name for name in names if name.endswith("/manifest")]
            if len(manifest_names) != 1:
                raise AssertionError(f"{key}: KLIB manifest not unique")
            hsl_manifest_data = archive.read(manifest_names[0])
            hsl_manifest = manifest_values(hsl_manifest_data)
            if hsl_manifest.get("unique_name") != DEPENDENCY_UNIQUE_NAME:
                raise AssertionError(f"{key}: cinterop unique_name mismatch")
            if hsl_manifest.get("native_targets") != spec["native_target"]:
                raise AssertionError(f"{key}: cinterop native target mismatch")

            inventory_lines = [
                "index\tcompressed\tuncompressed\tcrc32\tsha256\tkind\tmember"
            ]
            hash_lines = ["sha256\tbytes\tmember"]
            ar_detail_lines = [
                "container-member\tobject-index\tobject-bytes\tsha256\tkind\tarchitecture\tMach-O-filetype\tcode-sections\tcode-bytes\tobject-member"
            ]
            ar_container_count = 0
            ar_object_count = 0
            macho_object_count = 0
            llvm_bitcode_object_count = 0
            direct_macho_count = 0
            direct_bitcode_count = 0
            fat_container_count = 0
            fat_slice_count = 0
            fat_ar_slice_count = 0
            macho_code_object_count = 0
            macho_code_section_count = 0
            macho_code_bytes = 0
            ir_body_members: list[tuple[str, int, str]] = []
            native_payload_members: list[tuple[str, int, str]] = []

            for index, entry in enumerate(entries):
                member_data = b"" if entry.is_dir() else archive.read(entry)
                kind = "directory" if entry.is_dir() else payload_kind(member_data)
                member_sha = "-" if entry.is_dir() else digest(member_data)
                inventory_lines.append(
                    "\t".join(
                        [
                            str(index),
                            str(entry.compress_size),
                            str(entry.file_size),
                            f"{entry.CRC:08x}",
                            member_sha,
                            kind,
                            entry.filename,
                        ]
                    )
                )
                if entry.is_dir():
                    continue
                hash_lines.append(f"{member_sha}\t{entry.file_size}\t{entry.filename}")
                if entry.filename.endswith("/ir/bodies.knb"):
                    ir_body_members.append((entry.filename, entry.file_size, kind))
                if (
                    "/targets/" in entry.filename
                    or "/native/" in entry.filename
                    or kind in {
                        "Unix ar archive",
                        "LLVM bitcode",
                        "LLVM bitcode wrapper",
                    }
                    or kind.startswith("Mach-O")
                ):
                    native_payload_members.append((entry.filename, entry.file_size, kind))
                if kind.startswith("Mach-O"):
                    direct_macho_count += 1
                if kind in {"LLVM bitcode", "LLVM bitcode wrapper"}:
                    direct_bitcode_count += 1
                if kind == "Unix ar archive":
                    ar_container_count += 1
                    objects = parse_ar(member_data)
                    for object_index, (object_name, object_data) in enumerate(objects):
                        object_kind = payload_kind(object_data)
                        architecture, file_type, code_sections, code_bytes = (
                            macho_code_summary(object_data)
                        )
                        ar_object_count += 1
                        macho_object_count += int(object_kind.startswith("Mach-O"))
                        llvm_bitcode_object_count += int(object_kind == "LLVM bitcode")
                        macho_code_object_count += int(code_bytes > 0)
                        macho_code_section_count += code_sections
                        macho_code_bytes += code_bytes
                        ar_detail_lines.append(
                            "\t".join(
                                [
                                    entry.filename,
                                    str(object_index),
                                    str(len(object_data)),
                                    digest(object_data),
                                    object_kind,
                                    architecture,
                                    str(file_type),
                                    str(code_sections),
                                    str(code_bytes),
                                    object_name,
                                ]
                            )
                        )
                fat_slices = parse_fat(member_data)
                if fat_slices:
                    fat_container_count += 1
                    for architecture, cpu_type, cpu_subtype, slice_data in fat_slices:
                        fat_slice_count += 1
                        slice_kind = payload_kind(slice_data)
                        slice_architecture, slice_file_type, slice_code_sections, slice_code_bytes = (
                            macho_code_summary(slice_data)
                        )
                        macho_code_object_count += int(slice_code_bytes > 0)
                        macho_code_section_count += slice_code_sections
                        macho_code_bytes += slice_code_bytes
                        ar_detail_lines.append(
                            "\t".join(
                                [
                                    entry.filename,
                                    f"fat-{architecture}",
                                    str(len(slice_data)),
                                    digest(slice_data),
                                    slice_kind,
                                    slice_architecture,
                                    str(slice_file_type),
                                    str(slice_code_sections),
                                    str(slice_code_bytes),
                                    f"fat-slice cpu={cpu_type:#x} subtype={cpu_subtype:#x}",
                                ]
                            )
                        )
                        if slice_kind.startswith("Mach-O"):
                            macho_object_count += 1
                        if slice_kind in {"LLVM bitcode", "LLVM bitcode wrapper"}:
                            llvm_bitcode_object_count += 1
                        if slice_kind == "Unix ar archive":
                            fat_ar_slice_count += 1
                            objects = parse_ar(slice_data)
                            for object_index, (object_name, object_data) in enumerate(objects):
                                object_kind = payload_kind(object_data)
                                architecture_name, file_type, code_sections, code_bytes = (
                                    macho_code_summary(object_data)
                                )
                                ar_object_count += 1
                                macho_object_count += int(object_kind.startswith("Mach-O"))
                                llvm_bitcode_object_count += int(
                                    object_kind in {"LLVM bitcode", "LLVM bitcode wrapper"}
                                )
                                macho_code_object_count += int(code_bytes > 0)
                                macho_code_section_count += code_sections
                                macho_code_bytes += code_bytes
                                ar_detail_lines.append(
                                    "\t".join(
                                        [
                                            entry.filename,
                                            f"fat-{architecture}-object-{object_index}",
                                            str(len(object_data)),
                                            digest(object_data),
                                            object_kind,
                                            architecture_name,
                                            str(file_type),
                                            str(code_sections),
                                            str(code_bytes),
                                            object_name,
                                        ]
                                    )
                                )

                if write_derived:
                    destination = EXTRACTED / key / PurePosixPath(entry.filename)
                    if entry.is_dir():
                        destination.mkdir(parents=True, exist_ok=True)
                    else:
                        ensure_bytes(destination, member_data)

        if not native_payload_members:
            implementation_class = "metadata-only (no target/native payload member)"
        elif macho_code_object_count > 0 and macho_code_bytes > 0:
            implementation_class = (
                "implementation-bearing native Mach-O object bodies present "
                "(nonzero code sections)"
            )
        elif direct_bitcode_count + llvm_bitcode_object_count > 0:
            implementation_class = "implementation-bearing LLVM bitcode payload present"
        else:
            implementation_class = "target/native payload present; object format unclassified"

        classification_lines = [
            f"target-key: {key}",
            f"canonical-manifest-dependency: {DEPENDENCY_UNIQUE_NAME}",
            "canonical-manifest-dependency-version: absent",
            f"component-coordinate: {GROUP}:{COMPONENT}:{VERSION}",
            f"platform-publication-module: {GROUP}:{module}:{VERSION}",
            f"variant-name: {spec['variant']}",
            f"variant-native-target: {spec['native_target']}",
            f"logical-file-name: {selected['name']}",
            f"artifact-url-name: {filename}",
            f"artifact-bytes: {len(artifact_data)}",
            f"artifact-sha512: {selected['sha512']}",
            f"artifact-sha256: {selected['sha256']}",
            f"artifact-sha1: {selected['sha1']}",
            f"artifact-md5: {selected['md5']}",
            f"archive-entry-count: {len(entries)}",
            f"manifest-member: {manifest_names[0]}",
            f"manifest-unique_name: {hsl_manifest['unique_name']}",
            f"manifest-native_targets: {hsl_manifest['native_targets']}",
            f"serialized-ir-body-container-count: {len(ir_body_members)}",
            f"target/native-payload-member-count: {len(native_payload_members)}",
            f"direct-Mach-O-member-count: {direct_macho_count}",
            f"direct-LLVM-bitcode-member-count: {direct_bitcode_count}",
            f"fat-container-count: {fat_container_count}",
            f"fat-slice-count: {fat_slice_count}",
            f"fat-ar-slice-count: {fat_ar_slice_count}",
            f"ar-container-count: {ar_container_count}",
            f"ar-object-count: {ar_object_count}",
            f"ar-Mach-O-object-count: {macho_object_count}",
            f"ar-LLVM-bitcode-object-count: {llvm_bitcode_object_count}",
            f"Mach-O-code-object-count: {macho_code_object_count}",
            f"Mach-O-code-section-count: {macho_code_section_count}",
            f"Mach-O-code-section-bytes: {macho_code_bytes}",
            f"classification: {implementation_class}",
            "",
            "Serialized IR body containers:",
        ]
        classification_lines.extend(
            f"- {name}\t{size}\t{kind}" for name, size, kind in ir_body_members
        )
        classification_lines.append("")
        classification_lines.append("Target/native payload members:")
        classification_lines.extend(
            f"- {name}\t{size}\t{kind}" for name, size, kind in native_payload_members
        )
        classification_lines.extend(
            [
                "",
                "Scope note: payload presence/classification is an acquisition fact only.",
                "No behavioral, codec, framing, encryption, or secret conclusion is made.",
            ]
        )

        if write_derived:
            replace_text(
                INVENTORIES / f"{key}-archive-inventory.txt",
                "\n".join(inventory_lines) + "\n",
            )
            replace_text(
                INVENTORIES / f"{key}-member-hashes.txt",
                "\n".join(hash_lines) + "\n",
            )
            replace_bytes(INVENTORIES / f"{key}-manifest.txt", hsl_manifest_data)
            replace_text(
                INVENTORIES / f"{key}-native-object-inventory.txt",
                "\n".join(ar_detail_lines) + "\n",
            )
            replace_text(
                INVENTORIES / f"{key}-classification.txt",
                "\n".join(classification_lines) + "\n",
            )

        lines.append(
            "PASS "
            + f"{key} {spec['variant']} -> {filename} "
            + f"bytes={len(artifact_data)} sha256={selected['sha256']}"
        )
        lines.append(
            "PASS "
            + f"{key} KLIB entries={len(entries)} target={spec['native_target']} "
            + f"ir-bodies={len(ir_body_members)} ar={ar_container_count} "
            + f"fat-slices={fat_slice_count} Mach-O-objects={macho_object_count} "
            + f"code-objects={macho_code_object_count} code-bytes={macho_code_bytes} "
            + f"LLVM-bitcode-members/objects={direct_bitcode_count + llvm_bitcode_object_count}"
        )
        lines.append(f"PASS {key} classification: {implementation_class}")

    lines.append("PASS canonical archives and audited Phase 3 carriers preserved")
    lines.append("PASS PPCommon artifact acquisition intentionally excluded")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--verify-only",
        action="store_true",
        help="validate saved evidence without network access or filesystem writes",
    )
    parser.add_argument(
        "--regenerate-derived",
        action="store_true",
        help="regenerate inventories from saved inputs without network access",
    )
    parser.add_argument(
        "--verify-remote",
        action="store_true",
        help="re-fetch the exact saved endpoint set and compare without writes",
    )
    args = parser.parse_args()

    if args.verify_only:
        print(validate(write_derived=False), end="")
        return 0
    if args.regenerate_derived:
        validation = validate(write_derived=True)
        replace_text(HERE / "validation-output.txt", validation)
        print(validation, end="")
        return 0
    if args.verify_remote:
        print(validate(write_derived=False), end="")
        print(verify_remote(), end="")
        return 0

    for directory in (ARTIFACTS, METADATA, RESPONSES, INVENTORIES, EXTRACTED):
        directory.mkdir(parents=True, exist_ok=True)
    acquire()
    validation = validate(write_derived=True)
    replace_text(HERE / "validation-output.txt", validation)
    print(validation, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
