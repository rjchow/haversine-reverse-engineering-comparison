#!/usr/bin/env python3
"""Reference decoder for Index 01 COMPRESSED_16BIT_AUDIO (record type 0x51).

Recovered from:
  * libPPCommon_static.a: DDRiceCompression.o and PPCollection.o
  * Core Ring firmware 3.60: encoder at 0x07fc5b7c, record writer at 0x07fc5a74

This is analysis/reference code, not an assertion that malformed-stream handling is
byte-for-byte identical to PPCommon. PPCommon treats any end-of-bitstream reached
mid-code as its generic END status; this decoder is intentionally strict there.
"""

from __future__ import annotations

from dataclasses import dataclass
import struct
from typing import Iterator


COMPRESSED_16BIT_AUDIO = 0x51
UNCOMPRESSED_16BIT_AUDIO = 0x50


class DecodeError(ValueError):
    pass


@dataclass(frozen=True)
class CompressedAudioRecord:
    payload_size: int
    channel_config: int
    compressed_bit_count: int
    sample_rate_hz: int
    compressed_data: bytes

    @property
    def dropped_lsb_count(self) -> int:
        return self.channel_config & 0x0F

    @property
    def unary_escape_threshold(self) -> int:
        return self.channel_config >> 4


def iter_current_collection_records(collection: bytes) -> Iterator[tuple[int, bytes]]:
    """Iterate records in the current ring collection envelope.

    Firmware 3.60 stores/emits a four-byte little-endian total-size prefix.
    The native parser validates its low 24 bits against the received object
    size and starts records at offset four. Most record payloads use a u16 LE
    size; audio records 0x50 and 0x51 use u32 LE so a part can exceed 64 KiB.

    Yielded bytes include each record's type and length field.
    """
    if len(collection) < 4:
        raise DecodeError("collection is shorter than its size prefix")
    declared = struct.unpack_from("<I", collection)[0]
    if declared != len(collection):
        raise DecodeError(f"collection size mismatch: {declared} != {len(collection)}")
    p = 4
    while p < len(collection):
        record_type = collection[p]
        size_width = 4 if record_type in (UNCOMPRESSED_16BIT_AUDIO, COMPRESSED_16BIT_AUDIO) else 2
        if p + 1 + size_width > len(collection):
            raise DecodeError("truncated record length")
        payload_size = int.from_bytes(collection[p + 1:p + 1 + size_width], "little")
        end = p + 1 + size_width + payload_size
        if end > len(collection):
            raise DecodeError(f"record {record_type:#x} exceeds collection")
        yield record_type, collection[p:end]
        p = end


class BitReader:
    """MSB-first reader bounded by an explicit bit count."""

    def __init__(self, data: bytes, bit_count: int):
        if bit_count < 0 or bit_count > len(data) * 8:
            raise DecodeError("compressed bit count exceeds supplied bytes")
        self.data = data
        self.bit_count = bit_count
        self.position = 0

    @property
    def remaining(self) -> int:
        return self.bit_count - self.position

    def read_bit(self) -> int:
        if self.position >= self.bit_count:
            raise EOFError
        byte = self.data[self.position // 8]
        bit = (byte >> (7 - self.position % 8)) & 1
        self.position += 1
        return bit

    def read_bits(self, count: int) -> int:
        value = 0
        for _ in range(count):
            value = (value << 1) | self.read_bit()
        return value


def parse_compressed_record(record: bytes, *, includes_type: bool = True) -> CompressedAudioRecord:
    """Parse one 0x51 record.

    Wire form (all integers little-endian):
      u8  type = 0x51
      u32 payloadSize       # bytes after this field
      u8  channelConfig
      u32 compressedBitCount
      u32 sampleRateHz
      u8  compressedData[ceil(compressedBitCount / 8)]
    """
    p = 0
    if includes_type:
        if not record or record[0] != COMPRESSED_16BIT_AUDIO:
            raise DecodeError("not a COMPRESSED_16BIT_AUDIO (0x51) record")
        p = 1
    if len(record) < p + 13:
        raise DecodeError("truncated compressed-audio record")
    payload_size = struct.unpack_from("<I", record, p)[0]
    if payload_size < 9:
        raise DecodeError("compressed payload smaller than its 9-byte header")
    record_end = p + 4 + payload_size
    if record_end > len(record):
        raise DecodeError("declared audio payload exceeds record bytes")
    config = record[p + 4]
    bit_count, sample_rate = struct.unpack_from("<II", record, p + 5)
    compressed = record[p + 13:record_end]
    if bit_count > len(compressed) * 8:
        raise DecodeError("compressed bit count exceeds payload capacity")
    return CompressedAudioRecord(payload_size, config, bit_count, sample_rate, compressed)


def decode_diffs(data: bytes, bit_count: int, channel_config: int) -> Iterator[int]:
    """Yield modulo residual codes from a DD-Rice stream.

    Config high nibble H is the unary escape threshold. Config low nibble S
    is the number of source-sample LSBs discarded before coding. M=2^(16-S).

      1                         -> residual 0
      0^m 1 sign, 1<=m<H       -> +m when sign=0, -m modulo M when sign=1
      0^H raw[(16-S) bits]     -> escaped modulo residual
    """
    shift = channel_config & 0x0F
    threshold = channel_config >> 4
    if shift > 15:
        raise DecodeError("invalid shift")
    if threshold == 0:
        raise DecodeError("zero unary threshold is not supported by this format")
    width = 16 - shift
    modulus = 1 << width
    reader = BitReader(data, bit_count)

    while reader.remaining:
        try:
            first = reader.read_bit()
            if first:
                yield 0
                continue

            magnitude = 0
            # The initial zero is the first unary zero. Read up to H-1 more
            # decision bits; H consecutive zeroes select the raw escape.
            while magnitude + 1 < threshold:
                decision = reader.read_bit()
                magnitude += 1
                if decision:
                    negative = reader.read_bit()
                    yield modulus - magnitude if negative else magnitude
                    break
            else:
                yield reader.read_bits(width)
        except EOFError as exc:
            raise DecodeError("bitstream ended in the middle of a residual code") from exc


def decode_record(audio: CompressedAudioRecord) -> list[int]:
    """Return signed PCM16-valued samples, matching Haversine's ShortArray."""
    shift = audio.dropped_lsb_count
    first_delta = 0  # uint16 state in native implementation
    sample = 0       # uint16 state in native implementation
    out: list[int] = []

    for second_difference in decode_diffs(
        audio.compressed_data, audio.compressed_bit_count, audio.channel_config
    ):
        first_delta = (first_delta + second_difference) & 0xFFFF
        sample = (sample + first_delta) & 0xFFFF
        word = (sample << shift) & 0xFFFF
        out.append(word - 0x10000 if word & 0x8000 else word)
    return out


def parse_uncompressed_record(record: bytes, *, includes_type: bool = True) -> tuple[int, list[int]]:
    """Parse record 0x50: u32 payloadSize, u32 sampleRate, PCM16LE samples."""
    p = 0
    if includes_type:
        if not record or record[0] != UNCOMPRESSED_16BIT_AUDIO:
            raise DecodeError("not an UNCOMPRESSED_16BIT_AUDIO (0x50) record")
        p = 1
    if len(record) < p + 8:
        raise DecodeError("truncated uncompressed-audio record")
    payload_size, sample_rate = struct.unpack_from("<II", record, p)
    if payload_size < 4 or (payload_size - 4) % 2:
        raise DecodeError("invalid uncompressed audio payload size")
    end = p + 4 + payload_size
    if end > len(record):
        raise DecodeError("declared audio payload exceeds record bytes")
    count = (payload_size - 4) // 2
    return sample_rate, list(struct.unpack_from(f"<{count}h", record, p + 8))
