import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const web=readFileSync('bubbles-ai.js','utf8');
const native=readFileSync('android/bubbles-overlay/app/src/main/java/org/quantaphi/bubbles/FloatingOracleWindow.java','utf8');

test('account, recording and activity remain in the shared menu',()=>{
 assert.match(web,/accountBox\.append\(nativeLogin,ownerMode,chatConnectionSummary,chatGate,recorderStatus,recorderStop\)/);
 assert.ok(web.includes('tools.insertBefore(accountBox,summary.nextSibling)'));
 assert.ok(web.includes('menus.append(chatsPanel,tools,activity)'));
 assert.ok(web.includes('mountRecordBCard({document,container:tools,before:nativeProviderRow,native:true'));
 assert.ok(web.includes('composer.prepend(status)'));
});

test('tap for menu, hold for trusted chat history without another header button',()=>{
 assert.match(native,/menu\.setOnClickListener[\s\S]*?toggleNativeMenu/);
 assert.match(native,/menu\.setOnLongClickListener[\s\S]*?!websiteReady \|\| !trustedChat\(website\)\) return false;[\s\S]*?openHistory/);
 assert.ok(web.includes('setNativeMenu(true);chatsPanel.open=true'));
 assert.ok(native.includes('header.addView(menu, new LinearLayout.LayoutParams(dp(48), dp(48)))'));
});

test('Live and Record stay accessible and Hide stays below the resizable transcript',()=>{
 for(const name of ['liveBack','recordToggle']){
  assert.ok(native.includes('header.addView('+name+');'));
  assert.ok(native.includes(name+'.setMinHeight(dp(48))'));
 }
 assert.ok(native.includes('page.addView(close, new LinearLayout.LayoutParams(-1, dp(48)))'));
 assert.ok(native.includes('page.addView(website, page.getChildCount() - 1, new LinearLayout.LayoutParams(-1, 0, 1))'));
 assert.ok(native.includes('SOFT_INPUT_ADJUST_RESIZE'));
});
