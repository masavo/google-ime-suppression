"""Inspect candidates from the running Google Japanese Input converter on macOS."""

import argparse
import ctypes
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory


def load_connection(build_directory):
    library = Path(build_directory) / "converter_connection.dylib"
    source = Path(__file__).with_name("converter_connection.c")
    subprocess.run(["clang", "-Wall", "-Wextra", "-dynamiclib", str(source), "-o", str(library)], check=True)
    connection = ctypes.CDLL(str(library))
    connection.convert_request.argtypes = [
        ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_void_p),
        ctypes.POINTER(ctypes.c_size_t),
    ]
    return connection


libc = ctypes.CDLL(None)
libc.free.argtypes = [ctypes.c_void_p]
libc.free.restype = None


def varint(value):
    encoded = bytearray()
    while value >= 128:
        encoded.append((value & 127) | 128)
        value >>= 7
    encoded.append(value)
    return bytes(encoded)


def field(number, value):
    if isinstance(value, int):
        return varint(number << 3) + varint(value)
    return varint(number << 3 | 2) + varint(len(value)) + value


def parse(data):
    index = 0

    def read_varint():
        nonlocal index
        value = 0
        for shift in range(0, 70, 7):
            byte = data[index]
            index += 1
            value |= (byte & 127) << shift
            if byte < 128:
                return value
        raise ValueError("Invalid varint")

    def fields(end_group=None):
        nonlocal index
        result = defaultdict(list)
        while index < len(data):
            tag = read_varint()
            number, wire = tag >> 3, tag & 7
            if wire == 0:
                value = read_varint()
            elif wire in (1, 2, 5):
                length = read_varint() if wire == 2 else {1: 8, 5: 4}[wire]
                value = data[index:index + length]
                index += length
                if len(value) != length:
                    raise ValueError("Truncated field")
            elif wire == 3:
                value = fields(number)
            elif wire == 4 and number == end_group:
                return result
            else:
                raise ValueError(f"Unexpected wire type {wire}")
            result[number].append(value)
        if end_group is not None:
            raise ValueError("Unterminated group")
        return result

    return fields()


def send(connection, command, session=None, key=None):
    request = field(1, command)
    if session is not None:
        request += field(2, session)
    if key is not None:
        request += field(3, key)
    response = ctypes.c_void_p()
    size = ctypes.c_size_t()
    status = connection.convert_request(request, len(request), ctypes.byref(response), ctypes.byref(size))
    if status:
        raise RuntimeError(f"Google Japanese Input IPC returned {status}")
    try:
        output = parse(ctypes.string_at(response, size.value))
    finally:
        libc.free(response)
    if output.get(11, [0])[0] != 0:
        raise RuntimeError(f"Google Japanese Input rejected command {command}")
    return output


def check(connection, romanized, reading, forbidden, desired):
    session = send(connection, 1)[1][0]
    try:
        send(connection, 3, session, field(3, 2) + field(7, 1) + field(9, 1))
        for char in romanized:
            output = send(connection, 3, session, field(1, ord(char)) + field(7, 1) + field(9, 1))
        composed = "".join(segment[4][0].decode() for segment in parse(output[5][0])[2])
        if composed != reading:
            raise RuntimeError(f"Expected {reading}, composed {composed}")
        candidates = []
        for _ in range(2):
            output = send(connection, 3, session, field(3, 4) + field(7, 1) + field(9, 1))
            window = parse(output[6][0]) if output[6] else None
            if output[14]:
                candidate_list = parse(output[14][0])
                if candidate_list.get(3, [0])[0] != 0:
                    continue
                candidates = [parse(candidate)[4][0].decode() for candidate in candidate_list[2]]
            if window and window.get(11, [0])[0] == 0 and window[2][0] > 0:
                break
        else:
            raise RuntimeError(f"No conversion candidate window for {reading}")
        visible = [candidate[5][0].decode() for candidate in window[3]]
        if not visible or not set(visible).issubset(candidates) or len(candidates) < window[2][0]:
            raise RuntimeError(f"Incomplete conversion list for {reading}")
        excluded = forbidden not in candidates
        retained = desired in candidates
        print(f"{reading}: {len(candidates)} candidates ({window[2][0]} main)")
        print(f"  {forbidden} excluded: {excluded}; {desired} present: {retained}")
        print("  " + " / ".join(candidates))
        return excluded and retained
    finally:
        send(connection, 2, session)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--case", action="append", required=True, nargs=4,
        metavar=("ROMAJI", "READING", "EXCLUDE", "KEEP"),
    )
    checks = parser.parse_args().case
    if sys.platform != "darwin":
        parser.error("This tool requires macOS.")
    for romanized, reading, excluded, retained in checks:
        if not re.fullmatch(r"[a-z]+", romanized):
            parser.error("ROMAJI must contain lowercase ASCII letters.")
        if not reading or not excluded or not retained or excluded == retained:
            parser.error("Specify a reading and two distinct, nonempty candidate strings.")

    try:
        with TemporaryDirectory(prefix="google-ime-check-") as build_directory:
            connection = load_connection(build_directory)
            results = [check(connection, *case) for case in checks]
    except (OSError, subprocess.CalledProcessError, RuntimeError, ValueError, IndexError) as error:
        print(f"Candidate verification failed: {error}", file=sys.stderr)
        return 2
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
