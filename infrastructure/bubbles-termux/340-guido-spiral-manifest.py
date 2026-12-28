"""Script 340: bounded symbolic appendage manifest. No hardware or tools."""
import argparse
from dataclasses import dataclass, asdict
import hashlib
import json

@dataclass(frozen=True)
class Template:
    template_id: str = "guido.symbolic.appendage.v1"
    capabilities: tuple = ("symbolic_grasp", "symbolic_place", "symbolic_handoff")

TEMPLATE = Template()

@dataclass(frozen=True)
class Node:
    node_id: str
    parent_id: str | None
    template_id: str
    depth: int
    angle_index: int
    phase_index: int
    order: int
    status: str = "planned"
    lease: None = None

def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",",":"), ensure_ascii=True)

def budget(depth,width,max_depth,max_branching,max_nodes):
    for value in (depth,width,max_depth,max_branching,max_nodes):
        if type(value) is not int:
            raise ValueError("Integer budgets required")
    if not 0 <= depth <= max_depth <= 5:
        raise ValueError("Depth budget exceeded")
    if not 1 <= width <= max_branching <= 3:
        raise ValueError("Branching budget exceeded")
    if not 1 <= max_nodes <= 364:
        raise ValueError("Node budget outside hard ceiling")
    count=sum(width**level for level in range(depth+1))
    if count>max_nodes:
        raise ValueError("Node budget exceeded before expansion")
    return count

def instance_id(plan_id,path):
    return plan_id+":"+path

def generate(depth=4,width=2,*,max_depth=5,max_branching=3,max_nodes=364,scope="demo"):
    count=budget(depth,width,max_depth,max_branching,max_nodes)
    if not isinstance(scope,str) or not scope or len(scope)>80 or not scope.isascii():
        raise ValueError("Invalid scope")
    config={"depth":depth,"width":width,"max_depth":max_depth,
            "max_branching":max_branching,"max_nodes":max_nodes,"scope":scope}
    identity={"config":config,"template":asdict(TEMPLATE)}
    plan_id=hashlib.sha256(canonical(identity).encode()).hexdigest()
    root=Node(instance_id(plan_id,"root"),None,TEMPLATE.template_id,0,0,0,0)
    nodes=[root]
    frontier=[(root,"root")]
    for level in range(1,depth+1):
        following=[]
        for parent,path in frontier:
            for slot in range(width):
                child_path=path+"."+str(slot)
                child=Node(instance_id(plan_id,child_path),parent.node_id,
                           TEMPLATE.template_id,level,slot,(parent.phase_index+slot+1)%12,len(nodes))
                nodes.append(child)
                following.append((child,child_path))
        frontier=following
    manifest={"schema":1,"mode":"dry_run","plan_id":plan_id,**identity,
              "node_count":count,"counts_per_level":[width**i for i in range(depth+1)],
              "nodes":[asdict(n) for n in nodes]}
    verify(manifest)
    return manifest

def verify(m):
    c=m["config"]
    depth,width=c["depth"],c["width"]
    count=budget(depth,width,c["max_depth"],c["max_branching"],c["max_nodes"])
    if m["schema"]!=1 or m["mode"]!="dry_run" or canonical(m["template"])!=canonical(asdict(TEMPLATE)):
        raise ValueError("Invalid template or mode")
    expected_id=hashlib.sha256(canonical({"config":c,"template":m["template"]}).encode()).hexdigest()
    if m["plan_id"]!=expected_id:
        raise ValueError("Plan identity mismatch")
    nodes=m["nodes"]
    if len(nodes)!=count or m["node_count"]!=count:
        raise ValueError("Count mismatch")
    counts=[0]*(depth+1)
    by_id={}
    children={}
    for order,n in enumerate(nodes):
        if n["node_id"] in by_id or n["order"]!=order or n["template_id"]!=TEMPLATE.template_id:
            raise ValueError("Duplicate or invalid instance")
        if n["status"]!="planned" or n["lease"] is not None or not 0<=n["depth"]<=depth:
            raise ValueError("Invalid instance state")
        if order==0:
            if n["node_id"]!=instance_id(expected_id,"root") or n["parent_id"] is not None or n["depth"]!=0 or n["angle_index"]!=0 or n["phase_index"]!=0:
                raise ValueError("Invalid root")
        else:
            parent=by_id.get(n["parent_id"])
            if parent is None or n["depth"]!=parent["depth"]+1:
                raise ValueError("Missing parent, cycle or depth violation")
            slot=n["angle_index"]
            if type(slot) is not int or not 0<=slot<width or n["node_id"]!=parent["node_id"]+"."+str(slot):
                raise ValueError("Invalid branch identity")
            if n["phase_index"]!=(parent["phase_index"]+slot+1)%12:
                raise ValueError("Phase metadata mismatch")
            children.setdefault(parent["node_id"],[]).append(slot)
        counts[n["depth"]]+=1
        by_id[n["node_id"]]=n
    for n in nodes:
        slots=children.get(n["node_id"],[])
        if slots!=list(range(width if n["depth"]<depth else 0)):
            raise ValueError("Branch cardinality mismatch")
    if counts!=[width**i for i in range(depth+1)] or counts!=m["counts_per_level"]:
        raise ValueError("Level count mismatch")
    return hashlib.sha256(canonical(m).encode()).hexdigest()

def self_test():
    from copy import deepcopy
    from compound_execution import compile_expression
    for depth in range(6):
        for width in range(1,4):
            m=generate(depth,width)
            assert canonical(m)==canonical(generate(depth,width))
            assert verify(m)==verify(json.loads(canonical(m)))
            assert compile_expression("+".join(map(str,m["counts_per_level"])))["answer"]==m["node_count"]
    assert generate(4,2)["node_count"]==31
    assert generate(5,3)["node_count"]==364
    for args in ({"depth":6},{"width":4},{"max_nodes":30},{"max_branching":1},{"max_depth":3}):
        try: generate(**args)
        except ValueError: pass
        else: raise AssertionError("Budget violation accepted")
    original=generate()
    for field,value in (("parent_id","missing"),("node_id",original["nodes"][0]["node_id"]),
                        ("depth",0),("angle_index",3),("phase_index",99),("status","running"),
                        ("lease","active"),("order",99)):
        bad=deepcopy(original)
        bad["nodes"][1][field]=value
        try: verify(bad)
        except ValueError: pass
        else: raise AssertionError("Corruption accepted: "+field)
    print("PASS: 18 configurations, deterministic JSON and Guido counts")
    print("PASS: 5 budget rejections, 8 corrupted manifests rejected")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--depth",type=int,default=4)
    p.add_argument("--width",type=int,default=2)
    p.add_argument("--max-depth",type=int,default=5)
    p.add_argument("--max-branching",type=int,default=3)
    p.add_argument("--max-nodes",type=int,default=364)
    p.add_argument("--scope",default="demo")
    p.add_argument("--manifest",default="guido_spiral_manifest.json")
    p.add_argument("--test",action="store_true")
    args=p.parse_args()
    if args.test: self_test()
    m=generate(args.depth,args.width,max_depth=args.max_depth,max_branching=args.max_branching,
               max_nodes=args.max_nodes,scope=args.scope)
    from pathlib import Path
    path=Path(args.manifest)
    raw=(json.dumps(m,indent=2,sort_keys=True)+"\n").encode()
    if path.exists():
        if path.read_bytes()!=raw: raise SystemExit("Manifest exists with different contents; choose another path")
    else:
        with path.open("xb") as f: f.write(raw)
    print("DRY RUN:",m["counts_per_level"],"TOTAL:",m["node_count"])
    print("MANIFEST SHA256:",hashlib.sha256(raw).hexdigest())
    print("MANIFEST:",path)
    print("No tools, workers, gases or physical motion activated.")

if __name__=="__main__":
    main()
