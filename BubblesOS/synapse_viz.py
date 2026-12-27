#!/usr/bin/env python3
"""Synapse vector visualizer: nodes light only when pinged by a lit node.
Quantum layer: each node carries a phase; ping amplitude interferes.
Writes synapse_viz.html, open in any browser. Stdlib only."""
import json, math, random
random.seed(54)
N = 90
nodes = []
for i in range(N):
    a = random.uniform(0, 2*math.pi); r = random.uniform(0.08, 0.46)
    nodes.append({'x': .5+r*math.cos(a), 'y': .5+r*math.sin(a),
                  'phase': random.uniform(0, 2*math.pi),
                  'color': ['red','blue','yellow','green','purple','orange','pink'][i % 7]})
edges = []
for i in range(N):
    dists = sorted(range(N), key=lambda j: (nodes[i]['x']-nodes[j]['x'])**2 +
                   (nodes[i]['y']-nodes[j]['y'])**2)
    for j in dists[1:4]:
        if i < j:
            w = round(math.cos(nodes[i]['phase']-nodes[j]['phase']), 3)
            edges.append({'a': i, 'b': j, 'w': w})
html = """<!doctype html><meta charset=utf-8>
<title>Bubbles Synapse Vector Map</title>
<body style="margin:0;background:#05070d;overflow:hidden">
<canvas id=c></canvas>
<div style="position:fixed;left:12px;top:10px;color:#cfe;font:14px system-ui">
Bubbles synapse vector map — nodes light only when pinged by a lit node.
Click a node to ping it. Edge brightness = phase interference cos(Δφ).</div>
<script>
const NODES=__NODES__, EDGES=__EDGES__;
const cv=document.getElementById('c'), ctx=cv.getContext('2d');
let W,H; function rs(){W=cv.width=innerWidth;H=cv.height=innerHeight} rs(); addEventListener('resize',rs);
const COLORS={red:'#ff4d5e',blue:'#4da3ff',yellow:'#ffd84d',green:'#4dff88',purple:'#b44dff',orange:'#ff9a4d',pink:'#ff7ad9'};
let lit=new Float32Array(NODES.length), pings=[];
function ping(i,amp){ if(amp<0.05) return; lit[i]=Math.min(1,lit[i]+amp);
  for(const e of EDGES){ let j=e.a===i?e.b:e.b===i?e.a:-1;
    if(j>=0) pings.push({from:i,to:j,t:0,amp:amp*Math.abs(e.w)*0.75}); } }
cv.onclick=e=>{ let best=-1,bd=1e9;
  NODES.forEach((n,i)=>{let d=(n.x*W-e.clientX)**2+(n.y*H-e.clientY)**2;
    if(d<bd){bd=d;best=i}});
  ping(best,1); };
setInterval(()=>ping(Math.floor(Math.random()*NODES.length),0.9),1400);
function frame(){ ctx.fillStyle='rgba(5,7,13,0.35)'; ctx.fillRect(0,0,W,H);
  for(const e of EDGES){ const a=NODES[e.a],b=NODES[e.b];
    const glow=Math.max(lit[e.a],lit[e.b])*Math.abs(e.w);
    ctx.strokeStyle=`rgba(120,170,255,${0.05+glow*0.5})`; ctx.lineWidth=1;
    ctx.beginPath();ctx.moveTo(a.x*W,a.y*H);ctx.lineTo(b.x*W,b.y*H);ctx.stroke(); }
  pings=pings.filter(p=>p.t<=1);
  for(const p of pings){ p.t+=0.045; const a=NODES[p.from],b=NODES[p.to];
    const x=(a.x+(b.x-a.x)*p.t)*W, y=(a.y+(b.y-a.y)*p.t)*H;
    ctx.fillStyle='rgba(255,255,255,0.95)'; ctx.beginPath();
    ctx.arc(x,y,2.4,0,7); ctx.fill();
    if(p.t>=1) ping(p.to,p.amp); }
  NODES.forEach((n,i)=>{ lit[i]*=0.965; const r=2.5+lit[i]*7;
    ctx.fillStyle=COLORS[n.color]; ctx.globalAlpha=0.25+lit[i]*0.75;
    ctx.beginPath();ctx.arc(n.x*W,n.y*H,r,0,7);ctx.fill(); ctx.globalAlpha=1; });
  requestAnimationFrame(frame); }
frame();
</script>"""
html = html.replace('__NODES__', json.dumps(nodes)).replace('__EDGES__', json.dumps(edges))
open('synapse_viz.html', 'w').write(html)
print('nodes', N, 'edges', len(edges), 'wrote synapse_viz.html')
