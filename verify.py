#!/usr/bin/env python3
"""Check three fixed OpenOffice.org 2.4 PDF identifier examples offline."""

from __future__ import annotations

import argparse
import hashlib
import re
import struct
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass(frozen=True)
class Info:
    creator: str
    producer: str
    date: str


@dataclass(frozen=True)
class Example:
    tag: str
    filename: str
    size: int
    sha256: str
    checksum: str
    identifier: str
    date: str
    url: str
    seconds: int
    nanoseconds: int
    slots: tuple[int, int, int]  # directory, file, modular difference
    tick: int

    @property
    def info(self) -> Info:
        return Info("Writer", "OpenOffice.org 2.4", self.date)


EXAMPLES = (
    Example(
        "oct03",
        "2008-10-03-nakamoto-bitcoindraft.pdf",
        183697,
        "427c63b364c6db914cf23072a09ffd53ee078397b7c6ab2d604e12865a982faa",
        "94B5A950BE82F71A76361664D9DA141F",
        "BBD1C86BA0031ECDEFBD1FEDE45329B2",
        "D:20081003134958-07'00'",
        "file:///d:/tmp/svi9d.tmp/svial.tmp",
        1223066998,
        140000000,
        (12415, 12449, 34),
        9,
    ),
    Example(
        "nov11",
        "bitcoin-nb1.pdf",
        184366,
        "e6cc7c952c688b234f9872c3e2f50060ae6556fd27925cba503c6460048e50a9",
        "34F0F5B5B6D9FFA3BECB3A3AABF39B1D",
        "693BFE527899A65C197B4CD42561A6C4",
        "D:20081111080034-08'00'",
        "file:///d:/tmp/svnpe.tmp/sv55.tmp",
        1226419234,
        828000000,
        (16212, 135, 1499),
        53,
    ),
    Example(
        "mar24",
        "bitcoin.pdf",
        184292,
        "b1674191a88ec5cdd733e4240a81803105dc412d6c6708d53ab94fc248f4f553",
        "6F72EA7514DFAD23FABCC7A550021AF7",
        "CA1B0A44BD542453BEF918FFCD46DC04",
        "D:20090324113315-06'00'",
        "file:///d:/tmp/sv32m.tmp/sv33g.tmp",
        1237915995,
        203000000,
        (2102, 2122, 20),
        13,
    ),
)


def check(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


# Streaming translation of the little-endian MD5 path in sal/rtl/source/digest.c.
# The four rounds follow the source's register order and constants.
def _rotl32(a: int, n: int) -> int:
    a &= 0xFFFFFFFF
    return ((a << n) | (a >> (32 - n))) & 0xFFFFFFFF


class Sal3MD5Context:
    def __init__(self, emulate_tdf114939: bool = True):
        self.emulate_tdf114939 = emulate_tdf114939
        self.reset()

    def reset(self) -> None:
        self.m_nDatLen = 0
        self.m_pData = bytearray(64)
        self.m_nA = 0x67452301
        self.m_nB = 0xEFCDAB89
        self.m_nC = 0x98BADCFE
        self.m_nD = 0x10325476
        self.m_nL = 0
        self.m_nH = 0

    def _compress_words(self, X: list[int]) -> None:
        a, b, c, d = self.m_nA, self.m_nB, self.m_nC, self.m_nD

        def F(x, y, z):
            return (((y ^ z) & x) ^ z) & 0xFFFFFFFF

        def G(x, y, z):
            return (((x ^ y) & z) ^ y) & 0xFFFFFFFF

        def H(x, y, z):
            return (x ^ y ^ z) & 0xFFFFFFFF

        def I(x, y, z):  # noqa: E743 - RFC 1321 function name
            return ((x | (~z & 0xFFFFFFFF)) ^ y) & 0xFFFFFFFF

        def R0(a, b, c, d, k, s, t):
            return (b + _rotl32((a + k + t + F(b, c, d)) & 0xFFFFFFFF, s)) & 0xFFFFFFFF

        def R1(a, b, c, d, k, s, t):
            return (b + _rotl32((a + k + t + G(b, c, d)) & 0xFFFFFFFF, s)) & 0xFFFFFFFF

        def R2(a, b, c, d, k, s, t):
            return (b + _rotl32((a + k + t + H(b, c, d)) & 0xFFFFFFFF, s)) & 0xFFFFFFFF

        def R3(a, b, c, d, k, s, t):
            return (b + _rotl32((a + k + t + I(b, c, d)) & 0xFFFFFFFF, s)) & 0xFFFFFFFF

        # fmt: off
        a = R0(a, b, c, d, X[ 0],  7, 0xD76AA478)
        d = R0(d, a, b, c, X[ 1], 12, 0xE8C7B756)
        c = R0(c, d, a, b, X[ 2], 17, 0x242070DB)
        b = R0(b, c, d, a, X[ 3], 22, 0xC1BDCEEE)
        a = R0(a, b, c, d, X[ 4],  7, 0xF57C0FAF)
        d = R0(d, a, b, c, X[ 5], 12, 0x4787C62A)
        c = R0(c, d, a, b, X[ 6], 17, 0xA8304613)
        b = R0(b, c, d, a, X[ 7], 22, 0xFD469501)
        a = R0(a, b, c, d, X[ 8],  7, 0x698098D8)
        d = R0(d, a, b, c, X[ 9], 12, 0x8B44F7AF)
        c = R0(c, d, a, b, X[10], 17, 0xFFFF5BB1)
        b = R0(b, c, d, a, X[11], 22, 0x895CD7BE)
        a = R0(a, b, c, d, X[12],  7, 0x6B901122)
        d = R0(d, a, b, c, X[13], 12, 0xFD987193)
        c = R0(c, d, a, b, X[14], 17, 0xA679438E)
        b = R0(b, c, d, a, X[15], 22, 0x49B40821)

        a = R1(a, b, c, d, X[ 1],  5, 0xF61E2562)
        d = R1(d, a, b, c, X[ 6],  9, 0xC040B340)
        c = R1(c, d, a, b, X[11], 14, 0x265E5A51)
        b = R1(b, c, d, a, X[ 0], 20, 0xE9B6C7AA)
        a = R1(a, b, c, d, X[ 5],  5, 0xD62F105D)
        d = R1(d, a, b, c, X[10],  9, 0x02441453)
        c = R1(c, d, a, b, X[15], 14, 0xD8A1E681)
        b = R1(b, c, d, a, X[ 4], 20, 0xE7D3FBC8)
        a = R1(a, b, c, d, X[ 9],  5, 0x21E1CDE6)
        d = R1(d, a, b, c, X[14],  9, 0xC33707D6)
        c = R1(c, d, a, b, X[ 3], 14, 0xF4D50D87)
        b = R1(b, c, d, a, X[ 8], 20, 0x455A14ED)
        a = R1(a, b, c, d, X[13],  5, 0xA9E3E905)
        d = R1(d, a, b, c, X[ 2],  9, 0xFCEFA3F8)
        c = R1(c, d, a, b, X[ 7], 14, 0x676F02D9)
        b = R1(b, c, d, a, X[12], 20, 0x8D2A4C8A)

        a = R2(a, b, c, d, X[ 5],  4, 0xFFFA3942)
        d = R2(d, a, b, c, X[ 8], 11, 0x8771F681)
        c = R2(c, d, a, b, X[11], 16, 0x6D9D6122)
        b = R2(b, c, d, a, X[14], 23, 0xFDE5380C)
        a = R2(a, b, c, d, X[ 1],  4, 0xA4BEEA44)
        d = R2(d, a, b, c, X[ 4], 11, 0x4BDECFA9)
        c = R2(c, d, a, b, X[ 7], 16, 0xF6BB4B60)
        b = R2(b, c, d, a, X[10], 23, 0xBEBFBC70)
        a = R2(a, b, c, d, X[13],  4, 0x289B7EC6)
        d = R2(d, a, b, c, X[ 0], 11, 0xEAA127FA)
        c = R2(c, d, a, b, X[ 3], 16, 0xD4EF3085)
        b = R2(b, c, d, a, X[ 6], 23, 0x04881D05)
        a = R2(a, b, c, d, X[ 9],  4, 0xD9D4D039)
        d = R2(d, a, b, c, X[12], 11, 0xE6DB99E5)
        c = R2(c, d, a, b, X[15], 16, 0x1FA27CF8)
        b = R2(b, c, d, a, X[ 2], 23, 0xC4AC5665)

        a = R3(a, b, c, d, X[ 0],  6, 0xF4292244)
        d = R3(d, a, b, c, X[ 7], 10, 0x432AFF97)
        c = R3(c, d, a, b, X[14], 15, 0xAB9423A7)
        b = R3(b, c, d, a, X[ 5], 21, 0xFC93A039)
        a = R3(a, b, c, d, X[12],  6, 0x655B59C3)
        d = R3(d, a, b, c, X[ 3], 10, 0x8F0CCC92)
        c = R3(c, d, a, b, X[10], 15, 0xFFEFF47D)
        b = R3(b, c, d, a, X[ 1], 21, 0x85845DD1)
        a = R3(a, b, c, d, X[ 8],  6, 0x6FA87E4F)
        d = R3(d, a, b, c, X[15], 10, 0xFE2CE6E0)
        c = R3(c, d, a, b, X[ 6], 15, 0xA3014314)
        b = R3(b, c, d, a, X[13], 21, 0x4E0811A1)
        a = R3(a, b, c, d, X[ 4],  6, 0xF7537E82)
        d = R3(d, a, b, c, X[11], 10, 0xBD3AF235)
        c = R3(c, d, a, b, X[ 2], 15, 0x2AD7D2BB)
        b = R3(b, c, d, a, X[ 9], 21, 0xEB86D391)

        # fmt: on
        self.m_nA = (self.m_nA + a) & 0xFFFFFFFF
        self.m_nB = (self.m_nB + b) & 0xFFFFFFFF
        self.m_nC = (self.m_nC + c) & 0xFFFFFFFF
        self.m_nD = (self.m_nD + d) & 0xFFFFFFFF

    def update(self, data: bytes) -> None:
        # Exact port of rtl_digest_updateMD5 (digest.c:771-838)
        nDatLen = len(data)
        if nDatLen == 0:
            return
        new_L = (self.m_nL + ((nDatLen << 3) & 0xFFFFFFFF)) & 0xFFFFFFFF
        if new_L < self.m_nL:
            self.m_nH = (self.m_nH + 1) & 0xFFFFFFFF
        self.m_nH = (self.m_nH + (nDatLen >> 29)) & 0xFFFFFFFF
        self.m_nL = new_L

        pos = 0
        if self.m_nDatLen:
            n = 64 - self.m_nDatLen
            if nDatLen < n:
                self.m_pData[self.m_nDatLen : self.m_nDatLen + nDatLen] = data
                self.m_nDatLen += nDatLen
                return
            self.m_pData[self.m_nDatLen : 64] = data[:n]
            pos += n
            nDatLen -= n
            self._compress_words(list(struct.unpack("<16I", self.m_pData)))
            self.m_nDatLen = 0

        while nDatLen >= 64:
            self.m_pData[:] = data[pos : pos + 64]
            pos += 64
            nDatLen -= 64
            self._compress_words(list(struct.unpack("<16I", self.m_pData)))

        self.m_pData[:nDatLen] = data[pos : pos + nDatLen]
        self.m_nDatLen = nDatLen

    def digest(self) -> bytes:
        # Exact port of __rtl_digest_endMD5 + rtl_digest_getMD5 (digest.c:675-725, 843-870)
        X = list(struct.unpack("<16I", self.m_pData))
        i = self.m_nDatLen >> 2
        rem = self.m_nDatLen & 0x03
        if rem == 1:
            X[i] &= 0x000000FF
        elif rem == 2:
            X[i] &= 0x0000FFFF
        elif rem == 3:
            X[i] &= 0x00FFFFFF

        if rem == 0:
            X[i] = 0x80
        elif rem == 1:
            X[i] |= 0x80 << 8
        elif rem == 2:
            X[i] |= 0x80 << 16
        elif rem == 3:
            X[i] |= 0x80 << 24

        i += 1
        # Authentic OOo 2.4 / sal3.dll bug (tdf#114939): `i >= 14` instead of `i > 14`
        spill = (i >= 14) if self.emulate_tdf114939 else (i > 14)
        if spill:
            for j in range(i, 16):
                X[j] = 0
            self._compress_words(X)
            i = 0

        for j in range(i, 14):
            X[j] = 0
        X[14] = self.m_nL
        X[15] = self.m_nH
        self._compress_words(X)

        out = struct.pack("<4I", self.m_nA, self.m_nB, self.m_nC, self.m_nD)
        self.reset()
        return out


def self_test() -> None:
    """Check both finalizers, split updates and reuse after digest()."""
    standard = Sal3MD5Context(emulate_tdf114939=False)
    legacy = Sal3MD5Context()
    for length in range(140):
        data = bytes((i * 37 + 13) & 255 for i in range(length))
        expected = hashlib.md5(data, usedforsecurity=False).digest()
        for ctx in (standard, legacy):
            ctx.update(data[:7])
            ctx.update(data[7:])
        check(standard.digest() == expected, f"RFC 1321 mismatch at {length} bytes")
        differs = 52 <= length % 64 <= 55
        result = legacy.digest()
        check((result != expected) == differs, f"tdf#114939 mismatch at {length} bytes")
        legacy.update(data)
        check(legacy.digest() == result, f"split update mismatch at {length} bytes")


def check_digests(label: str, expected: str, *parts: bytes) -> None:
    standard = hashlib.md5(usedforsecurity=False)
    legacy = Sal3MD5Context()
    for part in parts:
        standard.update(part)
        legacy.update(part)
    check(standard.hexdigest().upper() == expected, f"{label} RFC 1321 mismatch")
    check(legacy.digest().hex().upper() == expected, f"{label} sal3.dll mismatch")


# These reference files have a single classic xref table and an uncompressed
# /Info object. Only parse the pinned files, and reject any other layout.
TRAILER = re.compile(
    rb"trailer\s*<</Size (\d+)/Root \d+ 0 R\s*"
    rb"/Info (\d+) 0 R\s*"
    rb"/ID\s*\[\s*<([0-9A-F]{32})>\s*<([0-9A-F]{32})>\s*\]\s*"
    rb"/DocChecksum /([0-9A-F]{32})\s*>>\s*startxref\s+(\d+)\s+%%EOF\s*"
)
INFO = re.compile(
    rb"(\d+) 0 obj\s*<</Creator<FEFF([0-9A-F]+)>\s*"
    rb"/Producer<FEFF([0-9A-F]+)>\s*"
    rb"/CreationDate\(([^()]+)\)>>\s*endobj\s*"
)


def read_pdf(path: Path, example: Example) -> tuple[Info, str]:
    check(path.is_file(), "missing or non-regular PDF file")
    with path.open("rb") as stream:
        raw = stream.read(example.size + 1)
    check(len(raw) == example.size, "file size mismatch")
    actual = hashlib.sha256(raw).hexdigest()
    check(actual == example.sha256, f"SHA-256 mismatch (got {actual})")

    offset = raw.rfind(b"trailer")
    trailer = TRAILER.fullmatch(raw, offset)
    if trailer is None:
        raise ValueError("invalid PDF trailer")
    count, ref, first, second, checksum, xref = trailer.groups()
    identifier = first.decode("ascii")
    check(first == second and identifier == example.identifier, "unexpected /ID pair")
    check(checksum.decode("ascii") == example.checksum, "unexpected /DocChecksum")
    check_digests("/DocChecksum", example.checksum, raw[:offset])

    table = raw[int(xref) : offset].splitlines()
    check(table[:2] == [b"xref", b"0 " + count], "unexpected xref header")
    check(len(table) == int(count) + 2 and int(ref) < int(count), "invalid xref size")
    entry = table[2 + int(ref)].split()
    check(entry[1:] == [b"00000", b"n"], "invalid /Info reference")
    obj = INFO.match(raw, int(entry[0]))
    if obj is None or obj[1] != ref:
        raise ValueError("invalid /Info dictionary")

    def decode_text(value: bytes) -> str:
        return bytes.fromhex(value.decode("ascii")).decode("utf-16-be")

    info = Info(decode_text(obj[2]), decode_text(obj[3]), obj[4].decode("ascii"))
    check(info == example.info, "/Info metadata mismatch")
    print(f"  {len(raw)} bytes   SHA-256 {actual}")
    print(f"  /DocChecksum {example.checksum}   bytes [0, {offset})")
    return info, identifier


def check_example(example: Example, info: Info, identifier: str) -> None:
    date = datetime.strptime(info.date.replace("'", ""), "D:%Y%m%d%H%M%S%z")
    check(date.timestamp() == example.seconds, "/CreationDate and UTC seconds disagree")
    millis = (1000 * example.tick) // 64
    check(
        0 <= example.tick < 64 and millis * 1_000_000 == example.nanoseconds,
        "timestamp does not match the stated 64 Hz tick",
    )
    tokens = re.fullmatch(
        r"file:///d:/tmp/sv([0-9a-p]{1,3})\.tmp/sv([0-9a-p]{1,3})\.tmp", example.url
    )
    if tokens is None:
        raise ValueError("unexpected temporary URL")
    directory, file_slot = (int(token, 26) for token in tokens.groups())
    delta = (file_slot - directory) % (26**3)
    check((directory, file_slot, delta) == example.slots, "base-26 slot mismatch")

    # PDFWriterImpl::setDocInfo makes three MD5 updates. Only Creator and
    # Producer are present among the six optional text fields in these files.
    text = "".join(
        "FEFF" + s.encode("utf-16-be").hex().upper() for s in (info.creator, info.producer)
    )
    check_digests(
        "/ID",
        identifier,
        struct.pack("<II", example.seconds, example.nanoseconds),
        example.url.encode("utf-16-le"),
        (text + info.date).encode("ascii"),
    )
    print(f"  {info.creator} | {info.producer} | {info.date}")
    print(f"  {example.url}   slots {directory} -> {file_slot}   k={delta}")
    print(
        f"  TimeValue ({example.seconds}, {example.nanoseconds})   "
        f"tick {example.tick} at 64 Hz ({millis} ms)"
    )
    print(f"  PASS  /ID = RFC 1321 = sal3.dll = {identifier}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--pdf-dir", type=Path, metavar="DIR", help="check known filenames in DIR (one or more)"
    )
    mode.add_argument(
        "--no-pdfs",
        action="store_true",
        help="check the embedded examples without reading PDF files",
    )
    args = parser.parse_args()
    try:
        self_test()
    except ValueError as exc:
        print(f"Self-test failed: {exc}", file=sys.stderr)
        return 1
    print("PASS  MD5 streaming self-test, lengths 0..139 (tdf#114939)")
    folder = None
    if args.no_pdfs:
        print("Embedded examples only. No PDF files checked.")
    else:
        folder = args.pdf_dir or Path(__file__).resolve().parent / "pdfs"
        if not folder.is_dir():
            parser.error(f"PDF directory unavailable: {folder}")

    passed = selected = 0
    for example in EXAMPLES:
        print(f"[{example.tag}] {example.filename}")
        try:
            if folder is None:
                info, identifier = example.info, example.identifier
            else:
                path = folder / example.filename
                if args.pdf_dir is not None:
                    try:
                        path.lstat()
                    except FileNotFoundError:
                        print("  SKIP  absent")
                        continue
                info, identifier = read_pdf(path, example)
            check_example(example, info, identifier)
        except (OSError, ValueError) as exc:
            print(f"  FAIL  {example.tag}: {exc}", file=sys.stderr)
        else:
            passed += 1
        selected += 1

    if not selected:
        print("No recognized PDF filenames found.", file=sys.stderr)
        return 1
    print(f"{passed}/{selected} IDs, {128 * passed}/{128 * selected} bits verified")
    return 0 if passed == selected else 1


if __name__ == "__main__":
    sys.exit(main())
