"""Offline Bubbles checkpoint queue. Requires Python 3.10+ and cryptography."""
import argparse
import hashlib
import os
from pathlib import Path
import secrets
import tempfile

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

LIMIT = 4 * 1024 * 1024
VERSION = b"omni-backup-v1"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(path, limit):
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError("oversize input")
    return data


def publish(path, data):
    # Atomic replacement within the same filesystem.
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        tmp = Path(stream.name)
        try:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
            stream.close()
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)


def enqueue(source, key, queue):
    data = read(source, LIMIT)
    nonce = secrets.token_bytes(12)
    blob = nonce + AESGCM(key).encrypt(nonce, data, VERSION)
    pin = digest(blob)
    publish(queue / (pin + ".pending"), blob)
    return pin


def xor(left, right):
    return bytes(a ^ b for a, b in zip(left, right, strict=True))


def split(blob):
    half = (len(blob) + 1) // 2
    a, b = blob[:half], blob[half:].ljust(half, b"\0")
    return a, b, xor(a, b)


def validate(peers):
    roots = [p.resolve() for p in peers]
    if len(set(roots)) != 3 or len(roots) != 3:
        raise ValueError("use three distinct directories")
    if any(a in b.parents for a in roots for b in roots):
        raise ValueError("nested destinations")


def flush(queue, peers):
    validate(peers)
    pending = 0
    for item in sorted(queue.glob("*.pending")):
        blob = read(item, LIMIT + 28)
        pin = digest(blob)
        if pin != item.stem:
            raise ValueError("damaged pending snapshot")
        count = 0
        for i, (peer, part) in enumerate(zip(peers, split(blob))):
            path = peer / f"{pin}.{i}"
            try:
                # Never create a missing mount point on the phone.
                publish(path, part)
                if read(path, len(part)) == part:
                    count += 1
            except (OSError, ValueError):
                continue
        print(pin, count, "of 3 verified")
        if count == 3:
            item.unlink()
        else:
            pending += 1
    return pending


def recover(pin, key, peers):
    validate(peers)
    if len(pin) != 64 or any(c not in "0123456789abcdef" for c in pin):
        raise ValueError("invalid snapshot ID")
    parts = {}
    for i, peer in enumerate(peers):
        try:
            parts[i] = read(peer / f"{pin}.{i}", (LIMIT + 28) // 2)
        except (OSError, ValueError):
            continue
    for i, j in ((0, 1), (0, 2), (1, 2)):
        if i not in parts or j not in parts:
            continue
        a, b = parts[i], parts[j]
        if len(a) != len(b):
            continue
        if j == 2:
            a, b = (a, xor(a, b)) if i == 0 else (xor(a, b), a)
        padded = a + b
        for blob in (padded, padded[:-1]):
            if digest(blob) == pin:
                return AESGCM(key).decrypt(blob[:12], blob[12:], VERSION)
    raise ValueError("need two intact shards for this snapshot")


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="op", required=True)
    for name, fields in {"keygen": "key", "queue": "key source queue",
                         "flush": "queue", "restore": "key pin output"}.items():
        cmd = commands.add_parser(name)
        for field in fields.split():
            cmd.add_argument(field, type=str if field == "pin" else Path)
        if name in ("flush", "restore"):
            cmd.add_argument("peers", nargs=3, type=Path)
    args = parser.parse_args()
    if args.op == "keygen":
        with args.key.open("xb") as stream:
            stream.write(secrets.token_bytes(32))
    elif args.op == "flush":
        if not args.queue.is_dir():
            parser.error("queue directory unavailable")
        return 2 if flush(args.queue, args.peers) else 0
    else:
        key = read(args.key, 32)
        if len(key) != 32:
            parser.error("expected a 32-byte recovery key")
        if args.op == "queue":
            print(enqueue(args.source, key, args.queue))
        else:
            data = recover(args.pin, key, args.peers)
            with args.output.open("xb") as stream:
                stream.write(data)


if __name__ == "__main__":
    raise SystemExit(main())
