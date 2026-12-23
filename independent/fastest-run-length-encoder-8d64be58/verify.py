"""Deterministic differential and file-level tests. Run with python3.13 verify.py."""
import itertools
import os
from pathlib import Path
import random
from statistics import median
import subprocess
import sys
import tempfile
from time import process_time_ns

from main import encode


def reference(data):
    return "".join(c + str(len(list(g))) for c, g in
                   itertools.groupby(data.decode("ascii"))).encode("ascii")


def samples():
    rng = random.Random(701)
    yield "single", b"g"
    yield "uniform", b"m" * 900000
    yield "alternating", b"jk" * 102500
    yield "alphabet", (b"abcdefghijklmnopqrstuvwxyz" * 7700)[:200000]
    yield "binary", rng.randbytes(378000).translate(bytes(i % 2 + 97 for i in range(256)))
    yield "random", bytes(rng.choices(range(97, 123), k=212000))
    for name, alphabet, limit, runs in (("mixed", 26, 4, 197000), ("powers", 26, 8, 186000),
                                        ("ternary", 3, 10, 188000), ("geometric", 3, 17, 197000)):
        sizes = [rng.randint(1, limit) for _ in range(runs)]
        if name == "mixed":
            for i in range(60):
                sizes[i * 3200] = rng.randint(100, 12900)
        if name == "powers":
            for i, size in enumerate((9, 10, 99, 100, 999, 1000, 9999, 10000, 99999, 100000)):
                sizes[i * 11000] = size
        if name == "geometric":
            sizes = rng.choices(range(1, 18), [2**-i for i in range(17)], k=runs)
        c = 0
        chunks = []
        for size in sizes:
            c = (c + rng.randrange(1, alphabet)) % alphabet
            chunks.append(bytes([97 + c]) * size)
        yield name, b"".join(chunks)[:900000]


def benchmark():
    for name, data in samples():
        expected = reference(data)
        times = []
        for _ in range(5):
            start = process_time_ns()
            actual = encode(data)
            times.append((process_time_ns() - start) / 1e6)
            assert actual == expected, name
        print(f"{name:12} {len(data):6} {median(times):7.3f} ms")


def differential():
    tested = 0

    def check(data):
        nonlocal tested
        assert encode(data) == reference(data), (len(data), data[:40])
        tested += 1

    for size in range(10):
        for pattern in itertools.product(b"abc", repeat=size):
            check(bytes(pattern))
    rng = random.Random(27)
    lengths = [1, 2, 9, 10, 11, 30, 31, 32, 33, 63, 64, 65, 98, 99,
               100, 101, 126, 127, 128, 129, 255, 256, 257, 999, 1000]
    for k in (2, 3, 4, 5, 26):
        for offset in range(128):
            parts = [b"z" * offset] if offset else []
            rng.shuffle(lengths)
            parts.extend(bytes([97 + i % k]) * r for i, r in enumerate(lengths))
            check(b"".join(parts))
    for _ in range(2000):
        k = rng.randint(2, 26)
        check(bytes(rng.choices(range(97, 97 + k), k=rng.randint(1, 1500))))
    for data in (b"abcd" * 100 + b"eff", b"a" * 899999 + b"z",
                 b"a" + b"b" * 899999, b"ab" * 450000,
                 (b"z" * 32 + b"x" * 33) * 13846,
                 (b"a" * 128 + b"bc" * 64) * 3500,
                 b"".join(b"x" * (10**i + d) + b"y"
                          for i in range(1, 6) for d in (-1, 0, 1))):
        check(data)
    print(f"{tested} differential cases passed")


def file_tests():
    script = Path(__file__).resolve().with_name("main.py")
    with tempfile.TemporaryDirectory() as root:
        source, target = Path(root, "in"), Path(root, "out")
        source.mkdir()
        target.mkdir()
        env = dict(os.environ, MAKEFUN_INPUT_DIR=str(source), MAKEFUN_OUTPUT_DIR=str(target))
        cases = [(b"aaabbc", b"\r\n"), (b"abcd", b""), (b"z" * 10, b"\n")]
        cases.extend((data, b"\n") for _, data in samples())
        for data, ending in cases:
            (source / "case.7.in").write_bytes(data + ending)
            expected = reference(data)
            for _ in range(2):
                subprocess.run([sys.executable, "-P", "-s", str(script)], env=env,
                               cwd=root, stdin=subprocess.DEVNULL, check=True, timeout=1.3)
                output = target / "case.7.out"
                assert output.read_bytes() == expected
                output.unlink()
        print(f"{len(cases) * 2} process checks passed")


if __name__ == "__main__":
    differential()
    file_tests()
    benchmark()
