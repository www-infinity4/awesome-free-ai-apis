"""Offline Omni 289. Import resolve(), layout(), pack() or unpack()."""
import argparse
import hashlib
import json
from pathlib import Path

SIZES = (53, 6, 2, 19, 74, 35, 3, 8, 41, 48)
SIDE = 17


def index_groups(groups):
    index = {}
    for name, words in groups.items():
        if not isinstance(words, list) or not words or words[0] != name:
            raise ValueError("Start each group with its canonical name")
        for word in words:
            if not isinstance(word, str) or not word.strip() or word.strip().casefold() in index:
                raise ValueError("Empty or overlapping alias")
            index[word.strip().casefold()] = (name, tuple(words))
    return index


INDEX = index_groups(json.loads(Path(__file__).with_name("groups.json").read_text("utf8")))


def resolve(word):
    key = word.strip().casefold()
    if key not in INDEX:
        raise ValueError("Unknown word. See groups.json")
    name, words = INDEX[key]
    return {"group": name, "members": list(words)}


def layout():
    # Increasing square radius, then row and column within each ring.
    cells = sorted(range(SIDE ** 2), key=lambda i: max(abs(v - SIDE // 2)
                                                       for v in divmod(i, SIDE)))
    if sum(SIZES) != len(cells) or min(SIZES) < 1:
        raise ValueError("Invalid layer sizes")
    start = 0
    for layer, size in enumerate(SIZES, 1):
        yield {"layer": layer, "size": size, "cells": cells[start:start + size]}
        start += size


def pack(word):
    data = resolve(word)
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()
    if len(payload) > SIDE ** 2:
        raise ValueError("Group exceeds 289 UTF-8 bytes")
    order = [cell for layer in layout() for cell in layer["cells"]]
    return {"sha256": hashlib.sha256(payload).hexdigest(),
            "records": list(zip(order, payload))}


def unpack(packet):
    order = [cell for layer in layout() for cell in layer["cells"]]
    records = packet["records"]
    by_cell = dict(records)
    if len(records) != len(by_cell) or set(by_cell) != set(order[:len(records)]):
        raise ValueError("Missing, duplicate or invalid cell")
    payload = bytes(by_cell[cell] for cell in order[:len(records)])
    if hashlib.sha256(payload).hexdigest() != packet["sha256"]:
        raise ValueError("Checksum mismatch")
    return json.loads(payload)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("word", nargs="?", default="smart")
    parser.add_argument("--grid", action="store_true")
    parser.add_argument("--packet", action="store_true")
    args = parser.parse_args()
    try:
        packet = pack(args.word)
        result = unpack(packet)
    except ValueError as error:
        parser.error(str(error))
    result.update(side=SIDE, sizes=SIZES, total=sum(SIZES), sha256=packet["sha256"])
    if args.grid:
        result["layers"] = list(layout())
    if args.packet:
        result["packet"] = packet
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
