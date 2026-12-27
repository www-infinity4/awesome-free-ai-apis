// Standalone reference. No task state, credentials or provider calls.
export function matches(rows, query, protocol, local) {
  const term = query.trim().toLowerCase();
  return rows.filter(row =>
    (!local || row.supports_local_endpoints === true) &&
    (!protocol || [row.api_protocol, row.catalog_protocol_group].includes(protocol)) &&
    [row.id, row.name, row.kind, row.category, row.example_model, row.example_base_url]
      .some(value => value?.toLowerCase().includes(term)));
}

function element(tag, text) {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;
  return node;
}

function render(panel, rows) {
  const controls = element('div');
  controls.className = 'controls';
  const search = element('input');
  search.type = 'search';
  const protocol = element('select');
  protocol.add(new Option('All protocols', ''));
  const groups = rows.flatMap(row => [row.api_protocol, row.catalog_protocol_group]).filter(Boolean);
  for (const group of [...new Set(groups)].sort()) protocol.add(new Option(group, group));
  const local = element('input');
  local.type = 'checkbox';
  for (const [title, input] of [['Tool or model', search], ['Protocol or group', protocol], ['Local support only', local]]) {
    const label = element('label', title);
    label.append(input);
    controls.append(label);
  }
  const count = element('p');
  count.setAttribute('role', 'status');
  const results = element('div');
  function draw() {
    const list = matches(rows, search.value, protocol.value, local.checked);
    count.textContent = list.length ? list.length + ' of ' + rows.length + ' setups' : 'No matches. Try another protocol or clear the filters.';
    results.replaceChildren();
    for (const row of list) {
      const item = element('article');
      const details = element('details');
      const support = row.supports_local_endpoints == null ? 'unknown' : row.supports_local_endpoints ? 'yes' : 'no';
      details.append(element('summary', row.name + ' · ' + row.kind),
        element('p', row.api_protocol + ' · Local endpoint support: ' + support),
        element('p', row.how));
      if (row.install_cmd) details.append(element('strong', 'Install'), element('pre', row.install_cmd));
      if (row.required_env.length) details.append(element('p', 'Environment variables: ' + row.required_env.join(', ')));
      details.append(element('strong', 'Example · ' + row.config_format), element('pre', row.config));
      const link = element('a', 'Tool website');
      if (row.website.startsWith('https://')) {
        link.href = row.website;
        link.rel = 'noreferrer';
        details.append(link);
      }
      item.append(details);
      results.append(item);
    }
  }
  controls.addEventListener('input', draw);
  draw();
  panel.append(element('p', 'Examples only. Local support can include cloud examples. Check the destination before use. The LiteLLM group includes direct SDK examples. No installations or endpoint checks run here.'), controls, count, results);
}

if (typeof document !== 'undefined') {
  const panel = document.querySelector('details.doctor:not(.vortex)');
  panel?.addEventListener('toggle', async () => {
    if (!panel.open || panel.dataset.loaded) return;
    panel.dataset.loaded = 'true';
    panel.querySelector('.retry')?.remove();
    const status = element('p', 'Loading setups…');
    panel.append(status);
    try {
      const response = await fetch(new URL('./ai-routing-catalog.json', import.meta.url), {credentials:'omit'});
      if (!response.ok) throw Error('catalog unavailable');
      render(panel, await response.json());
      status.remove();
    } catch {
      status.remove();
      const retry = element('p', 'Catalog unavailable. Close and reopen to retry.');
      retry.className = 'retry';
      panel.append(retry);
      delete panel.dataset.loaded;
    }
  });
}
