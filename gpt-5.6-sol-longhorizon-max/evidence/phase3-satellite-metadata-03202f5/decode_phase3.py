#!/usr/bin/env python3
"""Reproducible Phase 3 satellite-library metadata trace for 03202f5.

This read-only decoder reuses the audited Phase 2 protobuf/IR machinery.  It
maps every exact HaversineSatelliteLibrary reference in the canonical KLIBs,
reconciles the complete signature/call census, and follows the collection,
registration, application-data, and satellite-state delivery paths visible in
the local IR.  It deliberately does not download or substitute the external
cinterop dependency whose implementation is absent.
"""

from __future__ import annotations

import hashlib
import importlib.util
import re
import sys
import zipfile
from dataclasses import dataclass
from pathlib import Path


sys.dont_write_bytecode = True

WORKSPACE = Path(__file__).resolve().parents[2]
VERSION = "03202f5"
P2_PATH = (
    WORKSPACE
    / "evidence"
    / "phase2-collection-trace-03202f5"
    / "decode_phase2.py"
)
P2_SHA256 = "f3ac774163499bdc504c8816bc06799974225f46b4bcbe83de3891f9f93ee60e"
P2_EVIDENCE = P2_PATH.with_name("PHASE2-EVIDENCE.md")
P2_EVIDENCE_SHA256 = (
    "13fc02e245777061e09ddfbeb53288f4cc585f2d85c48af093c476f8312705ad"
)
HSL_PREFIX = "HaversineSatelliteLibrary."
DEPENDENCY_RAW = (
    "io.github.coredevices.haversine\\:"
    "haversine-cinterop-haversineSatelliteLibrary"
)
DEPENDENCY_LOGICAL = (
    "io.github.coredevices.haversine:"
    "haversine-cinterop-haversineSatelliteLibrary"
)

IR_FILES = (
    "ir/fileEntries.knf",
    "ir/strings.knt",
    "ir/debugInfo.knd",
    "ir/signatures.knt",
    "ir/types.knt",
    "ir/irDeclarations.knd",
    "ir/bodies.knb",
)

HSL_METADATA_FILES = tuple(
    f"linkdata/package_coredevices.haversine/{number:02d}_haversine.knm"
    for number in range(15, 23)
)

EXPECTED_METADATA_IDENTITIES = {
    "linkdata/package_coredevices.haversine/15_haversine.knm": (
        559,
        "88bc402caa288fdd438fc2b1ff7130743731798920e430cfcd47f53615400a20",
    ),
    "linkdata/package_coredevices.haversine/16_haversine.knm": (
        629,
        "430fc38dbaffb461edf49c1c83af8be20a53ce5f6c1c6239f76b30943695625a",
    ),
    "linkdata/package_coredevices.haversine/17_haversine.knm": (
        1034,
        "73bc2cd3dfa13dbca2a728b4c178689bed44033b1497a2b77c56fd7ac84a65e4",
    ),
    "linkdata/package_coredevices.haversine/18_haversine.knm": (
        466,
        "ff8c1c3aaaa32d9bae970f5163e26615731d4dd320213d4fe8401ff50469fa16",
    ),
    "linkdata/package_coredevices.haversine/19_haversine.knm": (
        354,
        "b4627483ec4163809753094967f12d9b2ed36ebe6976aefa25c45fc02df687b7",
    ),
    "linkdata/package_coredevices.haversine/20_haversine.knm": (
        583,
        "9d21aeb147a716840361926c43095506bf16e7522634e2bbf2afad4e72eb2e2e",
    ),
    "linkdata/package_coredevices.haversine/21_haversine.knm": (
        2914,
        "6895a4d64e4a5da43b261819f5646998ff820c49eadfc5c45af60802cd292da3",
    ),
    "linkdata/package_coredevices.haversine/22_haversine.knm": (
        581,
        "8915d7ade3626231feda73870e6c06baeb8d76127fdcf2d099d4c0368382abb1",
    ),
}

EXPECTED_SOURCES = {
    17: "/iosMain/kotlin/coredevices/haversine/IOSHaversineDebugDelegate.kt",
    18: "/iosMain/kotlin/coredevices/haversine/IOSHaversinePermissionsDelegate.kt",
    19: "/iosMain/kotlin/coredevices/haversine/IOSHaversineTransferDelegate.kt",
    20: "/iosMain/kotlin/coredevices/haversine/KMPHaversineAdvertisement.ios.kt",
    21: "/iosMain/kotlin/coredevices/haversine/KMPHaversineException.ios.kt",
    22: "/iosMain/kotlin/coredevices/haversine/KMPHaversineSatellite.ios.kt",
    23: "/iosMain/kotlin/coredevices/haversine/KMPHaversineSatelliteManager.ios.kt",
    24: "/iosMain/kotlin/coredevices/haversine/KMPHaversineSatelliteState.ios.kt",
}

EXPECTED_SIGNATURE_COUNTS = {
    17: 33,
    18: 9,
    19: 15,
    20: 6,
    21: 4,
    22: 15,
    23: 43,
    24: 12,
}

# This is an exhaustive, case-insensitive byte-substring search over the exact
# bounds printed by the decoder: the raw KLIB byte stream, every regular ZIP
# member after decompression, and every corresponding regular file in the
# audited extracted tree, for both targets.  Exact symbol/member decoding below
# supplies semantics; these terms close the wider string-search horizon without
# treating a zero hit as proof about absent dependency implementations.
BOUNDED_SEARCH_TERMS = (
    ("application/registration", "applicationData"),
    ("application/registration", "applicationDataUserId"),
    ("application/registration", "programWithApplicationData"),
    ("application/registration", "programSatelliteWithApplicationData"),
    ("application/registration", "programSatelliteWithUserID"),
    ("application/registration", "userId"),
    ("application/registration", "pendingProgramming"),
    ("application/registration", "PendingProgrammingOperation"),
    ("application/registration", "satelliteProgrammingUpdates"),
    ("application/registration", "ProgrammingUserId"),
    ("application/registration", "PPRingUser"),
    ("application/registration", "PPRingApplicationData"),
    ("application/registration", "fingerprintMatchesUserId"),
    ("application/registration", "cacheableStateFingerprint"),
    ("application/registration", "discoveredSatellites"),
    ("application/registration", "satelliteManagerDidDiscoverSatellite"),
    ("application/registration", "shouldHandleAdvertisement"),
    ("application/registration", "pairedSatelliteIdProvider"),
    ("satellite state delivery", "HaversineSatelliteState"),
    ("satellite state delivery", "HaversineSatelliteStateListenerProtocol"),
    ("satellite state delivery", "KMPHaversineSatelliteState"),
    ("satellite state delivery", "satelliteDidUpdateState"),
    ("satellite state delivery", "addListener"),
    ("satellite state delivery", "removeListener"),
    ("satellite state delivery", "lastAdvertisement"),
    ("satellite state delivery", "inCollectionState"),
    ("satellite state delivery", "inFailSafeMode"),
    ("satellite state delivery", "platformVersions"),
    ("satellite state delivery", "truncatedCollectionCount"),
    ("satellite state delivery", "serialNumber"),
    ("satellite state delivery", "30s"),
    ("negative hypothesis vocabulary", "registration"),
    ("negative hypothesis vocabulary", "register"),
    ("negative hypothesis vocabulary", "registrationToken"),
    ("negative hypothesis vocabulary", "pairing"),
    ("negative hypothesis vocabulary", "bonding"),
    ("negative hypothesis vocabulary", "pairingSecret"),
    ("negative hypothesis vocabulary", "sharedSecret"),
    ("negative hypothesis vocabulary", "persistentSecret"),
    ("negative hypothesis vocabulary", "secret"),
    ("negative hypothesis vocabulary", "Keychain"),
    ("negative hypothesis vocabulary", "SecItem"),
    ("negative hypothesis vocabulary", "kSecAttr"),
    ("negative hypothesis vocabulary", "SecRandom"),
    ("negative hypothesis vocabulary", "NSUserDefaults"),
    ("negative hypothesis vocabulary", "UserDefaults"),
    ("negative hypothesis vocabulary", "SQLite"),
    ("negative hypothesis vocabulary", "secureStorage"),
    ("negative hypothesis vocabulary", "preferences"),
    ("negative hypothesis vocabulary", "encrypt"),
    ("negative hypothesis vocabulary", "decrypt"),
    ("negative hypothesis vocabulary", "nonce"),
    ("negative hypothesis vocabulary", "cipher"),
    ("negative hypothesis vocabulary", "AES"),
    ("negative hypothesis vocabulary", "AES-GCM"),
    ("negative hypothesis vocabulary", "AES-CCM"),
    ("negative hypothesis vocabulary", "ChaCha20"),
    ("negative hypothesis vocabulary", "Poly1305"),
    ("negative hypothesis vocabulary", "Salsa20"),
    ("negative hypothesis vocabulary", "HKDF"),
    ("negative hypothesis vocabulary", "HMAC"),
    ("negative hypothesis vocabulary", "SHA-256"),
    ("negative hypothesis vocabulary", "SHA256"),
    ("negative hypothesis vocabulary", "Curve25519"),
    ("negative hypothesis vocabulary", "ECDH"),
    ("negative hypothesis vocabulary", "X25519"),
    ("negative hypothesis vocabulary", "P-256"),
    ("negative hypothesis vocabulary", "keyDerivation"),
    ("negative hypothesis vocabulary", "authenticationTag"),
    ("negative hypothesis vocabulary", "privateKey"),
    ("negative hypothesis vocabulary", "publicKey"),
    ("negative hypothesis vocabulary", "symmetricKey"),
    ("negative hypothesis vocabulary", "deviceSecret"),
)

APPLICATION_HSL_MEMBERS = (
    "HaversineSatelliteLibrary.HaversinePermissionsDelegateProtocol.shouldHandleAdvertisement",
    "HaversineSatelliteLibrary.HaversinePermissionsDelegateProtocol.shouldHandleSatellite",
    "HaversineSatelliteLibrary.HaversineAdvertisement.id",
    "HaversineSatelliteLibrary.HaversineAdvertisement.name",
    "HaversineSatelliteLibrary.HaversineAdvertisement.date",
    "HaversineSatelliteLibrary.HaversineAdvertisement.rssiObjc",
    "HaversineSatelliteLibrary.HaversineAdvertisement.cacheableStateFingerprint",
    "HaversineSatelliteLibrary.HaversineSatelliteManagerListenerProtocol.satelliteManagerDidDiscoverSatellite",
    "HaversineSatelliteLibrary.HaversineSatelliteManager.addListener",
    "HaversineSatelliteLibrary.HaversineSatelliteManager.scanForSatellitesWithCompletionHandler",
    "HaversineSatelliteLibrary.HaversineSatelliteManager.removeListener",
    "HaversineSatelliteLibrary.HaversineSatelliteManager.stopScanning",
    "HaversineSatelliteLibrary.HaversineSatelliteManager.discoveredSatellites",
    "HaversineSatelliteLibrary.HaversineSatellite.id",
    "HaversineSatelliteLibrary.HaversineSatellite.lastAdvertisement",
    "HaversineSatelliteLibrary.HaversineSatellite.addListener",
    "HaversineSatelliteLibrary.HaversineSatellite.removeListener",
    "HaversineSatelliteLibrary.HaversineSatellite.state",
    "HaversineSatelliteLibrary.HaversineSatellite.programWithApplicationData",
    "HaversineSatelliteLibrary.HaversineSatelliteStateListenerProtocol.satelliteDidUpdateState",
    "HaversineSatelliteLibrary.HaversineSatelliteState.applicationData",
    "HaversineSatelliteLibrary.HaversineSatelliteState.inCollectionState",
    "HaversineSatelliteLibrary.HaversineSatelliteState.inFailSafeMode",
    "HaversineSatelliteLibrary.HaversineSatelliteState.platformVersions",
    "HaversineSatelliteLibrary.HaversineSatelliteState.truncatedCollectionCount",
    "HaversineSatelliteLibrary.HaversineSatelliteState.serialNumber",
    "HaversineSatelliteLibrary.TelestoPlatformVersions.firmwareVersionMajor::<get-firmwareVersionMajor>",
    "HaversineSatelliteLibrary.TelestoPlatformVersions.firmwareVersionMinor::<get-firmwareVersionMinor>",
)

LOCAL_APPLICATION_SYMBOLS = (
    "coredevices.haversine.KMPHaversineSatelliteManager.programSatelliteWithApplicationData",
    "coredevices.haversine.KMPHaversineSatelliteManager.programSatelliteWithUserID",
    "coredevices.haversine.KMPHaversineSatelliteState.<init>",
    "coredevices.haversine.KMPHaversineSatellite.state::<get-state>",
    "coredevices.haversine.KMPHaversineSatelliteState.applicationDataUserId::<get-applicationDataUserId>",
    "coredevices.haversine.fingerprintMatchesUserId",
)


def hsl_census_disposition(signature: str) -> tuple[str, str]:
    """Classify every unique HSL signature without silently dropping entries."""
    if signature.endswith((".equals", ".hashCode", ".toString")):
        return (
            "exclude:interop-object-scaffold",
            "NSObject/Kotlin object-contract interop member; not registration or application-data behavior",
        )
    if signature.startswith("HaversineSatelliteLibrary.HaversineSatellite"):
        return (
            "include:satellite-registration-state",
            "satellite, manager, listener, programming, or state-delivery surface",
        )
    if signature.startswith("HaversineSatelliteLibrary.HaversineAdvertisement"):
        return (
            "include:advertisement-registration-state",
            "advertisement wrapper input used by permission or nearby-state logic",
        )
    if signature == "HaversineSatelliteLibrary.HaversinePermissionsDelegateProtocol.shouldTransferCollectionsOn":
        return (
            "exclude:collection-transfer-policy",
            "collection-transfer eligibility callback; covered by the transfer boundary rather than application-data registration",
        )
    if signature.startswith("HaversineSatelliteLibrary.HaversinePermissionsDelegateProtocol"):
        return (
            "include:registration-permission",
            "advertisement/satellite admission surface used during pending programming",
        )
    if signature in (
        "HaversineSatelliteLibrary.HaversineEnvironment",
        "HaversineSatelliteLibrary.HaversineEnvironment.<init>",
    ):
        return (
            "include:manager-environment-setup",
            "environment construction installs the permission/transfer/debug/update delegates used by the manager",
        )
    if signature == "HaversineSatelliteLibrary.HaversineEnvironment.updateDelegate":
        return (
            "exclude:firmware-update",
            "firmware-update delegate accessor, not registration/application data",
        )
    if signature.startswith("HaversineSatelliteLibrary.TelestoPlatformVersions"):
        return (
            "include:state-wrapper-incidental",
            "read by KMPHaversineSatelliteState.firmwareVersion on delivered state",
        )
    if signature.startswith((
        "HaversineSatelliteLibrary.HaversineCollectionTransferDelegateProtocol",
        "HaversineSatelliteLibrary.TelestoStoredCollectionIndexes",
    )):
        return (
            "exclude:collection-transfer-boundary",
            "collection callback/range surface already mapped separately; not registration/application data",
        )
    if signature.startswith((
        "HaversineSatelliteLibrary.HaversineDebugDelegateProtocol",
        "HaversineSatelliteLibrary.HaversineDebugInfo",
        "HaversineSatelliteLibrary.HaversineRebootReason",
    )):
        return (
            "exclude:debug-reporting",
            "debug/core-dump/reboot reporting surface, not registration/application data",
        )
    if signature.startswith((
        "HaversineSatelliteLibrary.HaversineFirmwareUpdate",
        "HaversineSatelliteLibrary.HaversineSensorConfigUpdate",
        "HaversineSatelliteLibrary.HaversineUpdateDelegateProtocol",
    )):
        return (
            "exclude:firmware-update",
            "firmware/sensor update surface, not registration/application data",
        )
    if signature.startswith((
        "HaversineSatelliteLibrary.HaversineLog",
        "HaversineSatelliteLibrary.HaversineLoggerProtocol",
    )):
        return (
            "exclude:logging",
            "logging adapter surface, not registration/application data",
        )
    if signature.startswith("HaversineSatelliteLibrary.HaversineSwiftError"):
        return (
            "exclude:error-adapter",
            "generic Swift-error wrapper used outside the application-data programming callback",
        )
    raise RuntimeError(f"unclassified HSL census signature: {signature}")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


if sha256(P2_PATH) != P2_SHA256:
    raise RuntimeError("audited Phase 2 decoder identity mismatch")
if sha256(P2_EVIDENCE) != P2_EVIDENCE_SHA256:
    raise RuntimeError("audited Phase 2 evidence identity mismatch")

spec = importlib.util.spec_from_file_location("audited_phase2_decoder", P2_PATH)
if spec is None or spec.loader is None:
    raise RuntimeError("could not load audited Phase 2 decoder")
p2 = importlib.util.module_from_spec(spec)
sys.modules["audited_phase2_decoder"] = p2
spec.loader.exec_module(p2)
p1 = p2.p1


def fail(message: str) -> "None":
    raise RuntimeError(message)


@dataclass(frozen=True)
class MetadataContext:
    relative: str
    data: bytes
    package: object
    strings: tuple
    string: object
    qname: object


def metadata_context(root: Path, relative: str) -> MetadataContext:
    data = (root / relative).read_bytes()
    package = p1.parse_message(data)
    strings = tuple(package.one(1, required=True).message().all(1))
    qualified = package.one(2, required=True).message().all(1)
    string, qname = p1.qname_resolver(list(strings), qualified)
    return MetadataContext(relative, data, package, strings, string, qname)


def metadata_class(context: MetadataContext, wanted: str):
    matches = []
    for field in context.package.all(4):
        klass = field.message()
        if context.qname(klass.int(3, required=True)) == wanted:
            matches.append((field, klass))
    if len(matches) != 1:
        fail(f"metadata class {wanted!r}: expected one match, found {len(matches)}")
    return matches[0]


def metadata_type_renderer(context: MetadataContext, klass):
    type_table = klass.one(30, required=True).message().all(1)

    def render_message(message, stack: tuple[int, ...]) -> str:
        class_id = message.int(6, required=True)
        result = context.qname(class_id)
        arguments: list[str] = []
        for argument_field in message.all(2):
            argument = argument_field.message()
            type_id = argument.int(3)
            if type_id is not None:
                arguments.append(render(type_id, stack))
            elif (inline := argument.one(2)) is not None:
                arguments.append(render_message(inline.message(), stack))
            else:
                arguments.append("*")
        if arguments:
            result += "<" + ", ".join(arguments) + ">"
        if message.int(3) == 1:
            result += "?"
        return result

    def render(type_id: int, stack: tuple[int, ...] = ()) -> str:
        if type_id in stack:
            return f"<type-cycle#{type_id}>"
        if not 0 <= type_id < len(type_table):
            return f"<type#{type_id}>"
        return render_message(type_table[type_id].message(), stack + (type_id,))

    def describe(type_id: int) -> tuple[str, int, int]:
        record = type_table[type_id]
        return render(type_id), record.value_offset, record.end_offset

    return render, describe


def decode_metadata_class(context: MetadataContext, wanted: str) -> dict:
    class_field, klass = metadata_class(context, wanted)
    render_type, describe_type = metadata_type_renderer(context, klass)
    supertypes = tuple(
        (type_id, *describe_type(type_id)) for type_id in klass.ints(2)
    )
    functions: dict[str, dict] = {}
    for function_field in klass.all(9):
        function = function_field.message()
        name = context.string(function.int(2, required=True))
        return_type_id = function.int(7, required=True)
        parameters = []
        for parameter_field in function.all(6):
            parameter = parameter_field.message()
            type_id = parameter.int(5, required=True)
            parameters.append(
                (
                    context.string(parameter.int(2, required=True)),
                    type_id,
                    *describe_type(type_id),
                    parameter_field.value_offset,
                    parameter_field.end_offset,
                )
            )
        functions[name] = {
            "span": (function_field.value_offset, function_field.end_offset),
            "return": (return_type_id, *describe_type(return_type_id)),
            "parameters": tuple(parameters),
        }
    properties: dict[str, dict] = {}
    for property_field in klass.all(10):
        prop = property_field.message()
        name = context.string(prop.int(2, required=True))
        type_id = prop.int(9, required=True)
        properties[name] = {
            "span": (property_field.value_offset, property_field.end_offset),
            "type": (type_id, *describe_type(type_id)),
        }
    return {
        "file": context.relative,
        "size": len(context.data),
        "sha256": hashlib.sha256(context.data).hexdigest(),
        "class": wanted,
        "span": (class_field.value_offset, class_field.end_offset),
        "supertypes": supertypes,
        "functions": functions,
        "properties": properties,
    }


def format_metadata_function(name: str, function: dict) -> str:
    params = ", ".join(
        f"{param[0]}: {param[2]}" for param in function["parameters"]
    )
    return f"{name}({params}): {function['return'][1]}"


def ir_function_wrappers(ir_root: Path, file_index: int) -> dict[str, dict]:
    resolver, _ = p2.resolver_for(ir_root, file_index)
    outer = p1.blob_array((ir_root / "irDeclarations.knd").read_bytes())
    records = p1.indexed_records(outer[file_index])
    result: dict[str, dict] = {}

    def visit(declaration) -> None:
        if (function_field := declaration.one(6)) is not None:
            wrapper = function_field.message()
            function = wrapper.one(1, required=True).message()
            base = function.one(1, required=True).message()
            signature_id, _ = p1.symbol_parts(base.int(1, required=True))
            signature = resolver.resolve(signature_id)
            overrides = []
            for override_field in wrapper.all(2):
                for code in p1.Message((override_field,), 0, 0).ints(2):
                    override_id, kind = p1.symbol_parts(code)
                    overrides.append(
                        (
                            override_id,
                            kind,
                            resolver.resolve(override_id),
                            override_field.value_offset,
                            override_field.end_offset,
                        )
                    )
            result[signature] = {
                "span": (function_field.value_offset, function_field.end_offset),
                "body_id": function.int(7),
                "overrides": tuple(overrides),
            }
        if (class_field := declaration.one(2)) is not None:
            for child in class_field.message().all(5):
                visit(child.message())

    for record in records:
        visit(p1.parse_message(record.data, record.offset))
    return result


def ir_type(ir_root: Path, file_index: int, type_id: int) -> tuple[str, int, int]:
    _, types = p1.table_records(ir_root, "types.knt", file_index)
    resolver, _ = p2.resolver_for(ir_root, file_index)

    def render(current: int, stack: tuple[int, ...] = ()) -> str:
        if current in stack:
            return f"<type-cycle#{current}>"
        record = types[current]
        root = p1.parse_message(record.data, record.offset)
        simple = root.one(5, required=True).message()
        signature_id, kind = p1.symbol_parts(simple.int(2, required=True))
        if kind != "CLASS_SYMBOL":
            fail(f"type {current} classifier is {kind}")
        result = resolver.resolve(signature_id)
        args = []
        for encoded in simple.ints(4):
            projection = encoded & 3
            if projection == 0:
                args.append("*")
            else:
                args.append(render(encoded >> 2, stack + (current,)))
        if args:
            result += "<" + ", ".join(args) + ">"
        nullability = simple.int(3, required=True)
        if nullability == 0:
            result += "?"
        elif nullability != 2:
            result += f"<nullability#{nullability}>"
        return result

    record = types[type_id]
    return render(type_id), record.offset, record.end


def exact_call(call_list, signature: str, offset: int):
    return p2.one_call(call_list, signature, offset)


def body_constants(ir_root: Path, file_index: int, body_ids: tuple[int, ...]):
    constants = []
    for body_id in body_ids:
        _, root = p2.body(ir_root, file_index, body_id)
        for expression in p2.expressions_for(root):
            operation = p1.operation_field(expression)
            if operation.number != 6:
                continue
            const = operation.message()
            if const.int(1) == 1:
                value = "null"
            elif (boolean := const.int(2)) is not None:
                value = "true" if boolean else "false"
            else:
                value = "raw:" + ",".join(
                    f"f{field.number}={field.value}" for field in const.fields
                )
            constants.append(
                (body_id, expression.offset, expression.end_offset, value)
            )
    return tuple(constants)


def byte_offsets(data: bytes, text: str) -> tuple[int, ...]:
    """Return every case-insensitive ASCII substring offset, including overlaps."""
    needle = text.encode("ascii").lower()
    haystack = data.lower()
    offsets = []
    cursor = 0
    while True:
        offset = haystack.find(needle, cursor)
        if offset < 0:
            return tuple(offsets)
        offsets.append(offset)
        cursor = offset + 1


def bounded_corpus_search(config: dict) -> dict:
    """Search raw KLIB, every ZIP file member, and every extracted file."""
    archive = config["archive"]
    root = config["root"]
    raw = archive.read_bytes()
    with zipfile.ZipFile(archive) as container:
        entries = tuple(container.infolist())
        members = tuple(sorted((item for item in entries if not item.is_dir()), key=lambda item: item.filename))
        if len(entries) != 50 or len(members) != 40:
            fail(
                f"bounded-search archive inventory changed: "
                f"entries={len(entries)} files={len(members)}"
            )
        member_data = []
        for member in members:
            if not member.filename.startswith("default/"):
                fail(f"unexpected archive member root: {member.filename}")
            relative = member.filename.removeprefix("default/")
            data = container.read(member)
            extracted = root / relative
            if not extracted.is_file() or extracted.read_bytes() != data:
                fail(f"archive/extracted byte mismatch: {relative}")
            member_data.append((relative, data))

    extracted_files = tuple(
        sorted(
            str(path.relative_to(root))
            for path in root.rglob("*")
            if path.is_file()
        )
    )
    member_files = tuple(relative for relative, _ in member_data)
    if extracted_files != member_files:
        fail("bounded-search archive/extracted filename sets differ")

    results = []
    for category, term in BOUNDED_SEARCH_TERMS:
        hits = tuple(
            (relative, offsets)
            for relative, data in member_data
            if (offsets := byte_offsets(data, term))
        )
        # The byte equality asserted above means these offsets apply to both the
        # decompressed ZIP member and its matching extracted regular file.
        results.append((category, term, byte_offsets(raw, term), hits))

    return {
        "raw_bytes": len(raw),
        "entry_count": len(entries),
        "file_count": len(members),
        "uncompressed_bytes": sum(len(data) for _, data in member_data),
        "member_files": member_files,
        "results": tuple(results),
    }


def local_class_members(root, source_index: int, resolver, signatures):
    """Recover class/function declarations embedded inside one IR body."""
    classes = []
    functions = []

    def visit_declaration(declaration) -> None:
        if (class_field := declaration.one(2)) is not None:
            klass = class_field.message()
            base = klass.one(1, required=True).message()
            signature_id, kind = p1.symbol_parts(base.int(1, required=True))
            classes.append(
                (
                    signature_id,
                    kind,
                    resolver.resolve(signature_id),
                    class_field.value_offset,
                    class_field.end_offset,
                )
            )
            for child in klass.all(5):
                visit_declaration(child.message())
        for field_number, role in ((3, "constructor"), (6, "function")):
            for function_field in declaration.all(field_number):
                wrapper = function_field.message()
                function = p2.function_from_wrapper(
                    source_index,
                    role,
                    function_field.value_offset,
                    wrapper,
                    resolver,
                    signatures,
                )
                overrides = []
                for override_field in wrapper.all(2):
                    for code in p1.Message((override_field,), 0, 0).ints(2):
                        override_id, override_kind = p1.symbol_parts(code)
                        overrides.append(
                            (
                                override_id,
                                override_kind,
                                resolver.resolve(override_id),
                                override_field.value_offset,
                                override_field.end_offset,
                            )
                        )
                functions.append((function, tuple(overrides)))

    def visit_statement(statement) -> None:
        if (declaration_field := statement.one(2)) is not None:
            declaration = declaration_field.message()
            visit_declaration(declaration)
            if (variable_field := declaration.one(9)) is not None:
                variable = variable_field.message()
                if (initializer := variable.one(3)) is not None:
                    visit_expression(initializer.message())
        if (expression_field := statement.one(3)) is not None:
            visit_expression(expression_field.message())
        if (block_body := statement.one(4)) is not None:
            for child in block_body.message().all(1):
                visit_statement(child.message())
        if (branch_field := statement.one(5)) is not None:
            branch = branch_field.message()
            for field_number in (1, 2):
                if (child := branch.one(field_number)) is not None:
                    visit_expression(child.message())
        if (catch_field := statement.one(6)) is not None:
            catch = catch_field.message()
            if (result := catch.one(2)) is not None:
                visit_expression(result.message())

    def visit_expression(expression) -> None:
        operation = p1.operation_field(expression)
        number = operation.number
        message = operation.message()
        if number in (3, 11):
            member = message.one(2 if number == 3 else 3, required=True).message()
            for child in p1.member_arguments(member):
                if child is not None:
                    visit_expression(child)
        elif number == 32:
            member = message.one(3, required=True).message()
            for child in p1.member_arguments(member):
                if child is not None:
                    visit_expression(child)
        elif number in (1, 5):
            for child in message.all(1):
                visit_statement(child.message())
        elif number == 12:
            visit_expression(message.one(1, required=True).message())
        elif number == 14:
            common = message.one(1, required=True).message()
            if (receiver := common.one(3)) is not None:
                visit_expression(receiver.message())
        elif number == 19:
            visit_expression(message.one(2, required=True).message())
        elif number == 20:
            common = message.one(1, required=True).message()
            if (receiver := common.one(3)) is not None:
                visit_expression(receiver.message())
            visit_expression(message.one(2, required=True).message())
        elif number == 21:
            visit_expression(message.one(2, required=True).message())
        elif number == 22:
            for child in message.all(1):
                visit_expression(child.message())
        elif number == 23:
            visit_expression(message.one(1, required=True).message())
        elif number == 24:
            visit_expression(message.one(1, required=True).message())
            for catch in message.all(2):
                visit_statement(catch.message())
            if (finally_field := message.one(3)) is not None:
                visit_expression(finally_field.message())
        elif number == 25:
            visit_expression(message.one(3, required=True).message())
        elif number == 26:
            for element_field in message.all(2):
                if (child := element_field.message().one(1)) is not None:
                    visit_expression(child.message())
        elif number == 27:
            for branch in message.all(1):
                visit_statement(branch.message())
        elif number == 29:
            visit_expression(message.one(2, required=True).message())
        elif number == 30:
            visit_expression(message.one(2, required=True).message())
            for argument in message.all(3):
                visit_expression(argument.message())

    visit_statement(root)
    return tuple(classes), tuple(functions)


ZERO_HIT_PATTERNS = {
    "sample/audio/codec": re.compile(
        r"\b(sample|samples|samplerate|samplecount|sampleratehz|audio|pcm|"
        r"codec|opus|adpcm)\b",
        re.I,
    ),
    "framing": re.compile(
        r"\b(frame|frames|framing|packet|packets|chunk|chunks|fragment|"
        r"fragments|mtu|header|headers|payload)\b",
        re.I,
    ),
    "BLE transport/security": re.compile(
        r"\b(ble|bluetooth|gatt|characteristic|characteristics|service|"
        r"services|peripheral|central|pairing|bond|bonding)\b",
        re.I,
    ),
    "cryptography/key material": re.compile(
        r"\b(encrypt|encrypted|encryption|decrypt|decrypted|decryption|"
        r"crypto|cryptography|cipher|aes|chacha20|poly1305|nonce|hmac|"
        r"hkdf|key|keys|keychain|privatekey|publickey|secret|secrets|"
        r"sharedsecret)\b",
        re.I,
    ),
    "persistent-secret storage": re.compile(
        r"shared.?secret|persistent.?secret|keychain|userdefaults|"
        r"secure.?storage",
        re.I,
    ),
}


def analyze_root(root: Path) -> dict:
    ir_root = root / "ir"
    paths, path_records = p1.source_paths(ir_root)
    for index, suffix in EXPECTED_SOURCES.items():
        if not paths[index].endswith(suffix):
            fail(f"source index {index} mismatch: {paths[index]}")

    metadata_candidates = tuple(
        relative
        for relative in HSL_METADATA_FILES
        if b"HaversineSatelliteLibrary" in (root / relative).read_bytes()
    )
    if metadata_candidates != HSL_METADATA_FILES:
        fail(f"unexpected HSL metadata candidates: {metadata_candidates}")

    metadata_identities = tuple(
        (
            relative,
            (root / relative).stat().st_size,
            sha256(root / relative),
        )
        for relative in HSL_METADATA_FILES
    )
    for relative, size, digest in metadata_identities:
        if (size, digest) != EXPECTED_METADATA_IDENTITIES[relative]:
            fail(f"metadata identity mismatch: {relative}")

    manifest_path = root / "manifest"
    manifest = manifest_path.read_bytes()
    dependency_offset = manifest.find(DEPENDENCY_RAW.encode("utf-8"))
    if dependency_offset != 1072 or manifest.count(
        DEPENDENCY_RAW.encode("utf-8")
    ) != 1:
        fail("satellite cinterop dependency coordinate/offset changed")

    hsl_signature_records = []
    hsl_signature_names: set[str] = set()
    signature_counts = {}
    total_signature_records = 0
    boundary_text_records = []
    for index in range(len(paths)):
        resolver, signatures = p2.resolver_for(ir_root, index)
        total_signature_records += len(signatures)
        source_hits = []
        for signature_id, record in enumerate(signatures):
            signature = resolver.resolve(signature_id)
            if signature.startswith(HSL_PREFIX):
                source_hits.append(
                    (
                        signature_id,
                        record.offset,
                        record.end,
                        resolver.debug_text(resolver.debug_index(signature_id)),
                        signature,
                    )
                )
                hsl_signature_names.add(signature)
                boundary_text_records.append(
                    ("signature", index, signature_id, record.offset, signature)
                )
        if source_hits:
            signature_counts[index] = len(source_hits)
            hsl_signature_records.extend(
                (index, *record) for record in source_hits
            )
        _, strings = p1.table_records(ir_root, "strings.knt", index)
        if index in EXPECTED_SOURCES:
            for string_id, record in enumerate(strings):
                boundary_text_records.append(
                    (
                        "ir-string",
                        index,
                        string_id,
                        record.offset,
                        record.data.decode("utf-8", "replace"),
                    )
                )

    if signature_counts != EXPECTED_SIGNATURE_COUNTS:
        fail(f"HSL signature distribution changed: {signature_counts}")
    if len(hsl_signature_records) != 137 or len(hsl_signature_names) != 115:
        fail("HSL signature totals changed")
    if len(paths) != 29 or total_signature_records != 3631:
        fail(
            f"complete signature-census bounds changed: "
            f"sources={len(paths)} signatures={total_signature_records}"
        )

    declared = []
    for index in range(len(paths)):
        declared.extend(p2.declaration_catalog(ir_root, index)[2])
    if len(declared) != 427:
        fail(f"in-KLIB function count changed: {len(declared)}")
    if any(function.signature.startswith(HSL_PREFIX) for function in declared):
        fail("HSL dependency unexpectedly has an in-KLIB function declaration")
    local_program_with = tuple(
        function.signature
        for function in declared
        if function.name == "programWithApplicationData"
    )
    local_program_satellite = tuple(
        function.signature
        for function in declared
        if function.name == "programSatelliteWithApplicationData"
    )
    if local_program_with or local_program_satellite != (
        "coredevices.haversine.KMPHaversineSatelliteManager.programSatelliteWithApplicationData",
    ):
        fail(
            "programWithApplicationData/programSatelliteWithApplicationData "
            "local naming census changed"
        )

    hsl_calls = []
    total_body_records = 0
    local_application_call_map = {
        signature: [] for signature in LOCAL_APPLICATION_SYMBOLS
    }
    for index in range(len(paths)):
        resolver, _ = p2.resolver_for(ir_root, index)
        _, bodies = p1.table_records(ir_root, "bodies.knb", index)
        total_body_records += len(bodies)
        for body_blob in bodies:
            body_root = p1.parse_message(body_blob.data, body_blob.offset)
            for call in p2.calls(body_root, resolver):
                if call.signature.startswith(HSL_PREFIX):
                    hsl_calls.append(
                        (
                            index,
                            body_blob.index,
                            call.offset,
                            call.end_offset,
                            call.signature,
                        )
                    )
                if call.signature in local_application_call_map:
                    local_application_call_map[call.signature].append(
                        (
                            index,
                            body_blob.index,
                            call.offset,
                            call.end_offset,
                        )
                    )
    if len(hsl_calls) != 67 or len({item[4] for item in hsl_calls}) != 45:
        fail("HSL body-call totals changed")
    if total_body_records != 622:
        fail(f"complete call-census body bound changed: {total_body_records}")
    expected_local_application_calls = {
        "coredevices.haversine.KMPHaversineSatelliteManager.programSatelliteWithApplicationData": [
            (23, 94, 121951, 122096),
            (23, 108, 130260, 130378),
        ],
        "coredevices.haversine.KMPHaversineSatelliteManager.programSatelliteWithUserID": [],
        "coredevices.haversine.KMPHaversineSatelliteState.<init>": [
            (22, 9, 84395, 84615),
            (22, 12, 89524, 89621),
        ],
        "coredevices.haversine.KMPHaversineSatellite.state::<get-state>": [],
        "coredevices.haversine.KMPHaversineSatelliteState.applicationDataUserId::<get-applicationDataUserId>": [],
        "coredevices.haversine.fingerprintMatchesUserId": [],
    }
    if local_application_call_map != expected_local_application_calls:
        fail(f"local application caller census changed: {local_application_call_map}")

    contexts = {
        number: metadata_context(
            root,
            f"linkdata/package_coredevices.haversine/{number:02d}_haversine.knm",
        )
        for number in range(15, 23)
    }
    for number, context in contexts.items():
        for string_id, field in enumerate(context.strings):
            boundary_text_records.append(
                (
                    "knm-string",
                    number,
                    string_id,
                    field.value_offset,
                    field.value.decode("utf-8", "replace"),
                )
            )

    permission_meta = decode_metadata_class(
        contexts[16], "coredevices.haversine.IOSHaversinePermissionsDelegate"
    )
    transfer_meta = decode_metadata_class(
        contexts[17], "coredevices.haversine.IOSHaversineTransferDelegate"
    )
    manager_meta = decode_metadata_class(
        contexts[21], "coredevices.haversine.KMPHaversineSatelliteManager"
    )
    pending_meta = decode_metadata_class(
        contexts[21],
        "coredevices.haversine.KMPHaversineSatelliteManager.PendingProgrammingOperation",
    )
    satellite_meta = decode_metadata_class(
        contexts[20], "coredevices.haversine.KMPHaversineSatellite"
    )
    state_meta = decode_metadata_class(
        contexts[22], "coredevices.haversine.KMPHaversineSatelliteState"
    )

    if tuple(item[1] for item in permission_meta["supertypes"]) != (
        "platform.darwin.NSObject",
        "HaversineSatelliteLibrary.HaversinePermissionsDelegateProtocol",
    ):
        fail("permissions-delegate metadata supertypes changed")
    if tuple(item[1] for item in transfer_meta["supertypes"]) != (
        "platform.darwin.NSObject",
        "HaversineSatelliteLibrary.HaversineCollectionTransferDelegateProtocol",
    ):
        fail("transfer-delegate metadata supertypes changed")

    expected_transfer_functions = {
        "collectionTransferDidFailWith": (
            "collectionTransferDidFailWith(error: HaversineSatelliteLibrary.HaversineSwiftError, collectionIndex: kotlin.UShort, satelliteId: platform.Foundation.NSUUID): kotlin.Unit"
        ),
        "collectionTransferDidFinishWith": (
            "collectionTransferDidFinishWith(data: platform.Foundation.NSData, collectionIndex: kotlin.UShort, satelliteId: platform.Foundation.NSUUID): kotlin.Unit"
        ),
        "firstCollectionToTransferIn": (
            "firstCollectionToTransferIn(range: kotlinx.cinterop.CValue<HaversineSatelliteLibrary.TelestoStoredCollectionIndexes>, for: platform.Foundation.NSUUID): kotlin.UShort"
        ),
        "willTransferCollectionsIn": (
            "willTransferCollectionsIn(range: kotlinx.cinterop.CValue<HaversineSatelliteLibrary.TelestoStoredCollectionIndexes>, for: platform.Foundation.NSUUID): kotlin.Unit"
        ),
    }
    for name, expected in expected_transfer_functions.items():
        actual = format_metadata_function(name, transfer_meta["functions"][name])
        if actual != expected:
            fail(f"metadata signature changed: {actual}")
    permission_signature = format_metadata_function(
        "shouldTransferCollectionsOn",
        permission_meta["functions"]["shouldTransferCollectionsOn"],
    )
    if permission_signature != (
        "shouldTransferCollectionsOn(satellite: "
        "HaversineSatelliteLibrary.HaversineSatellite): kotlin.Boolean"
    ):
        fail("permission callback metadata signature changed")
    expected_permission_functions = {
        "shouldHandleAdvertisement": (
            "shouldHandleAdvertisement(advertisement: "
            "HaversineSatelliteLibrary.HaversineAdvertisement): kotlin.Boolean"
        ),
        "shouldHandleSatellite": (
            "shouldHandleSatellite(satellite: "
            "HaversineSatelliteLibrary.HaversineSatellite): kotlin.Boolean"
        ),
    }
    for name, expected in expected_permission_functions.items():
        actual = format_metadata_function(name, permission_meta["functions"][name])
        if actual != expected:
            fail(f"registration permission metadata signature changed: {actual}")

    expected_programming_functions = {
        "programSatelliteWithApplicationData": (
            "programSatelliteWithApplicationData(satellite: "
            "HaversineSatelliteLibrary.HaversineSatellite, applicationData: "
            "platform.Foundation.NSData, continuation: "
            "kotlin.coroutines.Continuation<kotlin.Unit>): kotlin.Unit"
        ),
        "programSatelliteWithUserID": (
            "programSatelliteWithUserID(satelliteId: kotlin.String, "
            "userId: kotlin.String): kotlin.Result<kotlin.Unit>"
        ),
    }
    for name, expected in expected_programming_functions.items():
        actual = format_metadata_function(name, manager_meta["functions"][name])
        if actual != expected:
            fail(f"programming metadata signature changed: {actual}")

    if manager_meta["properties"]["pairedSatelliteIdProvider"]["type"][1] != (
        "kotlin.Function0<kotlin.String?>"
    ):
        fail("paired satellite provider type changed")
    if manager_meta["properties"]["environment"]["type"][1] != (
        "HaversineSatelliteLibrary.HaversineEnvironment"
    ):
        fail("environment property type changed")
    if manager_meta["properties"]["wrap"]["type"][1] != (
        "HaversineSatelliteLibrary.HaversineSatelliteManager"
    ):
        fail("manager wrapper property type changed")
    expected_satellite_properties = {
        "wrap": "HaversineSatelliteLibrary.HaversineSatellite",
        "scope": "kotlinx.coroutines.CoroutineScope",
        "id": "kotlin.String",
        "name": "kotlin.String?",
        "state": "kotlinx.coroutines.flow.StateFlow<coredevices.haversine.KMPHaversineSatelliteState?>",
        "lastAdvertisement": "coredevices.haversine.KMPHaversineAdvertisement?",
    }
    for name, expected in expected_satellite_properties.items():
        if satellite_meta["properties"][name]["type"][1] != expected:
            fail(f"KMP satellite metadata type changed: {name}")
    expected_state_properties = {
        "wrap": "HaversineSatelliteLibrary.HaversineSatelliteState",
        "_nearby": "kotlin.Boolean",
        "isInCollectionState": "kotlin.Boolean",
        "isNearby": "kotlin.Boolean",
        "isInFailsafeMode": "kotlin.Boolean",
        "firmwareVersion": "kotlin.String",
        "truncatedCollectionCount": "kotlin.Int",
        "serialNumber": "kotlin.String",
        "applicationDataUserId": "kotlin.String?",
    }
    for name, expected in expected_state_properties.items():
        if state_meta["properties"][name]["type"][1] != expected:
            fail(f"KMP satellite-state metadata type changed: {name}")
    expected_pending_properties = {
        "satelliteId": "platform.Foundation.NSUUID",
        "applicationData": "platform.Foundation.NSData",
        "continuation": "kotlin.coroutines.Continuation<kotlin.Unit>",
    }
    for name, expected in expected_pending_properties.items():
        if pending_meta["properties"][name]["type"][1] != expected:
            fail(f"pending-programming metadata type changed: {name}")

    permission_resolver, _, permission_functions, _, _, _ = p2.declaration_catalog(
        ir_root, 18
    )
    transfer_resolver, transfer_signatures, transfer_functions, _, _, _ = (
        p2.declaration_catalog(ir_root, 19)
    )
    manager_resolver, manager_signatures, manager_functions, manager_properties, _, _ = (
        p2.declaration_catalog(ir_root, 23)
    )
    satellite_resolver, satellite_signatures, satellite_functions, satellite_properties, _, _ = (
        p2.declaration_catalog(ir_root, 22)
    )
    state_resolver, state_signatures, state_functions, state_properties, _, _ = (
        p2.declaration_catalog(ir_root, 24)
    )
    advertisement_resolver, _, advertisement_functions, advertisement_properties, _, _ = (
        p2.declaration_catalog(ir_root, 20)
    )
    ppcommon_resolver, ppcommon_signatures, ppcommon_functions, _, _, _ = (
        p2.declaration_catalog(ir_root, 25)
    )

    permission_function = p2.one_function(
        permission_functions,
        "coredevices.haversine.IOSHaversinePermissionsDelegate.shouldTransferCollectionsOn",
    )
    handle_advertisement_function = p2.one_function(
        permission_functions,
        "coredevices.haversine.IOSHaversinePermissionsDelegate.shouldHandleAdvertisement",
    )
    handle_satellite_function = p2.one_function(
        permission_functions,
        "coredevices.haversine.IOSHaversinePermissionsDelegate.shouldHandleSatellite",
    )
    finish_function = p2.one_function(
        transfer_functions,
        "coredevices.haversine.IOSHaversineTransferDelegate.collectionTransferDidFinishWith",
    )
    fail_function = p2.one_function(
        transfer_functions,
        "coredevices.haversine.IOSHaversineTransferDelegate.collectionTransferDidFailWith",
    )
    first_function = p2.one_function(
        transfer_functions,
        "coredevices.haversine.IOSHaversineTransferDelegate.firstCollectionToTransferIn",
    )
    will_function = p2.one_function(
        transfer_functions,
        "coredevices.haversine.IOSHaversineTransferDelegate.willTransferCollectionsIn",
    )
    if (
        handle_advertisement_function.declaration_offset,
        handle_advertisement_function.body_id,
        handle_satellite_function.declaration_offset,
        handle_satellite_function.body_id,
        permission_function.declaration_offset,
        permission_function.body_id,
        fail_function.declaration_offset,
        fail_function.body_id,
        finish_function.declaration_offset,
        finish_function.body_id,
        first_function.declaration_offset,
        first_function.body_id,
        will_function.declaration_offset,
        will_function.body_id,
    ) != (
        25436,
        3,
        25500,
        4,
        25564,
        5,
        29946,
        5,
        30046,
        6,
        30146,
        8,
        30229,
        10,
    ):
        fail("collection callback declaration/body linkage changed")

    handle_advertisement_blob, handle_advertisement_root = p2.body(ir_root, 18, 3)
    handle_advertisement_calls = p2.calls(
        handle_advertisement_root, permission_resolver
    )
    handle_advertisement_common = exact_call(
        handle_advertisement_calls,
        "coredevices.haversine.KMPHaversinePermissionsDelegate.shouldHandleAdvertisement",
        80151,
    )
    handle_satellite_blob, handle_satellite_root = p2.body(ir_root, 18, 4)
    handle_satellite_calls = p2.calls(handle_satellite_root, permission_resolver)
    handle_satellite_common = exact_call(
        handle_satellite_calls,
        "coredevices.haversine.KMPHaversinePermissionsDelegate.shouldHandleSatellite",
        80277,
    )

    permission_blob, permission_root = p2.body(ir_root, 18, 5)
    permission_calls = p2.calls(permission_root, permission_resolver)
    permission_common = exact_call(
        permission_calls,
        "coredevices.haversine.KMPHaversinePermissionsDelegate.shouldTransferCollections",
        80405,
    )

    finish_blob, finish_root = p2.body(ir_root, 19, 6)
    finish_calls = p2.calls(finish_root, transfer_resolver)
    finish_common = exact_call(
        finish_calls,
        "coredevices.haversine.HaversineTransferDelegate.collectionTransferDidFinish",
        81039,
    )
    exact_call(
        finish_calls, "kotlinx.io.bytestring.ByteString.toByteArray", 81096
    )
    exact_call(finish_calls, "kotlinx.io.bytestring.toByteString", 81109)
    exact_call(finish_calls, "kotlin.UShort.toInt", 81156)
    exact_call(
        finish_calls, "coredevices.haversine.KMPHaversineSatellite.<init>", 81193
    )

    first_blob, first_root = p2.body(ir_root, 19, 8)
    first_links = p2.function_expression_links(
        first_root, transfer_resolver, transfer_signatures
    )
    if [(item.declaration_offset, item.body_id) for item in first_links] != [
        (81731, 7)
    ]:
        fail("first-collection lambda linkage changed")
    first_lambda_blob, first_lambda_root = p2.body(ir_root, 19, 7)
    first_calls = p2.calls(first_lambda_root, transfer_resolver)
    first_common = exact_call(
        first_calls,
        "coredevices.haversine.HaversineTransferDelegate.firstCollectionToTransferInRange",
        81347,
    )
    first_return = exact_call(first_calls, "kotlin.toUShort", 81329)
    exact_call(
        first_calls,
        "HaversineSatelliteLibrary.TelestoStoredCollectionIndexes.rangeStart::<get-rangeStart>",
        81433,
    )
    exact_call(
        first_calls,
        "HaversineSatelliteLibrary.TelestoStoredCollectionIndexes.rangeEnd::<get-rangeEnd>",
        81493,
    )

    will_blob, will_root = p2.body(ir_root, 19, 10)
    will_links = p2.function_expression_links(
        will_root, transfer_resolver, transfer_signatures
    )
    if [(item.declaration_offset, item.body_id) for item in will_links] != [
        (82194, 9)
    ]:
        fail("will-transfer lambda linkage changed")
    will_lambda_blob, will_lambda_root = p2.body(ir_root, 19, 9)
    will_calls = p2.calls(will_lambda_root, transfer_resolver)
    will_common = exact_call(
        will_calls,
        "coredevices.haversine.HaversineTransferDelegate.willTransferCollectionsInRange",
        81808,
    )
    exact_call(
        will_calls,
        "HaversineSatelliteLibrary.TelestoStoredCollectionIndexes.rangeStart::<get-rangeStart>",
        81900,
    )
    exact_call(
        will_calls,
        "HaversineSatelliteLibrary.TelestoStoredCollectionIndexes.rangeEnd::<get-rangeEnd>",
        81964,
    )

    environment_property = p2.one_property(
        manager_properties,
        "coredevices.haversine.KMPHaversineSatelliteManager.environment",
    )
    wrap_property = p2.one_property(
        manager_properties, "coredevices.haversine.KMPHaversineSatelliteManager.wrap"
    )
    if (
        environment_property.initializer_body_id,
        wrap_property.initializer_body_id,
    ) != (66, 82):
        fail("satellite environment/manager initializer linkage changed")
    environment_blob, environment_root = p2.body(ir_root, 23, 66)
    environment_calls = p2.calls(environment_root, manager_resolver)
    environment_ctor = exact_call(
        environment_calls,
        "HaversineSatelliteLibrary.HaversineEnvironment.<init>",
        112503,
    )
    get_satellite_ref = exact_call(
        environment_calls,
        "coredevices.haversine.KMPHaversineSatelliteManager.getSatellite",
        112540,
    )
    manager_blob, manager_root = p2.body(ir_root, 23, 82)
    manager_calls = p2.calls(manager_root, manager_resolver)
    manager_ctor = exact_call(
        manager_calls,
        "HaversineSatelliteLibrary.HaversineSatelliteManager.<init>",
        119528,
    )

    # Complete application-data programming path.  The public user-ID method
    # serializes caller data through PPCommon, resolves or awaits the target
    # satellite, and reaches the local NSData helper, which is the exact caller
    # of HSL's programWithApplicationData member.
    program_application = p2.one_function(
        manager_functions,
        "coredevices.haversine.KMPHaversineSatelliteManager.programSatelliteWithApplicationData",
    )
    program_user = p2.one_function(
        manager_functions,
        "coredevices.haversine.KMPHaversineSatelliteManager.programSatelliteWithUserID",
    )
    start_scanning = p2.one_function(
        manager_functions,
        "coredevices.haversine.KMPHaversineSatelliteManager.startScanning",
    )
    pending_property = p2.one_property(
        manager_properties,
        "coredevices.haversine.KMPHaversineSatelliteManager.pendingProgramming",
    )
    permissions_property = p2.one_property(
        manager_properties,
        "coredevices.haversine.KMPHaversineSatelliteManager.permissionsDelegate",
    )
    programming_updates_property = p2.one_property(
        manager_properties,
        "coredevices.haversine.KMPHaversineSatelliteManager.satelliteProgrammingUpdates",
    )
    if (
        program_application.declaration_offset,
        program_application.body_id,
        program_user.declaration_offset,
        program_user.body_id,
        start_scanning.declaration_offset,
        start_scanning.body_id,
        pending_property.declaration_offset,
        pending_property.initializer_body_id,
        permissions_property.declaration_offset,
        permissions_property.initializer_body_id,
        programming_updates_property.declaration_offset,
        programming_updates_property.initializer_body_id,
    ) != (
        38140,
        88,
        38478,
        113,
        38430,
        105,
        36422,
        8,
        37800,
        64,
        38339,
        91,
    ):
        fail("application-data declaration/body linkage changed")

    programming_declarations = []
    for label, function in (
        ("local NSData programming helper", program_application),
        ("public user-ID programming method", program_user),
        ("discovery flow", start_scanning),
    ):
        signature_record = manager_signatures[function.signature_id]
        body_blob, _ = p2.body(ir_root, 23, function.body_id)
        programming_declarations.append(
            (
                label,
                23,
                function.signature_id,
                signature_record.offset,
                signature_record.end,
                function.signature,
                function.declaration_offset,
                function.body_id,
                body_blob.offset,
                body_blob.end,
            )
        )

    program_blob, program_root = p2.body(ir_root, 23, 88)
    program_calls = p2.calls(program_root, manager_resolver)
    program_hsl = exact_call(
        program_calls,
        "HaversineSatelliteLibrary.HaversineSatellite.programWithApplicationData",
        121374,
    )
    exact_call(
        program_calls,
        "coredevices.haversine.SatelliteStatus.ProgrammingUserId.InProgress.<init>",
        121285,
    )
    program_links = p2.function_expression_links(
        program_root, manager_resolver, manager_signatures
    )
    if [(item.declaration_offset, item.signature_id, item.body_id) for item in program_links] != [
        (121163, 648, 84),
        (121435, 656, 87),
    ]:
        fail("programWithApplicationData callback linkage changed")
    program_callback_blob, program_callback_root = p2.body(ir_root, 23, 87)
    program_callback_calls = p2.calls(program_callback_root, manager_resolver)
    exact_call(
        program_callback_calls,
        "coredevices.haversine.SatelliteStatus.ProgrammingUserId.Completed.<init>",
        120275,
    )
    exact_call(
        program_callback_calls,
        "coredevices.haversine.SatelliteStatus.ProgrammingUserId.Failed.<init>",
        120708,
    )
    callback_links = p2.function_expression_links(
        program_callback_root, manager_resolver, manager_signatures
    )
    if [(item.declaration_offset, item.signature_id, item.body_id) for item in callback_links] != [
        (120153, 658, 85),
        (120581, 665, 86),
    ]:
        fail("program completion logging lambda linkage changed")

    user_blob, user_root = p2.body(ir_root, 23, 113)
    user_links = p2.function_expression_links(
        user_root, manager_resolver, manager_signatures
    )
    if [(item.declaration_offset, item.signature_id, item.body_id) for item in user_links] != [
        (132934, 827, 106),
        (133093, 828, 112),
    ]:
        fail("programSatelliteWithUserID coroutine linkage changed")
    user_worker_blob, user_worker_root = p2.body(ir_root, 23, 112)
    user_worker_calls = p2.calls(user_worker_root, manager_resolver)
    user_init = exact_call(user_worker_calls, "PPCommon.PPRingUser_init", 131583)
    time_call = exact_call(user_worker_calls, "platform.posix.time", 131667)
    application_init = exact_call(
        user_worker_calls, "PPCommon.PPRingApplicationData_init", 131741
    )
    application_size = exact_call(
        user_worker_calls,
        "PPCommon.PPRingApplicationData_serializedSize",
        131847,
    )
    discovered_satellites = exact_call(
        user_worker_calls,
        "HaversineSatelliteLibrary.HaversineSatelliteManager.discoveredSatellites",
        132232,
    )
    user_worker_links = p2.function_expression_links(
        user_worker_root, manager_resolver, manager_signatures
    )
    if [(item.declaration_offset, item.signature_id, item.body_id) for item in user_worker_links] != [
        (132041, 851, 107),
        (132477, 862, 108),
        (132680, 865, 111),
    ]:
        fail("user-ID programming worker linkage changed")
    serialize_blob, serialize_root = p2.body(ir_root, 23, 107)
    serialize_call = exact_call(
        p2.calls(serialize_root, manager_resolver),
        "PPCommon.PPRingApplicationData_serialize",
        129903,
    )
    direct_program_blob, direct_program_root = p2.body(ir_root, 23, 108)
    direct_program_call = exact_call(
        p2.calls(direct_program_root, manager_resolver),
        "coredevices.haversine.KMPHaversineSatelliteManager.programSatelliteWithApplicationData",
        130260,
    )
    timeout_blob, timeout_root = p2.body(ir_root, 23, 111)
    timeout_links = p2.function_expression_links(
        timeout_root, manager_resolver, manager_signatures
    )
    if [(item.declaration_offset, item.signature_id, item.body_id) for item in timeout_links] != [
        (130766, 867, 110)
    ]:
        fail("pending-programming timeout linkage changed")
    pending_blob, pending_root = p2.body(ir_root, 23, 110)
    pending_operation_call = exact_call(
        p2.calls(pending_root, manager_resolver),
        "coredevices.haversine.KMPHaversineSatelliteManager.PendingProgrammingOperation.<init>",
        130513,
    )
    pending_links = p2.function_expression_links(
        pending_root, manager_resolver, manager_signatures
    )
    if [(item.declaration_offset, item.signature_id, item.body_id) for item in pending_links] != [
        (130660, 870, 109)
    ]:
        fail("pending-programming cancellation linkage changed")

    # startScanning embeds the HSL listener class.  Its discovery callback
    # consumes pendingProgramming, checks HSL satellite.id, and invokes the same
    # NSData helper before clearing the pending operation.
    start_blob, start_root = p2.body(ir_root, 23, 105)
    start_links = p2.function_expression_links(
        start_root, manager_resolver, manager_signatures
    )
    if [(item.declaration_offset, item.signature_id, item.body_id) for item in start_links] != [
        (129687, 683, 104)
    ]:
        fail("startScanning callbackFlow linkage changed")
    scan_flow_blob, scan_flow_root = p2.body(ir_root, 23, 104)
    manager_local_classes, manager_local_functions = local_class_members(
        scan_flow_root, 23, manager_resolver, manager_signatures
    )
    listener_classes = [
        item
        for item in manager_local_classes
        if item[2] == "<private container=683 local=54>"
    ]
    if listener_classes != [(686, "CLASS_SYMBOL", "<private container=683 local=54>", 124247, 128728)]:
        fail("embedded satellite-manager listener class changed")
    listener_functions = [
        item
        for item in manager_local_functions
        if item[0].name == "satelliteManagerDidDiscoverSatellite"
    ]
    if len(listener_functions) != 1:
        fail("embedded discovery-listener method changed")
    listener_function, listener_overrides = listener_functions[0]
    if (
        listener_function.declaration_offset,
        listener_function.signature_id,
        listener_function.body_id,
        listener_overrides,
    ) != (
        124318,
        688,
        95,
        ((
            696,
            "FUNCTION_SYMBOL",
            "HaversineSatelliteLibrary.HaversineSatelliteManagerListenerProtocol.satelliteManagerDidDiscoverSatellite",
            124406,
            124409,
        ),),
    ):
        fail("embedded discovery-listener override changed")
    listener_blob, listener_root = p2.body(ir_root, 23, 95)
    listener_links = p2.function_expression_links(
        listener_root, manager_resolver, manager_signatures
    )
    if [(item.declaration_offset, item.signature_id, item.body_id) for item in listener_links] != [
        (122481, 694, 94)
    ]:
        fail("pending discovery handler linkage changed")
    listener_program_blob, listener_program_root = p2.body(ir_root, 23, 94)
    listener_program_calls = p2.calls(listener_program_root, manager_resolver)
    listener_satellite_id = exact_call(
        listener_program_calls,
        "HaversineSatelliteLibrary.HaversineSatellite.id",
        121843,
    )
    listener_program_call = exact_call(
        listener_program_calls,
        "coredevices.haversine.KMPHaversineSatelliteManager.programSatelliteWithApplicationData",
        121951,
    )
    scan_setup_blob, scan_setup_root = p2.body(ir_root, 23, 98)
    scan_setup_calls = p2.calls(scan_setup_root, manager_resolver)
    scan_add_listener = exact_call(
        scan_setup_calls,
        "HaversineSatelliteLibrary.HaversineSatelliteManager.addListener",
        123155,
    )
    scan_start = exact_call(
        scan_setup_calls,
        "HaversineSatelliteLibrary.HaversineSatelliteManager.scanForSatellitesWithCompletionHandler",
        123248,
    )
    scan_cleanup_blob, scan_cleanup_root = p2.body(ir_root, 23, 103)
    scan_cleanup_calls = p2.calls(scan_cleanup_root, manager_resolver)
    scan_remove_listener = exact_call(
        scan_cleanup_calls,
        "HaversineSatelliteLibrary.HaversineSatelliteManager.removeListener",
        123707,
    )
    scan_stop = exact_call(
        scan_cleanup_calls,
        "HaversineSatelliteLibrary.HaversineSatelliteManager.stopScanning",
        123995,
    )

    # Full satellite-state delivery chain.  KMPHaversineSatellite.state is a
    # lazy StateFlow seeded from HSL's current state and backed by a callbackFlow
    # listener.  The listener wraps each new HSL state in
    # KMPHaversineSatelliteState and awaitClose removes the same listener.
    satellite_state_property = p2.one_property(
        satellite_properties,
        "coredevices.haversine.KMPHaversineSatellite.state",
    )
    satellite_state_getter = p2.one_function(
        satellite_functions,
        "coredevices.haversine.KMPHaversineSatellite.state::<get-state>",
    )
    if (
        satellite_state_property.declaration_offset,
        satellite_state_property.signature_id,
        satellite_state_property.field_offset,
        satellite_state_property.initializer_body_id,
        satellite_state_getter.declaration_offset,
        satellite_state_getter.signature_id,
        satellite_state_getter.body_id,
    ) != (35775, 35, 35794, 13, 35814, 233, 14):
        fail("KMP satellite state property/getter linkage changed")
    satellite_state_signature = satellite_signatures[
        satellite_state_property.signature_id
    ]
    satellite_state_getter_signature = satellite_signatures[
        satellite_state_getter.signature_id
    ]
    satellite_state_getter_blob, _ = p2.body(
        ir_root, 22, satellite_state_getter.body_id
    )
    state_flow_init_blob, state_flow_init_root = p2.body(ir_root, 22, 13)
    state_flow_init_links = p2.function_expression_links(
        state_flow_init_root, satellite_resolver, satellite_signatures
    )
    if [
        (item.declaration_offset, item.signature_id, item.body_id)
        for item in state_flow_init_links
    ] != [(89656, 42, 12)]:
        fail("KMP satellite state lazy-initializer linkage changed")
    state_flow_builder_blob, state_flow_builder_root = p2.body(ir_root, 22, 12)
    state_flow_builder_links = p2.function_expression_links(
        state_flow_builder_root, satellite_resolver, satellite_signatures
    )
    if [
        (item.declaration_offset, item.signature_id, item.body_id)
        for item in state_flow_builder_links
    ] != [(89384, 49, 11)]:
        fail("KMP satellite state callbackFlow linkage changed")
    state_flow_builder_calls = p2.calls(
        state_flow_builder_root, satellite_resolver
    )
    state_in_call = exact_call(
        state_flow_builder_calls, "kotlinx.coroutines.flow.stateIn", 89342
    )
    callback_flow_call = exact_call(
        state_flow_builder_calls, "kotlinx.coroutines.flow.callbackFlow", 89361
    )
    initial_hsl_state = exact_call(
        state_flow_builder_calls,
        "HaversineSatelliteLibrary.HaversineSatellite.state",
        89541,
    )
    initial_state_constructor = exact_call(
        state_flow_builder_calls,
        "coredevices.haversine.KMPHaversineSatelliteState.<init>",
        89524,
    )

    state_listener_flow_blob, state_listener_flow_root = p2.body(ir_root, 22, 11)
    state_listener_flow_links = p2.function_expression_links(
        state_listener_flow_root, satellite_resolver, satellite_signatures
    )
    if [
        (item.declaration_offset, item.signature_id, item.body_id)
        for item in state_listener_flow_links
    ] != [(89276, 226, 10)]:
        fail("KMP satellite state awaitClose linkage changed")
    satellite_listener_classes, satellite_listener_functions = local_class_members(
        state_listener_flow_root, 22, satellite_resolver, satellite_signatures
    )
    if satellite_listener_classes != (
        (52, "CLASS_SYMBOL", "<private container=49 local=3>", 84775, 89107),
    ):
        fail("embedded satellite-state listener class changed")
    state_update_functions = [
        item
        for item in satellite_listener_functions
        if item[0].name == "satelliteDidUpdateState"
    ]
    if len(state_update_functions) != 1:
        fail("embedded satellite-state listener method changed")
    state_update_function, state_update_overrides = state_update_functions[0]
    if (
        state_update_function.declaration_offset,
        state_update_function.signature_id,
        state_update_function.body_id,
        state_update_function.parameters,
        state_update_overrides,
    ) != (
        84840,
        55,
        9,
        (
            ("dispatch", "<this>", 14347, 17),
            ("regular", "satellite", 14596, 1),
            ("regular", "newState", 14852, 18),
            ("regular", "oldState", 15364, 19),
        ),
        ((
            82,
            "FUNCTION_SYMBOL",
            "HaversineSatelliteLibrary.HaversineSatelliteStateListenerProtocol.satelliteDidUpdateState",
            84934,
            84937,
        ),),
    ):
        fail("embedded satellite-state listener override changed")
    state_listener_flow_calls = p2.calls(
        state_listener_flow_root, satellite_resolver
    )
    state_listener_constructor = exact_call(
        state_listener_flow_calls, "<private container=52 local=4>", 89115
    )
    state_add_listener = exact_call(
        state_listener_flow_calls,
        "HaversineSatelliteLibrary.HaversineSatellite.addListener",
        89151,
    )
    state_await_close = exact_call(
        state_listener_flow_calls, "kotlinx.coroutines.channels.awaitClose", 89235
    )
    state_listener_remove_blob, state_listener_remove_root = p2.body(
        ir_root, 22, 10
    )
    state_remove_listener = exact_call(
        p2.calls(state_listener_remove_root, satellite_resolver),
        "HaversineSatelliteLibrary.HaversineSatellite.removeListener",
        84641,
    )

    state_listener_ctor_blob, _ = p2.body(ir_root, 22, 8)
    state_update_blob, state_update_root = p2.body(ir_root, 22, 9)
    state_update_calls = p2.calls(state_update_root, satellite_resolver)
    state_update_last_advertisement = exact_call(
        state_update_calls,
        "HaversineSatelliteLibrary.HaversineSatellite.lastAdvertisement",
        84223,
    )
    state_update_advertisement_date = exact_call(
        state_update_calls,
        "HaversineSatelliteLibrary.HaversineAdvertisement.date",
        84209,
    )
    state_update_now = exact_call(
        state_update_calls, "kotlin.time.Clock.System.now", 84298
    )
    state_update_duration = exact_call(
        state_update_calls, "kotlin.time.Duration.Companion.parse", 84527
    )
    update_state_constructor = exact_call(
        state_update_calls,
        "coredevices.haversine.KMPHaversineSatelliteState.<init>",
        84395,
    )
    state_update_try_send = exact_call(
        state_update_calls,
        "kotlinx.coroutines.channels.ProducerScope.trySend",
        84356,
    )
    _, satellite_strings = p1.table_records(ir_root, "strings.knt", 22)
    nearby_threshold = satellite_strings[93]
    if (
        nearby_threshold.offset,
        nearby_threshold.end,
        nearby_threshold.data,
    ) != (28353, 28356, b"30s"):
        fail("satellite nearby-state threshold changed")
    state_update_names = {
        12811: "producerScope",
        14596: "satellite",
        14852: "newState",
        15364: "oldState",
        15624: "last",
        17416: "now",
    }
    rendered_initial_state = p2.render(
        initial_state_constructor.expression,
        satellite_resolver,
        {57355: "satelliteThis"},
    )
    rendered_update_state = p2.render(
        update_state_constructor.expression,
        satellite_resolver,
        state_update_names,
    )
    if "HaversineSatellite.state" not in rendered_initial_state or not rendered_initial_state.endswith(", true)"):
        fail("initial KMP satellite-state construction changed")
    if (
        "newState[symbol=14852]" not in rendered_update_state
        or "string(93)" not in rendered_update_state
    ):
        fail("updated KMP satellite-state construction changed")

    # The wrapper constructor stores the delivered HSL state and the locally
    # computed nearby Boolean through its two field-initializer bodies.
    state_constructor = p2.one_function(
        state_functions, "coredevices.haversine.KMPHaversineSatelliteState.<init>"
    )
    if (
        state_constructor.declaration_offset,
        state_constructor.signature_id,
        state_constructor.body_id,
        state_constructor.parameters,
    ) != (
        38719,
        1,
        0,
        (("regular", "wrap", 516, 1), ("regular", "_nearby", 1028, 2)),
    ):
        fail("KMP satellite-state constructor changed")
    state_constructor_signature = state_signatures[state_constructor.signature_id]
    state_constructor_blob, _ = p2.body(ir_root, 24, 0)
    state_wrap_property = p2.one_property(
        state_properties, "coredevices.haversine.KMPHaversineSatelliteState.wrap"
    )
    state_nearby_property = p2.one_property(
        state_properties, "coredevices.haversine.KMPHaversineSatelliteState._nearby"
    )
    if (
        state_wrap_property.declaration_offset,
        state_wrap_property.signature_id,
        state_wrap_property.field_offset,
        state_wrap_property.initializer_body_id,
        state_nearby_property.declaration_offset,
        state_nearby_property.signature_id,
        state_nearby_property.field_offset,
        state_nearby_property.initializer_body_id,
    ) != (38778, 8, 38796, 1, 38857, 14, 38875, 3):
        fail("KMP satellite-state constructor field linkage changed")
    state_wrap_init_blob, state_wrap_init_root = p2.body(ir_root, 24, 1)
    state_nearby_init_blob, state_nearby_init_root = p2.body(ir_root, 24, 3)
    if p2.render(state_wrap_init_root, state_resolver, {516: "wrap"}) != "wrap[symbol=516]":
        fail("KMP satellite-state wrap initializer changed")
    if p2.render(state_nearby_init_root, state_resolver, {1028: "_nearby"}) != "_nearby[symbol=1028]":
        fail("KMP satellite-state nearby initializer changed")

    permissions_blob, permissions_root = p2.body(ir_root, 23, 64)
    permission_provider_links = p2.function_expression_links(
        permissions_root, manager_resolver, manager_signatures
    )
    if [(item.declaration_offset, item.signature_id, item.body_id) for item in permission_provider_links] != [
        (112351, 480, 63)
    ]:
        fail("pending-programming permission-provider linkage changed")
    pending_provider_blob, pending_provider_root = p2.body(ir_root, 23, 63)
    pending_provider_call = exact_call(
        p2.calls(pending_provider_root, manager_resolver),
        "coredevices.haversine.KMPHaversineSatelliteManager.pendingProgramming::<get-pendingProgramming>",
        111834,
    )

    collection_state = p2.one_function(
        state_functions,
        "coredevices.haversine.KMPHaversineSatelliteState.isInCollectionState::<get-isInCollectionState>",
    )
    nearby_state = p2.one_function(
        state_functions,
        "coredevices.haversine.KMPHaversineSatelliteState.isNearby::<get-isNearby>",
    )
    failsafe_state = p2.one_function(
        state_functions,
        "coredevices.haversine.KMPHaversineSatelliteState.isInFailsafeMode::<get-isInFailsafeMode>",
    )
    firmware_version = p2.one_function(
        state_functions,
        "coredevices.haversine.KMPHaversineSatelliteState.firmwareVersion::<get-firmwareVersion>",
    )
    truncated_count = p2.one_function(
        state_functions,
        "coredevices.haversine.KMPHaversineSatelliteState.truncatedCollectionCount::<get-truncatedCollectionCount>",
    )
    serial_number = p2.one_function(
        state_functions,
        "coredevices.haversine.KMPHaversineSatelliteState.serialNumber::<get-serialNumber>",
    )
    if tuple(
        (function.declaration_offset, function.signature_id, function.body_id)
        for function in (
            collection_state,
            nearby_state,
            failsafe_state,
            firmware_version,
            truncated_count,
            serial_number,
        )
    ) != (
        (38954, 19, 5),
        (39014, 23, 6),
        (39074, 26, 7),
        (39134, 30, 9),
        (39194, 47, 10),
        (39254, 53, 11),
    ):
        fail("KMP satellite-state getter declaration linkage changed")
    state_blob, state_root = p2.body(ir_root, 24, collection_state.body_id)
    state_calls = p2.calls(state_root, state_resolver)
    collection_state_call = exact_call(
        state_calls,
        "HaversineSatelliteLibrary.HaversineSatelliteState.inCollectionState",
        133749,
    )
    nearby_blob, nearby_root = p2.body(ir_root, 24, nearby_state.body_id)
    nearby_local_call = exact_call(
        p2.calls(nearby_root, state_resolver),
        "coredevices.haversine.KMPHaversineSatelliteState._nearby::<get-_nearby>",
        133835,
    )
    failsafe_blob, failsafe_root = p2.body(
        ir_root, 24, failsafe_state.body_id
    )
    failsafe_state_call = exact_call(
        p2.calls(failsafe_root, state_resolver),
        "HaversineSatelliteLibrary.HaversineSatelliteState.inFailSafeMode",
        133902,
    )
    firmware_blob, firmware_root = p2.body(
        ir_root, 24, firmware_version.body_id
    )
    firmware_calls = p2.calls(firmware_root, state_resolver)
    platform_versions_call = exact_call(
        firmware_calls,
        "HaversineSatelliteLibrary.HaversineSatelliteState.platformVersions",
        134162,
    )
    firmware_links = p2.function_expression_links(
        firmware_root, state_resolver, state_signatures
    )
    if [
        (item.declaration_offset, item.signature_id, item.body_id)
        for item in firmware_links
    ] != [(134229, 39, 8)]:
        fail("KMP satellite-state firmware-version lambda linkage changed")
    firmware_format_blob, firmware_format_root = p2.body(ir_root, 24, 8)
    firmware_format_calls = p2.calls(firmware_format_root, state_resolver)
    firmware_major_call = exact_call(
        firmware_format_calls,
        "HaversineSatelliteLibrary.TelestoPlatformVersions.firmwareVersionMajor::<get-firmwareVersionMajor>",
        133998,
    )
    firmware_minor_call = exact_call(
        firmware_format_calls,
        "HaversineSatelliteLibrary.TelestoPlatformVersions.firmwareVersionMinor::<get-firmwareVersionMinor>",
        134051,
    )
    truncated_blob, truncated_root = p2.body(
        ir_root, 24, truncated_count.body_id
    )
    truncated_calls = p2.calls(truncated_root, state_resolver)
    truncated_state_call = exact_call(
        truncated_calls,
        "HaversineSatelliteLibrary.HaversineSatelliteState.truncatedCollectionCount",
        134324,
    )
    truncated_to_int = exact_call(
        truncated_calls, "kotlin.UByte.toInt", 134311
    )
    serial_blob, serial_root = p2.body(ir_root, 24, serial_number.body_id)
    serial_state_call = exact_call(
        p2.calls(serial_root, state_resolver),
        "HaversineSatelliteLibrary.HaversineSatelliteState.serialNumber",
        134416,
    )

    application_user_property = p2.one_property(
        state_properties,
        "coredevices.haversine.KMPHaversineSatelliteState.applicationDataUserId",
    )
    application_user_getter = p2.one_function(
        state_functions,
        "coredevices.haversine.KMPHaversineSatelliteState.applicationDataUserId::<get-applicationDataUserId>",
    )
    if (
        application_user_property.declaration_offset,
        application_user_property.field_offset,
        application_user_property.initializer_body_id,
        application_user_getter.declaration_offset,
        application_user_getter.body_id,
    ) != (39296, 39315, 15, 39335, 16):
        fail("applicationDataUserId property linkage changed")
    application_user_signature = state_signatures[
        application_user_getter.signature_id
    ]
    application_user_blob, application_user_root = p2.body(ir_root, 24, 16)
    application_init_blob, application_init_root = p2.body(ir_root, 24, 15)
    application_init_links = p2.function_expression_links(
        application_init_root, state_resolver, state_signatures
    )
    if [(item.declaration_offset, item.signature_id, item.body_id) for item in application_init_links] != [
        (135483, 61, 14)
    ]:
        fail("applicationDataUserId lazy initializer linkage changed")
    application_lazy_blob, application_lazy_root = p2.body(ir_root, 24, 14)
    application_lazy_links = p2.function_expression_links(
        application_lazy_root, state_resolver, state_signatures
    )
    if [(item.declaration_offset, item.signature_id, item.body_id) for item in application_lazy_links] != [
        (135183, 64, 12),
        (135387, 101, 13),
    ]:
        fail("applicationDataUserId decode/error lambda linkage changed")
    application_decode_blob, application_decode_root = p2.body(ir_root, 24, 12)
    application_decode_calls = p2.calls(application_decode_root, state_resolver)
    state_application_data = exact_call(
        application_decode_calls,
        "HaversineSatelliteLibrary.HaversineSatelliteState.applicationData",
        134514,
    )
    application_deserialize = exact_call(
        application_decode_calls,
        "PPCommon.PPRingApplicationData_deserialize",
        134674,
    )
    application_user_member = exact_call(
        application_decode_calls,
        "PPCommon.PPRingApplicationData_t.user::<get-user>",
        134965,
    )
    application_uid_member = exact_call(
        application_decode_calls,
        "PPCommon.PPRingUser_t.uid::<get-uid>",
        134951,
    )
    application_uid_string = exact_call(
        application_decode_calls,
        "kotlinx.cinterop.toKString",
        134937,
    )
    state_application_type_id = state_application_data.expression.int(
        2, required=True
    )
    state_application_type = ir_type(ir_root, 24, state_application_type_id)
    if state_application_type[0] != "platform.Foundation.NSData":
        fail(f"HSL state applicationData type changed: {state_application_type}")

    permission_wrappers = ir_function_wrappers(ir_root, 18)
    transfer_wrappers = ir_function_wrappers(ir_root, 19)
    expected_overrides = {
        "coredevices.haversine.IOSHaversinePermissionsDelegate.shouldHandleAdvertisement": (
            "HaversineSatelliteLibrary.HaversinePermissionsDelegateProtocol.shouldHandleAdvertisement",
            25494,
            25496,
        ),
        "coredevices.haversine.IOSHaversinePermissionsDelegate.shouldHandleSatellite": (
            "HaversineSatelliteLibrary.HaversinePermissionsDelegateProtocol.shouldHandleSatellite",
            25558,
            25560,
        ),
        "coredevices.haversine.IOSHaversinePermissionsDelegate.shouldTransferCollectionsOn": (
            "HaversineSatelliteLibrary.HaversinePermissionsDelegateProtocol.shouldTransferCollectionsOn",
            25622,
            25624,
        ),
        "coredevices.haversine.IOSHaversineTransferDelegate.collectionTransferDidFailWith": (
            "HaversineSatelliteLibrary.HaversineCollectionTransferDelegateProtocol.collectionTransferDidFailWith",
            30040,
            30042,
        ),
        "coredevices.haversine.IOSHaversineTransferDelegate.collectionTransferDidFinishWith": (
            "HaversineSatelliteLibrary.HaversineCollectionTransferDelegateProtocol.collectionTransferDidFinishWith",
            30140,
            30142,
        ),
        "coredevices.haversine.IOSHaversineTransferDelegate.firstCollectionToTransferIn": (
            "HaversineSatelliteLibrary.HaversineCollectionTransferDelegateProtocol.firstCollectionToTransferIn",
            30222,
            30225,
        ),
        "coredevices.haversine.IOSHaversineTransferDelegate.willTransferCollectionsIn": (
            "HaversineSatelliteLibrary.HaversineCollectionTransferDelegateProtocol.willTransferCollectionsIn",
            30309,
            30312,
        ),
    }
    override_records = []
    for local, (external, start, end) in expected_overrides.items():
        source = permission_wrappers if "Permissions" in local else transfer_wrappers
        overrides = source[local]["overrides"]
        matches = [item for item in overrides if item[2] == external]
        if len(matches) != 1 or matches[0][3:] != (start, end):
            fail(f"override edge changed: {local}")
        override_records.append((local, *matches[0]))

    # Registration-adjacent permission policy.  During a pending programming
    # operation the manager exposes the pending satellite UUID string through a
    # lambda; the advertisement policy compares it with the wrapped HSL
    # advertisement ID.  The same policy also consults the externally
    # implemented cacheable-state fingerprint helper.  None of these names or
    # calls establishes a secret or a cryptographic algorithm.
    common_resolver, _, common_functions, _, _, _ = p2.declaration_catalog(
        ir_root, 6
    )
    common_handle_advertisement = p2.one_function(
        common_functions,
        "coredevices.haversine.KMPHaversinePermissionsDelegate.shouldHandleAdvertisement",
    )
    common_handle_satellite = p2.one_function(
        common_functions,
        "coredevices.haversine.KMPHaversinePermissionsDelegate.shouldHandleSatellite",
    )
    if (
        common_handle_advertisement.declaration_offset,
        common_handle_advertisement.body_id,
        common_handle_satellite.declaration_offset,
        common_handle_satellite.body_id,
    ) != (8924, 24, 8986, 25):
        fail("common registration-permission linkage changed")
    common_advertisement_blob, common_advertisement_root = p2.body(
        ir_root, 6, 24
    )
    common_advertisement_calls = p2.calls(
        common_advertisement_root, common_resolver
    )
    fingerprint_failsafe_call = exact_call(
        common_advertisement_calls,
        "coredevices.haversine.fingerprintMatchesFailsafe",
        37769,
    )
    pending_id_getter = exact_call(
        common_advertisement_calls,
        "coredevices.haversine.KMPHaversinePermissionsDelegate.pendingProgrammingSatelliteId::<get-pendingProgrammingSatelliteId>",
        38265,
    )
    pending_id_compare = exact_call(
        common_advertisement_calls, "kotlin.internal.ir.EQEQ", 38197
    )
    exact_call(
        common_advertisement_calls,
        "coredevices.haversine.KMPHaversineAdvertisement.id::<get-id>",
        38211,
    )
    common_satellite_blob, common_satellite_root = p2.body(ir_root, 6, 25)
    exact_call(
        p2.calls(common_satellite_root, common_resolver),
        "kotlinx.coroutines.flow.MutableStateFlow.value::<set-value>",
        40317,
    )

    advertisement_member_calls = []
    expected_advertisement_members = (
        ("id", 1, "HaversineSatelliteLibrary.HaversineAdvertisement.id", 82361),
        ("name", 3, "HaversineSatelliteLibrary.HaversineAdvertisement.name", 82463),
        ("timestamp/date", 5, "HaversineSatelliteLibrary.HaversineAdvertisement.date", 82570),
        ("rssi", 7, "HaversineSatelliteLibrary.HaversineAdvertisement.rssiObjc", 82704),
        (
            "cacheableStateFingerprint",
            9,
            "HaversineSatelliteLibrary.HaversineAdvertisement.cacheableStateFingerprint",
            82993,
        ),
    )
    for label, body_id, signature, offset in expected_advertisement_members:
        property_blob, property_root = p2.body(ir_root, 20, body_id)
        call = exact_call(
            p2.calls(property_root, advertisement_resolver), signature, offset
        )
        advertisement_member_calls.append(
            (
                label,
                20,
                body_id,
                property_blob.offset,
                property_blob.end,
                call.offset,
                call.end_offset,
                signature,
            )
        )

    fingerprint_failsafe = p2.one_function(
        ppcommon_functions, "coredevices.haversine.fingerprintMatchesFailsafe"
    )
    if (
        fingerprint_failsafe.declaration_offset,
        fingerprint_failsafe.signature_id,
        fingerprint_failsafe.body_id,
    ) != (39408, 0, 0):
        fail("fingerprintMatchesFailsafe declaration linkage changed")
    fingerprint_failsafe_signature = ppcommon_signatures[
        fingerprint_failsafe.signature_id
    ]
    fingerprint_failsafe_blob, fingerprint_failsafe_root = p2.body(
        ir_root, 25, 0
    )
    fingerprint_failsafe_external = exact_call(
        p2.calls(fingerprint_failsafe_root, ppcommon_resolver),
        "PPCommon.PPRingApplicationData_fingerprintMatchesFailsafe",
        135688,
    )

    fingerprint_user = p2.one_function(
        ppcommon_functions, "coredevices.haversine.fingerprintMatchesUserId"
    )
    if (
        fingerprint_user.declaration_offset,
        fingerprint_user.signature_id,
        fingerprint_user.body_id,
    ) != (39445, 8, 1):
        fail("fingerprintMatchesUserId declaration linkage changed")
    fingerprint_user_signature = ppcommon_signatures[
        fingerprint_user.signature_id
    ]
    fingerprint_user_blob, fingerprint_user_root = p2.body(ir_root, 25, 1)
    fingerprint_user_external = exact_call(
        p2.calls(fingerprint_user_root, ppcommon_resolver),
        "PPCommon.PPRingApplicationData_fingerprintMatchesUserId",
        135770,
    )
    fingerprint_user_local_calls = []
    for source_index in range(len(paths)):
        source_resolver, _ = p2.resolver_for(ir_root, source_index)
        _, source_bodies = p1.table_records(ir_root, "bodies.knb", source_index)
        for source_body in source_bodies:
            source_root = p1.parse_message(source_body.data, source_body.offset)
            for call in p2.calls(source_root, source_resolver):
                if call.signature == fingerprint_user.signature:
                    fingerprint_user_local_calls.append(
                        (
                            source_index,
                            source_body.index,
                            call.offset,
                            call.end_offset,
                        )
                    )
    if fingerprint_user_local_calls:
        fail(
            "fingerprintMatchesUserId unexpectedly has local callers: "
            f"{fingerprint_user_local_calls}"
        )

    # Directly connected transfer permission policy: identity matching, not crypto.
    common_permission = p2.one_function(
        common_functions,
        "coredevices.haversine.KMPHaversinePermissionsDelegate.shouldTransferCollections",
    )
    common_blob, common_root = p2.body(
        ir_root, 6, common_permission.body_id
    )
    common_calls = p2.calls(common_root, common_resolver)
    exact_call(common_calls, "kotlin.Function0.invoke", 40673)
    exact_call(common_calls, "kotlin.text.lowercase", 40862)
    identifier_match = exact_call(
        common_calls, "kotlin.internal.ir.EQEQ", 41069
    )
    exact_call(common_calls, "kotlin.text.lowercase", 41083)
    policy_constants = body_constants(ir_root, 6, (27,))
    if policy_constants != (
        (27, 40799, 40812, "null"),
        (27, 40823, 40836, "null"),
        (27, 40847, 40860, "true"),
        (27, 41036, 41049, "null"),
        (27, 41183, 41196, "true"),
        (27, 41198, 41211, "false"),
    ):
        fail(f"permission policy constants changed: {policy_constants}")

    boundary_body_constants = (
        body_constants(ir_root, 18, (5,))
        + body_constants(ir_root, 19, (5, 6, 7, 8, 9, 10))
        + body_constants(ir_root, 23, (66, 82))
        + body_constants(ir_root, 24, (5, 10))
    )
    if boundary_body_constants:
        fail(f"unexpected literal in bounded HSL callback bodies: {boundary_body_constants}")

    zero_hits = {}
    for category, pattern in ZERO_HIT_PATTERNS.items():
        matches = tuple(
            record for record in boundary_text_records if pattern.search(record[-1])
        )
        if matches:
            fail(f"unexpected {category} vocabulary: {matches}")
        zero_hits[category] = 0
    paired_hits = tuple(
        record
        for record in boundary_text_records
        if re.search(r"pairedSatelliteIdProvider", record[-1], re.I)
    )
    if len(paired_hits) != 3:
        fail(f"paired-identifier metadata hits changed: {paired_hits}")

    raw_strings = []
    wanted_strings = {
        16: ("HaversineSatelliteLibrary", "shouldTransferCollectionsOn"),
        17: (
            "HaversineSatelliteLibrary",
            "HaversineCollectionTransferDelegateProtocol",
            "collectionTransferDidFinishWith",
            "collectionIndex",
            "UShort",
            "NSData",
            "TelestoStoredCollectionIndexes",
        ),
        21: (
            "pairedSatelliteIdProvider",
            "HaversineSatelliteLibrary",
            "transferDelegate",
            "pendingProgramming",
            "PendingProgrammingOperation",
            "programSatelliteWithApplicationData",
            "applicationData",
            "programSatelliteWithUserID",
            "userId",
            "NSData",
        ),
        20: (
            "HaversineSatelliteLibrary",
            "HaversineSatellite",
            "KMPHaversineSatelliteState",
            "state",
            "lastAdvertisement",
        ),
        22: (
            "HaversineSatelliteLibrary",
            "HaversineSatelliteState",
            "KMPHaversineSatelliteState",
            "isInCollectionState",
            "isNearby",
            "isInFailsafeMode",
            "firmwareVersion",
            "truncatedCollectionCount",
            "serialNumber",
            "applicationDataUserId",
        ),
    }
    for number, strings in wanted_strings.items():
        context = contexts[number]
        for wanted in strings:
            matches = [
                (string_id, field)
                for string_id, field in enumerate(context.strings)
                if field.value.decode("utf-8", "replace") == wanted
            ]
            if len(matches) != 1:
                fail(f"raw metadata string {number}:{wanted!r} changed")
            string_id, field = matches[0]
            raw_strings.append(
                (
                    number,
                    string_id,
                    field.value_offset,
                    field.end_offset,
                    wanted,
                )
            )

    finish_names = {
        symbol: name for _, name, symbol, _ in finish_function.parameters
    }
    permission_names = {
        symbol: name for _, name, symbol, _ in permission_function.parameters
    }
    first_names = {
        symbol: name
        for _, name, symbol, _ in first_function.parameters
        + first_links[0].parameters
    }
    manager_constructor = p2.one_function(
        manager_functions,
        "coredevices.haversine.KMPHaversineSatelliteManager.<init>",
    )
    manager_names = {
        symbol: name for _, name, symbol, _ in manager_constructor.parameters
    }
    manager_names[80395] = "this"

    selected_types = (
        (19, "data", 12, *ir_type(ir_root, 19, 12)),
        (19, "collectionIndex", 8, *ir_type(ir_root, 19, 8)),
        (19, "satelliteId", 1, *ir_type(ir_root, 19, 1)),
        (19, "range", 16, *ir_type(ir_root, 19, 16)),
        (23, "program satellite", 23, *ir_type(ir_root, 23, 23)),
        (23, "program applicationData", 19, *ir_type(ir_root, 23, 19)),
        (23, "program continuation", 20, *ir_type(ir_root, 23, 20)),
        (23, "program satelliteId/userId", 13, *ir_type(ir_root, 23, 13)),
        (24, "state wrapper", 1, *ir_type(ir_root, 24, 1)),
        (24, "state nearby flag", 2, *ir_type(ir_root, 24, 2)),
        (
            24,
            "state applicationData result",
            state_application_type_id,
            *state_application_type,
        ),
    )
    if tuple(item[3] for item in selected_types) != (
        "platform.Foundation.NSData",
        "kotlin.UShort",
        "platform.Foundation.NSUUID",
        "kotlinx.cinterop.CValue<HaversineSatelliteLibrary.TelestoStoredCollectionIndexes>",
        "HaversineSatelliteLibrary.HaversineSatellite",
        "platform.Foundation.NSData",
        "kotlin.coroutines.Continuation<kotlin.Unit>",
        "kotlin.String",
        "HaversineSatelliteLibrary.HaversineSatelliteState",
        "kotlin.Boolean",
        "platform.Foundation.NSData",
    ):
        fail(f"selected IR types changed: {selected_types}")

    # Reconcile the complete 115-member HSL signature census against all 622
    # local bodies.  Calls, override-only callbacks, type/signature-only
    # entries, and explicitly justified exclusions remain separate.
    census_override_edges = []
    for source_index in (17, 18, 19):
        for local_signature, wrapper in ir_function_wrappers(
            ir_root, source_index
        ).items():
            for _, _, external, start, end in wrapper["overrides"]:
                if external.startswith(HSL_PREFIX):
                    census_override_edges.append(
                        (
                            external,
                            source_index,
                            local_signature,
                            wrapper["span"][0],
                            wrapper["body_id"],
                            start,
                            end,
                        )
                    )
    for source_index, functions in (
        (22, satellite_listener_functions),
        (23, manager_local_functions),
    ):
        for function, overrides in functions:
            for _, _, external, start, end in overrides:
                if external.startswith(HSL_PREFIX):
                    census_override_edges.append(
                        (
                            external,
                            source_index,
                            function.signature,
                            function.declaration_offset,
                            function.body_id,
                            start,
                            end,
                        )
                    )
    census_override_edges = tuple(sorted(census_override_edges))
    if len(census_override_edges) != 25:
        fail(f"complete HSL override census changed: {len(census_override_edges)}")
    required_registration_overrides = (
        "HaversineSatelliteLibrary.HaversinePermissionsDelegateProtocol.shouldHandleAdvertisement",
        "HaversineSatelliteLibrary.HaversinePermissionsDelegateProtocol.shouldHandleSatellite",
        "HaversineSatelliteLibrary.HaversineSatelliteManagerListenerProtocol.satelliteManagerDidDiscoverSatellite",
        "HaversineSatelliteLibrary.HaversineSatelliteStateListenerProtocol.satelliteDidUpdateState",
    )
    for external in required_registration_overrides:
        matches = [
            edge for edge in census_override_edges if edge[0] == external
        ]
        if len(matches) != 1:
            fail(f"registration/state override census changed: {external} {matches}")

    hsl_census = []
    disposition_counts: dict[str, int] = {}
    for member in sorted(hsl_signature_names):
        disposition, reason = hsl_census_disposition(member)
        signature_sites = tuple(
            record for record in hsl_signature_records if record[-1] == member
        )
        call_sites = tuple(
            record for record in hsl_calls if record[-1] == member
        )
        override_sites = tuple(
            edge for edge in census_override_edges if edge[0] == member
        )
        if not signature_sites:
            fail(f"census member lacks signature evidence: {member}")
        disposition_counts[disposition] = (
            disposition_counts.get(disposition, 0) + 1
        )
        hsl_census.append(
            (
                member,
                disposition,
                reason,
                signature_sites,
                call_sites,
                override_sites,
            )
        )
    hsl_census = tuple(hsl_census)
    if (
        len(hsl_census),
        sum(len(entry[3]) for entry in hsl_census),
        sum(len(entry[4]) for entry in hsl_census),
        sum(not entry[4] for entry in hsl_census),
    ) != (115, 137, 67, 70):
        fail("complete HSL census reconciliation totals changed")
    expected_disposition_counts = {
        "exclude:collection-transfer-boundary": 10,
        "exclude:collection-transfer-policy": 1,
        "exclude:debug-reporting": 18,
        "exclude:error-adapter": 4,
        "exclude:firmware-update": 11,
        "exclude:interop-object-scaffold": 21,
        "exclude:logging": 8,
        "include:advertisement-registration-state": 6,
        "include:manager-environment-setup": 2,
        "include:registration-permission": 3,
        "include:satellite-registration-state": 26,
        "include:state-wrapper-incidental": 5,
    }
    if disposition_counts != expected_disposition_counts:
        fail(f"HSL census disposition counts changed: {disposition_counts}")
    for member in APPLICATION_HSL_MEMBERS:
        entry = next(item for item in hsl_census if item[0] == member)
        if not entry[1].startswith("include:"):
            fail(f"relevant HSL member was excluded: {member} {entry[1]}")
    local_application_calls = tuple(
        (signature, tuple(local_application_call_map[signature]))
        for signature in LOCAL_APPLICATION_SYMBOLS
    )
    naming_reconciliation = (
        (
            "local helper",
            "coredevices.haversine.KMPHaversineSatelliteManager.programSatelliteWithApplicationData",
            len(local_application_call_map[
                "coredevices.haversine.KMPHaversineSatelliteManager.programSatelliteWithApplicationData"
            ]),
        ),
        (
            "external HSL member",
            "HaversineSatelliteLibrary.HaversineSatellite.programWithApplicationData",
            sum(
                record[-1]
                == "HaversineSatelliteLibrary.HaversineSatellite.programWithApplicationData"
                for record in hsl_calls
            ),
        ),
        (
            "local exact-name declaration search",
            "programWithApplicationData",
            len(local_program_with),
        ),
    )

    related_hsl_signatures = tuple(
        record
        for member in APPLICATION_HSL_MEMBERS
        for record in hsl_signature_records
        if record[-1] == member
    )
    related_hsl_calls = tuple(
        record
        for member in APPLICATION_HSL_MEMBERS
        for record in hsl_calls
        if record[-1] == member
    )
    missing_related_signatures = tuple(
        member
        for member in APPLICATION_HSL_MEMBERS
        if not any(record[-1] == member for record in related_hsl_signatures)
    )
    if missing_related_signatures:
        fail(f"application/registration HSL signatures missing: {missing_related_signatures}")

    return {
        "source_records": tuple(
            (
                index,
                path_records[index].offset,
                path_records[index].end,
                paths[index],
            )
            for index in EXPECTED_SOURCES
        ),
        "metadata_identities": metadata_identities,
        "manifest": (
            len(manifest),
            hashlib.sha256(manifest).hexdigest(),
            dependency_offset,
            dependency_offset + len(DEPENDENCY_RAW),
        ),
        "signature_counts": tuple(sorted(signature_counts.items())),
        "census_bounds": (
            len(paths),
            total_signature_records,
            total_body_records,
        ),
        "signature_total": len(hsl_signature_records),
        "signature_unique": len(hsl_signature_names),
        "declared_count": len(declared),
        "hsl_call_total": len(hsl_calls),
        "hsl_call_unique": len({item[4] for item in hsl_calls}),
        "permission_meta": permission_meta,
        "transfer_meta": transfer_meta,
        "manager_meta": manager_meta,
        "pending_meta": pending_meta,
        "satellite_meta": satellite_meta,
        "state_meta": state_meta,
        "hsl_census": hsl_census,
        "hsl_census_dispositions": tuple(sorted(disposition_counts.items())),
        "census_override_edges": census_override_edges,
        "local_application_calls": local_application_calls,
        "naming_reconciliation": naming_reconciliation,
        "programming_declarations": tuple(programming_declarations),
        "application_property": (
            22,
            state_meta["file"],
            state_meta["properties"]["applicationDataUserId"]["span"],
            state_meta["properties"]["applicationDataUserId"]["type"],
            application_user_property.signature_id,
            state_signatures[application_user_property.signature_id].offset,
            state_signatures[application_user_property.signature_id].end,
            application_user_property.declaration_offset,
            application_user_property.field_offset,
            application_user_property.initializer_body_id,
            application_user_getter.signature_id,
            application_user_signature.offset,
            application_user_signature.end,
            application_user_getter.declaration_offset,
            application_user_getter.body_id,
            application_user_blob.offset,
            application_user_blob.end,
        ),
        "related_hsl_signatures": related_hsl_signatures,
        "related_hsl_calls": related_hsl_calls,
        "listener_record": (
            listener_classes[0],
            listener_function.declaration_offset,
            listener_function.signature_id,
            listener_function.name,
            listener_function.body_id,
            listener_function.parameters,
            listener_overrides,
            listener_blob.offset,
            listener_blob.end,
        ),
        "state_delivery": {
            "satellite_state_property": (
                satellite_meta["file"],
                satellite_meta["properties"]["state"]["span"],
                satellite_meta["properties"]["state"]["type"],
                satellite_state_property.signature_id,
                satellite_state_signature.offset,
                satellite_state_signature.end,
                satellite_state_property.declaration_offset,
                satellite_state_property.field_offset,
                satellite_state_property.initializer_body_id,
                satellite_state_getter.signature_id,
                satellite_state_getter_signature.offset,
                satellite_state_getter_signature.end,
                satellite_state_getter.declaration_offset,
                satellite_state_getter.body_id,
            ),
            "flow_links": (
                (13, tuple((item.declaration_offset, item.signature_id, item.body_id) for item in state_flow_init_links)),
                (12, tuple((item.declaration_offset, item.signature_id, item.body_id) for item in state_flow_builder_links)),
                (11, tuple((item.declaration_offset, item.signature_id, item.body_id) for item in state_listener_flow_links)),
            ),
            "listener": (
                satellite_listener_classes[0],
                state_update_function.declaration_offset,
                state_update_function.signature_id,
                state_update_function.name,
                state_update_function.body_id,
                state_update_function.parameters,
                state_update_overrides,
                state_update_blob.offset,
                state_update_blob.end,
            ),
            "wrapper_constructor": (
                state_constructor.signature_id,
                state_constructor_signature.offset,
                state_constructor_signature.end,
                state_constructor.declaration_offset,
                state_constructor.body_id,
                state_constructor.parameters,
                state_constructor_blob.offset,
                state_constructor_blob.end,
                state_wrap_property.declaration_offset,
                state_wrap_property.field_offset,
                state_wrap_property.initializer_body_id,
                state_wrap_init_blob.offset,
                state_wrap_init_blob.end,
                state_nearby_property.declaration_offset,
                state_nearby_property.field_offset,
                state_nearby_property.initializer_body_id,
                state_nearby_init_blob.offset,
                state_nearby_init_blob.end,
            ),
            "nearby_threshold": (
                22,
                93,
                nearby_threshold.offset,
                nearby_threshold.end,
                nearby_threshold.data.decode("utf-8"),
            ),
            "calls": (
                ("stateIn", 22, 12, state_in_call.offset, state_in_call.end_offset, state_in_call.signature),
                ("callbackFlow", 22, 12, callback_flow_call.offset, callback_flow_call.end_offset, callback_flow_call.signature),
                ("initial HSL state", 22, 12, initial_hsl_state.offset, initial_hsl_state.end_offset, initial_hsl_state.signature),
                ("initial wrapper", 22, 12, initial_state_constructor.offset, initial_state_constructor.end_offset, initial_state_constructor.signature),
                ("listener constructor", 22, 11, state_listener_constructor.offset, state_listener_constructor.end_offset, state_listener_constructor.signature),
                ("add state listener", 22, 11, state_add_listener.offset, state_add_listener.end_offset, state_add_listener.signature),
                ("await close", 22, 11, state_await_close.offset, state_await_close.end_offset, state_await_close.signature),
                ("remove state listener", 22, 10, state_remove_listener.offset, state_remove_listener.end_offset, state_remove_listener.signature),
                ("latest advertisement", 22, 9, state_update_last_advertisement.offset, state_update_last_advertisement.end_offset, state_update_last_advertisement.signature),
                ("advertisement date", 22, 9, state_update_advertisement_date.offset, state_update_advertisement_date.end_offset, state_update_advertisement_date.signature),
                ("current time", 22, 9, state_update_now.offset, state_update_now.end_offset, state_update_now.signature),
                ("nearby duration", 22, 9, state_update_duration.offset, state_update_duration.end_offset, state_update_duration.signature),
                ("updated wrapper", 22, 9, update_state_constructor.offset, update_state_constructor.end_offset, update_state_constructor.signature),
                ("emit updated wrapper", 22, 9, state_update_try_send.offset, state_update_try_send.end_offset, state_update_try_send.signature),
                ("collection state", 24, 5, collection_state_call.offset, collection_state_call.end_offset, collection_state_call.signature),
                ("local nearby flag", 24, 6, nearby_local_call.offset, nearby_local_call.end_offset, nearby_local_call.signature),
                ("failsafe state", 24, 7, failsafe_state_call.offset, failsafe_state_call.end_offset, failsafe_state_call.signature),
                ("platform versions", 24, 9, platform_versions_call.offset, platform_versions_call.end_offset, platform_versions_call.signature),
                ("firmware major", 24, 8, firmware_major_call.offset, firmware_major_call.end_offset, firmware_major_call.signature),
                ("firmware minor", 24, 8, firmware_minor_call.offset, firmware_minor_call.end_offset, firmware_minor_call.signature),
                ("truncated count", 24, 10, truncated_state_call.offset, truncated_state_call.end_offset, truncated_state_call.signature),
                ("truncated count to Int", 24, 10, truncated_to_int.offset, truncated_to_int.end_offset, truncated_to_int.signature),
                ("serial number", 24, 11, serial_state_call.offset, serial_state_call.end_offset, serial_state_call.signature),
                ("application data", 24, 12, state_application_data.offset, state_application_data.end_offset, state_application_data.signature),
            ),
            "rendered": (rendered_initial_state, rendered_update_state),
        },
        "advertisement_member_calls": tuple(advertisement_member_calls),
        "fingerprint_failsafe_record": (
            25,
            fingerprint_failsafe.signature_id,
            fingerprint_failsafe_signature.offset,
            fingerprint_failsafe_signature.end,
            fingerprint_failsafe.signature,
            fingerprint_failsafe.declaration_offset,
            fingerprint_failsafe.body_id,
            fingerprint_failsafe_blob.offset,
            fingerprint_failsafe_blob.end,
            fingerprint_failsafe_external.offset,
            fingerprint_failsafe_external.end_offset,
            fingerprint_failsafe_external.signature,
        ),
        "fingerprint_user_record": (
            25,
            fingerprint_user.signature_id,
            fingerprint_user_signature.offset,
            fingerprint_user_signature.end,
            fingerprint_user.signature,
            fingerprint_user.declaration_offset,
            fingerprint_user.body_id,
            fingerprint_user_blob.offset,
            fingerprint_user_blob.end,
            fingerprint_user_external.offset,
            fingerprint_user_external.end_offset,
            fingerprint_user_external.signature,
            tuple(fingerprint_user_local_calls),
        ),
        "raw_strings": tuple(raw_strings),
        "override_records": tuple(override_records),
        "selected_types": selected_types,
        "body_spans": (
            ("shouldTransferCollectionsOn", 18, 5, permission_blob.offset, permission_blob.end),
            ("collectionTransferDidFinishWith", 19, 6, finish_blob.offset, finish_blob.end),
            ("firstCollectionToTransferIn lambda", 19, 7, first_lambda_blob.offset, first_lambda_blob.end),
            ("firstCollectionToTransferIn", 19, 8, first_blob.offset, first_blob.end),
            ("willTransferCollectionsIn lambda", 19, 9, will_lambda_blob.offset, will_lambda_blob.end),
            ("willTransferCollectionsIn", 19, 10, will_blob.offset, will_blob.end),
            ("HaversineEnvironment field initializer", 23, 66, environment_blob.offset, environment_blob.end),
            ("HaversineSatelliteManager field initializer", 23, 82, manager_blob.offset, manager_blob.end),
            ("shouldHandleAdvertisement adapter", 18, 3, handle_advertisement_blob.offset, handle_advertisement_blob.end),
            ("shouldHandleSatellite adapter", 18, 4, handle_satellite_blob.offset, handle_satellite_blob.end),
            ("common advertisement permission policy", 6, 24, common_advertisement_blob.offset, common_advertisement_blob.end),
            ("common satellite permission policy", 6, 25, common_satellite_blob.offset, common_satellite_blob.end),
            ("pending-ID permission provider", 23, 63, pending_provider_blob.offset, pending_provider_blob.end),
            ("permissionsDelegate initializer", 23, 64, permissions_blob.offset, permissions_blob.end),
            ("programSatelliteWithApplicationData", 23, 88, program_blob.offset, program_blob.end),
            ("programWithApplicationData callback", 23, 87, program_callback_blob.offset, program_callback_blob.end),
            ("pending discovery listener", 23, 95, listener_blob.offset, listener_blob.end),
            ("pending discovery program lambda", 23, 94, listener_program_blob.offset, listener_program_blob.end),
            ("startScanning", 23, 105, start_blob.offset, start_blob.end),
            ("startScanning callbackFlow", 23, 104, scan_flow_blob.offset, scan_flow_blob.end),
            ("scan listener setup", 23, 98, scan_setup_blob.offset, scan_setup_blob.end),
            ("scan listener cleanup", 23, 103, scan_cleanup_blob.offset, scan_cleanup_blob.end),
            ("programSatelliteWithUserID", 23, 113, user_blob.offset, user_blob.end),
            ("programSatelliteWithUserID worker", 23, 112, user_worker_blob.offset, user_worker_blob.end),
            ("application-data serialize lambda", 23, 107, serialize_blob.offset, serialize_blob.end),
            ("direct satellite program lambda", 23, 108, direct_program_blob.offset, direct_program_blob.end),
            ("pending-program timeout lambda", 23, 111, timeout_blob.offset, timeout_blob.end),
            ("pending-program continuation lambda", 23, 110, pending_blob.offset, pending_blob.end),
            ("KMP satellite state lazy initializer", 22, 13, state_flow_init_blob.offset, state_flow_init_blob.end),
            ("KMP satellite state StateFlow builder", 22, 12, state_flow_builder_blob.offset, state_flow_builder_blob.end),
            ("KMP satellite state listener flow", 22, 11, state_listener_flow_blob.offset, state_listener_flow_blob.end),
            ("KMP satellite state listener constructor", 22, 8, state_listener_ctor_blob.offset, state_listener_ctor_blob.end),
            ("satelliteDidUpdateState", 22, 9, state_update_blob.offset, state_update_blob.end),
            ("KMP satellite state listener cleanup", 22, 10, state_listener_remove_blob.offset, state_listener_remove_blob.end),
            ("KMP satellite state getter", 22, 14, satellite_state_getter_blob.offset, satellite_state_getter_blob.end),
            ("KMPHaversineSatelliteState constructor", 24, 0, state_constructor_blob.offset, state_constructor_blob.end),
            ("KMPHaversineSatelliteState.wrap initializer", 24, 1, state_wrap_init_blob.offset, state_wrap_init_blob.end),
            ("KMPHaversineSatelliteState._nearby initializer", 24, 3, state_nearby_init_blob.offset, state_nearby_init_blob.end),
            ("applicationDataUserId lazy initializer", 24, 15, application_init_blob.offset, application_init_blob.end),
            ("applicationDataUserId decode wrapper", 24, 14, application_lazy_blob.offset, application_lazy_blob.end),
            ("applicationDataUserId decode", 24, 12, application_decode_blob.offset, application_decode_blob.end),
            ("applicationDataUserId getter", 24, 16, application_user_blob.offset, application_user_blob.end),
            ("isInCollectionState getter", 24, collection_state.body_id, state_blob.offset, state_blob.end),
            ("isNearby getter", 24, nearby_state.body_id, nearby_blob.offset, nearby_blob.end),
            ("isInFailsafeMode getter", 24, failsafe_state.body_id, failsafe_blob.offset, failsafe_blob.end),
            ("firmwareVersion getter", 24, firmware_version.body_id, firmware_blob.offset, firmware_blob.end),
            ("firmwareVersion format lambda", 24, 8, firmware_format_blob.offset, firmware_format_blob.end),
            ("truncatedCollectionCount getter", 24, truncated_count.body_id, truncated_blob.offset, truncated_blob.end),
            ("serialNumber getter", 24, serial_number.body_id, serial_blob.offset, serial_blob.end),
            ("common transfer-permission policy", 6, 27, common_blob.offset, common_blob.end),
        ),
        "call_offsets": (
            ("HSL environment constructor", environment_ctor.offset),
            ("manager getSatellite function reference", get_satellite_ref.offset),
            ("HSL satellite-manager constructor", manager_ctor.offset),
            ("HSL permission -> common permission", permission_common.offset),
            ("HSL shouldHandleAdvertisement -> common", handle_advertisement_common.offset),
            ("HSL shouldHandleSatellite -> common", handle_satellite_common.offset),
            ("HSL finish callback -> common finish", finish_common.offset),
            ("NSData -> ByteString", 81109),
            ("ByteString -> ByteArray", 81096),
            ("UShort collection index -> Int", 81156),
            ("first-range -> common", first_common.offset),
            ("first result -> UShort", first_return.offset),
            ("will-range -> common", will_common.offset),
            ("paired ID provider invoke", 40673),
            ("paired ID lowercase", 40862),
            ("satellite ID lowercase equality", identifier_match.offset),
        ),
        "application_call_records": (
            ("pending provider reads operation", 23, 63, pending_provider_call.offset, pending_provider_call.end_offset, pending_provider_call.signature),
            ("advertisement policy fingerprint", 6, 24, fingerprint_failsafe_call.offset, fingerprint_failsafe_call.end_offset, fingerprint_failsafe_call.signature),
            ("advertisement policy pending ID", 6, 24, pending_id_getter.offset, pending_id_getter.end_offset, pending_id_getter.signature),
            ("advertisement policy ID equality", 6, 24, pending_id_compare.offset, pending_id_compare.end_offset, pending_id_compare.signature),
            ("program opaque NSData", 23, 88, program_hsl.offset, program_hsl.end_offset, program_hsl.signature),
            ("initialize ring user", 23, 112, user_init.offset, user_init.end_offset, user_init.signature),
            ("read current epoch time", 23, 112, time_call.offset, time_call.end_offset, time_call.signature),
            ("initialize ring application data", 23, 112, application_init.offset, application_init.end_offset, application_init.signature),
            ("measure serialized application data", 23, 112, application_size.offset, application_size.end_offset, application_size.signature),
            ("serialize application data", 23, 107, serialize_call.offset, serialize_call.end_offset, serialize_call.signature),
            ("lookup discovered satellite", 23, 112, discovered_satellites.offset, discovered_satellites.end_offset, discovered_satellites.signature),
            ("invoke local NSData helper", 23, 108, direct_program_call.offset, direct_program_call.end_offset, direct_program_call.signature),
            ("save pending operation", 23, 110, pending_operation_call.offset, pending_operation_call.end_offset, pending_operation_call.signature),
            ("listener reads satellite ID", 23, 94, listener_satellite_id.offset, listener_satellite_id.end_offset, listener_satellite_id.signature),
            ("listener invokes NSData helper", 23, 94, listener_program_call.offset, listener_program_call.end_offset, listener_program_call.signature),
            ("install discovery listener", 23, 98, scan_add_listener.offset, scan_add_listener.end_offset, scan_add_listener.signature),
            ("start HSL scan", 23, 98, scan_start.offset, scan_start.end_offset, scan_start.signature),
            ("remove discovery listener", 23, 103, scan_remove_listener.offset, scan_remove_listener.end_offset, scan_remove_listener.signature),
            ("stop HSL scan", 23, 103, scan_stop.offset, scan_stop.end_offset, scan_stop.signature),
            ("read HSL applicationData", 24, 12, state_application_data.offset, state_application_data.end_offset, state_application_data.signature),
            ("deserialize application data", 24, 12, application_deserialize.offset, application_deserialize.end_offset, application_deserialize.signature),
            ("read application user", 24, 12, application_user_member.offset, application_user_member.end_offset, application_user_member.signature),
            ("read application user uid", 24, 12, application_uid_member.offset, application_uid_member.end_offset, application_uid_member.signature),
            ("convert uid to String", 24, 12, application_uid_string.offset, application_uid_string.end_offset, application_uid_string.signature),
        ),
        "application_links": (
            (23, 88, tuple((item.declaration_offset, item.signature_id, item.body_id) for item in program_links)),
            (23, 87, tuple((item.declaration_offset, item.signature_id, item.body_id) for item in callback_links)),
            (23, 113, tuple((item.declaration_offset, item.signature_id, item.body_id) for item in user_links)),
            (23, 112, tuple((item.declaration_offset, item.signature_id, item.body_id) for item in user_worker_links)),
            (23, 111, tuple((item.declaration_offset, item.signature_id, item.body_id) for item in timeout_links)),
            (23, 110, tuple((item.declaration_offset, item.signature_id, item.body_id) for item in pending_links)),
            (23, 105, tuple((item.declaration_offset, item.signature_id, item.body_id) for item in start_links)),
            (23, 95, tuple((item.declaration_offset, item.signature_id, item.body_id) for item in listener_links)),
            (23, 64, tuple((item.declaration_offset, item.signature_id, item.body_id) for item in permission_provider_links)),
            (22, 13, tuple((item.declaration_offset, item.signature_id, item.body_id) for item in state_flow_init_links)),
            (22, 12, tuple((item.declaration_offset, item.signature_id, item.body_id) for item in state_flow_builder_links)),
            (22, 11, tuple((item.declaration_offset, item.signature_id, item.body_id) for item in state_listener_flow_links)),
            (24, 9, tuple((item.declaration_offset, item.signature_id, item.body_id) for item in firmware_links)),
            (24, 15, tuple((item.declaration_offset, item.signature_id, item.body_id) for item in application_init_links)),
            (24, 14, tuple((item.declaration_offset, item.signature_id, item.body_id) for item in application_lazy_links)),
        ),
        "rendered": (
            p2.render(
                environment_ctor.expression, manager_resolver, manager_names
            ),
            p2.render(get_satellite_ref.expression, manager_resolver, manager_names),
            p2.render(manager_ctor.expression, manager_resolver, manager_names),
            p2.render(
                permission_common.expression,
                permission_resolver,
                permission_names,
            ),
            p2.render(finish_common.expression, transfer_resolver, finish_names),
            p2.render(first_return.expression, transfer_resolver, first_names),
        ),
        "application_rendered": (
            p2.render(
                program_hsl.expression,
                manager_resolver,
                {symbol: name for _, name, symbol, _ in program_application.parameters},
            ),
            p2.render(
                user_init.expression,
                manager_resolver,
                {symbol: name for _, name, symbol, _ in program_user.parameters},
            ),
            p2.render(
                time_call.expression,
                manager_resolver,
                {symbol: name for _, name, symbol, _ in program_user.parameters},
            ),
            p2.render(
                application_init.expression,
                manager_resolver,
                {symbol: name for _, name, symbol, _ in program_user.parameters},
            ),
            p2.render(
                listener_program_call.expression,
                manager_resolver,
                {symbol: name for _, name, symbol, _ in listener_function.parameters},
            ),
            p2.render(
                state_application_data.expression,
                state_resolver,
                {17675: "this"},
            ),
            p2.render(
                application_deserialize.expression,
                state_resolver,
                {17675: "this"},
            ),
            p2.render(
                application_uid_string.expression,
                state_resolver,
                {17675: "this"},
            ),
            p2.render(
                fingerprint_user_external.expression,
                ppcommon_resolver,
                {symbol: name for _, name, symbol, _ in fingerprint_user.parameters},
            ),
        ),
        "policy_constants": policy_constants,
        "boundary_body_constant_count": len(boundary_body_constants),
        "zero_hits": tuple(sorted(zero_hits.items())),
        "paired_hits": paired_hits,
    }


def semantic_summary(result: dict) -> tuple:
    return (
        result["source_records"],
        result["metadata_identities"],
        result["signature_counts"],
        result["census_bounds"],
        result["signature_total"],
        result["signature_unique"],
        result["declared_count"],
        result["hsl_call_total"],
        result["hsl_call_unique"],
        result["permission_meta"],
        result["transfer_meta"],
        result["manager_meta"],
        result["pending_meta"],
        result["satellite_meta"],
        result["state_meta"],
        result["hsl_census"],
        result["hsl_census_dispositions"],
        result["census_override_edges"],
        result["local_application_calls"],
        result["naming_reconciliation"],
        result["programming_declarations"],
        result["application_property"],
        result["related_hsl_signatures"],
        result["related_hsl_calls"],
        result["listener_record"],
        result["state_delivery"],
        result["advertisement_member_calls"],
        result["fingerprint_failsafe_record"],
        result["fingerprint_user_record"],
        result["raw_strings"],
        result["override_records"],
        result["selected_types"],
        result["body_spans"],
        result["call_offsets"],
        result["application_call_records"],
        result["application_links"],
        result["rendered"],
        result["application_rendered"],
        result["policy_constants"],
        result["boundary_body_constant_count"],
        result["zero_hits"],
        result["paired_hits"],
    )


def main() -> int:
    identities = {}
    results = {}
    searches = {}
    for target, config in p1.TARGETS.items():
        archive_hash = sha256(config["archive"])
        if archive_hash != config["sha256"]:
            fail(f"{target}: archive SHA-256 mismatch")
        native_target = p1.manifest_value(
            config["root"] / "manifest", "native_targets"
        )
        if native_target != config["manifest_target"]:
            fail(f"{target}: manifest native target mismatch")
        native_dir = config["root"] / "targets" / native_target / "native"
        if not native_dir.is_dir() or any(native_dir.iterdir()):
            fail(f"{target}: target native directory is not empty")
        identities[target] = {
            "archive": str(config["archive"]),
            "sha256": archive_hash,
            "native_target": native_target,
            "manifest": (
                (config["root"] / "manifest").stat().st_size,
                sha256(config["root"] / "manifest"),
            ),
            "common_files": tuple(
                (
                    relative,
                    (config["root"] / relative).stat().st_size,
                    sha256(config["root"] / relative),
                )
                for relative in IR_FILES + HSL_METADATA_FILES
            ),
        }
        results[target] = analyze_root(config["root"])
        searches[target] = bounded_corpus_search(config)

    if identities["iosarm64"]["common_files"] != identities[
        "iossimulatorarm64"
    ]["common_files"]:
        fail("Phase 3 metadata/IR inputs differ across targets")
    if semantic_summary(results["iosarm64"]) != semantic_summary(
        results["iossimulatorarm64"]
    ):
        fail("decoded Phase 3 semantics differ across targets")
    if searches["iosarm64"]["member_files"] != searches["iossimulatorarm64"][
        "member_files"
    ] or searches["iosarm64"]["results"] != searches["iossimulatorarm64"][
        "results"
    ]:
        fail("bounded application/registration search results differ across targets")

    result = results["iosarm64"]
    print("PHASE 3 HAVERSINE SATELLITE-LIBRARY METADATA — VERSION 03202f5")
    print("All findings are asserted against both canonical KLIBs.")
    print()
    print("INPUT AND CROSS-TARGET VALIDATION")
    print(f"- audited Phase 2 decoder: {P2_PATH} sha256={P2_SHA256}")
    print(
        f"- audited Phase 2 evidence: {P2_EVIDENCE} "
        f"sha256={P2_EVIDENCE_SHA256}"
    )
    for target, identity in identities.items():
        print(
            f"- {target}: archive={identity['archive']} "
            f"sha256={identity['sha256']} "
            f"manifest.native_targets={identity['native_target']} "
            f"manifest={identity['manifest'][0]} bytes/sha256={identity['manifest'][1]}"
        )
    print("- all 7 relevant IR files and all 8 HSL-reference KNMs byte-identical: True")
    print("- decoded Phase 3 semantic identity: True")
    print()
    print("HSL METADATA CORPUS AND DEPENDENCY LEAD")
    print(
        f"- manifest bytes [{result['manifest'][2]},{result['manifest'][3]}): "
        f"raw={DEPENDENCY_RAW} logical={DEPENDENCY_LOGICAL}"
    )
    print("- dependency version in manifest depends entry: not serialized")
    for relative, size, digest in result["metadata_identities"]:
        print(f"- {digest} {size:4d} {relative}")
    print()
    print("SOURCE AND REFERENCE COVERAGE")
    for index, start, end, path in result["source_records"]:
        print(f"- file_index={index} fileEntries.knf=[{start},{end}) path={path}")
    print(
        f"- HSL signature records={result['signature_total']} "
        f"unique={result['signature_unique']} per_source={result['signature_counts']}"
    )
    print(
        f"- HSL call records={result['hsl_call_total']} "
        f"unique={result['hsl_call_unique']}"
    )
    print(
        f"- recovered in-KLIB functions/accessors/constructors="
        f"{result['declared_count']}; HSL-prefixed declarations=0"
    )
    print(
        f"- complete census scope per target: source_chunks={result['census_bounds'][0]} "
        f"signature_records_scanned={result['census_bounds'][1]} "
        f"body_records_scanned={result['census_bounds'][2]}"
    )
    print()
    print("COMPLETE HSL SIGNATURE/CALL CENSUS RECONCILIATION")
    print(
        "- signature scope: every record in every one of the 29 indexed "
        "source tables in ir/signatures.knt; HSL selection is exact resolved "
        f"prefix {HSL_PREFIX!r}"
    )
    print(
        "- call scope: every decodable call/constructor expression in all 622 "
        "body records in ir/bodies.knb; local_call_expressions=0 is an explicit "
        "bounded zero-caller result, not a missing-library absence claim"
    )
    print(
        "- disposition rule: registration/application/state entries are included; "
        "collection-transfer, debug, update, logging, error-adapter, and generated "
        "object-contract entries retain a per-member justified exclusion"
    )
    print(f"- disposition_counts={result['hsl_census_dispositions']}")
    for member, disposition, reason, signatures, calls, overrides in result[
        "hsl_census"
    ]:
        caller_result = (
            str(len(calls)) if calls else "0 (explicit bounded zero-local-caller)"
        )
        print(
            f"- member={member} disposition={disposition} "
            f"local_call_expressions={caller_result} override_edges={len(overrides)} "
            f"reason={reason}"
        )
        for index, signature_id, start, end, debug, _ in signatures:
            print(
                f"  signature file_index={index} id={signature_id} "
                f"signatures.knt=[{start},{end}) debug={debug!r}"
            )
        for index, body_id, start, end, _ in calls:
            print(
                f"  call file_index={index} body_id={body_id} "
                f"bodies.knb=[{start},{end})"
            )
        for external, index, local, declaration, body_id, start, end in overrides:
            print(
                f"  override file_index={index} local={local} "
                f"IrFunction={declaration} body_id={body_id} "
                f"override_field=[{start},{end}) -> {external}"
            )
    print()
    print("BOUNDED WHOLE-CORPUS BYTE SEARCH")
    print(
        "- scope per target: the complete raw canonical .klib byte stream; "
        "all 40 regular members among all 50 ZIP entries after decompression; "
        "and all 40 corresponding regular files under the audited extracted "
        "default/ root"
    )
    print(
        "- matching rule: case-insensitive ASCII byte-substring search; offsets "
        "are zero-based within the raw archive or within each uncompressed "
        "member/extracted file; overlaps are retained"
    )
    for target, search in searches.items():
        print(
            f"- {target}: raw_bytes={search['raw_bytes']} "
            f"zip_entries={search['entry_count']} regular_members={search['file_count']} "
            f"uncompressed_member_bytes={search['uncompressed_bytes']} "
            f"extracted_regular_files={len(search['member_files'])}; "
            f"every member byte-matches extracted counterpart=True"
        )
    print("- normalized term results byte-identical across targets: True")
    for category, term, raw_offsets, hits in searches["iosarm64"]["results"]:
        occurrence_count = sum(len(offsets) for _, offsets in hits)
        print(
            f"- category={category!r} term={term!r} "
            f"raw_archive_offsets={raw_offsets} "
            f"member/extracted_occurrences={occurrence_count} files={len(hits)}"
        )
        for relative, offsets in hits:
            print(
                f"  member=default/{relative} extracted={relative} "
                f"offsets={offsets}"
            )
    print(
        "- horizon: zero hits apply only to the exact bytes and terms above; "
        "they do not prove absence from HSL/PPCommon implementations that are "
        "not present in these KLIBs"
    )
    print()
    print("DECODED LINKDATA DECLARATIONS")
    transfer = result["transfer_meta"]
    print(
        f"- {transfer['file']} class={transfer['class']} "
        f"class_bytes=[{transfer['span'][0]},{transfer['span'][1]})"
    )
    for _, type_name, start, end in transfer["supertypes"]:
        print(f"  supertype={type_name} type_bytes=[{start},{end})")
    for name in (
        "collectionTransferDidFailWith",
        "collectionTransferDidFinishWith",
        "firstCollectionToTransferIn",
        "willTransferCollectionsIn",
    ):
        function = transfer["functions"][name]
        print(
            f"  function_bytes=[{function['span'][0]},{function['span'][1]}): "
            f"{format_metadata_function(name, function)}"
        )
        for param in function["parameters"]:
            print(
                f"    parameter={param[0]} parameter_bytes=[{param[5]},{param[6]}) "
                f"type_id={param[1]} type={param[2]} "
                f"type_bytes=[{param[3]},{param[4]})"
            )
    permission = result["permission_meta"]
    for name in (
        "shouldHandleAdvertisement",
        "shouldHandleSatellite",
        "shouldTransferCollectionsOn",
    ):
        permission_function = permission["functions"][name]
        print(
            f"- {permission['file']} function_bytes="
            f"[{permission_function['span'][0]},{permission_function['span'][1]}): "
            f"{format_metadata_function(name, permission_function)}"
        )
    manager = result["manager_meta"]
    for name in (
        "programSatelliteWithApplicationData",
        "programSatelliteWithUserID",
    ):
        function = manager["functions"][name]
        print(
            f"- {manager['file']} function_bytes="
            f"[{function['span'][0]},{function['span'][1]}): "
            f"{format_metadata_function(name, function)}"
        )
        for param in function["parameters"]:
            print(
                f"    parameter={param[0]} parameter_bytes=[{param[5]},{param[6]}) "
                f"type_id={param[1]} type={param[2]} "
                f"type_bytes=[{param[3]},{param[4]})"
            )
    for name in (
        "pairedSatelliteIdProvider",
        "pendingProgramming",
        "permissionsDelegate",
        "environment",
        "wrap",
        "satelliteProgrammingUpdates",
    ):
        prop = manager["properties"][name]
        print(
            f"- {manager['file']} property_bytes=[{prop['span'][0]},{prop['span'][1]}): "
            f"{name}: {prop['type'][1]} type_bytes=[{prop['type'][2]},{prop['type'][3]})"
        )
    pending = result["pending_meta"]
    print(
        f"- {pending['file']} class={pending['class']} "
        f"class_bytes=[{pending['span'][0]},{pending['span'][1]})"
    )
    for name in ("satelliteId", "applicationData", "continuation"):
        prop = pending["properties"][name]
        print(
            f"  property_bytes=[{prop['span'][0]},{prop['span'][1]}): "
            f"{name}: {prop['type'][1]} type_bytes=[{prop['type'][2]},{prop['type'][3]})"
        )
    satellite = result["satellite_meta"]
    print(
        f"- {satellite['file']} class={satellite['class']} "
        f"class_bytes=[{satellite['span'][0]},{satellite['span'][1]})"
    )
    for name in ("wrap", "scope", "id", "name", "state", "lastAdvertisement"):
        prop = satellite["properties"][name]
        print(
            f"  property_bytes=[{prop['span'][0]},{prop['span'][1]}): "
            f"{name}: {prop['type'][1]} "
            f"type_bytes=[{prop['type'][2]},{prop['type'][3]})"
        )
    state = result["state_meta"]
    print(
        f"- {state['file']} class={state['class']} "
        f"class_bytes=[{state['span'][0]},{state['span'][1]})"
    )
    for name in (
        "wrap",
        "_nearby",
        "isInCollectionState",
        "isNearby",
        "isInFailsafeMode",
        "firmwareVersion",
        "truncatedCollectionCount",
        "serialNumber",
        "applicationDataUserId",
    ):
        prop = state["properties"][name]
        print(
            f"  property_bytes=[{prop['span'][0]},{prop['span'][1]}): "
            f"{name}: {prop['type'][1]} "
            f"type_bytes=[{prop['type'][2]},{prop['type'][3]})"
        )
    print()
    print("RAW METADATA STRING EVIDENCE")
    for number, string_id, start, end, value in result["raw_strings"]:
        print(
            f"- {number:02d}_haversine.knm string_id={string_id} "
            f"bytes=[{start},{end}) {value}"
        )
    print()
    print("APPLICATION/REGISTRATION HSL MEMBER COVERAGE")
    print(
        "- membership rule: every HSL signature directly used by the decoded "
        "application-data, pending-discovery, advertisement-permission, and "
        "scan/state-listener paths; all HSL state members consumed by the "
        "KMPHaversineSatelliteState wrapper are retained, as are incidental "
        "advertisement name/date/RSSI reads executed by wrapper construction"
    )
    for index, signature_id, start, end, debug, signature in result[
        "related_hsl_signatures"
    ]:
        print(
            f"- signature file_index={index} id={signature_id} "
            f"signatures.knt=[{start},{end}) member={signature} debug={debug!r}"
        )
    for index, body_id, start, end, signature in result["related_hsl_calls"]:
        print(
            f"- call file_index={index} body_id={body_id} "
            f"bodies.knb=[{start},{end}) member={signature}"
        )
    listener = result["listener_record"]
    listener_class = listener[0]
    print(
        f"- embedded listener class signature={listener_class[2]} "
        f"IrClass=[{listener_class[3]},{listener_class[4]})"
    )
    print(
        f"- embedded listener method name={listener[3]} signature_id={listener[2]} "
        f"IrFunction={listener[1]} body_id={listener[4]} "
        f"bodies.knb=[{listener[7]},{listener[8]}) params={listener[5]}"
    )
    for signature_id, kind, external, start, end in listener[6]:
        print(
            f"  override_field=[{start},{end}) -> {external} "
            f"[sig={signature_id},kind={kind}]"
        )
    for label, index, body_id, body_start, body_end, call_start, call_end, signature in result[
        "advertisement_member_calls"
    ]:
        print(
            f"- advertisement adapter={label} file_index={index} body_id={body_id} "
            f"body=[{body_start},{body_end}) call=[{call_start},{call_end}) "
            f"member={signature}"
        )
    failsafe = result["fingerprint_failsafe_record"]
    print(
        f"- local failsafe-fingerprint wrapper file_index={failsafe[0]} "
        f"signature_id={failsafe[1]} signatures.knt=[{failsafe[2]},{failsafe[3]}) "
        f"signature={failsafe[4]} IrFunction={failsafe[5]} body_id={failsafe[6]} "
        f"body=[{failsafe[7]},{failsafe[8]}) external_call="
        f"[{failsafe[9]},{failsafe[10]}) {failsafe[11]}"
    )
    fingerprint = result["fingerprint_user_record"]
    print(
        f"- local user-fingerprint wrapper file_index={fingerprint[0]} "
        f"signature_id={fingerprint[1]} signatures.knt=[{fingerprint[2]},{fingerprint[3]}) "
        f"signature={fingerprint[4]} IrFunction={fingerprint[5]} body_id={fingerprint[6]} "
        f"body=[{fingerprint[7]},{fingerprint[8]}) external_call="
        f"[{fingerprint[9]},{fingerprint[10]}) {fingerprint[11]} "
        f"local_callers={fingerprint[12]}"
    )
    print()
    print("SATELLITE STATE DELIVERY AND WRAPPER CONSTRUCTION")
    delivery = result["state_delivery"]
    state_property = delivery["satellite_state_property"]
    print(
        f"- metadata_file={state_property[0]} "
        f"state_property_bytes=[{state_property[1][0]},{state_property[1][1]}) "
        f"type={state_property[2][1]} "
        f"type_bytes=[{state_property[2][2]},{state_property[2][3]})"
    )
    print(
        f"- IR state property signature_id={state_property[3]} "
        f"signatures.knt=[{state_property[4]},{state_property[5]}) "
        f"IrProperty={state_property[6]} backing_field={state_property[7]} "
        f"initializer_body_id={state_property[8]}"
    )
    print(
        f"- IR state getter signature_id={state_property[9]} "
        f"signatures.knt=[{state_property[10]},{state_property[11]}) "
        f"IrFunction={state_property[12]} body_id={state_property[13]}"
    )
    for parent_body, links in delivery["flow_links"]:
        print(
            f"- state-flow function-expression links file_index=22 "
            f"parent_body_id={parent_body}: {links}"
        )
    state_listener = delivery["listener"]
    state_listener_class = state_listener[0]
    print(
        f"- embedded state-listener class signature={state_listener_class[2]} "
        f"IrClass=[{state_listener_class[3]},{state_listener_class[4]})"
    )
    print(
        f"- embedded state-listener method name={state_listener[3]} "
        f"signature_id={state_listener[2]} IrFunction={state_listener[1]} "
        f"body_id={state_listener[4]} "
        f"bodies.knb=[{state_listener[7]},{state_listener[8]}) "
        f"params={state_listener[5]}"
    )
    for signature_id, kind, external, start, end in state_listener[6]:
        print(
            f"  override_field=[{start},{end}) -> {external} "
            f"[sig={signature_id},kind={kind}]"
        )
    constructor = delivery["wrapper_constructor"]
    print(
        f"- wrapper constructor signature_id={constructor[0]} "
        f"signatures.knt=[{constructor[1]},{constructor[2]}) "
        f"IrFunction={constructor[3]} body_id={constructor[4]} "
        f"params={constructor[5]} bodies.knb=[{constructor[6]},{constructor[7]})"
    )
    print(
        f"  wrap field IrProperty={constructor[8]} backing_field={constructor[9]} "
        f"initializer_body_id={constructor[10]} "
        f"body=[{constructor[11]},{constructor[12]})"
    )
    print(
        f"  nearby field IrProperty={constructor[13]} backing_field={constructor[14]} "
        f"initializer_body_id={constructor[15]} "
        f"body=[{constructor[16]},{constructor[17]})"
    )
    threshold = delivery["nearby_threshold"]
    print(
        f"- nearby threshold file_index={threshold[0]} string_id={threshold[1]} "
        f"strings.knt=[{threshold[2]},{threshold[3]}) value={threshold[4]!r}"
    )
    for label, index, body_id, start, end, signature in delivery["calls"]:
        print(
            f"- {label}: file_index={index} body_id={body_id} "
            f"bodies.knb=[{start},{end}) call={signature}"
        )
    print("- decoded state-construction expressions:")
    for expression in delivery["rendered"]:
        print(f"  - {expression}")
    print()
    print("LOCAL APPLICATION/STATE CALLER CENSUS AND NAMING")
    print(
        "- scope: all decodable calls in all 622 body records across all 29 "
        "source chunks; empty tuples are explicit bounded zero-local-caller results"
    )
    for signature, sites in result["local_application_calls"]:
        print(
            f"- local_symbol={signature} local_call_expressions={len(sites)} "
            f"sites={sites}"
        )
    for role, exact_name, count in result["naming_reconciliation"]:
        print(
            f"- naming role={role!r} exact_name={exact_name} "
            f"local_or_external_call_count={count}"
        )
    print(
        "- exact reconciliation: programSatelliteWithApplicationData is the "
        "local KMP helper; programWithApplicationData is the distinct external "
        "HaversineSatellite member invoked by that helper. No local declaration "
        "uses the shorter exact name."
    )
    print()
    print("IR OVERRIDE, TYPE, BODY, AND CALL ANCHORS")
    for local, signature_id, kind, external, start, end in result[
        "override_records"
    ]:
        print(
            f"- override_field=[{start},{end}) local={local} -> "
            f"{external} [sig={signature_id},kind={kind}]"
        )
    for (
        label,
        index,
        signature_id,
        signature_start,
        signature_end,
        signature,
        declaration_offset,
        body_id,
        body_start,
        body_end,
    ) in result["programming_declarations"]:
        print(
            f"- {label}: file_index={index} signature_id={signature_id} "
            f"signatures.knt=[{signature_start},{signature_end}) "
            f"signature={signature} IrFunction={declaration_offset} "
            f"body_id={body_id} bodies.knb=[{body_start},{body_end})"
        )
    application_property = result["application_property"]
    print(
        f"- applicationDataUserId metadata_file={application_property[1]} "
        f"property_bytes=[{application_property[2][0]},{application_property[2][1]}) "
        f"type={application_property[3][1]} "
        f"type_bytes=[{application_property[3][2]},{application_property[3][3]})"
    )
    print(
        f"  IR property signature_id={application_property[4]} "
        f"signatures.knt=[{application_property[5]},{application_property[6]}) "
        f"IrProperty={application_property[7]} backing_field={application_property[8]} "
        f"initializer_body_id={application_property[9]}"
    )
    print(
        f"  getter signature_id={application_property[10]} "
        f"signatures.knt=[{application_property[11]},{application_property[12]}) "
        f"IrFunction={application_property[13]} body_id={application_property[14]} "
        f"bodies.knb=[{application_property[15]},{application_property[16]})"
    )
    for index, role, type_id, type_name, start, end in result["selected_types"]:
        print(
            f"- file_index={index} parameter={role} type_id={type_id} "
            f"types.knt=[{start},{end}) type={type_name}"
        )
    for label, index, body_id, start, end in result["body_spans"]:
        print(
            f"- {label}: file_index={index} body_id={body_id} "
            f"bodies.knb=[{start},{end})"
        )
    for label, offset in result["call_offsets"]:
        print(f"- call byte={offset}: {label}")
    print()
    print("APPLICATION-DATA LOCAL CROSS-REFERENCES")
    for index, parent_body, links in result["application_links"]:
        print(
            f"- function-expression links file_index={index} "
            f"parent_body_id={parent_body}: {links}"
        )
    for label, index, body_id, start, end, signature in result[
        "application_call_records"
    ]:
        print(
            f"- {label}: file_index={index} body_id={body_id} "
            f"bodies.knb=[{start},{end}) call={signature}"
        )
    print()
    print("SELECTED DECODED EXPRESSIONS")
    for expression in result["rendered"]:
        print(f"- {expression}")
    print("- application-data expressions:")
    for expression in result["application_rendered"]:
        print(f"  - {expression}")
    print()
    print("CONSTANTS AND BOUNDED VOCABULARY")
    print(
        f"- IrConst count in the original transfer-only subset "
        f"(18:5, 19:5-10, 23:66/82, 24:5/10): "
        f"{result['boundary_body_constant_count']}"
    )
    for body_id, start, end, value in result["policy_constants"]:
        print(
            f"- common permission body_id={body_id} IrConst=[{start},{end}) "
            f"value={value}"
        )
    for category, count in result["zero_hits"]:
        print(f"- boundary vocabulary category={category!r} hits={count}")
    for source, index, item_id, offset, value in result["paired_hits"]:
        print(
            f"- pairing-adjacent identifier: source={source} index={index} "
            f"id={item_id} byte={offset} value={value}"
        )
    print()
    print("VERIFIED TRACE AND EXACT IMPLEMENTATION BOUNDARY")
    print("- HaversineEnvironment is initialized with IOSHaversineTransferDelegate, IOSHaversinePermissionsDelegate, IOSHaversineDebugDelegate, an update delegate, and two hardware-version UBytes; HaversineSatelliteManager is then initialized from that environment.")
    print("- The serialized override edge proves collectionTransferDidFinishWith is the HSL protocol callback. Its opaque NSData is passed through the serialized toByteString().toByteArray() call chain, its UShort index becomes Int, and the values enter the common collectionTransferDidFinish path audited in Phase 2.")
    print("- The HSL range struct exposes only rangeStart/rangeEnd UShort values here. Local code converts them to an IntRange for common first/will-transfer handling and converts the selected first index back to UShort.")
    print("- HSL asks shouldTransferCollectionsOn(satellite). The connected common policy invokes pairedSatelliteIdProvider(): String?, lowercases identifiers, and compares satellite.id to that identifier. This is transfer eligibility by identifier; no cryptographic operation is exposed.")
    print("- programSatelliteWithUserID takes caller-supplied satelliteId/userId strings. Its serialized worker calls PPRingUser_init(userId), time(NULL), PPRingApplicationData_init, serializedSize, and serialize; converts the resulting bytes to NSData; looks up wrap.discoveredSatellites[NSUUID(satelliteId)]; and reaches programSatelliteWithApplicationData either directly or through a pending discovery operation.")
    print("- Naming is exact and role-specific: local KMP helper programSatelliteWithApplicationData sends ProgrammingUserId.InProgress and calls external HSL member HaversineSatellite.programWithApplicationData. There is no local declaration named programWithApplicationData. The callback maps NSError? to Completed/Failed and resumes the continuation; the external HSL method has no in-KLIB declaration/body.")
    print("- A pending operation is an in-memory local tuple of NSUUID, NSData, and Continuation<Unit>. startScanning installs an embedded HSL listener; satelliteManagerDidDiscoverSatellite checks HSL satellite.id against that pending UUID, invokes the same NSData helper, then clears the pending property. The HSL permission adapter separately exposes the pending UUID string to shouldHandleAdvertisement, whose common policy compares it with the wrapped advertisement ID.")
    print("- KMPHaversineSatellite.state is a lazy StateFlow. It seeds from HaversineSatellite.state with KMPHaversineSatelliteState(state,true), installs an embedded HaversineSatelliteStateListenerProtocol with HaversineSatellite.addListener, and removes it through awaitClose/HaversineSatellite.removeListener. satelliteDidUpdateState wraps newState and emits it through ProducerScope.trySend.")
    print("- The update wrapper's nearby Boolean is computed locally from Clock.System.now minus HaversineSatellite.lastAdvertisement.date, compared against the exact serialized duration string '30s'. KMPHaversineSatelliteState stores the delivered HSL state and nearby flag, then exposes nearby locally and reads HSL inCollectionState, inFailSafeMode, platformVersions, truncatedCollectionCount, serialNumber, and applicationData through separate getters.")
    print("- KMPHaversineSatelliteState.applicationDataUserId is a lazy String? property. Its decode body reads HaversineSatelliteState.applicationData:NSData, passes bytes/length to PPRingApplicationData_deserialize, and on a zero result reads applicationData.user.uid and converts it to a Kotlin String.")
    print("- The local fingerprintMatchesUserId(Long,String) wrapper calls only PPCommon.PPRingApplicationData_fingerprintMatchesUserId and has zero local IR call sites. Its algorithm and semantics are not serialized; the advertisement policy calls the distinct fingerprintMatchesFailsafe wrapper.")
    print("- The complete HSL reconciliation enumerates all 115 unique signature members, all 137 signature records, all 67 local call expressions, override-only callbacks, 70 explicit zero-local-caller members, and a justified disposition for every entry. The application-data path exposes user-ID/timestamp initializer inputs but no local samples, sampleRate, audio, framing, key-generation, key-storage, or cryptographic operation.")
    print("- HSL references are signatures/calls only: none of 427 in-KLIB function declarations implements an HSL-prefixed member, and each target native directory is empty. The trace enters unavailable external-library territory at the incoming HSL protocol callback and at HSL constructors/member calls.")
    print()
    print("CERTAINTY CLASSIFICATION")
    print("- VERIFIED: the satellite-library boundary delivers an opaque NSData per finished collection plus UShort collection index and NSUUID satellite ID. The local callback body contains the toByteString/toByteArray conversion calls and no in-body parser, framing, crypto, codec, or resampling call; implementations of external helpers remain outside this KLIB.")
    print("- VERIFIED NEGATIVE WITH BOUNDED HORIZON: the earlier exact HSL-reference linkdata/IR/signature subset has the recorded zero audio/framing/BLE/crypto terms, and the new whole-corpus byte search reports every positive and zero result for its exact application/registration/secret/persistence terms. Neither bounded result is a whole-library or missing-dependency absence proof.")
    print("- VERIFIED: pairedSatelliteIdProvider is typed Function0<String?> and participates in case-normalized satellite-ID permission matching. An identifier is not evidence of a persistent shared secret.")
    print("- VERIFIED: the KLIB-visible programming path supplies caller userId plus time(NULL)-derived data to PPCommon and opaque NSData to HSL. It exposes no explicit generated/received key, secret parameter, key exchange, persistence API, or recording-decoder reference to this application data.")
    print("- VERIFIED: the KLIB-visible state delivery chain is listener-driven and wraps HSL state both initially and on updates. This establishes how HaversineSatelliteState.applicationData reaches the local lazy user-ID decoder; it does not reveal how HSL constructs or persists its state.")
    print("- NOT ESTABLISHED: applicationData is registration state, but its value/layout beyond the observed PPCommon calls, persistence/lifetime on the ring or host, confidentiality, cryptographic use, and relationship to recording decoding are not serialized here. Names such as fingerprint are not proof of cryptography.")
    print("- UNRESOLVED: device storage audio format, BLE packet aggregation/framing, codec behavior, and whether HSL transforms the opaque NSData before this callback.")
    print("- UNRESOLVED: BLE link encryption, application/storage encryption, and the persistent shared-secret hypothesis. The local path supplies no affirmative secret evidence, but absent HSL/PPCommon implementations prevent a conclusion about hidden generation, storage, lifetime, cryptographic use, or recording dependence.")
    print(f"- FUTURE AUTHORITATIVE-INPUT LEAD ONLY: {DEPENDENCY_LOGICAL}; the KLIB manifest supplies no dependency version or implementation payload, so the coordinate is not implementation evidence.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, RuntimeError, ValueError, IndexError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        sys.exit(1)
