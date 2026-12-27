// Entrance Quick Cards — Kris Dec 24: Comic Book Men clips, Empire Records
// trailer, Bullet 45 record-store card. Data only; rendering stays in
// existing Quick Card / lite-youtube path. No network, no fake stock/checkout.
const YT = /^[A-Za-z0-9_-]{11}$/;
export const ENTRANCE_CARDS = Object.freeze([
  { id:'comic-book-men-1', kind:'youtube', youtubeId:'M9o63K01x7I', title:'Comic Book Men clip', tags:['comic-book-men','collectibles','entrance'] },
  { id:'comic-book-men-2', kind:'youtube', youtubeId:'IcNOIfjlWSc', title:'Comic Book Men clip', tags:['comic-book-men','collectibles','entrance'] },
  { id:'comic-book-men-3', kind:'youtube', youtubeId:'OnanpWC6zUQ', title:'Comic Book Men clip', tags:['comic-book-men','collectibles','entrance'] },
  { id:'comic-book-men-4', kind:'youtube', youtubeId:'HVjY3NkFR1I', title:'Comic Book Men clip', tags:['comic-book-men','collectibles','entrance'] },
  { id:'empire-records-trailer', kind:'youtube', youtubeId:'sSQX1pSVh4Q', title:'Empire Records (1995) trailer', tags:['empire-records','record-store','1990s','entrance'] },
  { id:'bullet-45-saint-marie', kind:'store', title:'Smashing Pumpkins — 1979 / Bullet With Butterfly Wings (Jukebox 45)',
    store:'Saint Marie Records', format:'Vinyl 7" 45 RPM single, used',
    url:'https://saintmarierecords.com/products/smashing-pumpkins-1979-bullet-with-butterfly-wings',
    note:'Real independent record store, online + in store. Listing showed sold out / not available for shipping at check time — verify live before any buy claim. No QuantaPhi checkout.',
    tags:['bullet-with-butterfly-wings','45','record-store','1990s','entrance'] },
]);
export function validateCards(cards=ENTRANCE_CARDS){
  const seen=new Set(), errors=[];
  for(const c of cards){
    if(!c.id||seen.has(c.id)) errors.push(`dup-or-missing-id:${c.id}`);
    seen.add(c.id);
    if(c.kind==='youtube'&&!YT.test(c.youtubeId||'')) errors.push(`bad-youtube-id:${c.id}`);
    if(c.kind==='store'&&!/^https:\/\//.test(c.url||'')) errors.push(`bad-store-url:${c.id}`);
    if(!c.title) errors.push(`missing-title:${c.id}`);
  }
  return { ok:errors.length===0, errors, count:cards.length };
}
export function entranceCardsByTag(tag){ return ENTRANCE_CARDS.filter(c=>c.tags.includes(tag)); }
