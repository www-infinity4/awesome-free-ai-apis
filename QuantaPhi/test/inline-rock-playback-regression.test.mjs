import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const get=path=>readFileSync(new URL('../'+path,import.meta.url),'utf8');

test('Steve Miller and Classic Rock request real provider-owned music from one shared player',()=>{
 for(const path of ['steve-miller-book-of-dreams.js','classic-rock-official-card.mjs']){
  const source=get(path);
  assert.ok(source.includes('InfinityArtistMusic'),path);
  assert.ok(!source.includes('window.InfinityRadioQuick.toggle()'),path);
 }
 const player=get('infinity-artist-music.js');
 assert.ok(player.includes('new YT.Player'));
 assert.ok(player.includes('loadVideoById'));
 assert.ok(player.includes('infinity:music-focus'));
});
test('the existing Infinity Radio is a distinct source and stops when an artist starts',()=>{
 const radio=get('quick-infinity-radio.js');
 assert.ok(radio.includes("window.InfinityRadioQuick = Object.freeze"));
 assert.ok(radio.includes("window.addEventListener('quantaphi:artist-radio-start'"));
 assert.ok(radio.includes("audio.pause()"));
});
