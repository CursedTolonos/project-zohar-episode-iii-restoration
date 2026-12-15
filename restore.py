"""Japanese movie pictures with the English sound, and the restored Japanese sound effects.

A movie (.sfd) interleaves MPEG-1 video and one ADX sound stream in 2048-byte packs. The two
releases use the same pack layout for the same movie, so the English sound payload can be
written into the Japanese movie in place: the Japanese picture is copied without re-encoding.
"""
import hashlib
import numpy as np
from adx import Track, FRAME

AUDIO, VIDEO = 0xC0, 0xE0
RATE = 48000


def payload(a):
    """(stream, start, end) of the payload of every audio and video packet."""
    for base in range(0, len(a), 2048):
        if a[base:base + 4] != b"\0\0\1\xba":
            continue
        i = base + 12
        while i + 6 <= base + 2048 and a[i:i + 3] == b"\0\0\1":
            stream = a[i + 3]
            end = i + 6 + int.from_bytes(a[i + 4:i + 6], "big")
            if end > base + 2048:
                raise ValueError("Damaged movie pack")
            if stream in (AUDIO, VIDEO):
                j = i + 6
                while a[j] == 255:
                    j += 1
                if a[j] & 192 == 64:
                    j += 2
                j += {2: 5, 3: 10, 0: 1}[a[j] >> 4]
                yield stream, j, end
            i = end


def streams(a):
    """The sound stream, a digest of the video stream and the number of pictures."""
    sound = bytearray()
    video = hashlib.sha256()
    pictures, last = 0, b""
    for stream, i, n in payload(a):
        if stream == AUDIO:
            sound += a[i:n]
        else:
            video.update(a[i:n])
            s = last + a[i:n]
            pictures += s.count(b"\0\0\1\0")
            last = s[-3:]
    return bytes(sound), video.hexdigest(), pictures


def with_sound(movie, sound):
    """The movie with its sound stream replaced by another of the same length."""
    data = bytearray(movie)
    before, video, pictures = streams(data)
    if len(before) != len(sound) or before[:16] != sound[:16]:
        raise ValueError("The two releases' movie sound streams do not line up")
    pos = 0
    for stream, i, n in payload(data):
        if stream == AUDIO:
            data[i:n] = sound[pos:pos + n - i]
            pos += n - i
    if streams(data) != (bytes(sound), video, pictures):
        raise ValueError("Movie check failed after replacing the sound")
    return bytes(data)


def japanese_picture(us, jp):
    """The Japanese movie with the US sound."""
    eng, _, us_pictures = streams(us)
    _, _, jp_pictures = streams(jp)
    if us_pictures != jp_pictures or not us_pictures:
        raise ValueError("The two releases' movies have different picture counts")
    return with_sound(jp, eng)


# ---- the hospital movie: three short effects lifted out of the Japanese mix -------------------

HOSPITAL = [(2.32, 3.125), (35.89, 36.235), (37.36, 37.66)]


def hospital(us_sound, jp_sound):
    """US sound of s072900 with the impact and the two drips of the Japanese mix added."""
    a, b = Track(us_sound), Track(jp_sound)
    n = 46 * RATE
    y = b.decode(0, n // FRAME).transpose(0, 2, 1).reshape(-1, b.ch)[:n].astype(float)
    a.decode(0, (n + FRAME - 1) // FRAME)
    win = np.hanning(1024)

    def spec(v):
        return np.fft.rfft(np.lib.stride_tricks.sliding_window_view(v, 1024, axis=0)[::128] * win, axis=-1)

    effects = np.zeros((n, 2))
    for lo, hi in HOSPITAL:
        s, e = round(lo * RATE), round(hi * RATE)
        # the steady score from a nearby pause in the same Japanese mix
        m = spec(y[s:e])
        base = spec(y[round((lo - .24) * RATE):s] if lo < 36 else y[e:e + 9000])
        floor = np.median(abs(base), axis=0)
        g = np.clip(1 - (1.55 * floor / (abs(m) + 1e-8)) ** 2, 0, 1)
        # without steady musical tones and low rumble
        if lo < 3:
            g[:, :, :2] = 0
            g[:, :, 2:6] *= np.linspace(.1, 1, 4)
        else:
            g[:, :, :6] = 0
        if lo > 3:
            g[:, :, 6:13] *= np.linspace(.1, 1, 7)
        z = np.fft.irfft(m * g) * win / 3
        out = np.zeros_like(y[s:e])
        for k, row in enumerate(z):
            out[k * 128:k * 128 + 1024] += row.T
        fade = np.linspace(0, 1, 1100)[:, None]
        out[:1100] *= fade
        out[-1100:] *= fade[::-1]
        effects[s + 11:s + 11 + len(out)] = out
    windows = []
    for lo, hi in HOSPITAL:
        i, j = round(lo * 1500) - 1, round(hi * 1500) + 2
        old = a.decode(i, j).astype(float)
        add = effects[i * FRAME:j * FRAME].reshape(-1, FRAME, 2).transpose(0, 2, 1)
        target = np.rint(old + add)
        if abs(target).max() >= 32768:
            raise ValueError("Restored effect would clip")
        a.encode(i, target.astype(np.int16))
        windows.append((i, j))
    return bytes(a.a), windows


# ---- two stretches without English dialogue taken over from the Japanese mix ------------------

# movie: (start s, end s, crossfade s, level of the Japanese mix)
CROSSFADES = {"s095200": (0.10, 7.35, 0.10, 0.845), "s093500": (252.50, 255.40, 0.10, 0.82)}


def crossfade(us_sound, jp_sound, lo, hi, fade, gain):
    a, b = Track(us_sound), Track(jp_sound)
    if a.rate != RATE or b.rate != RATE or a.ch != 2 or b.ch != 2:
        raise ValueError("Unexpected movie sound format")
    i, j = int(lo * 1500) - 1, int(hi * 1500) + 2
    us = a.decode(i, j).transpose(0, 2, 1).reshape(-1, 2).astype(float)
    jp = b.decode(i, j).transpose(0, 2, 1).reshape(-1, 2).astype(float) * gain
    t = np.arange(len(us)) / RATE + i * FRAME / RATE
    f = np.clip(np.minimum((t - lo) / fade, (hi - t) / fade), 0, 1)
    f = (0.5 - 0.5 * np.cos(np.pi * f))[:, None]
    new = np.clip(np.rint(us * (1 - f) + jp * f), -32768, 32767)
    a.encode(i, new.reshape(-1, FRAME, 2).transpose(0, 2, 1).astype(np.int16))
    return bytes(a.a), [(i, j)]


def same_outside(old, new, windows):
    """True when two ADX streams differ only inside the given frame ranges."""
    t = Track(old)
    if len(old) != len(new) or old[:t.offset] != new[:t.offset]:
        return False
    edges = [t.offset] + [x for i, j in windows for x in (t._at(i, 0), t._at(j, 0))] + [len(old)]
    return all(old[s:e] == new[s:e] for s, e in zip(edges[::2], edges[1::2]))
