import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const get=path=>readFileSync(new URL('../'+path,import.meta.url),'utf8');

test('Steve Miller button selects verified Book of Dreams recordings in the shared player',()=>{
 const s=get('steve-miller-book-of-dreams.js');
 const player=get('infinity-artist-music.js');
 assert.ok(s.includes("music.toggle('steve-miller')"));
 assert.ok(player.includes('JHa1hiFYbFQ'));
 assert.ok(player.includes('new YT.Player'));
 assert.ok(player.includes('loadPlaylist'));
 assert.ok(!s.includes('window.InfinityRadioQuick.toggle()'));
});

test('Pink Floyd and other classic-rock buttons select their artist in the shared player',()=>{
 const s=get('classic-rock-official-card.mjs');
 assert.ok(s.includes('InfinityArtistMusic?.toggle(band.id)'));
 const player=get('infinity-artist-music.js');
 assert.ok(player.includes('track.videoId'), 'selected artist plays the current verified track video ID');
 assert.ok(player.includes('K6qj09OHvjw'));
 assert.ok(!s.includes('window.InfinityRadioQuick.toggle()'));
});

test('one visible official player replaces competing per-card embeds',()=>{
 const s=get('infinity-artist-music.js');
 assert.ok(s.includes('width:220px;height:220px'));
 assert.ok(s.includes('infinity:music-focus'));
 assert.ok(s.includes('referrerPolicy'));
 assert.ok(s.includes('player.stopVideo()'));
 assert.equal((s.match(/new YT\.Player/g)||[]).length,1);
 for(const path of ['steve-miller-book-of-dreams.js','classic-rock-official-card.mjs'])
  assert.ok(!get(path).includes("createElement('iframe')"),path);
});
