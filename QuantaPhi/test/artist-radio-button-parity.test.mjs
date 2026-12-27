import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

const source = path => readFileSync(new URL('../'+path,import.meta.url),'utf8');

test('Steve Miller and Classic Rock use the original Infinity Radio control treatment without sharing its audio',()=>{
 const steve=source('steve-miller-book-of-dreams.js');
 const rock=source('classic-rock-official-card.mjs');
 for(const [label,code] of [
  ['Steve Miller',steve],
  ['Classic Rock',rock]
 ]){
  assert.ok(code.includes('width:48px;height:48px'),label+' has the 48px circular play control');
  assert.ok(code.includes('aria-pressed'),label+' exposes playback state');
  assert.ok(code.includes('InfinityArtistMusic'),label+' uses the shared artist transport');
  assert.ok(!code.includes('window.InfinityRadioQuick.toggle()'),label+' cannot start Infinity catalog');
 }
});
test('Pink Floyd has its own clearly labeled radio button and a multi-recording official playlist',()=>{
 const rock=source('classic-rock-official-card.mjs');
 const catalog=source('classic-rock-official-catalog.mjs');
 assert.ok(rock.includes("'Play '+band.name"),'artist control is named for its selected band');
 assert.ok(rock.includes('cr-radio-next'),'Next track control exists in artist card');
 const player=source('infinity-artist-music.js');
 assert.ok(player.includes('loadPlaylist'),'official YouTube queue follows the selected recording');
 for(const id of ['K6qj09OHvjw','HrxX9TBj2zY','sZCkb0F51qw'])
  assert.ok(catalog.includes(id),'verified Pink Floyd official video '+id);
 assert.ok(player.includes('quantaphi:artist-radio-start'),'artist focus pauses Infinity radio');
});

test('homepage and imported catalog change cache versions with the radio fixes',()=>{
 const page=source('index.html');
 const classic=source('classic-rock-official-card.mjs');
 assert.ok(page.includes('/steve-miller-book-of-dreams.js?v=20261203-integrated2'));
 assert.ok(page.includes('/classic-rock-official-card.mjs?v=20261203-integrated2'));
 assert.ok(classic.includes("./classic-rock-official-catalog.mjs?v=20261106-artist-radio3"));
});
