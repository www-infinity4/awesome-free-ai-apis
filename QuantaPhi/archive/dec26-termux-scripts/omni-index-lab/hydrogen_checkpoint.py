import hashlib
import hmac
import os
import struct
import tempfile
from pathlib import Path

from incremental_hydrogen import HydrogenTree,sha

MAGIC = b"HYDROGEN1"

def save(tree,destination):

    destination = Path(destination)
    destination.parent.mkdir(
        parents=True,exist_ok=True
    )

    checksum = hashlib.sha256()

    fd,temp = tempfile.mkstemp(
        dir=destination.parent
    )

    try:
        with os.fdopen(fd,"wb") as f:

            def write(data):
                checksum.update(data)
                f.write(data)

            write(MAGIC)
            write(struct.pack(
                ">I",len(tree.levels)
            ))

            for level in tree.levels:

                write(struct.pack(
                    ">Q",len(level)
                ))

                for value in level:
                    write(value)

            f.write(checksum.digest())
            f.flush()
            os.fsync(f.fileno())

        os.replace(temp,destination)

    finally:
        if os.path.exists(temp):
            os.unlink(temp)

    return destination.stat().st_size

def load(source,trusted_root):

    data = Path(source).read_bytes()

    if len(data)<45:
        raise ValueError("Truncated checkpoint")

    payload = memoryview(data)[:-32]

    if not hmac.compare_digest(
        hashlib.sha256(payload).digest(),
        data[-32:]
    ):
        raise ValueError("Checkpoint corruption")

    if bytes(payload[:9])!=MAGIC:
        raise ValueError("Invalid format")

    count = struct.unpack_from(
        ">I",payload,9
    )[0]

    if not 1<=count<=64:
        raise ValueError("Invalid depth")

    offset = 13
    levels = []

    for depth in range(count):

        size = struct.unpack_from(
            ">Q",payload,offset
        )[0]

        offset += 8

        if size<1 or offset+size*32>len(payload):
            raise ValueError("Invalid level size")

        if levels and size!=(len(levels[-1])+1)//2:
            raise ValueError("Invalid hierarchy")

        level = [
            bytes(payload[i:i+32])
            for i in range(
                offset,offset+size*32,32
            )
        ]

        offset += size*32
        levels.append(level)

    if offset!=len(payload) or len(levels[-1])!=1:
        raise ValueError("Invalid checkpoint")

    for lower,upper in zip(levels,levels[1:]):

        for i,parent in enumerate(upper):

            left = i*2
            right = min(left+1,len(lower)-1)

            if sha(b"\x01"+lower[left]+lower[right])!=parent:
                raise ValueError("Invalid branch")

    tree = HydrogenTree.__new__(HydrogenTree)
    tree.levels = levels

    if tree.root()!=trusted_root:
        raise ValueError("Untrusted root")

    return tree
