const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync('bubbles-ai.js', 'utf8');

function fixture(readback) {
  const control = () => ({dataset:{}, setAttribute(){}, addEventListener(){}});
  const topButton = control();
  const status = control();
  const quickButton = control();
  const view = {
    approveChatGPT: async () => ({enabled:true}),
    checkChatGPT: async () => readback
  };
  const start = source.indexOf(" const topButton=document.getElementById('bubblesChatGPTTopAccess')");
  const end = source.indexOf(" quickButton.addEventListener('click'", start);
  const grant = vm.runInNewContext(source.slice(start, end) + '\ngrantBridge', {
    document:{getElementById:()=>topButton}, create:()=>status,
    loadBrowser:async()=>view, quickButton, quickState:control()
  });
  return {grant, topButton, quickButton, status};
}

test('the top button shows the verified expiration alongside the chat control', async () => {
  const f = fixture({enabled:true, expiresAt:Date.now()+60000});
  await f.grant();
  assert.match(f.status.textContent, /connected until/);
  assert.equal(f.topButton.textContent, f.quickButton.textContent);
  assert.equal(f.topButton.dataset.connected, 'true');
  assert.equal(f.quickButton.dataset.connected, 'true');
});

test('a click alone or an expired readback cannot display a connected grant', async () => {
  for (const readback of [{enabled:false}, {enabled:true,expiresAt:Date.now()-1}]) {
    const f = fixture(readback);
    await f.grant();
    assert.equal(f.topButton.dataset.connected, 'false');
    assert.equal(f.topButton.disabled, false);
    assert.doesNotMatch(f.status.textContent,/connected until/);
  }
});
