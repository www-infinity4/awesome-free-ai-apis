import test from 'node:test';
import assert from 'node:assert/strict';
import {
 REVIEWED_OWNER_VIDEO_LINKS,
 REVIEWED_OWNER_VIDEO_CARDS,
 validateOwnerYouTubeLink
} from '../youtube-owner-video-links.mjs';
import {isPublicSourceCard,validSourceCard} from '../source-quick-cards.mjs';
import {ALL_FEED_CARDS} from '../quanta-feed.mjs';
import {departmentFor} from '../quanta-context-placement.mjs';

test('new owner YouTube link creates an attributed, non-fabricated Oracle Quick Card',()=>{
 const id='QR_c5m1RLtk';
 const sources=REVIEWED_OWNER_VIDEO_LINKS.filter(v=>v.videoId===id);
 assert.equal(sources.length,1,'Owner link must be retained exactly once');
 const source=sources[0];
 assert.equal(source.sourceUrl,'https://www.youtube.com/watch?v='+id);
 assert.equal(source.observedAt,'2026-11-21');
 assert.equal(source.publishedAt,null);
 assert.equal(source.publisherVerified,false);
 assert.equal(source.titleVerified,false);
 assert.equal(source.sourceMetadataVerified,false);
 assert.match(source.title,/title unverified/i);
 assert.equal(validateOwnerYouTubeLink(source),true);
 assert.equal(validateOwnerYouTubeLink({...source,sourceMetadataVerified:true}),false,
  'The owner-provided URL alone must not establish verified channel or title data');
 assert.equal(validateOwnerYouTubeLink({...source,titleVerified:true}),false);
 const cards=REVIEWED_OWNER_VIDEO_CARDS.filter(c=>c.reviewedYouTubeVideoId===id);
 assert.equal(cards.length,1,'Card must be included exactly once');
 const card=cards[0];
 assert.equal(card.featureUrl,source.sourceUrl);
 assert.equal(card.image,'https://i.ytimg.com/vi/'+id+'/hqdefault.jpg');
 assert.equal(card.contentBoundary,'general-media');
 assert.match(card.details,/not independently verified/i);
 assert.ok(isPublicSourceCard(card)&&validSourceCard(card));
 assert.ok(ALL_FEED_CARDS.some(c=>c.id===card.id));
 assert.equal(departmentFor(card),'media');
});
