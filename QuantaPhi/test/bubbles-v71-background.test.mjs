import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const java=name=>readFileSync('android/bubbles-overlay/app/src/main/java/org/quantaphi/bubbles/'+name+'.java','utf8');
test('hidden ambient input stops after optional Room Notes and before voice dispatch',()=>{
 const body=java('BubblesService').split('private void heard(String raw, boolean typed)')[1];
 assert.match(body,/RoomNotes.add[\s\S]*?if \(!typed && !directed && !suffixCapture\s+&& \(oracleWindow == null \|\| !oracleWindow.isChatVisible\(\)\)\) return;[\s\S]*?sendSpoken/);
});
test('replacement web views remain above hide control',()=>{
 assert.match(java('FloatingOracleWindow'),/page.addView\(close,[\s\S]*page.addView\(website, page.getChildCount\(\) - 1,/);
});
test('owner gate rechecked after asynchronous engine startup',()=>{
 assert.match(java('BubblesVoicePicker'),/!BubblesService.canChooseOwnerVoice\(\) \|\| !NeuralSpeechEngine.useEngine/);
 assert.match(java('BubblesService'),/offsetByCodePoints\(0, 179\)/);
});
test('a previous page or delayed owner poll cannot grant voice access',()=>{
 const panel=java('FloatingOracleWindow');
 assert.match(panel,/ownerGeneration != loadGeneration \|\| lastRobotStatusAt != now/);
 assert.match(panel,/elapsedRealtime\(\) - ownerVoiceConfirmedAt < 5000L/);
});
