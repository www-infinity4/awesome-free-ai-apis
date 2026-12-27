import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

test('Avatar guide mounts the existing card and retains manual fallback', () => {
  const html = readFileSync(new URL('../avatarai/index.html', import.meta.url), 'utf8');
  assert.match(html, /id="avatar-starter"/);
  assert.match(html, /href="\/avatar-ai-card.css"/);
  assert.match(html, /src="\.\/starter.mjs"/);
  assert.match(html, /id="guide-prompt"/);
  const js = readFileSync(new URL('../avatarai/starter.mjs', import.meta.url), 'utf8');
  assert.match(js, /import .*mountAvatarAiCard.*from '\.\.\/avatar-ai-card.mjs'/);
  assert.match(js, /mountAvatarAiCard\(host\)/);
  assert.doesNotMatch(js, /fetch\(|localStorage|sessionStorage/);
});
