#!/usr/bin/env python3
"""Inspect and build TC22/HC24 theme packages locally."""

import argparse
import hashlib
import re
import secrets
import struct
from pathlib import Path

SIZE = (320, 240)
COLOR_OFFSET = 0x34900
IMAGE_OFFSET = 0x34A00
IMAGE_END = IMAGE_OFFSET + 2 * SIZE[0] * SIZE[1]
COLORS = ("work", "sleep", "shutdown", "info", "warning")
HEADER_SIZE = 2048
HEADER = struct.Struct("<6I")
MAGIC = (0x20003F04, 0x08023F04)
VERSION = 10020
MASK = 0xFFFFFFFF
BASES = {
    # Stock builds whose theme colours and background were confirmed at the
    # offsets above by rendering a modified theme through the firmware itself.
    "3e957808371f666c465413c5e3ed17862ddfcb330262019f073cd23c4009ce47": "1.22",
    "159a82bc767ea13ef7dd328d6d338dc810f321b3eca8ca707e0e48cb5bb8e830": "1.23",
    "ab2e3948276a7a247135343efe32352ab9e3513ace807d5dc0c654222796e6cf": "1.25 (build 20250337)",
    "97137801860041eb95ca670252613c37940cf4d5396eb707fbbc1d8f1dbb05b4": "1.25",
    "984020208b0acaed92dcbe50e7a937f5330a5701cccf1f7e73350d1e85ddc673": "1.27",
    "bce87d0a3d5fc4a1ecd023c56072605d4ee0d14635ae73475eb1ddf8ca7aaec8": "1.28",
    "5848e818e9153ef03bad48500d5bd7799335f5b42284397f33fb0b1720ea47e4": "1.31",
}


def crc_shift_byte(word):
    for _ in range(8):
        polynomial = 0x04C11DB7 if word & 0x80000000 else 0
        word = ((word << 1) ^ polynomial) & MASK
    return word


CRC_TABLE = tuple(crc_shift_byte(value << 24) for value in range(256))


def checksum(payload):
    # The editor feeds each payload byte as a zero-extended 32-bit word.
    crc = MASK
    for byte in payload:
        crc ^= byte
        for _ in range(4):
            crc = ((crc << 8) & MASK) ^ CRC_TABLE[crc >> 24]
    return crc


def load_base(path):
    return parse_base(path.read_bytes(), path.suffix.lower())


def parse_base(payload, suffix, require_known=True):
    """Return (payload, version). With require_known=False, an unlisted build
    returns version None instead of raising, so a caller can verify it another way."""
    if suffix == ".gbn":
        if len(payload) < HEADER_SIZE:
            raise ValueError("truncated GBN header")
        first, second, crc, version, length, end = HEADER.unpack_from(payload)
        payload = payload[HEADER_SIZE:]
        if (first, second) != MAGIC or version != VERSION or end != MASK:
            raise ValueError("unrecognized GBN header")
        if length != len(payload) or crc != checksum(payload):
            raise ValueError("GBN payload length or checksum does not match")
    elif suffix != ".bin":
        raise ValueError("base must be a .bin or .gbn file")

    # Identify the firmware by every byte outside the two editable regions.
    unchanged = payload[:COLOR_OFFSET] + payload[COLOR_OFFSET + 10:IMAGE_OFFSET]
    unchanged += payload[IMAGE_END:]
    version = BASES.get(hashlib.sha256(unchanged).hexdigest())
    if len(payload) < IMAGE_END:
        raise ValueError("base is too small to hold a theme")
    if version is None and require_known:
        raise ValueError("unrecognized base; use a stock TC22/HC24 image from 1.22 to 1.31")
    return bytearray(payload), version


def rgb565(red, green, blue):
    return ((red & 0xF8) << 8) | ((green & 0xFC) << 3) | (blue >> 3)


def rgb888(value):
    return ((value >> 11) << 3, ((value >> 5) & 63) << 2, (value & 31) << 3)


def parse_color(text):
    text = text.removeprefix("#")
    if not re.fullmatch(r"[0-9a-fA-F]{6}", text):
        raise argparse.ArgumentTypeError("expected RRGGBB")
    return rgb565(*bytes.fromhex(text))


def image_module():
    try:
        from PIL import Image
    except ImportError as error:
        raise ValueError("image operations require Pillow: python3 -m pip install Pillow") from error
    return Image


def encode_image(path):
    with image_module().open(path) as image:
        if image.size != SIZE:
            raise ValueError("background must be exactly 320 × 240 pixels")
        return encode_pixels(image)


def encode_pixels(image):
    return b"".join(
        struct.pack(">H", rgb565(*pixel))
        for pixel in struct.iter_unpack("BBB", image.convert("RGB").tobytes())
    )


def make_gbn(payload):
    header = HEADER.pack(*MAGIC, checksum(payload), VERSION, len(payload), MASK)
    # The Windows editor fills the rest of the header with random bytes.
    padding = secrets.token_bytes(HEADER_SIZE - len(header)).replace(b"\xff", b"\x00")
    return header + padding + payload


def inspect(payload, version, output):
    print(f"TC22/HC24 firmware {version}")
    for name, value in zip(COLORS, struct.unpack_from("<5H", payload, COLOR_OFFSET)):
        print(f"{name}: #{bytes(rgb888(value)).hex().upper()}")
    if output is not None:
        image = image_module().frombytes(
            "RGB", SIZE,
            bytes(channel for (value,) in struct.iter_unpack(">H", payload[IMAGE_OFFSET:IMAGE_END])
                  for channel in rgb888(value)),
        )
        with output.open("xb") as file:
            image.save(file, format="PNG")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    read = commands.add_parser("inspect", help="show firmware and colors; optionally extract the image")
    read.add_argument("base", type=Path)
    read.add_argument("--extract", type=Path, metavar="PNG")
    build = commands.add_parser("build", help="write a new .gbn with the specified changes")
    build.add_argument("base", type=Path)
    build.add_argument("output", type=Path)
    build.add_argument("--image", type=Path, help="320 × 240 background image")
    for name in COLORS:
        build.add_argument(f"--{name}", type=parse_color, metavar="RRGGBB")
    args = parser.parse_args()
    try:
        payload, version = load_base(args.base)
        if args.command == "inspect":
            inspect(payload, version, args.extract)
            return

        if args.output.suffix.lower() != ".gbn":
            raise ValueError("output filename must end in .gbn")
        if args.image is not None:
            payload[IMAGE_OFFSET:IMAGE_END] = encode_image(args.image)
        for index, name in enumerate(COLORS):
            value = getattr(args, name)
            if value is not None:
                struct.pack_into("<H", payload, COLOR_OFFSET + index * 2, value)
        with args.output.open("xb") as output:
            output.write(make_gbn(payload))
        print(f"Wrote {args.output} (TC22/HC24 firmware {version})")
    except (OSError, ValueError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")


if __name__ == "__main__":
    main()
