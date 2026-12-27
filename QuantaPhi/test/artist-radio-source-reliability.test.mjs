import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

const source=path=>readFileSync(new URL('../'+path,import.meta.url),'utf8');

test('Steve Miller radio uses verified official Book of Dreams tracks instead of an unverified playlist',()=>{
 const s=source('infinity-artist-music.js');
 for(const videoId of ['JHa1hiFYbFQ','HUv7pXgZ9NA','EFOjLc6vjas','cTyFNA6939w'])
  assert.ok(s.includes(videoId),videoId);
 assert.ok(s.includes('loadPlaylist'));
 assert.ok(source('steve-miller-book-of-dreams.js').includes("next.className='smb-radio-next'"));
 assert.ok(!s.includes('www.youtube.com/embed/videoseries?list='));
 assert.ok(!s.includes('window.InfinityRadioQuick.toggle()'));
});
test('artist playback is tap-initiated and uses a genuinely visible player with official fallback',()=>{
 const s=source('infinity-artist-music.js');
 assert.ok(s.includes('width:220px;height:220px'));
 assert.ok(s.includes('referrerPolicy'));
 assert.ok(s.includes('player.stopVideo()'));
 assert.ok(s.includes('stevemillerband.com/releases-archive/book-dreams'));
 const classic=source('classic-rock-official-card.mjs');
 assert.ok(classic.includes('InfinityArtistMusic?.toggle(band.id)'), 'current artist selects its verified shared-player source');
 assert.ok(s.includes('new YT.Player'));
 assert.ok(!classic.includes('window.InfinityRadioQuick.toggle()'));
});
