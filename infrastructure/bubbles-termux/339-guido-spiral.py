"""Script 339: recursive symbolic appendage templates, not a physical model."""
from dataclasses import dataclass
from math import cos, sin, pi
from compound_execution import compile_expression

@dataclass(frozen=True)
class Branch:
    name: str
    parent: str | None
    depth: int
    x: float
    y: float

def expand(depth=4, width=2):
    if type(depth) is not int or not 0 <= depth <= 5:
        raise ValueError("Depth outside simulation budget")
    if type(width) is not int or not 1 <= width <= 3:
        raise ValueError("Width outside simulation budget")
    nodes=[Branch("root",None,0,0.0,0.0)]
    frontier=nodes[:]
    for level in range(1,depth+1):
        next_level=[]
        for parent in frontier:
            for i in range(width):
                angle=(level*0.7+i*2*pi/width)
                child=Branch(parent.name+"."+str(i),parent.name,level,
                             parent.x+cos(angle),parent.y+sin(angle))
                next_level.append(child)
        nodes.extend(next_level)
        frontier=next_level
    return nodes

def verify(nodes,depth,width):
    counts=[sum(n.depth==level for n in nodes) for level in range(depth+1)]
    expected=[width**level for level in range(depth+1)]
    if counts!=expected:
        raise ValueError("Branch count mismatch")
    index={n.name:n for n in nodes}
    if len(index)!=len(nodes):
        raise ValueError("Duplicate branch")
    for n in nodes:
        if n.depth==0:
            if n.name!="root" or n.parent is not None:
                raise ValueError("Invalid root")
        elif n.parent not in index or index[n.parent].depth!=n.depth-1:
            raise ValueError("Invalid ancestry")
    result=compile_expression("+".join(map(str,counts)))
    if result["answer"]!=len(nodes):
        raise ValueError("Guido inventory mismatch")
    return result["seal"]

def main():
    tests=0
    for depth in range(6):
        for width in range(1,4):
            nodes=expand(depth,width)
            verify(nodes,depth,width)
            tests+=1
    print("[PINK] PASS:",tests,"symbolic branch configurations")
    nodes=expand(4,2)
    seal=verify(nodes,4,2)
    for level in range(5):
        print("[GREEN] LEVEL",level,"BRANCHES",sum(n.depth==level for n in nodes))
    print("[BLACK] TOTAL:",len(nodes))
    print("[BLACK] GUIDO INVENTORY SEAL:",seal)
    print("SYMBOLIC SIMULATION ONLY; no gas, hardware, or physical motion.")

if __name__=="__main__":
    main()
