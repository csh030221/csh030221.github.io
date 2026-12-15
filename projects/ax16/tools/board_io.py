"""Offline AX16 data layout examples. No weights or serial I/O required."""

import math
from itertools import product


def quantize_row(values):
    """Symmetric W6 quantization of one non-embedding output row."""
    if not values or not all(math.isfinite(v) for v in values):
        raise ValueError("expected a nonempty row of finite weights")
    scale = max(map(abs, values)) / 31 or 1.0
    return [max(-31, min(31, round(v / scale))) for v in values], scale


def pack_pair(lo, hi):
    """Pack two signed six-bit codes into a 12-bit local memory word."""
    if not (-32 <= lo <= 31 and -32 <= hi <= 31):
        raise ValueError("weight outside signed six-bit range")
    return (lo & 63) | ((hi & 63) << 6)


def unpack_pair(word):
    if not 0 <= word < 4096:
        raise ValueError("invalid 12-bit word")
    return tuple(v - 64 if v >= 32 else v for v in (word & 63, word >> 6))


def rx_frame(token_ids):
    """Caller supplies 9-bit content IDs only. Add BOS and pad with EOS."""
    ids = [1, *token_ids]
    if len(ids) > 32 or any(type(i) is not int or not 0 <= i < 512 for i in ids):
        raise ValueError("expected up to 31 content IDs in the range 0..511")
    ids.extend([2] * (32 - len(ids)))
    return [sum(ids[k + lane] << (12 * lane) for lane in range(4))
            for k in range(0, 32, 4)]


def check_formats():
    # The full multiplier input range includes -32. W6 export uses -31..31.
    for lo, hi in product(range(-32, 32), repeat=2):
        if unpack_pair(pack_pair(lo, hi)) != (lo, hi):
            raise AssertionError((lo, hi))
    if quantize_row([0.0, 0.0]) != ([0, 0], 1.0):
        raise AssertionError("zero scale")
    if quantize_row([-1.0, 0.0, 1.0])[0] != [-31, 0, 31]:
        raise AssertionError("quantization endpoints")
    frame = rx_frame([259, 425, 420])
    if frame != [0x1A41A9103001] + [0x002002002002] * 7:
        raise AssertionError("BOS, lane order or EOS mismatch")
    if rx_frame([511] * 31)[-1] != 0x1ff1ff1ff1ff:
        raise AssertionError("full frame")
    for invalid in ([-1], [512], [1] * 32):
        try:
            rx_frame(invalid)
        except ValueError:
            continue
        raise AssertionError("invalid frame accepted")
    print("PASS: 4,096 signed pairs, W6 endpoints and token framing")


if __name__ == "__main__":
    check_formats()
