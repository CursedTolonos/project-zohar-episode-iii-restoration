"""CRI ADX (type 3, 4-bit) decoding and encoding of short stretches, in plain Python and NumPy.

Only the frames of a stretch that changes are encoded again; every other byte stays as it was.
"""
import math
import struct
import numpy as np

FRAME = 32          # samples per frame and channel
BYTES = 18          # bytes per frame and channel


class Track:
    def __init__(self, data):
        self.a = bytearray(data)
        a = self.a
        if a[0] != 0x80 or a[4:7] != b"\x03\x12\x04" or a[7] not in (1, 2):
            raise ValueError("Unsupported ADX sound")
        self.offset = int.from_bytes(a[2:4], "big") + 4
        self.ch = a[7]
        self.rate, self.count, cut = struct.unpack_from(">IIH", a, 8)
        self.frames = (self.count + FRAME - 1) // FRAME
        root2 = math.sqrt(2)
        x = root2 - math.cos(2 * math.pi * cut / self.rate)
        y = root2 - 1
        k = (x - math.sqrt((x + y) * (x - y))) / y
        self.c0 = int(_round(k * 8192))
        self.c1 = int(_round(-(k * k) * 4096))
        if a[18] == 4:
            self.start = [tuple(struct.unpack_from(">hh", a, 24 + 4 * c)) for c in range(self.ch)]
        else:
            self.start = [(0, 0)] * self.ch
        self.state = list(self.start)
        self.done = 0
        self.changed = False
        self.pcm = np.empty((0, self.ch, FRAME), np.int16)

    def _at(self, frame, c):
        return self.offset + (frame * self.ch + c) * BYTES

    def decode(self, first, last):
        """Samples of frames first..last-1 as an int16 array (frames, channels, 32).

        Decoding always runs from the start of the track (and is kept), because a stretch of
        silence can hold a wrong starting history forever."""
        if last > self.done:
            if self.changed:
                raise ValueError("Decode the whole stretch before changing the sound")
            self._decode_to(last)
        return self.pcm[first:last].copy()

    def _decode_to(self, last):
        c0, c1, a = self.c0, self.c1, self.a
        grow = np.empty((last - self.done, self.ch, FRAME), np.int16)
        for c in range(self.ch):
            h0, h1 = self.state[c]
            for f in range(self.done, last):
                p = self._at(f, c)
                scale = a[p] << 8 | a[p + 1]
                row = [0] * FRAME
                for i in range(FRAME):
                    b = a[p + 2 + (i >> 1)]
                    n = b & 15 if i & 1 else b >> 4
                    if n >= 8:
                        n -= 16
                    s = n * scale + ((c0 * h0 + c1 * h1) >> 12)
                    s = -32768 if s < -32768 else 32767 if s > 32767 else s
                    row[i] = s
                    h1, h0 = h0, s
                grow[f - self.done, c] = row
            self.state[c] = (h0, h1)
        self.pcm = np.concatenate([self.pcm, grow])
        self.done = last

    def history(self, frame):
        """The predictor state (last, before) of each channel just before a frame."""
        if frame == 0:
            return [tuple(h) for h in self.start]
        pcm = self.decode(frame - 1, frame)
        return [(int(pcm[0, c, -1]), int(pcm[0, c, -2])) for c in range(self.ch)]

    def encode(self, first, pcm):
        """Writes new samples (frames, channels, 32) over the frames from first on.

        The predictor starts from the samples decoded before any change, as they were tested."""
        c0, c1 = self.c0, self.c1
        state = self.history(first)
        if first + len(pcm) > self.done:
            self._decode_to(first + len(pcm))
        self.pcm[first:first + len(pcm)] = pcm
        self.changed = True
        tenths = np.arange(5, 21)
        for c in range(self.ch):
            h0, h1 = state[c]
            for f in range(len(pcm)):
                x = [int(v) for v in pcm[f, c]]
                last, before, largest = h0, h1, 0
                for v in x:
                    d = abs(v - ((c0 * last + c1 * before) >> 12))
                    if d > largest:
                        largest = d
                    before, last = last, v
                guess = (largest + 6) // 7
                scales = np.clip(guess * tenths // 10, 0, 0x7FFF)
                # all sixteen trial scales at once; the first smallest error wins
                l = np.full(16, h0, np.int64)
                b = np.full(16, h1, np.int64)
                err = np.zeros(16, np.int64)
                safe = np.where(scales > 0, scales, 1)
                for v in x:
                    pred = (c0 * l + c1 * b) >> 12
                    n = np.where(scales > 0, np.floor((v - pred) / safe + 0.5), 0).astype(np.int64)
                    n = np.clip(n, -8, 7)
                    s = np.clip(n * scales + pred, -32768, 32767)
                    err += (s - v) ** 2
                    b, l = l, s
                scale = int(scales[int(np.argmin(err))])
                frame = bytearray(BYTES)
                frame[0], frame[1] = scale >> 8, scale & 255
                last, before = h0, h1
                for i, v in enumerate(x):
                    pred = (c0 * last + c1 * before) >> 12
                    n = math.floor((v - pred) / scale + 0.5) if scale > 0 else 0
                    n = -8 if n < -8 else 7 if n > 7 else n
                    s = n * scale + pred
                    s = -32768 if s < -32768 else 32767 if s > 32767 else s
                    frame[2 + i // 2] |= (n & 15) << (0 if i & 1 else 4)
                    before, last = last, s
                h0, h1 = last, before
                p = self._at(first + f, c)
                self.a[p:p + BYTES] = frame


def _round(v):
    """C lrint: round half to even."""
    return round(v)
