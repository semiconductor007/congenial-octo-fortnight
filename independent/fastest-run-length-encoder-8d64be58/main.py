"""Run-length encoding of one lowercase ASCII line, using byte-wide lanes."""
import os

LOW = bytes(range(128))
UNFLAG = LOW * 2
STEPS = bytes(range(0, 128, 4))
UNPACK = bytes(i & 124 for i in range(256))
# Multi-digit counts use a temporary non-ASCII tag, distinct from all output.
DIGITS = bytes(i + 48 if 0 < i < 10 else i + 128 for i in LOW)
TABLE = {1: DIGITS * 2, 4: bytes(DIGITS[i // 4] for i in LOW) * 2}


def boundaries(data, x, marks):
    """Select the position and letter at every marked byte."""
    n = len(data)
    alphabet = sorted(set(data[:256]))
    if len(alphabet) <= 4:
        # Index and letter fit in seven bits together. Check the entire line
        # before committing to the alphabet inferred from the prefix.
        table = bytearray(b"\xff" * 256)
        for i, c in enumerate(alphabet):
            table[c] = i
        codes = data.translate(table)
        if 255 not in codes:
            index = int.from_bytes((STEPS * (n // 32 + 1))[:n], "little")
            tagged = index | marks | int.from_bytes(codes, "little")
            packed = tagged.to_bytes(n, "little").translate(None, LOW)
            return packed.translate(UNPACK), packed.translate(bytes(alphabet).ljust(4) * 64), 4

    index = int.from_bytes((LOW * (n // 128 + 1))[:n], "little")
    pos = (index | marks).to_bytes(n, "little").translate(UNFLAG, LOW)
    letters = (x | marks).to_bytes(n, "little").translate(UNFLAG, LOW)
    return pos, letters, 1


def restore(result, flags, period, missing):
    """Replace modular counts for runs at least one full period long."""
    needle = b"\0" * (period - 1)
    prev = runs = cursor = 0
    pieces = []
    while missing:
        i = flags.index(needle, prev)  # One byte after the start.
        j = flags.find(128, i + period - 1)
        if j < 0:
            j = len(flags)
        length = j - i + 1
        runs += int.from_bytes(flags[prev:i], "little").bit_count()
        pieces.append(result[cursor:2 * runs - 1])
        pieces.append(str(length).encode())
        cursor = 2 * runs
        missing -= length // period
        prev = j
    pieces.append(result[cursor:])
    return b"".join(pieces)


def encode(data):
    n = len(data)
    if not n:
        return b""
    if data[:32] == data[:1] * min(32, n) and data.count(data[:1]) == n:
        return data[:1] + str(n).encode()

    # Adjacent ASCII bytes XOR to at most 127. Adding 127 sets bit 7
    # exactly for a change, without carrying into the next byte.
    x = int.from_bytes(data, "little")
    top = int.from_bytes(b"\x80" * n, "little")
    marks = ((x ^ (x << 8)) + int.from_bytes(b"\x7f" * n, "little")) & top
    if marks == top:
        result = bytearray(b"11" * n)
        result[::2] = data
        return result

    pos, letters, scale = boundaries(data, x, marks)
    period = 128 // scale
    m = len(pos)
    # Add a guard bit to each end so subtraction never borrows across
    # lanes. A cleared guard means the end residue is below the start.
    high = int.from_bytes(b"\x80" * m, "little")
    start = int.from_bytes(pos, "little")
    end = int.from_bytes(pos[1:] + bytes([n * scale % 128]), "little")
    delta = (end | high) - start
    wraps = m - (delta & high).bit_count()
    counts = delta.to_bytes(m, "little").translate(TABLE[scale])
    result = bytearray(2 * m)
    result[::2] = letters
    result[1::2] = counts

    # Each run crosses floor(length / period) full periods plus a
    # possible visible wrap. The total number crossed is n // period.
    missing = n // period - wraps
    if missing:
        result = restore(result, marks.to_bytes(n, "little"), period, missing)
    for tag in set(counts.translate(None, b"123456789")):
        result = result.replace(bytes([tag]), str(tag - 128).encode())
    return result


def main():
    source = os.getenv("MAKEFUN_INPUT_DIR", "/input")
    target = os.getenv("MAKEFUN_OUTPUT_DIR", "/output")
    name, = os.listdir(source)
    with open(os.path.join(source, name), "rb") as stream:
        data = stream.read().rstrip(b"\r\n")
    with open(os.path.join(target, name[:-3] + ".out"), "wb") as stream:
        stream.write(encode(data))


if __name__ == "__main__":
    main()
