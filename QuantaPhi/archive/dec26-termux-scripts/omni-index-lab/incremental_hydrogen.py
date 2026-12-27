import hashlib

def sha(data):
    return hashlib.sha256(data).digest()

class HydrogenTree:

    def __init__(self,leaves):

        if not leaves:
            raise ValueError("Empty tree")

        self.levels = [list(leaves)]

        while len(self.levels[-1])>1:

            level = self.levels[-1]

            parents = []

            for i in range(0,len(level),2):

                right = min(i+1,len(level)-1)

                parents.append(
                    sha(
                        b"\x01"+
                        level[i]+level[right]
                    )
                )

            self.levels.append(parents)

    def root(self):
        return self.levels[-1][0].hex()

    def update(self,index,value):

        if not 0<=index<len(self.levels[0]):
            raise IndexError(index)

        if not isinstance(value,bytes) or len(value)!=32:
            raise ValueError("Invalid leaf hash")

        self.levels[0][index] = value
        calculations = 0

        for depth in range(len(self.levels)-1):

            level = self.levels[depth]

            left = (index//2)*2
            right = min(left+1,len(level)-1)

            parent = sha(
                b"\x01"+
                level[left]+level[right]
            )

            index //= 2

            self.levels[depth+1][index] = parent
            calculations += 1

        return calculations
