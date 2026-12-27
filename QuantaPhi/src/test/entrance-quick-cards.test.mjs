import test from 'node:test'; import assert from 'node:assert/strict';
import { ENTRANCE_CARDS, validateCards, entranceCardsByTag } from '../entrance-quick-cards.mjs';
test('six cards validate',()=>{ const v=validateCards(); assert.equal(v.ok,true,v.errors.join(',')); assert.equal(v.count,6); });
test('comic book men four clips exact ids',()=>{ assert.deepEqual(entranceCardsByTag('comic-book-men').map(c=>c.youtubeId),['M9o63K01x7I','IcNOIfjlWSc','OnanpWC6zUQ','HVjY3NkFR1I']); });
test('empire records trailer id',()=>{ assert.equal(ENTRANCE_CARDS.find(c=>c.id==='empire-records-trailer').youtubeId,'sSQX1pSVh4Q'); });
test('bullet 45 card honest stock note, no checkout',()=>{ const c=ENTRANCE_CARDS.find(x=>x.id==='bullet-45-saint-marie'); assert.match(c.note,/sold out/); assert.match(c.note,/No QuantaPhi checkout/); assert.match(c.url,/saintmarierecords\.com/); });
test('bad id rejected',()=>{ assert.equal(validateCards([{id:'x',kind:'youtube',youtubeId:'nope',title:'t',tags:[]}]).ok,false); });
