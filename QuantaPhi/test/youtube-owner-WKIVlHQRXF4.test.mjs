import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {REVIEWED_OWNER_VIDEO_LINKS,REVIEWED_OWNER_VIDEO_CARDS,validateOwnerYouTubeLink} from '../youtube-owner-video-links.mjs';
import {isPublicSourceCard,validSourceCard} from '../source-quick-cards.mjs';
import {ALL_FEED_CARDS} from '../quanta-feed.mjs';
import {departmentFor} from '../quanta-context-placement.mjs';

test('owner WKIVlHQRXF4 has exactly one source-backed Oracle Public/Media Quick Card',()=>{
 const id='WKIVlHQRXF4';
 const matches=REVIEWED_OWNER_VIDEO_LINKS.filter(row=>row.videoId===id);
 assert.equal(matches.length,1,'One owner link must create exactly one record');
 const video=matches[0];
 assert.equal(video.title,'11 de julho de 2019','Title observed on the public YouTube watch page');
 assert.equal(video.sourceUrl,'https://www.youtube.com/watch?v='+id);
 assert.equal(video.observedAt,'2026-11-22');
 assert.equal(video.publishedAt,null,'Do not treat the title as a verified publication date');
 assert.equal(video.publisherVerified,false,'Do not infer channel identity from the share link');
 assert.equal(video.contentBoundary,'general-media','No unverified family or 21+ categorization');
 assert.ok(validateOwnerYouTubeLink(video));
 const cards=REVIEWED_OWNER_VIDEO_CARDS.filter(card=>card.reviewedYouTubeVideoId===id);
 assert.equal(cards.length,1,'Reuse the existing player, do not make a second media viewer');
 const card=cards[0];
 assert.equal(card.featureUrl,video.sourceUrl);
 assert.equal(card.image,'https://i.ytimg.com/vi/'+id+'/hqdefault.jpg');
 assert.ok(isPublicSourceCard(card)&&validSourceCard(card));
 assert.ok(ALL_FEED_CARDS.some(row=>row.id===card.id),'Owner URL must appear in the Oracle feed');
 assert.equal(departmentFor(card),'media');
 const mixed=readFileSync(new URL('../youtube-creator-mixed-card.mjs',import.meta.url),'utf8');
 assert.match(mixed,/REVIEWED_OWNER_VIDEO_LINKS/,'The owner View More feed includes reviewed original links');
 assert.match(mixed,/Load more videos/);
});

test('owner report on WKIVlHQRXF4 is tracked as an unverified review case, not a verdict or identity hunt',async()=>{
 const {CREATOR_VIDEO_REVIEW_CASES,validateCreatorVideoReviewCase,reviewCasesForVideo,CREATOR_VIDEO_REVIEW_RULES}=await import('../creator-video-review-ledger.mjs');
 const id='WKIVlHQRXF4';
 const cases=reviewCasesForVideo(id);
 assert.equal(cases.length,1,'One distinct review case per owner report');
 const record=cases[0];
 assert.equal(record.caseId,'CVID-20261122-WKIVlHQRXF4');
 assert.equal(record.sourceUrl,'https://www.youtube.com/watch?v='+id);
 assert.equal(record.reportedBy,'owner');
 assert.equal(record.status,'reported-unverified');
 assert.equal(record.concernCode,'on-camera-visibility-request');
 assert.match(record.summary,/owner.+child.+asked.+person filming.+appear/i);
 assert.equal(record.evidence.videoDirectlyReviewed,false);
 assert.deepEqual(record.evidence.verifiedTimestamps,[]);
 assert.equal(record.personIdentified,false);
 assert.equal(record.automaticSanction,false);
 assert.equal(record.publicAccusation,false);
 assert.ok(validateCreatorVideoReviewCase(record));
 assert.equal(CREATOR_VIDEO_REVIEW_CASES.filter(v=>v.videoId===id).length,1);
 assert.equal(reviewCasesForVideo('NOT-AN-ID').length,0);
 assert.ok(CREATOR_VIDEO_REVIEW_RULES.some(rule=>rule.id==='minor-consent-and-comfort'));
 assert.ok(CREATOR_VIDEO_REVIEW_RULES.some(rule=>rule.id==='no-identification-pressure'));
 assert.equal(validateCreatorVideoReviewCase({...record,status:'verified-violation'}),false,
   'Do not silently promote an owner report to an adjudicated violation');
 assert.equal(validateCreatorVideoReviewCase({...record,personIdentified:true}),false);
 assert.equal(validateCreatorVideoReviewCase({...record,automaticSanction:true}),false);
});

test('Creator workflow runs for review ledger and focused regression changes on PRs and main',()=>{
 const workflow=readFileSync(new URL('../.github/workflows/creator-post-cards.yml',import.meta.url),'utf8');
 const triggers=workflow.split('permissions:')[0];
 const sections=[triggers.split('  pull_request:')[1]?.split('  push:')[0],triggers.split('  push:')[1]];
 for(const section of sections){
  assert.ok(section);
  for(const path of ['creator-video-review-ledger.mjs','test/youtube-owner-WKIVlHQRXF4.test.mjs']){
   assert.ok(section.includes(`      - '${path}'`),`${path} must trigger this event`);
  }
 }
});
