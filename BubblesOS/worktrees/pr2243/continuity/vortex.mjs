// Matched steady runs. Pressure is a diagnostic, never an extra wattage term.
const fields = [
  ['core', 'Core depth (m)', .1, .3],
  ['tap', 'Tap depth (m)', .25, .45],
  ['pressure', 'Gauge (kPa)', 2.2, 3.9],
  ['primary', 'Primary (W)', 4.4, 4.3],
  ['secondary', 'Secondary (W)', .8, 1.1],
  ['aux', 'Auxiliary (W)', .15, .17],
  ['pump', 'Pump (W)', 0, 0],
  ['error', '± error (W)', .05, .05]
];

export function compareDepth(head, flow, a, b) {
  const hydraulic = 9.81 * head * flow;
  if (![head, flow, hydraulic].every(x => Number.isFinite(x) && x > 0))
    throw Error('Enter positive total head and flow.');
  function run(x) {
    for (const [key, title] of fields) {
      const min = key === 'pressure' ? -90 : 0;
      const max = key === 'pressure' ? 1000 : ['core','tap'].includes(key) ? 100 : Infinity;
      if (!Number.isFinite(x[key]) || x[key] < min || x[key] > max)
        throw Error('Check ' + title + '. Minimum ' + min + (max === Infinity ? '.' : ', maximum ' + max + '.'));
    }
    const gross = x.primary + x.secondary;
    if (gross > hydraulic) throw Error('Combined output exceeds hydraulic input. Check units and head.');
    if (x.pump && x.pump < hydraulic) throw Error('Check full recirculation pump input.');
    return {net:gross-x.aux-x.pump, reference:9.81*x.tap,
      ppm:x.pressure/2.2, elastic:x.pressure**2/4400};
  }
  const shallow = run(a), deep = run(b);
  if (a.core >= b.core) throw Error('Enter the shallower vortex on the left.');
  if (Boolean(a.pump) !== Boolean(b.pump)) throw Error('Use the same supply type for both runs.');
  const delta = deep.net - shallow.net, bound = a.error + b.error;
  if (![delta,bound].every(Number.isFinite)) throw Error('Check power and error values.');
  const margin = Math.max(Math.abs(shallow.net),Math.abs(deep.net),bound)*1e-14;
  const result = delta > bound+margin ? 'Gain' : delta < -bound-margin ? 'Loss' : 'Unresolved';
  return {hydraulic,shallow,deep,delta,bound,result};
}

function mount(panel) {
  function add(parent, tag, text) {
    const node = document.createElement(tag);
    node.textContent = text;
    parent.append(node);
    return node;
  }
  add(panel,'p','Synthetic example. Compare steady runs at the same flow, head, turbine setup and load. Values stay on this page.');
  add(panel,'p','Use the level difference between open reservoirs for head. Measure air-core depth and submerged tap depth from the outer surface. Enter gauge pressure measured at the tap.');
  const controls = add(panel,'div','');
  controls.className = 'controls';
  function number(parent,title,value) {
    const input = add(parent,'input','');
    input.type = 'number';
    input.step = 'any';
    input.value = value;
    input.setAttribute('aria-label',title);
    return input;
  }
  const head = number(add(controls,'label','Total head (m)'),'Total head (m)',1);
  const flow = number(add(controls,'label','Flow (L/s)'),'Flow (L/s)',1);
  const grid = add(panel,'div','');
  grid.className = 'pair';
  for (const name of ['Reading','Shallow','Deep']) add(grid,'strong',name);
  const inputs = fields.map(([key,title,a,b]) => {
    add(grid,'span',title);
    return [key,number(grid,'Shallow '+title,a),number(grid,'Deep '+title,b)];
  });
  const output = add(panel,'output','');
  const read = i => Object.fromEntries(inputs.map(row => [row[0],row[i].valueAsNumber]));
  const fmt = x => Number(x.toPrecision(5));
  function draw() {
    try {
      const r = compareDepth(head.valueAsNumber,flow.valueAsNumber,read(1),read(2));
      const pair = key => fmt(r.shallow[key])+' → '+fmt(r.deep[key]);
      output.textContent = [
        r.result+' · Net change '+fmt(r.delta)+' W ± '+fmt(r.bound)+' W',
        'Hydraulic input per run · '+fmt(r.hydraulic)+' W',
        'Net power · '+pair('net')+' W',
        'Still-water reference · '+pair('reference')+' kPa',
        'Compression · '+pair('ppm')+' ppm',
        'Elastic energy · '+pair('elastic')+' mJ/L'
      ].join('\n');
    } catch (error) { output.textContent = error.message; }
  }
  panel.addEventListener('input',draw);
  draw();
  add(panel,'p','Net power subtracts pump and auxiliary costs. A change within the two error bounds added together is unresolved. Compression uses a water bulk modulus of 2.2 GPa. Stored energy is excluded from continuous power. A gain alone cannot identify its cause.');
  const link = add(panel,'a','Measurement guide and Python comparison');
  link.href = 'https://github.com/www-infinity4/awesome-free-ai-apis/tree/6e39ec97f17aa0e3e7f60114529000f00785cacf/scripts/vortex_systems';
}
if (typeof document !== 'undefined') {
  const panel = document.querySelector('details.vortex');
  if (panel) mount(panel);
}
