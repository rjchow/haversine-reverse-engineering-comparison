#!/usr/bin/env python3
"""Acquire and validate only the exact PPCommon cinterop KLIBs for 03202f5.

Identity is derived from the already-audited canonical manifests and HSL
dependency-provenance carrier.  This increment classifies payload presence and
architecture coverage only; it deliberately performs no PPCommon semantics.
"""

from __future__ import annotations

import argparse
import copy
import datetime as dt
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import xml.etree.ElementTree as ET
import zipfile


sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[1]
ARTIFACTS = HERE / "artifacts"
METADATA = HERE / "metadata"
RESPONSES = HERE / "responses"
INVENTORIES = HERE / "inventories"
EXTRACTED = HERE / "extracted"

HSL_PROVENANCE = WORKSPACE / "evidence" / "hsl-dependency-provenance-03202f5"
HSL_NATIVE = WORKSPACE / "evidence" / "hsl-native-application-state-03202f5"
HSL_HELPER = HSL_PROVENANCE / "acquire_validate_hsl.py"

BASE = "https://repo1.maven.org/maven2/io/github/coredevices/haversine"
GROUP = "io.github.coredevices.haversine"
COMPONENT = "haversine"
VERSION = "03202f5"
PPCOMMON_UNIQUE_NAME = f"{GROUP}:haversine-cinterop-PPCommon"
HSL_UNIQUE_NAME = f"{GROUP}:haversine-cinterop-haversineSatelliteLibrary"
BRIEF_SHA256 = "941cb0d94c37b5ac9373faaa431ec149e962137768db92a4c55d76420babbaf4"

# These are the admitted audited predecessor identities, not newly discovered
# or alternate inputs.  Metadata hashes pin the exact bytes used for selection.
TRUSTED_IDENTITIES = {
    HSL_PROVENANCE / "acquire_validate_hsl.py":
        "d841a9d41c73d45d7f24eefd376bb53bdae781b74ba73f0a8aef776073986141",
    HSL_PROVENANCE / "HSL-DEPENDENCY-EVIDENCE.md":
        "5adb2bad5b642577caa7a950d890c8950ae57230d2d66f08c15b6989bba5b0da",
    HSL_PROVENANCE / "retrieval-record.txt":
        "669914e97540299516758bbd3ba5f79d47b2e6c60518f03e9c10527c08aad65c",
    HSL_PROVENANCE / "validation-output.txt":
        "a49e3acb53fed02e75d9ff3d41b60c23281a0e34613418643eedfd67bb600e42",
    HSL_PROVENANCE / "metadata/haversine-03202f5.module":
        "fbec57094ef8dd94a9eecdfb342e355c6ba67001c8ec78165ae97c34dd13c65d",
    HSL_PROVENANCE / "metadata/haversine-03202f5.pom":
        "cdf4798be78acfe894b5f8cea17eb074a3e5bbd95350ab6b4e44884eb0a7ce8e",
    HSL_PROVENANCE / "metadata/haversine-iosarm64-03202f5.module":
        "0843b1791445ab65fa537c76aede94b1d4c660a6b86acfd9c5d40b959501c6b7",
    HSL_PROVENANCE / "metadata/haversine-iosarm64-03202f5.pom":
        "949988ead06a440c0d573ca25abb033741a6514495e78c88418c943d17ae2168",
    HSL_PROVENANCE / "metadata/haversine-iossimulatorarm64-03202f5.module":
        "c875d15237509df26c0f3b460cf70fcc2da1c95f958c9418a967a9422beb5b00",
    HSL_PROVENANCE / "metadata/haversine-iossimulatorarm64-03202f5.pom":
        "83a79100580e17ca61adb59a02ab526ebc580bff0856ab10fbaff475c8265ad9",
    HSL_PROVENANCE / "artifacts/haversine-iosarm64-03202f5-cinterop-haversineSatelliteLibrary.klib":
        "d515f1a62ad2ed7479fa964cbeb2f63e68443d4309d83c87fed4ba8f9ab1dc21",
    HSL_PROVENANCE / "artifacts/haversine-iossimulatorarm64-03202f5-cinterop-haversineSatelliteLibrary.klib":
        "98cf6bad80999aa22bc58597b43bf5400ce7e0a486481199b8a757f0f54555bf",
    HSL_NATIVE / "analyze_hsl_native.py":
        "a7f9c4987364b035be281a8c9355c239d589a8925d96441d2396daf17aaefc2e",
    HSL_NATIVE / "raw-output.txt":
        "5aae53e9ff23fd58fc96dd8b29c52687dcb73e288fa9bfc8881dc7db5eacafc7",
    HSL_NATIVE / "HSL-NATIVE-EVIDENCE.md":
        "075909865c2a54263f6f80b4bab212295f39202fb49f248d14fd22bd8f9fd851",
    HSL_NATIVE / "validation-output.txt":
        "d854985b46cbf90012cd477864e953207134110bbec994a00915df5748280ce3",
}

TARGETS = {
    "iosarm64": {
        "canonical": WORKSPACE / "artifacts/03202f5/downloads/haversine-iosarm64-03202f5.klib",
        "canonical_sha256": "4f14675b857cff246dbc8ad607c3003972cc04506823e5ab40a42055eb7ec576",
        "module": "haversine-iosarm64",
        "variant": "iosArm64ApiElements-published",
        "native_target": "ios_arm64",
        "hsl_url_name": "haversine-iosarm64-03202f5-cinterop-haversineSatelliteLibrary.klib",
        "hsl_sha256": "d515f1a62ad2ed7479fa964cbeb2f63e68443d4309d83c87fed4ba8f9ab1dc21",
    },
    "iossimulatorarm64": {
        "canonical": WORKSPACE / "artifacts/03202f5/downloads/haversine-iossimulatorarm64-03202f5.klib",
        "canonical_sha256": "9ba0534f81762d59c2e73b24f053933836fe10cbdf7497d578f8e950f53e46a7",
        "module": "haversine-iossimulatorarm64",
        "variant": "iosSimulatorArm64ApiElements-published",
        "native_target": "ios_simulator_arm64",
        "hsl_url_name": "haversine-iossimulatorarm64-03202f5-cinterop-haversineSatelliteLibrary.klib",
        "hsl_sha256": "98cf6bad80999aa22bc58597b43bf5400ce7e0a486481199b8a757f0f54555bf",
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
    """Atomically create a durable input; never replace a differing candidate."""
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
        if line:
            key, value = line.split("=", 1)
            result[key] = value.replace(r"\:", ":")
    return result


def pom_identity(data: bytes) -> tuple[str, str, str]:
    root = ET.fromstring(data)
    ns = {"m": "http://maven.apache.org/POM/4.0.0"}
    values = []
    for name in ("groupId", "artifactId", "version"):
        node = root.find(f"m:{name}", ns)
        values.append(node.text if node is not None and node.text else "")
    return tuple(values)  # type: ignore[return-value]


def load_hsl_helper():
    if file_digest(HSL_HELPER) != TRUSTED_IDENTITIES[HSL_HELPER]:
        raise AssertionError("audited HSL helper identity mismatch before parser reuse")
    spec = importlib.util.spec_from_file_location("audited_hsl_parser", HSL_HELPER)
    if spec is None or spec.loader is None:
        raise AssertionError("cannot load audited HSL parser")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


HSL_PARSER = load_hsl_helper()


def canonical_manifest(path: Path) -> dict[str, str]:
    with zipfile.ZipFile(path) as archive:
        names = [name for name in archive.namelist() if name.endswith("/manifest")]
        if len(names) != 1:
            raise AssertionError(f"canonical KLIB manifest not unique: {path}")
        return manifest_values(archive.read(names[0]))


def exact_variant(model: dict, name: str, target: str) -> dict:
    variants = [
        item for item in model.get("variants", [])
        if item.get("name") == name
        and item.get("attributes", {}).get("org.jetbrains.kotlin.native.target") == target
    ]
    if len(variants) != 1:
        raise AssertionError(f"variant is missing or ambiguous: {name}/{target}")
    return variants[0]


def authoritative_selection_from_models(models: dict[str, dict]) -> dict[str, dict]:
    """Resolve PPCommon from an exact in-memory root/platform metadata set."""
    root = models[f"{COMPONENT}-{VERSION}.module"]
    component = root.get("component", {})
    if (component.get("group"), component.get("module"), component.get("version")) != (
        GROUP, COMPONENT, VERSION
    ):
        raise AssertionError("root component identity mismatch")

    selections: dict[str, dict] = {}
    for key, configured in TARGETS.items():
        root_variant = exact_variant(root, str(configured["variant"]), str(configured["native_target"]))
        available = root_variant.get("available-at", {})
        module = str(configured["module"])
        expected_available = {
            "url": f"../../{module}/{VERSION}/{module}-{VERSION}.module",
            "group": GROUP,
            "module": module,
            "version": VERSION,
        }
        if available != expected_available:
            raise AssertionError(f"{key}: root available-at mapping mismatch")

        model = models[f"{module}-{VERSION}.module"]
        platform_component = model.get("component", {})
        if (
            platform_component.get("group"),
            platform_component.get("module"),
            platform_component.get("version"),
            platform_component.get("url"),
        ) != (
            GROUP,
            COMPONENT,
            VERSION,
            f"../../{COMPONENT}/{VERSION}/{COMPONENT}-{VERSION}.module",
        ):
            raise AssertionError(f"{key}: platform-to-root component identity mismatch")

        variant = exact_variant(model, str(configured["variant"]), str(configured["native_target"]))
        attrs = variant.get("attributes", {})
        expected_attrs = {
            "artifactType": "org.jetbrains.kotlin.klib",
            "org.gradle.category": "library",
            "org.gradle.usage": "kotlin-api",
            "org.jetbrains.kotlin.native.target": configured["native_target"],
            "org.jetbrains.kotlin.platform.type": "native",
        }
        for attr, expected in expected_attrs.items():
            if attrs.get(attr) != expected:
                raise AssertionError(f"{key}: variant attribute mismatch: {attr}")

        hsl_files = [
            item for item in variant.get("files", [])
            if item.get("url") == configured["hsl_url_name"]
        ]
        if len(hsl_files) != 1 or hsl_files[0].get("sha256") != configured["hsl_sha256"]:
            raise AssertionError(f"{key}: audited HSL file anchor missing or ambiguous")

        pp_files = [
            item for item in variant.get("files", [])
            if item.get("url", "").endswith("-cinterop-PPCommon.klib")
        ]
        all_platform_pp_files = [
            item
            for candidate_variant in model.get("variants", [])
            for item in candidate_variant.get("files", [])
            if item.get("url", "").endswith("-cinterop-PPCommon.klib")
        ]
        if len(pp_files) != 1 or len(all_platform_pp_files) != 1:
            raise AssertionError(f"{key}: PPCommon candidate is missing or ambiguous")
        selected = pp_files[0]
        expected_logical_suffix = f"Cinterop-PPCommonMain-{VERSION}.klib"
        if not selected.get("name", "").endswith(expected_logical_suffix):
            raise AssertionError(f"{key}: PPCommon logical filename mismatch")
        url_name = str(selected["url"])
        if PurePosixPath(url_name).name != url_name or ".." in PurePosixPath(url_name).parts:
            raise AssertionError(f"{key}: unsafe PPCommon metadata URL")

        selections[key] = {
            "module": module,
            "variant": configured["variant"],
            "native_target": configured["native_target"],
            "root_available_at": available,
            "pp_file": selected,
            "hsl_file": hsl_files[0],
        }

    urls = [str(item["pp_file"]["url"]) for item in selections.values()]
    hashes = [str(item["pp_file"]["sha256"]) for item in selections.values()]
    if len(set(urls)) != len(urls) or len(set(hashes)) != len(hashes):
        raise AssertionError("cross-target PPCommon candidates are contaminated or duplicated")
    return selections


def authoritative_selection(source_metadata: Path) -> dict[str, dict]:
    """Resolve PPCommon only through the exact audited component metadata."""
    names = [
        f"{COMPONENT}-{VERSION}.module",
        *(f"{configured['module']}-{VERSION}.module" for configured in TARGETS.values()),
    ]
    models = {name: json.loads((source_metadata / name).read_bytes()) for name in names}
    return authoritative_selection_from_models(models)


class Retrieved:
    def __init__(self, label: str, requested: str, effective: str, status: int,
                 data: bytes, headers: list[tuple[str, str]]) -> None:
        self.label = label
        self.requested = requested
        self.effective = effective
        self.status = status
        self.data = data
        self.headers = headers


def fetch(label: str, url: str) -> Retrieved:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "LongHorizon-PPCommon-provenance/1.0"},
        method="GET",
    )
    with urllib.request.urlopen(request, timeout=90) as response:
        item = Retrieved(
            label, url, response.geturl(), int(response.status), response.read(),
            list(response.headers.items()),
        )
    if item.status != 200:
        raise AssertionError(f"{label}: expected HTTP 200, got {item.status}")
    if item.effective != url:
        raise AssertionError(f"{label}: unexpected redirect to {item.effective}")
    return item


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


def endpoint_plan(selections: dict[str, dict], root: Path) -> list[tuple[str, str, Path]]:
    result = [
        (
            "root-module",
            f"{BASE}/{COMPONENT}/{VERSION}/{COMPONENT}-{VERSION}.module",
            root / "metadata" / f"{COMPONENT}-{VERSION}.module",
        ),
        (
            "root-pom",
            f"{BASE}/{COMPONENT}/{VERSION}/{COMPONENT}-{VERSION}.pom",
            root / "metadata" / f"{COMPONENT}-{VERSION}.pom",
        ),
    ]
    for key, selected in selections.items():
        module = str(selected["module"])
        filename = str(selected["pp_file"]["url"])
        artifact_url = f"{BASE}/{module}/{VERSION}/{filename}"
        result.extend([
            (
                f"{key}-module",
                f"{BASE}/{module}/{VERSION}/{module}-{VERSION}.module",
                root / "metadata" / f"{module}-{VERSION}.module",
            ),
            (
                f"{key}-pom",
                f"{BASE}/{module}/{VERSION}/{module}-{VERSION}.pom",
                root / "metadata" / f"{module}-{VERSION}.pom",
            ),
            (f"{key}-ppcommon-klib", artifact_url, root / "artifacts" / filename),
            (
                f"{key}-ppcommon-sha256",
                artifact_url + ".sha256",
                root / "metadata" / f"{filename}.sha256",
            ),
        ])
    return result


def validate_artifact_bytes(key: str, selected: dict, artifact: bytes, sidecar: str) -> None:
    if len(artifact) != selected["size"]:
        raise AssertionError(f"{key}: artifact byte count mismatch")
    for algorithm in ("sha512", "sha256", "sha1", "md5"):
        if digest(artifact, algorithm) != selected[algorithm]:
            raise AssertionError(f"{key}: artifact {algorithm} mismatch")
    if sidecar.strip().split()[0] != selected["sha256"]:
        raise AssertionError(f"{key}: SHA-256 sidecar mismatch")


def acquire() -> None:
    selections = authoritative_selection(HSL_PROVENANCE / "metadata")
    retrievals: list[Retrieved] = []
    trusted_metadata_names = {
        f"{COMPONENT}-{VERSION}.module",
        f"{COMPONENT}-{VERSION}.pom",
        *(f"{item['module']}-{VERSION}.module" for item in selections.values()),
        *(f"{item['module']}-{VERSION}.pom" for item in selections.values()),
    }
    for label, url, destination in endpoint_plan(selections, HERE):
        item = fetch(label, url)
        retrievals.append(item)
        if destination.name in trusted_metadata_names:
            trusted = HSL_PROVENANCE / "metadata" / destination.name
            if item.data != trusted.read_bytes():
                raise AssertionError(f"{label}: remote metadata differs from audited source bytes")
        ensure_bytes(destination, item.data)
        ensure_text(RESPONSES / f"{label}-response.txt", response_text(item))

    for key, selected in selections.items():
        pp = selected["pp_file"]
        filename = str(pp["url"])
        artifact = (ARTIFACTS / filename).read_bytes()
        sidecar = (METADATA / f"{filename}.sha256").read_text("ascii")
        validate_artifact_bytes(key, pp, artifact, sidecar)

    timestamp = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace(
        "+00:00", "Z"
    )
    lines = [
        "PPCommon dependency retrieval record",
        f"retrieved-at-utc: {timestamp}",
        "source-boundary: audited canonical manifests plus exact audited HSL/root/platform metadata",
        f"resolved-component-version: {GROUP}:{COMPONENT}:{VERSION}",
        f"canonical-dependency-unique-name: {PPCOMMON_UNIQUE_NAME}",
        "standalone-PPCommon-version-in-canonical-manifest: absent",
        "semantic-analysis-performed: no",
        "",
        "label\thttp\tbytes\tsha256\tredirects\trequested/effective URL",
    ]
    for item in retrievals:
        lines.append("\t".join([
            item.label,
            str(item.status),
            str(len(item.data)),
            digest(item.data),
            "0",
            item.requested,
        ]))
    lines.extend([
        "",
        "All metadata responses byte-match the admitted round_008 HSL provenance carrier.",
        "Only the two metadata-selected PPCommon KLIBs and their exact SHA-256 sidecars were added.",
        "No alternate version, publication, architecture, mirror, repository, or source snapshot was queried.",
    ])
    ensure_text(HERE / "retrieval-record.txt", "\n".join(lines) + "\n")


def verify_response_record(label: str, url: str, payload: Path) -> None:
    data = payload.read_bytes()
    expected = "\n".join([
        f"label: {label}",
        f"requested-url: {url}",
        "http-status: 200",
        f"effective-url: {url}",
        f"payload-bytes: {len(data)}",
        f"payload-sha256: {digest(data)}",
        "response-headers:",
    ]) + "\n"
    actual = (RESPONSES / f"{label}-response.txt").read_text("utf-8")
    if not actual.startswith(expected):
        raise AssertionError(f"{label}: response evidence does not match saved payload")


def expected_remote_validation(selections: dict[str, dict]) -> str:
    lines = ["PPCommon exact remote endpoint revalidation"]
    for label, url, saved in endpoint_plan(selections, HERE):
        lines.append(
            f"PASS {label} HTTP=200 redirects=0 bytes={saved.stat().st_size} "
            f"sha256={file_digest(saved)} URL={url}"
        )
    lines.append("PASS remote endpoint set 10/10 byte-identical to saved inputs")
    return "\n".join(lines) + "\n"


def inspect_payload(top_member: str, location: str, data: bytes,
                    rows: list[str], stats: dict) -> None:
    """Recursively inventory ar/fat containers and Mach-O/bitcode leaves."""
    kind = HSL_PARSER.payload_kind(data)
    architecture = "-"
    file_type = "-"
    code_sections = 0
    code_bytes = 0
    if kind.startswith("Mach-O") and not HSL_PARSER.parse_fat(data):
        architecture, file_type_num, code_sections, code_bytes = HSL_PARSER.macho_code_summary(data)
        file_type = str(file_type_num)
        stats["macho_objects"] += 1
        stats["architectures"].add(architecture)
        stats["code_objects"] += int(code_bytes > 0)
        stats["code_sections"] += code_sections
        stats["code_bytes"] += code_bytes
        stats["objects"].append({
            "member": location.rsplit("/", 1)[-1],
            "location": location,
            "bytes": len(data),
            "sha256": digest(data),
            "architecture": architecture,
            "code_sections": code_sections,
            "code_bytes": code_bytes,
        })
    elif kind in {"LLVM bitcode", "LLVM bitcode wrapper"}:
        stats["bitcode_payloads"] += 1

    rows.append("\t".join([
        top_member, location, str(len(data)), digest(data), kind, architecture,
        file_type, str(code_sections), str(code_bytes),
    ]))

    ar_members = HSL_PARSER.parse_ar(data)
    if ar_members:
        stats["ar_containers"] += 1
        for index, (name, member) in enumerate(ar_members):
            if not HSL_PARSER.safe_member(name):
                raise AssertionError(f"unsafe ar member name: {name}")
            inspect_payload(top_member, f"{location}/ar[{index}]/{name}", member, rows, stats)
        return

    fat_slices = HSL_PARSER.parse_fat(data)
    if fat_slices:
        stats["fat_containers"] += 1
        stats["fat_slices"] += len(fat_slices)
        for index, (arch, cpu_type, cpu_subtype, member) in enumerate(fat_slices):
            inspect_payload(
                top_member,
                f"{location}/fat[{index}]/{arch}-cpu-{cpu_type:#x}-subtype-{cpu_subtype:#x}",
                member,
                rows,
                stats,
            )


def tool_corroboration() -> str:
    """Run independent stock CLI container/member/section checks, without disassembly."""
    device_artifact = ARTIFACTS / "haversine-iosarm64-03202f5-cinterop-PPCommon.klib"
    simulator_artifact = ARTIFACTS / "haversine-iossimulatorarm64-03202f5-cinterop-PPCommon.klib"
    device_library = (
        EXTRACTED / "iosarm64/default/targets/ios_arm64/included/libPPCommon_static.a"
    )
    simulator_library = (
        EXTRACTED
        / "iossimulatorarm64/default/targets/ios_simulator_arm64/included/libPPCommon_static.a"
    )
    programs = {name: shutil.which(name) for name in ("file", "unzip", "llvm-ar", "llvm-objdump")}
    if any(path is None for path in programs.values()):
        raise AssertionError(f"required corroboration tool unavailable: {programs}")
    commands = [
        [programs["file"], str(device_artifact), str(simulator_artifact),
         str(device_library), str(simulator_library)],
        [programs["unzip"], "-t", str(device_artifact)],
        [programs["unzip"], "-t", str(simulator_artifact)],
        [programs["llvm-ar"], "t", str(device_library)],
        [programs["llvm-objdump"], "--macho", "--archive-headers", str(device_library)],
        [programs["llvm-objdump"], "--macho", "--universal-headers", str(simulator_library)],
        [programs["llvm-objdump"], "--macho", "--arch=arm64", "--archive-headers", str(simulator_library)],
        [programs["llvm-objdump"], "--macho", "--arch=x86_64", "--archive-headers", str(simulator_library)],
        [programs["llvm-objdump"], "--macho", "--arch=arm64", "--section-headers", str(device_library)],
        [programs["llvm-objdump"], "--macho", "--arch=arm64", "--section-headers", str(simulator_library)],
        [programs["llvm-objdump"], "--macho", "--arch=x86_64", "--section-headers", str(simulator_library)],
    ]
    lines = [
        "PPCommon independent CLI archive/section corroboration",
        "scope: file type, ZIP integrity, archive members, fat headers, and section headers only",
        "semantic-disassembly: not performed",
        "",
    ]
    outputs: list[str] = []
    env = dict(os.environ)
    env["LC_ALL"] = "C"
    for command in commands:
        result = subprocess.run(command, check=False, capture_output=True, text=True, env=env)
        rendered = " ".join(str(part) for part in command)
        lines.extend([
            f"command: {rendered}",
            f"exit-code: {result.returncode}",
            "stdout:",
            result.stdout.rstrip("\n"),
            "stderr:",
            result.stderr.rstrip("\n"),
            "",
        ])
        if result.returncode != 0:
            raise AssertionError(f"corroboration command failed: {rendered}")
        outputs.append(result.stdout)
    if "current ar archive" not in outputs[0] or "Mach-O universal binary with 2 architectures" not in outputs[0]:
        raise AssertionError("file(1) did not corroborate expected library container types")
    if "No errors detected" not in outputs[1] or "No errors detected" not in outputs[2]:
        raise AssertionError("unzip did not corroborate full archive integrity")
    expected_members = [
        "DDRiceCompression.o", "PPSatelliteEvents.o", "PPParsing.o", "PPRebootReasons.o",
        "PPBluetoothUtils.o", "PPTypes.o", "PPRingApplicationData.o", "PPCollection.o",
    ]
    if outputs[3].splitlines() != expected_members:
        raise AssertionError("llvm-ar device member inventory mismatch")
    if "nfat_arch 2" not in outputs[5] or "architecture x86_64" not in outputs[5] or "architecture arm64" not in outputs[5]:
        raise AssertionError("llvm-objdump did not corroborate both simulator fat slices")
    for output in outputs[6:8]:
        if any(output.count(name) != 1 for name in expected_members):
            raise AssertionError("llvm-objdump simulator slice member inventory mismatch")
    if outputs[8].count("__text") != 8 or outputs[9].count("__text") != 8 or outputs[10].count("__text") != 8:
        raise AssertionError("llvm-objdump code-section counts disagree with direct parser")
    return "\n".join(lines).rstrip("\n") + "\n"


def negative_regression_tests() -> str:
    """Prove that ambiguity, identity, target, and hash mutations are rejected."""
    source = HSL_PROVENANCE / "metadata"
    module_names = [
        f"{COMPONENT}-{VERSION}.module",
        *(f"{configured['module']}-{VERSION}.module" for configured in TARGETS.values()),
    ]

    def expect_rejection(label: str, action) -> str:
        try:
            action()
        except AssertionError as error:
            return f"PASS {label} rejected: {error}"
        raise AssertionError(f"negative regression was not rejected: {label}")

    base_models = {name: json.loads((source / name).read_bytes()) for name in module_names}
    lines = ["PPCommon provenance validator negative regressions"]

    models = copy.deepcopy(base_models)
    device_name = f"{TARGETS['iosarm64']['module']}-{VERSION}.module"
    device_variant = exact_variant(
        models[device_name],
        str(TARGETS["iosarm64"]["variant"]),
        str(TARGETS["iosarm64"]["native_target"]),
    )
    selected = next(
        item for item in device_variant["files"]
        if item.get("url", "").endswith("-cinterop-PPCommon.klib")
    )
    device_variant["files"].append(dict(selected))
    lines.append(expect_rejection(
        "duplicate PPCommon variant candidate",
        lambda: authoritative_selection_from_models(models),
    ))

    models = copy.deepcopy(base_models)
    root_model = models[f"{COMPONENT}-{VERSION}.module"]
    exact_variant(
        root_model,
        str(TARGETS["iosarm64"]["variant"]),
        str(TARGETS["iosarm64"]["native_target"]),
    )["attributes"]["org.jetbrains.kotlin.native.target"] = "ios_x64"
    lines.append(expect_rejection(
        "target mapping mismatch",
        lambda: authoritative_selection_from_models(models),
    ))

    models = copy.deepcopy(base_models)
    models[f"{COMPONENT}-{VERSION}.module"]["component"]["version"] = "mutated"
    lines.append(expect_rejection(
        "root component identity mismatch",
        lambda: authoritative_selection_from_models(models),
    ))

    selections = authoritative_selection(HSL_PROVENANCE / "metadata")
    pp = selections["iosarm64"]["pp_file"]
    artifact = bytearray((ARTIFACTS / str(pp["url"])).read_bytes())
    artifact[len(artifact) // 2] ^= 0x01
    lines.append(expect_rejection(
        "artifact hash mismatch",
        lambda: validate_artifact_bytes("negative", pp, bytes(artifact), str(pp["sha256"])),
    ))
    return "\n".join(lines) + "\n"


def validate(write_derived: bool = False) -> str:
    lines = ["PPCommon dependency provenance validation"]
    if file_digest(WORKSPACE / "brief.md") != BRIEF_SHA256:
        raise AssertionError("authoritative brief hash mismatch")
    lines.append(f"PASS brief SHA-256 {BRIEF_SHA256}")

    for path, expected in TRUSTED_IDENTITIES.items():
        if file_digest(path) != expected:
            raise AssertionError(f"audited predecessor identity mismatch: {path}")
    lines.append(f"PASS audited HSL provenance/native predecessor identities ({len(TRUSTED_IDENTITIES)} files)")

    trusted_selections = authoritative_selection(HSL_PROVENANCE / "metadata")
    local_selections = authoritative_selection(METADATA)
    if trusted_selections != local_selections:
        raise AssertionError("local metadata selection differs from audited HSL metadata")
    for name in (
        f"{COMPONENT}-{VERSION}.module",
        f"{COMPONENT}-{VERSION}.pom",
        *(f"{item['module']}-{VERSION}.module" for item in trusted_selections.values()),
        *(f"{item['module']}-{VERSION}.pom" for item in trusted_selections.values()),
    ):
        if (METADATA / name).read_bytes() != (HSL_PROVENANCE / "metadata" / name).read_bytes():
            raise AssertionError(f"saved authoritative metadata differs from audited input: {name}")
    if pom_identity((METADATA / f"{COMPONENT}-{VERSION}.pom").read_bytes()) != (
        GROUP, COMPONENT, VERSION
    ):
        raise AssertionError("root POM coordinate mismatch")
    lines.append(f"PASS authoritative root component {GROUP}:{COMPONENT}:{VERSION}")

    expected_artifacts: set[str] = set()
    all_architectures: dict[str, list[str]] = {}
    object_summaries: dict[str, list[dict]] = {}
    for key, selected in trusted_selections.items():
        configured = TARGETS[key]
        canonical = Path(configured["canonical"])
        if file_digest(canonical) != configured["canonical_sha256"]:
            raise AssertionError(f"{key}: canonical KLIB hash mismatch")
        canonical_values = canonical_manifest(canonical)
        dependencies = canonical_values.get("depends", "").split()
        if dependencies.count(PPCOMMON_UNIQUE_NAME) != 1:
            raise AssertionError(f"{key}: canonical PPCommon dependency identity is not unique")
        if canonical_values.get("native_targets") != configured["native_target"]:
            raise AssertionError(f"{key}: canonical target mismatch")

        module = str(selected["module"])
        if pom_identity((METADATA / f"{module}-{VERSION}.pom").read_bytes()) != (
            GROUP, module, VERSION
        ):
            raise AssertionError(f"{key}: platform POM coordinate mismatch")
        pp = selected["pp_file"]
        filename = str(pp["url"])
        expected_artifacts.add(filename)
        artifact_path = ARTIFACTS / filename
        artifact_data = artifact_path.read_bytes()
        sidecar = (METADATA / f"{filename}.sha256").read_text("ascii")
        validate_artifact_bytes(key, pp, artifact_data, sidecar)

        with zipfile.ZipFile(artifact_path) as archive:
            entries = archive.infolist()
            names = [entry.filename for entry in entries]
            if len(names) != len(set(names)):
                raise AssertionError(f"{key}: duplicate ZIP member")
            if not all(HSL_PARSER.safe_member(name) for name in names):
                raise AssertionError(f"{key}: unsafe ZIP member path")
            if archive.testzip() is not None:
                raise AssertionError(f"{key}: ZIP integrity/CRC failure")
            manifests = [name for name in names if name.endswith("/manifest")]
            if len(manifests) != 1:
                raise AssertionError(f"{key}: KLIB manifest not unique")
            manifest_data = archive.read(manifests[0])
            manifest = manifest_values(manifest_data)
            if manifest.get("unique_name") != PPCOMMON_UNIQUE_NAME:
                raise AssertionError(f"{key}: PPCommon KLIB unique_name mismatch")
            if manifest.get("native_targets") != configured["native_target"]:
                raise AssertionError(f"{key}: PPCommon KLIB target mismatch")

            archive_rows = ["index\tcompressed\tuncompressed\tcrc32\tsha256\tkind\tmember"]
            member_hash_rows = ["sha256\tbytes\tmember"]
            object_rows = [
                "top-member\tlocation\tbytes\tsha256\tkind\tarchitecture\tMach-O-filetype\tcode-sections\tcode-bytes"
            ]
            stats = {
                "ar_containers": 0,
                "fat_containers": 0,
                "fat_slices": 0,
                "macho_objects": 0,
                "code_objects": 0,
                "code_sections": 0,
                "code_bytes": 0,
                "bitcode_payloads": 0,
                "architectures": set(),
                "objects": [],
            }
            ir_bodies: list[str] = []
            native_members: list[tuple[str, int, str]] = []
            regular_names: set[str] = set()
            for index, entry in enumerate(entries):
                member_data = b"" if entry.is_dir() else archive.read(entry)
                kind = "directory" if entry.is_dir() else HSL_PARSER.payload_kind(member_data)
                sha = "-" if entry.is_dir() else digest(member_data)
                archive_rows.append("\t".join([
                    str(index), str(entry.compress_size), str(entry.file_size),
                    f"{entry.CRC:08x}", sha, kind, entry.filename,
                ]))
                if entry.is_dir():
                    continue
                regular_names.add(entry.filename)
                member_hash_rows.append(f"{sha}\t{entry.file_size}\t{entry.filename}")
                if entry.filename.endswith("/ir/bodies.knb"):
                    ir_bodies.append(entry.filename)
                is_native = (
                    "/targets/" in entry.filename
                    or "/native/" in entry.filename
                    or "/included/" in entry.filename
                    or kind.startswith("Mach-O")
                    or kind in {"Unix ar archive", "LLVM bitcode", "LLVM bitcode wrapper"}
                )
                if is_native:
                    native_members.append((entry.filename, entry.file_size, kind))
                    inspect_payload(entry.filename, entry.filename, member_data, object_rows, stats)
                if write_derived:
                    destination = EXTRACTED / key / PurePosixPath(entry.filename)
                    ensure_bytes(destination, member_data)

        if "arm64" not in stats["architectures"]:
            raise AssertionError(f"{key}: implementation archive lacks applicable arm64 body coverage")
        if stats["code_objects"] <= 0 or stats["code_bytes"] <= 0:
            implementation_class = "no implementation-bearing PPCommon Mach-O code bodies found"
            raise AssertionError(f"{key}: {implementation_class}")
        implementation_class = "implementation-bearing native Mach-O object bodies present"
        all_architectures[key] = sorted(stats["architectures"])
        object_summaries[key] = list(stats["objects"])

        extracted_root = EXTRACTED / key
        actual_regular = {
            path.relative_to(extracted_root).as_posix()
            for path in extracted_root.rglob("*") if path.is_file()
        }
        if actual_regular != regular_names:
            raise AssertionError(f"{key}: extracted candidate set mismatch")

        classification = [
            f"target-key: {key}",
            f"canonical-manifest-dependency: {PPCOMMON_UNIQUE_NAME}",
            "canonical-manifest-dependency-version: absent",
            f"resolved-root-component: {GROUP}:{COMPONENT}:{VERSION}",
            f"platform-publication: {GROUP}:{module}:{VERSION}",
            f"variant-name: {selected['variant']}",
            f"variant-native-target: {selected['native_target']}",
            f"root-available-at-url: {selected['root_available_at']['url']}",
            f"logical-file-name: {pp['name']}",
            f"artifact-url-name: {filename}",
            f"artifact-endpoint: {BASE}/{module}/{VERSION}/{filename}",
            f"artifact-bytes: {len(artifact_data)}",
            f"artifact-sha512: {pp['sha512']}",
            f"artifact-sha256: {pp['sha256']}",
            f"artifact-sha1: {pp['sha1']}",
            f"artifact-md5: {pp['md5']}",
            f"archive-entry-count: {len(entries)}",
            f"manifest-member: {manifests[0]}",
            f"manifest-unique_name: {manifest['unique_name']}",
            f"manifest-native_targets: {manifest['native_targets']}",
            f"serialized-ir-body-container-count: {len(ir_bodies)}",
            f"target/native-payload-member-count: {len(native_members)}",
            f"ar-container-count: {stats['ar_containers']}",
            f"fat-container-count: {stats['fat_containers']}",
            f"fat-slice-count: {stats['fat_slices']}",
            f"Mach-O-object-count: {stats['macho_objects']}",
            f"Mach-O-code-object-count: {stats['code_objects']}",
            f"Mach-O-code-section-count: {stats['code_sections']}",
            f"Mach-O-code-section-bytes: {stats['code_bytes']}",
            f"LLVM-bitcode-payload-count: {stats['bitcode_payloads']}",
            f"architecture-inventory: {','.join(sorted(stats['architectures']))}",
            f"classification: {implementation_class}",
            "",
            "Serialized IR body containers:",
            *(f"- {name}" for name in ir_bodies),
            "",
            "Target/native payload members:",
            *(f"- {name}\t{size}\t{kind}" for name, size, kind in native_members),
            "",
            "Scope: direct payload/section presence only. No PPCommon behavioral, codec, framing,",
            "encryption, BLE-security, or secret-lifetime conclusion is made.",
        ]
        if write_derived:
            replace_text(INVENTORIES / f"{key}-archive-inventory.txt", "\n".join(archive_rows) + "\n")
            replace_text(INVENTORIES / f"{key}-member-hashes.txt", "\n".join(member_hash_rows) + "\n")
            replace_bytes(INVENTORIES / f"{key}-manifest.txt", manifest_data)
            replace_text(INVENTORIES / f"{key}-native-object-inventory.txt", "\n".join(object_rows) + "\n")
            replace_text(INVENTORIES / f"{key}-classification.txt", "\n".join(classification) + "\n")

        lines.append(
            f"PASS {key} canonical unique-name -> {GROUP}:{COMPONENT}:{VERSION} -> "
            f"{GROUP}:{module}:{VERSION} -> {selected['variant']} / {selected['native_target']}"
        )
        lines.append(
            f"PASS {key} unique PPCommon file {filename} bytes={len(artifact_data)} sha256={pp['sha256']}"
        )
        lines.append(
            f"PASS {key} ZIP entries={len(entries)} target={manifest['native_targets']} "
            f"architectures={','.join(all_architectures[key])} Mach-O-objects={stats['macho_objects']} "
            f"code-objects={stats['code_objects']} code-sections={stats['code_sections']} "
            f"code-bytes={stats['code_bytes']} classification={implementation_class}"
        )

    if all_architectures != {
        "iosarm64": ["arm64"],
        "iossimulatorarm64": ["arm64", "x86_64"],
    }:
        raise AssertionError(f"exact architecture coverage mismatch: {all_architectures}")

    def architecture_map(target: str, architecture: str) -> dict[str, dict]:
        records = [
            item for item in object_summaries[target]
            if item["architecture"] == architecture
        ]
        result = {str(item["member"]): item for item in records}
        if len(result) != len(records):
            raise AssertionError(f"duplicate object member in {target}/{architecture}")
        return result

    device_arm64 = architecture_map("iosarm64", "arm64")
    simulator_arm64 = architecture_map("iossimulatorarm64", "arm64")
    simulator_x86_64 = architecture_map("iossimulatorarm64", "x86_64")
    if not (len(device_arm64) == len(simulator_arm64) == len(simulator_x86_64) == 8):
        raise AssertionError("expected eight exact implementation objects per admitted architecture")
    if not (set(device_arm64) == set(simulator_arm64) == set(simulator_x86_64)):
        raise AssertionError("implementation object-member coverage differs across exact slices")
    for name in device_arm64:
        if device_arm64[name]["code_bytes"] != simulator_arm64[name]["code_bytes"]:
            raise AssertionError(f"device/simulator ARM64 code-section size differs: {name}")
        if device_arm64[name]["code_sections"] != simulator_arm64[name]["code_sections"]:
            raise AssertionError(f"device/simulator ARM64 code-section count differs: {name}")
    comparison_lines = [
        "PPCommon exact architecture payload comparison",
        f"component: {GROUP}:{COMPONENT}:{VERSION}",
        "scope: object membership, object identity, and code-section presence/size only",
        "behavioral comparison: not performed",
        "device target/architectures: ios_arm64 / arm64",
        "simulator target/architectures: ios_simulator_arm64 / arm64,x86_64",
        "member coverage: 8 object names shared by all three exact slices",
        "device-vs-simulator ARM64: per-member code-section counts and byte sizes equal; full object hashes differ",
        "",
        "member\tdevice-arm64-object-sha256\tdevice-arm64-code-bytes\tsimulator-arm64-object-sha256\tsimulator-arm64-code-bytes\tsimulator-x86_64-object-sha256\tsimulator-x86_64-code-bytes",
    ]
    for name in sorted(device_arm64):
        comparison_lines.append("\t".join([
            name,
            str(device_arm64[name]["sha256"]),
            str(device_arm64[name]["code_bytes"]),
            str(simulator_arm64[name]["sha256"]),
            str(simulator_arm64[name]["code_bytes"]),
            str(simulator_x86_64[name]["sha256"]),
            str(simulator_x86_64[name]["code_bytes"]),
        ]))
    comparison_text = "\n".join(comparison_lines) + "\n"
    if write_derived:
        replace_text(INVENTORIES / "architecture-comparison.txt", comparison_text)
    if (INVENTORIES / "architecture-comparison.txt").read_text("utf-8") != comparison_text:
        raise AssertionError("saved exact architecture comparison is not reproducible")
    lines.append("PASS exact architecture comparison: 8 shared object names; ARM64 code-section sizes match")

    actual_artifacts = {path.name for path in ARTIFACTS.iterdir() if path.is_file()}
    if actual_artifacts != expected_artifacts:
        raise AssertionError("artifact candidate set is incomplete or contaminated")
    transient = [
        path for path in HERE.rglob("*")
        if path.is_file() and (path.name.endswith((".part", ".tmp", ".pyc")) or path.name == ".DS_Store")
    ]
    if transient:
        raise AssertionError(f"transient candidate contamination: {transient}")
    sibling_carriers = [
        path for path in HERE.parent.glob("ppcommon-dependency-provenance-*") if path.is_dir()
    ]
    if sibling_carriers != [HERE]:
        raise AssertionError(f"PPCommon provenance carrier is not unique: {sibling_carriers}")

    endpoints = endpoint_plan(trusted_selections, HERE)
    if len(endpoints) != 10 or len({url for _label, url, _path in endpoints}) != 10:
        raise AssertionError("exact endpoint set is incomplete or ambiguous")
    retrieval_text = (HERE / "retrieval-record.txt").read_text("utf-8")
    for label, url, payload in endpoints:
        verify_response_record(label, url, payload)
        record_fragment = f"{label}\t200\t{payload.stat().st_size}\t{file_digest(payload)}\t0\t{url}"
        if record_fragment not in retrieval_text:
            raise AssertionError(f"retrieval record missing exact endpoint row: {label}")
    expected_metadata = {
        f"{COMPONENT}-{VERSION}.module",
        f"{COMPONENT}-{VERSION}.pom",
        *(f"{item['module']}-{VERSION}.module" for item in trusted_selections.values()),
        *(f"{item['module']}-{VERSION}.pom" for item in trusted_selections.values()),
        *(f"{item['pp_file']['url']}.sha256" for item in trusted_selections.values()),
    }
    if {path.name for path in METADATA.iterdir() if path.is_file()} != expected_metadata:
        raise AssertionError("metadata candidate set is incomplete or contaminated")
    expected_responses = {f"{label}-response.txt" for label, _url, _path in endpoints}
    if {path.name for path in RESPONSES.iterdir() if path.is_file()} != expected_responses:
        raise AssertionError("response-evidence candidate set is incomplete or contaminated")
    expected_inventories = {
        "architecture-comparison.txt",
        *(f"{key}-{suffix}.txt" for key in TARGETS for suffix in (
            "archive-inventory", "member-hashes", "manifest",
            "native-object-inventory", "classification",
        )),
    }
    if {path.name for path in INVENTORIES.iterdir() if path.is_file()} != expected_inventories:
        raise AssertionError("derived inventory set is incomplete or contaminated")
    expected_top_level = {
        "acquire_validate_ppcommon.py",
        "PPCOMMON-DEPENDENCY-EVIDENCE.md",
        "retrieval-record.txt",
        "validation-output.txt",
        "tool-corroboration.txt",
        "negative-test-output.txt",
        "remote-validation-output.txt",
        "artifacts",
        "metadata",
        "responses",
        "inventories",
        "extracted",
    }
    if {path.name for path in HERE.iterdir()} != expected_top_level:
        raise AssertionError("PPCommon carrier top-level set is incomplete or contaminated")
    progress_candidates = [
        path for path in WORKSPACE.iterdir()
        if path.is_file() and path.name.lower().startswith("progress")
    ]
    if progress_candidates != [WORKSPACE / "PROGRESS.md"]:
        raise AssertionError(f"progress-log candidate is not unique: {progress_candidates}")
    if (HERE / "remote-validation-output.txt").read_text("utf-8") != expected_remote_validation(
        trusted_selections
    ):
        raise AssertionError("saved exact remote-revalidation transcript is malformed")
    corroboration = tool_corroboration()
    if write_derived:
        replace_text(HERE / "tool-corroboration.txt", corroboration)
    if (HERE / "tool-corroboration.txt").read_text("utf-8") != corroboration:
        raise AssertionError("saved stock-tool corroboration is not reproducible")
    negative_output = negative_regression_tests()
    if write_derived:
        replace_text(HERE / "negative-test-output.txt", negative_output)
    if (HERE / "negative-test-output.txt").read_text("utf-8") != negative_output:
        raise AssertionError("saved negative-regression output is not reproducible")
    lines.append("PASS 10/10 exact endpoint records: HTTP 200, no redirect, byte/hash-linked payloads")
    lines.append("PASS stock CLI corroboration: file/unzip/llvm-ar/llvm-objdump member and section checks")
    lines.append("PASS negative regressions: ambiguity, target, component, and artifact-hash mutations rejected")
    lines.append("PASS candidate uniqueness: two targets, one selected file per variant, one carrier, no transients")
    lines.append("PASS scope boundary: payload presence only; PPCommon semantic analysis excluded")
    return "\n".join(lines) + "\n"


def verify_remote() -> str:
    selections = authoritative_selection(METADATA)
    lines = ["PPCommon exact remote endpoint revalidation"]
    for label, url, saved in endpoint_plan(selections, HERE):
        item = fetch(label, url)
        if item.data != saved.read_bytes():
            raise AssertionError(f"{label}: fresh remote bytes differ from saved evidence")
        lines.append(
            f"PASS {label} HTTP=200 redirects=0 bytes={len(item.data)} sha256={digest(item.data)} URL={url}"
        )
    lines.append("PASS remote endpoint set 10/10 byte-identical to saved inputs")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify-only", action="store_true")
    parser.add_argument("--regenerate-derived", action="store_true")
    parser.add_argument("--verify-remote", action="store_true")
    args = parser.parse_args()

    if args.verify_only:
        print(validate(write_derived=False), end="")
        return 0
    if args.regenerate_derived:
        output = validate(write_derived=True)
        replace_text(HERE / "validation-output.txt", output)
        print(output, end="")
        return 0
    if args.verify_remote:
        print(validate(write_derived=False), end="")
        print(verify_remote(), end="")
        return 0

    for directory in (ARTIFACTS, METADATA, RESPONSES, INVENTORIES, EXTRACTED):
        directory.mkdir(parents=True, exist_ok=True)
    acquire()
    output = validate(write_derived=True)
    replace_text(HERE / "validation-output.txt", output)
    print(output, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
