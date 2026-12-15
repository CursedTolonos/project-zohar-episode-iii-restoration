"""Puts the "Restored" mark under the logo of the title screen (mnu/us/title1.png)."""
import struct
import zlib
from pathlib import Path

import numpy as np

KEY = "mnu/us/title1.png"
MARK = Path(__file__).resolve().parent / "restored-mark.png"
PLACE = (316, 230)          # top left corner of the mark in the 512 x 448 logo picture, right of EPISODE III


def read_png(data):
    """An 8-bit RGBA, non-interlaced PNG as a height x width x 4 array."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("Not a PNG picture")
    pos, idat, size = 8, [], None
    while pos < len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + length]
        if kind == b"IHDR":
            width, height, depth, colour, _, _, interlace = struct.unpack(">IIBBBBB", body)
            if (depth, colour, interlace) != (8, 6, 0):
                raise ValueError("Unexpected PNG format")
            size = width, height
        elif kind == b"IDAT":
            idat.append(body)
        pos += 12 + length
    width, height = size
    raw = zlib.decompress(b"".join(idat))
    stride = width * 4
    out = bytearray(height * stride)
    prev = bytearray(stride)
    for y in range(height):
        kind = raw[y * (stride + 1)]
        line = bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for i in range(stride):
            a = line[i - 4] if i >= 4 else 0
            b = prev[i]
            c = prev[i - 4] if i >= 4 else 0
            if kind == 1:
                line[i] = (line[i] + a) & 255
            elif kind == 2:
                line[i] = (line[i] + b) & 255
            elif kind == 3:
                line[i] = (line[i] + (a + b) // 2) & 255
            elif kind == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
            elif kind:
                raise ValueError("Unexpected PNG filter")
        out[y * stride:(y + 1) * stride] = line
        prev = line
    return np.frombuffer(bytes(out), np.uint8).reshape(height, width, 4)


def write_png(pixels):
    """An RGBA array as a PNG."""
    height, width, _ = pixels.shape
    rows = np.zeros((height, width * 4 + 1), np.uint8)
    rows[:, 1:] = pixels.reshape(height, -1)

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)) +
            chunk(b"IDAT", zlib.compress(rows.tobytes(), 9)) + chunk(b"IEND", b""))


def marked(logo):
    """The logo picture with the mark laid over it."""
    base = read_png(logo).astype(np.float64) / 255
    mark = read_png(MARK.read_bytes()).astype(np.float64) / 255
    x, y = PLACE
    h, w, _ = mark.shape
    under = base[y:y + h, x:x + w]
    a, b = mark[..., 3:], under[..., 3:]
    alpha = a + b * (1 - a)
    colour = np.where(alpha > 0, (mark[..., :3] * a + under[..., :3] * b * (1 - a)) / np.maximum(alpha, 1e-9), 0)
    base[y:y + h, x:x + w] = np.concatenate([colour, alpha], axis=2)
    return write_png(np.rint(base * 255).astype(np.uint8))
