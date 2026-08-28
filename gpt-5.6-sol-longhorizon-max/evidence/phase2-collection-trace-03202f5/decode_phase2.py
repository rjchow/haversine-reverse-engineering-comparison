#!/usr/bin/env python3
"""Reproducible Phase 2 KLIB trace for Haversine version 03202f5.

The script extends the audited Phase 1 wire decoder without downloading or
writing anything.  It validates the Phase 1 decoder identity, both canonical
KLIB identities/manifests, cross-target IR equality, and the exact serialized
call/data-flow chain from TransferComplete back to the PPCommon cinterop
boundary.
"""

from __future__ import annotations

import hashlib
import importlib.util
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator


sys.dont_write_bytecode = True

WORKSPACE = Path(__file__).resolve().parents[2]
VERSION = "03202f5"
P1_PATH = (
    WORKSPACE
    / "evidence"
    / "phase1-transfercomplete-03202f5"
    / "decode_phase1.py"
)
P1_SHA256 = "b01360b225460ab65d1011976981b19788e510ad084d72733aa265bf8af78198"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


if sha256(P1_PATH) != P1_SHA256:
    raise RuntimeError("audited Phase 1 decoder identity mismatch")

spec = importlib.util.spec_from_file_location("audited_phase1_decoder", P1_PATH)
if spec is None or spec.loader is None:
    raise RuntimeError("could not load audited Phase 1 decoder")
p1 = importlib.util.module_from_spec(spec)
sys.modules["audited_phase1_decoder"] = p1
spec.loader.exec_module(p1)


RELEVANT_FILES = (
    "ir/fileEntries.knf",
    "ir/strings.knt",
    "ir/debugInfo.knd",
    "ir/signatures.knt",
    "ir/irDeclarations.knd",
    "ir/bodies.knb",
)

FILE_INDEXES = {
    "delegate": 2,
    "multipart": 10,
    "audio": 26,
    "collection": 27,
}


@dataclass(frozen=True)
class Function:
    source_index: int
    role: str
    declaration_offset: int
    symbol: int
    signature_id: int
    signature: str
    name: str
    body_id: int | None
    debug: str | None
    parameters: tuple[tuple[str, str, int, int], ...]


@dataclass(frozen=True)
class Property:
    source_index: int
    declaration_offset: int
    signature_id: int
    signature: str
    field_offset: int | None
    field_signature_id: int | None
    field_signature: str | None
    initializer_body_id: int | None


@dataclass(frozen=True)
class Call:
    offset: int
    end_offset: int
    operation: int
    signature_id: int
    kind: str
    signature: str
    expression: object


def fail(message: str) -> "None":
    raise RuntimeError(message)


def resolver_for(ir_root: Path, file_index: int):
    _, strings = p1.table_records(ir_root, "strings.knt", file_index)
    _, debug = p1.table_records(ir_root, "debugInfo.knd", file_index)
    _, signatures = p1.table_records(ir_root, "signatures.knt", file_index)
    return p1.SignatureResolver(strings, debug, signatures), signatures


def function_from_wrapper(
    source_index: int,
    role: str,
    offset: int,
    wrapper,
    resolver,
    signatures,
) -> Function:
    function = wrapper.one(1, required=True).message()
    declaration_base = function.one(1, required=True).message()
    symbol = declaration_base.int(1, required=True)
    signature_id, _ = p1.symbol_parts(symbol)
    name_id, _ = p1.decode_name_type(function.int(2, required=True))
    parameters: list[tuple[str, str, int, int]] = []
    for parameter_role, field_number in (
        ("dispatch", 4),
        ("context", 9),
        ("extension", 5),
        ("regular", 6),
    ):
        for parameter_field in function.all(field_number):
            parameter = parameter_field.message()
            parameter_base = parameter.one(1, required=True).message()
            parameter_symbol = parameter_base.int(1, required=True)
            parameter_name, parameter_type = p1.decode_name_type(
                parameter.int(2, required=True)
            )
            parameters.append(
                (
                    parameter_role,
                    resolver.string(parameter_name),
                    parameter_symbol,
                    parameter_type,
                )
            )
    debug_index = (
        resolver.debug_index(signature_id)
        if 0 <= signature_id < len(signatures)
        else None
    )
    return Function(
        source_index=source_index,
        role=role,
        declaration_offset=offset,
        symbol=symbol,
        signature_id=signature_id,
        signature=resolver.resolve(signature_id),
        name=resolver.string(name_id),
        body_id=function.int(7),
        debug=resolver.debug_text(debug_index),
        parameters=tuple(parameters),
    )


def declaration_catalog(ir_root: Path, file_index: int):
    resolver, signatures = resolver_for(ir_root, file_index)
    declaration_outer = p1.blob_array((ir_root / "irDeclarations.knd").read_bytes())
    records = p1.indexed_records(declaration_outer[file_index])
    functions: list[Function] = []
    properties: list[Property] = []
    anonymous_initializers: list[tuple[int, int]] = []

    def visit(declaration) -> None:
        if (class_field := declaration.one(2)) is not None:
            for child in class_field.message().all(5):
                visit(child.message())
        if (function_field := declaration.one(6)) is not None:
            functions.append(
                function_from_wrapper(
                    file_index,
                    "function",
                    function_field.value_offset,
                    function_field.message(),
                    resolver,
                    signatures,
                )
            )
        if (constructor_field := declaration.one(3)) is not None:
            functions.append(
                function_from_wrapper(
                    file_index,
                    "constructor",
                    constructor_field.value_offset,
                    constructor_field.message(),
                    resolver,
                    signatures,
                )
            )
        if (property_field := declaration.one(7)) is not None:
            prop = property_field.message()
            prop_base = prop.one(1, required=True).message()
            prop_symbol = prop_base.int(1, required=True)
            prop_signature_id, _ = p1.symbol_parts(prop_symbol)
            field_offset = None
            field_signature_id = None
            field_signature = None
            initializer_body_id = None
            if (backing_field := prop.one(3)) is not None:
                field = backing_field.message()
                field_base = field.one(1, required=True).message()
                field_symbol = field_base.int(1, required=True)
                field_signature_id, _ = p1.symbol_parts(field_symbol)
                field_signature = resolver.resolve(field_signature_id)
                field_offset = backing_field.value_offset
                initializer_body_id = field.int(3)
            properties.append(
                Property(
                    source_index=file_index,
                    declaration_offset=property_field.value_offset,
                    signature_id=prop_signature_id,
                    signature=resolver.resolve(prop_signature_id),
                    field_offset=field_offset,
                    field_signature_id=field_signature_id,
                    field_signature=field_signature,
                    initializer_body_id=initializer_body_id,
                )
            )
            for accessor_role, field_number in (("getter", 4), ("setter", 5)):
                for accessor in prop.all(field_number):
                    functions.append(
                        function_from_wrapper(
                            file_index,
                            accessor_role,
                            accessor.value_offset,
                            accessor.message(),
                            resolver,
                            signatures,
                        )
                    )
        if (anonymous_field := declaration.one(1)) is not None:
            anonymous = anonymous_field.message()
            body_id = anonymous.int(2, required=True)
            anonymous_initializers.append((anonymous_field.value_offset, body_id))

    for record in records:
        visit(p1.parse_message(record.data, record.offset))
    return resolver, signatures, functions, properties, anonymous_initializers, records


def one_function(functions: list[Function], signature: str) -> Function:
    matches = [item for item in functions if item.signature == signature]
    if len(matches) != 1:
        fail(f"function {signature!r}: expected one declaration, found {len(matches)}")
    return matches[0]


def one_property(properties: list[Property], signature: str) -> Property:
    matches = [item for item in properties if item.signature == signature]
    if len(matches) != 1:
        fail(f"property {signature!r}: expected one declaration, found {len(matches)}")
    return matches[0]


def walk_statement(statement) -> Iterator:
    if (declaration_field := statement.one(2)) is not None:
        declaration = declaration_field.message()
        if (variable_field := declaration.one(9)) is not None:
            variable = variable_field.message()
            if (initializer := variable.one(3)) is not None:
                yield from walk_expression(initializer.message())
    if (expression_field := statement.one(3)) is not None:
        yield from walk_expression(expression_field.message())
    if (block_body := statement.one(4)) is not None:
        for child in block_body.message().all(1):
            yield from walk_statement(child.message())
    if (branch_field := statement.one(5)) is not None:
        branch = branch_field.message()
        for field_number in (1, 2):
            if (child := branch.one(field_number)) is not None:
                yield from walk_expression(child.message())
    if (catch_field := statement.one(6)) is not None:
        catch = catch_field.message()
        if (result := catch.one(2)) is not None:
            yield from walk_expression(result.message())


def walk_expression(expression) -> Iterator:
    yield expression
    operation = p1.operation_field(expression)
    number = operation.number
    message = operation.message()
    if number in (3, 11):
        member = message.one(2 if number == 3 else 3, required=True).message()
        for child in p1.member_arguments(member):
            if child is not None:
                yield from walk_expression(child)
    elif number == 32:
        member = message.one(3, required=True).message()
        for child in p1.member_arguments(member):
            if child is not None:
                yield from walk_expression(child)
    elif number in (1, 5):
        for child in message.all(1):
            yield from walk_statement(child.message())
    elif number in (9, 28):
        loop = message.one(1, required=True).message()
        for field_number in (2, 4):
            if (child := loop.one(field_number)) is not None:
                yield from walk_expression(child.message())
    elif number == 12:
        yield from walk_expression(message.one(1, required=True).message())
    elif number == 14:
        common = message.one(1, required=True).message()
        if (receiver := common.one(3)) is not None:
            yield from walk_expression(receiver.message())
    elif number == 19:
        yield from walk_expression(message.one(2, required=True).message())
    elif number == 20:
        common = message.one(1, required=True).message()
        if (receiver := common.one(3)) is not None:
            yield from walk_expression(receiver.message())
        yield from walk_expression(message.one(2, required=True).message())
    elif number == 21:
        yield from walk_expression(message.one(2, required=True).message())
    elif number == 22:
        for child in message.all(1):
            yield from walk_expression(child.message())
    elif number == 23:
        yield from walk_expression(message.one(1, required=True).message())
    elif number == 24:
        yield from walk_expression(message.one(1, required=True).message())
        for catch in message.all(2):
            yield from walk_statement(catch.message())
        if (finally_field := message.one(3)) is not None:
            yield from walk_expression(finally_field.message())
    elif number == 25:
        yield from walk_expression(message.one(3, required=True).message())
    elif number == 26:
        for element_field in message.all(2):
            if (child := element_field.message().one(1)) is not None:
                yield from walk_expression(child.message())
    elif number == 27:
        for branch in message.all(1):
            yield from walk_statement(branch.message())
    elif number == 29:
        yield from walk_expression(message.one(2, required=True).message())
    elif number == 30:
        yield from walk_expression(message.one(2, required=True).message())
        for argument in message.all(3):
            yield from walk_expression(argument.message())


def body(ir_root: Path, file_index: int, body_id: int):
    _, bodies = p1.table_records(ir_root, "bodies.knb", file_index)
    blob = bodies[body_id]
    return blob, p1.parse_message(blob.data, blob.offset)


def expressions_for(root) -> list:
    return list(walk_statement(root)) if root.one(4) is not None else list(walk_expression(root))


def calls(root, resolver) -> list[Call]:
    result: list[Call] = []
    for expression in expressions_for(root):
        operation = p1.operation_field(expression)
        if operation.number not in (3, 11, 32):
            continue
        message = operation.message()
        signature_id, kind = p1.symbol_parts(message.int(1, required=True))
        result.append(
            Call(
                expression.offset,
                expression.end_offset,
                operation.number,
                signature_id,
                kind,
                resolver.resolve(signature_id),
                expression,
            )
        )
    return result


def call_matches(call_list: list[Call], signature: str) -> list[Call]:
    return [item for item in call_list if item.signature == signature]


def one_call(call_list: list[Call], signature: str, expected_offset: int) -> Call:
    matches = call_matches(call_list, signature)
    offsets = [item.offset for item in matches]
    if expected_offset not in offsets:
        fail(f"call {signature!r}: expected offset {expected_offset}, found {offsets}")
    return next(item for item in matches if item.offset == expected_offset)


def call_arguments(call: Call):
    operation = p1.operation_field(call.expression)
    message = operation.message()
    member_number = 2 if operation.number == 3 else 3
    return p1.member_arguments(message.one(member_number, required=True).message())


def render(expression, resolver, local_names: dict[int, str]) -> str:
    operation = p1.operation_field(expression)
    if operation.number == 11:
        message = operation.message()
        signature_id, kind = p1.symbol_parts(message.int(1, required=True))
        arguments = p1.member_arguments(message.one(3, required=True).message())
        rendered = [
            "<omitted>" if argument is None else render(argument, resolver, local_names)
            for argument in arguments
        ]
        return (
            f"ref {resolver.resolve(signature_id)}[sig={signature_id},kind={kind}]("
            + ", ".join(rendered)
            + ")"
        )
    return p1.render_expression(expression, resolver, local_names)


def function_expression_links(root, resolver, signatures) -> list[Function]:
    result: list[Function] = []
    for expression in expressions_for(root):
        operation = p1.operation_field(expression)
        if operation.number != 33:
            continue
        wrapper = operation.message().one(1, required=True).message()
        result.append(
            function_from_wrapper(
                -1,
                "lambda",
                wrapper.offset,
                wrapper,
                resolver,
                signatures,
            )
        )
    return result


def class_span(ir_root: Path, file_index: int) -> tuple[int, int]:
    declaration_outer = p1.blob_array((ir_root / "irDeclarations.knd").read_bytes())
    records = p1.indexed_records(declaration_outer[file_index])
    if len(records) != 1:
        fail(f"source index {file_index}: expected one declaration record")
    declaration = p1.parse_message(records[0].data, records[0].offset)
    class_field = declaration.one(2, required=True)
    return class_field.value_offset, class_field.end_offset


def analyze_root(root: Path) -> dict:
    ir_root = root / "ir"
    paths, path_records = p1.source_paths(ir_root)
    expected_suffixes = {
        2: "/commonMain/kotlin/coredevices/haversine/HaversineTransferDelegate.kt",
        10: "/commonMain/kotlin/coredevices/haversine/MultipartCollection.kt",
        26: "/iosMain/kotlin/coredevices/haversine/ppcommon/PPAudioTimeline.ios.kt",
        27: "/iosMain/kotlin/coredevices/haversine/ppcommon/PPCollection.ios.kt",
    }
    for file_index, suffix in expected_suffixes.items():
        if not paths[file_index].endswith(suffix):
            fail(f"source index {file_index} mismatch: {paths[file_index]}")

    catalogs = {
        index: declaration_catalog(ir_root, index)
        for index in FILE_INDEXES.values()
    }
    delegate_resolver, delegate_signatures, delegate_functions, _, _, _ = catalogs[2]
    multipart_resolver, multipart_signatures, multipart_functions, multipart_properties, multipart_anons, _ = catalogs[10]
    audio_resolver, audio_signatures, audio_functions, audio_properties, audio_anons, _ = catalogs[26]
    collection_resolver, collection_signatures, collection_functions, collection_properties, collection_anons, _ = catalogs[27]

    emit = one_function(
        delegate_functions,
        "coredevices.haversine.HaversineTransferDelegate.emitCompleteTransfer",
    )
    multi = one_function(
        delegate_functions,
        "coredevices.haversine.HaversineTransferDelegate.processMultiPartAudio",
    )
    single = one_function(
        delegate_functions,
        "coredevices.haversine.HaversineTransferDelegate.processSinglePartAudio",
    )
    finish = one_function(
        delegate_functions,
        "coredevices.haversine.HaversineTransferDelegate.handleDidFinish",
    )
    if (emit.body_id, multi.body_id, single.body_id, finish.body_id) != (93, 88, 89, 85):
        fail("delegate body linkage changed")

    add_part = one_function(
        multipart_functions, "coredevices.haversine.MultipartCollection.addPart"
    )
    flush = one_function(
        multipart_functions, "coredevices.haversine.MultipartCollection.flushBuffer"
    )
    sample_rate_getter = one_function(
        multipart_functions,
        "coredevices.haversine.MultipartCollection.sampleRate::<get-sampleRate>",
    )
    if (add_part.body_id, flush.body_id, sample_rate_getter.body_id) != (25, 27, 16):
        fail("MultipartCollection body linkage changed")
    sample_rate_blob, sample_rate_root = body(ir_root, 10, 16)
    sample_rate_calls = calls(sample_rate_root, multipart_resolver)
    one_call(
        sample_rate_calls,
        "coredevices.haversine.MultipartCollection._sampleRate::<get-_sampleRate>",
        56982,
    )
    one_call(sample_rate_calls, "kotlin.IllegalStateException.<init>", 57106)
    multipart_buffer = one_property(
        multipart_properties, "coredevices.haversine.MultipartCollection.buffer"
    )
    multipart_indices = one_property(
        multipart_properties, "coredevices.haversine.MultipartCollection._indices"
    )
    if (
        multipart_buffer.initializer_body_id,
        multipart_indices.initializer_body_id,
    ) != (3, 9):
        fail("MultipartCollection buffer/index initializer linkage changed")

    audio_sample_rate = one_property(
        audio_properties,
        "coredevices.haversine.ppcommon.PPAudioTimeline.sampleRateHz",
    )
    audio_sample_count = one_property(
        audio_properties,
        "coredevices.haversine.ppcommon.PPAudioTimeline.sampleCount",
    )
    audio_samples = one_property(
        audio_properties,
        "coredevices.haversine.ppcommon.PPAudioTimeline.samples",
    )
    if (
        audio_sample_rate.initializer_body_id,
        audio_sample_count.initializer_body_id,
        audio_samples.initializer_body_id,
    ) != (1, 3, 11):
        fail("PPAudioTimeline backing-field linkage changed")
    if audio_anons != [(40074, 14)]:
        fail(f"unexpected PPAudioTimeline anonymous initializer: {audio_anons}")

    collection_audio = one_property(
        collection_properties,
        "coredevices.haversine.ppcommon.PPCollection.audioTimeline",
    )
    collection_ctor = one_function(
        collection_functions, "coredevices.haversine.ppcommon.PPCollection.<init>"
    )
    if collection_ctor.body_id != 0 or collection_anons != [(40598, 13)]:
        fail("PPCollection initializer linkage changed")

    # Delegate/caller layer.
    finish_blob, finish_root = body(ir_root, 2, 85)
    finish_calls = calls(finish_root, delegate_resolver)
    one_call(
        finish_calls,
        "coredevices.haversine.ppcommon.PPCollection.<init>",
        16462,
    )
    one_call(
        finish_calls,
        "coredevices.haversine.HaversineTransferDelegate.processMultiPartAudio",
        20499,
    )
    one_call(
        finish_calls,
        "coredevices.haversine.HaversineTransferDelegate.processSinglePartAudio",
        20624,
    )

    emit_blob, emit_root = body(ir_root, 2, 93)
    emit_calls = calls(emit_root, delegate_resolver)
    one_call(
        emit_calls,
        "coredevices.haversine.MultipartCollection.flushBuffer",
        23554,
    )
    one_call(emit_calls, "kotlin.UInt.toLong", 24249)
    one_call(
        emit_calls,
        "coredevices.haversine.MultipartCollection.sampleRate::<get-sampleRate>",
        24263,
    )

    multi_blob, multi_root = body(ir_root, 2, 88)
    multi_calls = calls(multi_root, delegate_resolver)
    one_call(
        multi_calls,
        "coredevices.haversine.ppcommon.PPCollection.audioTimeline::<get-audioTimeline>",
        21038,
    )
    one_call(
        multi_calls,
        "coredevices.haversine.HaversineTransferDelegate.currentCollection::<get-currentCollection>",
        21160,
    )
    for constructor_offset in (21311, 21988):
        one_call(
            multi_calls,
            "coredevices.haversine.MultipartCollection.<init>",
            constructor_offset,
        )
    one_call(
        multi_calls,
        "coredevices.haversine.ppcommon.PPAudioTimeline.collectionStartIndex::<get-collectionStartIndex>",
        21655,
    )
    one_call(
        multi_calls,
        "coredevices.haversine.MultipartCollection.addPart",
        22179,
    )
    multi_emit_offsets = [
        item.offset
        for item in call_matches(
            multi_calls,
            "coredevices.haversine.HaversineTransferDelegate.emitCompleteTransfer",
        )
    ]
    if multi_emit_offsets != [21889, 22456]:
        fail(f"unexpected multipart emit offsets: {multi_emit_offsets}")

    single_blob, single_root = body(ir_root, 2, 89)
    single_calls = calls(single_root, delegate_resolver)
    one_call(
        single_calls,
        "coredevices.haversine.MultipartCollection.addPart",
        22831,
    )
    one_call(
        single_calls,
        "coredevices.haversine.HaversineTransferDelegate.emitCompleteTransfer",
        23029,
    )

    # Multipart aggregation layer.
    buffer_blob, buffer_root = body(ir_root, 10, 3)
    buffer_calls = calls(buffer_root, multipart_resolver)
    one_call(buffer_calls, "kotlinx.io.Buffer.<init>", 56325)
    indices_blob, indices_root = body(ir_root, 10, 9)
    indices_calls = calls(indices_root, multipart_resolver)
    one_call(indices_calls, "kotlin.collections.mutableSetOf", 56606)

    add_blob, add_root = body(ir_root, 10, 25)
    add_calls = calls(add_root, multipart_resolver)
    one_call(add_calls, "kotlin.collections.MutableSet.add", 58576)
    set_rate = one_call(
        add_calls,
        "coredevices.haversine.MultipartCollection._sampleRate::<set-_sampleRate>",
        58817,
    )
    one_call(
        add_calls,
        "coredevices.haversine.ppcommon.PPAudioTimeline.sampleRateHz::<get-sampleRateHz>",
        58851,
    )
    one_call(add_calls, "kotlin.Boolean.not", 58914)
    one_call(add_calls, "kotlin.internal.ir.EQEQ", 58928)
    one_call(add_calls, "kotlin.IllegalArgumentException.<init>", 59065)
    for_each = one_call(add_calls, "kotlin.collections.forEach", 59881)
    function_ref = one_call(add_calls, "kotlinx.io.writeShortLe", 59938)
    if function_ref.operation != 11:
        fail("writeShortLe relationship is not a function reference")
    ref_args = call_arguments(function_ref)
    if len(ref_args) != 2 or ref_args[0] is None or ref_args[1] is not None:
        fail("writeShortLe reference does not have one bound receiver")
    bound_receiver_calls = calls(ref_args[0], multipart_resolver)
    one_call(
        bound_receiver_calls,
        "coredevices.haversine.MultipartCollection.buffer::<get-buffer>",
        59952,
    )
    for_each_args = call_arguments(for_each)
    if len(for_each_args) != 2 or for_each_args[0] is None or for_each_args[1] is None:
        fail("ShortArray.forEach arguments are incomplete")
    sample_source_calls = calls(for_each_args[0], multipart_resolver)
    one_call(
        sample_source_calls,
        "coredevices.haversine.ppcommon.PPAudioTimeline.samples::<get-samples>",
        59895,
    )

    flush_blob, flush_root = body(ir_root, 10, 27)
    flush_calls = calls(flush_root, multipart_resolver)
    one_call(flush_calls, "kotlin.Long.rem", 60113)
    one_call(flush_calls, "kotlin.ShortArray.<init>", 60327)
    one_call(flush_calls, "kotlin.Int.div", 60347)
    one_call(flush_calls, "kotlin.ShortArray.set", 60765)
    one_call(flush_calls, "kotlinx.io.readShortLe", 60819)

    # PPResultAudioTimeline_t -> owned Kotlin ShortArray/UInt layer.
    rate_blob, rate_root = body(ir_root, 26, 1)
    rate_calls = calls(rate_root, audio_resolver)
    one_call(
        rate_calls,
        "PPCommon.PPResultAudioTimeline_t.sampleRateHz::<get-sampleRateHz>",
        135960,
    )
    count_blob, count_root = body(ir_root, 26, 3)
    count_calls = calls(count_root, audio_resolver)
    one_call(
        count_calls,
        "PPCommon.PPResultAudioTimeline_t.sampleCount::<get-sampleCount>",
        136056,
    )
    samples_blob, samples_root = body(ir_root, 26, 11)
    samples_calls = calls(samples_root, audio_resolver)
    one_call(samples_calls, "kotlin.ShortArray.<init>", 136440)
    one_call(
        samples_calls,
        "PPCommon.PPResultAudioTimeline_t.sampleCount::<get-sampleCount>",
        136469,
    )

    audio_init_blob, audio_init_root = body(ir_root, 26, 14)
    audio_init_calls = calls(audio_init_root, audio_resolver)
    one_call(audio_init_calls, "kotlin.Boolean.not", 136881)
    one_call(audio_init_calls, "kotlin.internal.ir.EQEQ", 136894)
    one_call(
        audio_init_calls,
        "PPCommon.PPResultAudioTimeline_t.sampleCount::<get-sampleCount>",
        136907,
    )
    one_call(audio_init_calls, "kotlinx.cinterop.usePinned", 137004)
    audio_lambdas = function_expression_links(
        audio_init_root, audio_resolver, audio_signatures
    )
    if [(item.declaration_offset, item.body_id) for item in audio_lambdas] != [
        (137069, 13)
    ]:
        fail(f"unexpected audio-copy lambda linkage: {audio_lambdas}")
    copy_blob, copy_root = body(ir_root, 26, 13)
    copy_calls = calls(copy_root, audio_resolver)
    memcpy_call = one_call(copy_calls, "platform.posix.memcpy", 136607)
    one_call(copy_calls, "kotlinx.cinterop.addressOf", 136623)
    one_call(
        copy_calls,
        "PPCommon.PPResultAudioTimeline_t.samples::<get-samples>",
        136676,
    )
    one_call(copy_calls, "kotlin.ULong.times", 136716)
    one_call(copy_calls, "kotlin.ShortArray.size::<get-size>", 136744)

    # ByteArray -> PPCommon collection/timeline boundary.
    collection_init_blob, collection_init_root = body(ir_root, 27, 13)
    collection_init_calls = calls(collection_init_root, collection_resolver)
    one_call(collection_init_calls, "kotlinx.cinterop.usePinned", 140145)
    create_timeline = one_call(
        collection_init_calls,
        "PPCommon.PPCollectionSimple_createAudioTimeline",
        141211,
    )
    one_call(collection_init_calls, "PPCommon.PPCollection_free", 141662)
    collection_lambdas = function_expression_links(
        collection_init_root, collection_resolver, collection_signatures
    )
    lambda_links = [
        (item.declaration_offset, item.signature_id, item.body_id)
        for item in collection_lambdas
    ]
    expected_lambda_links = [
        (140187, 42, 8),
        (140743, 80, 9),
        (140933, 92, 10),
        (141133, 102, 11),
        (141334, 108, 12),
    ]
    if lambda_links != expected_lambda_links:
        fail(f"unexpected PPCollection lambda linkage: {lambda_links}")

    collection_expression_map = {
        expression.offset: expression
        for expression in expressions_for(collection_init_root)
    }
    audio_field_assignment = collection_expression_map.get(141587)
    if audio_field_assignment is None:
        fail("PPCollection.audioTimeline backing-field assignment is missing")
    assignment_operation = p1.operation_field(audio_field_assignment)
    if assignment_operation.number != 20:
        fail("PPCollection.audioTimeline anchor is not IrSetField")
    assignment_message = assignment_operation.message()
    assignment_common = assignment_message.one(1, required=True).message()
    assignment_signature_id, assignment_kind = p1.symbol_parts(
        assignment_common.int(1, required=True)
    )
    assignment_value = assignment_message.one(2, required=True).message()
    assignment_value_operation = p1.operation_field(assignment_value)
    if (
        assignment_kind != "FIELD_SYMBOL"
        or assignment_signature_id != collection_audio.field_signature_id
        or assignment_value_operation.number != 16
        or assignment_value_operation.message().int(1, required=True) != 27400
    ):
        fail("PPCollection.audioTimeline backing-field data flow changed")

    pinned_blob, pinned_root = body(ir_root, 27, 8)
    pinned_calls = calls(pinned_root, collection_resolver)
    one_call(pinned_calls, "kotlinx.cinterop.memScoped", 137944)
    pinned_lambdas = function_expression_links(
        pinned_root, collection_resolver, collection_signatures
    )
    if [(item.declaration_offset, item.signature_id, item.body_id) for item in pinned_lambdas] != [
        (137967, 47, 7)
    ]:
        fail(f"unexpected data-pinning/memScoped linkage: {pinned_lambdas}")

    parse_blob, parse_root = body(ir_root, 27, 7)
    parse_calls = calls(parse_root, collection_resolver)
    create_collection = one_call(
        parse_calls, "PPCommon.PPCollection_createFromBinaryData", 137694
    )
    one_call(parse_calls, "kotlinx.cinterop.addressOf", 137710)
    one_call(parse_calls, "kotlin.ByteArray.size::<get-size>", 137776)

    timeline_result_blob, timeline_result_root = body(ir_root, 27, 12)
    timeline_result_calls = calls(timeline_result_root, collection_resolver)
    one_call(
        timeline_result_calls,
        "coredevices.haversine.ppcommon.PPAudioTimeline.<init>",
        139722,
    )
    one_call(
        timeline_result_calls,
        "PPCommon.PPCollection_freeAudioTimeline",
        139972,
    )

    external_signatures = {
        "PPCommon.PPCollection_createFromBinaryData",
        "PPCommon.PPCollectionSimple_createAudioTimeline",
        "PPCommon.PPCollection_freeAudioTimeline",
        "PPCommon.PPCollection_free",
    }
    all_declared_signatures: set[str] = set()
    declared_function_count = 0
    for source_index in range(len(paths)):
        source_functions = declaration_catalog(ir_root, source_index)[2]
        declared_function_count += len(source_functions)
        all_declared_signatures.update(item.signature for item in source_functions)
    if declared_function_count != 427:
        fail(f"unexpected in-KLIB declaration count: {declared_function_count}")
    if all_declared_signatures & external_signatures:
        fail("PPCommon boundary unexpectedly has an in-KLIB function declaration")

    manifests = (root / "manifest").read_text(encoding="utf-8")
    if "io.github.coredevices.haversine\\:haversine-cinterop-PPCommon" not in manifests:
        fail("PPCommon cinterop dependency missing from manifest")

    # Render only selected, already-asserted expressions for durable evidence.
    delegate_names = {
        90123: "this",
        90372: "satellite",
        90628: "collection",
        90888: "timeline",
        91400: "multipart",
        95243: "this",
        95492: "satellite",
        95748: "collection",
        96008: "timeline",
        96264: "multipart",
    }
    multipart_names = {
        21259: "this",
        21508: "index",
        21764: "sequence",
        22020: "timestamp",
        22276: "timeline",
        32779: "this",
        34312: "samples",
        35336: "iterator",
        36872: "i",
    }
    audio_names = {516: "wrap", 14091: "this", 15108: "pinnedSamples"}
    collection_names = {
        1028: "data",
        8713: "this",
        11012: "dataPinned",
        12299: "memScope",
        12552: "errorPtr",
        16648: "nativeCollection",
        27915: "result",
    }

    return {
        "paths": tuple(
            (i, paths[i], path_records[i].offset, path_records[i].end)
            for i in FILE_INDEXES.values()
        ),
        "class_spans": tuple(
            (i, *class_span(ir_root, i)) for i in (10, 26, 27)
        ),
        "declarations": (
            (finish.signature, finish.declaration_offset, finish.body_id),
            (multi.signature, multi.declaration_offset, multi.body_id),
            (single.signature, single.declaration_offset, single.body_id),
            (emit.signature, emit.declaration_offset, emit.body_id),
            (add_part.signature, add_part.declaration_offset, add_part.body_id),
            (flush.signature, flush.declaration_offset, flush.body_id),
            (
                sample_rate_getter.signature,
                sample_rate_getter.declaration_offset,
                sample_rate_getter.body_id,
            ),
            (
                multipart_buffer.signature,
                multipart_buffer.field_offset,
                multipart_buffer.initializer_body_id,
            ),
            (
                multipart_indices.signature,
                multipart_indices.field_offset,
                multipart_indices.initializer_body_id,
            ),
            (
                audio_sample_rate.signature,
                audio_sample_rate.field_offset,
                audio_sample_rate.initializer_body_id,
            ),
            (
                audio_sample_count.signature,
                audio_sample_count.field_offset,
                audio_sample_count.initializer_body_id,
            ),
            (
                audio_samples.signature,
                audio_samples.field_offset,
                audio_samples.initializer_body_id,
            ),
            (
                collection_audio.signature,
                collection_audio.field_offset,
                collection_audio.initializer_body_id,
            ),
        ),
        "bodies": (
            ("handleDidFinish", 85, finish_blob.offset, finish_blob.end),
            ("processMultiPartAudio", 88, multi_blob.offset, multi_blob.end),
            ("processSinglePartAudio", 89, single_blob.offset, single_blob.end),
            ("emitCompleteTransfer", 93, emit_blob.offset, emit_blob.end),
            ("MultipartCollection.buffer field initializer", 3, buffer_blob.offset, buffer_blob.end),
            ("MultipartCollection._indices field initializer", 9, indices_blob.offset, indices_blob.end),
            ("MultipartCollection.sampleRate getter", 16, sample_rate_blob.offset, sample_rate_blob.end),
            ("addPart", 25, add_blob.offset, add_blob.end),
            ("flushBuffer", 27, flush_blob.offset, flush_blob.end),
            ("sampleRateHz field initializer", 1, rate_blob.offset, rate_blob.end),
            ("sampleCount field initializer", 3, count_blob.offset, count_blob.end),
            ("samples field initializer", 11, samples_blob.offset, samples_blob.end),
            ("PPAudioTimeline copy lambda", 13, copy_blob.offset, copy_blob.end),
            ("PPAudioTimeline anonymous initializer", 14, audio_init_blob.offset, audio_init_blob.end),
            ("PPCollection parse lambda", 7, parse_blob.offset, parse_blob.end),
            ("PPCollection pinned-data lambda", 8, pinned_blob.offset, pinned_blob.end),
            ("PPCollection audio result lambda", 12, timeline_result_blob.offset, timeline_result_blob.end),
            ("PPCollection anonymous initializer", 13, collection_init_blob.offset, collection_init_blob.end),
        ),
        "call_offsets": (
            ("PPCollection.<init>(index,data)", 16462),
            ("processMultiPartAudio", 20499),
            ("processSinglePartAudio", 20624),
            ("multi PPCollection.audioTimeline", 21038),
            ("multi addPart", 22179),
            ("multi emit-before-reset", 21889),
            ("multi emit-final", 22456),
            ("single addPart", 22831),
            ("single emit", 23029),
            ("emit flushBuffer", 23554),
            ("emit sampleRate UInt.toLong", 24249),
            ("emit MultipartCollection.sampleRate", 24263),
            ("addPart set _sampleRate", set_rate.offset),
            ("addPart samples.forEach", for_each.offset),
            ("addPart buffer::writeShortLe", function_ref.offset),
            ("flush size % 2", 60113),
            ("flush ShortArray(size / 2)", 60327),
            ("flush samples[i] = buffer.readShortLe", 60765),
            ("PPAudioTimeline ShortArray(sampleCount)", 136440),
            ("PPAudioTimeline sampleCount != 0 guard", 136881),
            ("PPAudioTimeline usePinned", 137004),
            ("PPAudioTimeline memcpy", memcpy_call.offset),
            ("PPCollection_createFromBinaryData", create_collection.offset),
            ("PPCollectionSimple_createAudioTimeline", create_timeline.offset),
            ("PPAudioTimeline.<init>(result.audioTimeline)", 139722),
            ("PPCollection_freeAudioTimeline", 139972),
            ("PPCollection.audioTimeline backing-field assignment", 141587),
        ),
        "rendered": (
            render(
                one_call(
                    multi_calls,
                    "coredevices.haversine.MultipartCollection.addPart",
                    22179,
                ).expression,
                delegate_resolver,
                delegate_names,
            ),
            render(
                one_call(
                    single_calls,
                    "coredevices.haversine.MultipartCollection.addPart",
                    22831,
                ).expression,
                delegate_resolver,
                delegate_names,
            ),
            render(set_rate.expression, multipart_resolver, multipart_names),
            render(for_each.expression, multipart_resolver, multipart_names),
            render(function_ref.expression, multipart_resolver, multipart_names),
            render(rate_root, audio_resolver, audio_names),
            render(samples_root, audio_resolver, audio_names),
            render(memcpy_call.expression, audio_resolver, audio_names),
            render(create_collection.expression, collection_resolver, collection_names),
            render(create_timeline.expression, collection_resolver, collection_names),
        ),
        "external_signatures": tuple(sorted(external_signatures)),
    }


def semantic_summary(result: dict) -> tuple:
    return (
        result["paths"],
        result["class_spans"],
        result["declarations"],
        result["bodies"],
        result["call_offsets"],
        result["rendered"],
        result["external_signatures"],
    )


def main() -> int:
    results: dict[str, dict] = {}
    identities: dict[str, dict] = {}
    for name, config in p1.TARGETS.items():
        archive_hash = sha256(config["archive"])
        if archive_hash != config["sha256"]:
            fail(f"{name}: archive SHA-256 mismatch")
        target = p1.manifest_value(config["root"] / "manifest", "native_targets")
        if target != config["manifest_target"]:
            fail(f"{name}: manifest target mismatch")
        identities[name] = {
            "archive": str(config["archive"]),
            "sha256": archive_hash,
            "manifest": target,
            "files": tuple(
                (
                    relative,
                    (config["root"] / relative).stat().st_size,
                    sha256(config["root"] / relative),
                )
                for relative in RELEVANT_FILES
            ),
        }
        results[name] = analyze_root(config["root"])

    arm_files = identities["iosarm64"]["files"]
    sim_files = identities["iossimulatorarm64"]["files"]
    if arm_files != sim_files:
        fail("relevant IR entries are not byte-identical across targets")
    if semantic_summary(results["iosarm64"]) != semantic_summary(
        results["iossimulatorarm64"]
    ):
        fail("decoded Phase 2 trace differs across targets")

    result = results["iosarm64"]
    print("PHASE 2 COLLECTION/AUDIO BACKWARD TRACE — VERSION 03202f5")
    print("All printed findings are decoded/verified unless explicitly classified later.")
    print()
    print("INPUT AND CROSS-TARGET VALIDATION")
    print(f"- Audited Phase 1 decoder: {P1_PATH} sha256={P1_SHA256}")
    for name, identity in identities.items():
        print(
            f"- {name}: archive={identity['archive']} sha256={identity['sha256']} "
            f"manifest.native_targets={identity['manifest']}"
        )
    print("- Relevant IR byte identity across targets: True")
    print("- Decoded Phase 2 semantic identity across targets: True")
    for relative, size, digest in arm_files:
        print(f"  {digest} {size:6d} {relative}")
    print()
    print("SOURCE AND DECLARATION ANCHORS")
    for index, path, offset, end in result["paths"]:
        print(f"- file_index={index} fileEntry=[{offset},{end}) path={path}")
    for index, offset, end in result["class_spans"]:
        print(f"- file_index={index} IrClass=[{offset},{end})")
    for signature, offset, body_id in result["declarations"]:
        print(f"- declaration={signature} byte={offset} body_id={body_id}")
    print()
    print("BODY SPANS")
    for label, body_id, offset, end in result["bodies"]:
        print(f"- {label}: body_id={body_id} bodies.knb=[{offset},{end})")
    print()
    print("ASSERTED CALL/TRANSFORMATION OFFSETS")
    for label, offset in result["call_offsets"]:
        print(f"- byte={offset}: {label}")
    print()
    print("SELECTED DECODED EXPRESSIONS")
    for expression in result["rendered"]:
        print(f"- {expression}")
    print()
    print("VERIFIED TRACE")
    print("- handleDidFinish constructs PPCollection(index, data), obtains audioTimeline, and dispatches to the multi- or single-part processor.")
    print("- Both processors pass collection index/button sequence/unix time and PPAudioTimeline to MultipartCollection.addPart; both terminate through the audited emitCompleteTransfer body 93.")
    print("- PPAudioTimeline.sampleRateHz is initialized directly from PPResultAudioTimeline_t.sampleRateHz (UInt). MultipartCollection.addPart stores the first value, rejects a later mismatch, and emitCompleteTransfer converts the retained UInt to Long.")
    print("- PPAudioTimeline.samples is allocated as ShortArray(PPResultAudioTimeline_t.sampleCount.toInt()). If sampleCount != 0, the array is pinned and memcpy copies samples.size * 2 bytes from PPResultAudioTimeline_t.samples.")
    print("- MultipartCollection.addPart iterates timeline.samples with the bound reference buffer::writeShortLe. flushBuffer requires buffer.size % 2 == 0, allocates ShortArray(buffer.size.toInt() / 2), fills each element with buffer.readShortLe(), and returns that array to emitCompleteTransfer.")
    print("- PPCollection passes the received ByteArray address and length to PPCollection_createFromBinaryData, then calls PPCollectionSimple_createAudioTimeline. The result is wrapped/copied into PPAudioTimeline before PPCollection_freeAudioTimeline, and the collection is released with PPCollection_free.")
    print()
    print("EXACT EVIDENCE BOUNDARY AND CLASSIFICATION")
    print("- VERIFIED: PPCollection_createFromBinaryData, PPCollectionSimple_createAudioTimeline, PPCollection_freeAudioTimeline, and PPCollection_free are call signatures only; no matching IrFunction declaration/body exists in this KLIB.")
    print("- VERIFIED: the manifest identifies their provider boundary as io.github.coredevices.haversine:haversine-cinterop-PPCommon.")
    print("- VERIFIED FORMAT IMPLICATION: the Kotlin aggregation layer represents samples as signed 16-bit Short values and serializes its temporary multipart Buffer in little-endian two-byte units. This is internal aggregation behavior, not proof of device storage or BLE wire encoding.")
    print("- INFERRED: PPResultAudioTimeline_t.samples is a contiguous native array with one two-byte element per sample; this follows from ShortArray(sampleCount) plus memcpy(samples.size * 2), but the external producer implementation is unavailable.")
    print("- UNRESOLVED AT BOUNDARY: how PPCommon parses the received ByteArray, its packet/container framing, any codec/decompression, original storage encoding, and any application/storage cryptography.")
    print("- UNRESOLVED OUTSIDE THIS TRACE: BLE transport/link encryption and the persistent shared-secret hypothesis; this increment contains no direct evidence sufficient to decide either.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, RuntimeError, ValueError, IndexError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        sys.exit(1)
