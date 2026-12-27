import random
import time

CAPACITY = 10**12
RADIX = 1000

def address(number):
    if not isinstance(number,int):
        raise TypeError("Integer required")

    if not 0 <= number < CAPACITY:
        raise ValueError("Outside address space")

    parts = []

    for _ in range(4):
        number,remainder = divmod(number,RADIX)
        parts.append(f"{remainder:03d}")

    return ".".join(reversed(parts))

def resolve(path):
    parts = path.split(".")

    if len(parts)!=4:
        raise ValueError("Invalid hierarchy")

    number = 0

    for part in parts:

        if (
            len(part)!=3
            or not part.isascii()
            or not part.isdigit()
        ):
            raise ValueError("Invalid segment")

        number = number*RADIX+int(part)

    return number

def examination():

    rng = random.Random(2027)
    total = 1000000
    start = time.perf_counter()

    for i in range(total):

        original = rng.randrange(CAPACITY)
        encoded = address(original)
        restored = resolve(encoded)

        assert restored == original

        if (i+1)%200000==0:
            print("VERIFIED:",i+1,"/",total)

    assert resolve(address(0))==0
    assert resolve(address(CAPACITY-1))==CAPACITY-1

    elapsed = time.perf_counter()-start

    print("=== HIERARCHICAL ADDRESS SPACE ===")
    print("VIRTUAL CAPACITY:",CAPACITY)
    print("LOWEST:",address(0))
    print("HIGHEST:",address(CAPACITY-1))
    print("ROUND TRIPS:",total)
    print("ACCURACY: 100%")
    print("SECONDS:",round(elapsed,4))
    print("ADDRESSES PER SECOND:",
          round(total/elapsed,2))
    print("VERDICT: PASS")

if __name__=="__main__":
    examination()
