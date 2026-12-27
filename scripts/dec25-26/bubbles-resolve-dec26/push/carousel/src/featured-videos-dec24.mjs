// Featured videos — Kris Dec 24. Kris sent Oqafbyf_L3w and confirmed featured,
// plus Doc Hollywood and The Frighteners. Data only; render via featured
// lineup / lite-youtube. Titles/publishers not live-play verified.
const ID=/^[A-Za-z0-9_-]{11}$/;
export const FEATURED_VIDEOS_DEC24=Object.freeze([
 {id:'featured-kris-link-dec24',kind:'youtube',videoId:'Oqafbyf_L3w',title:'Kris featured link Dec 24 (title unverified)',tags:['featured','kris-pick'],titleVerified:false,publisherVerified:false,observed:'2026-12-24',source:'Kris link https://youtu.be/Oqafbyf_L3w'},
 {id:'featured-doc-hollywood-trailer',kind:'youtube',videoId:'xeBEAEWMbA8',title:'Doc Hollywood — trailer',tags:['featured','movie','trailer','hollywood','comedy'],titleVerified:false,publisherVerified:false,observed:'2026-12-24',source:'Kris request Dec 24'},
 {id:'featured-frighteners-trailer',kind:'youtube',videoId:'FlTfL7w20zE',title:'The Frighteners — trailer',tags:['featured','movie','trailer','frighteners'],titleVerified:false,publisherVerified:false,observed:'2026-12-24',source:'Kris request Dec 24'},
].map(c=>Object.freeze({...c,tags:Object.freeze(c.tags)})));
export function validCards(cards=FEATURED_VIDEOS_DEC24){return cards.every(c=>ID.test(c.videoId)&&c.title&&c.tags.includes('featured')&&c.titleVerified===false&&c.publisherVerified===false);}
export function byTag(tag){return FEATURED_VIDEOS_DEC24.filter(c=>c.tags.includes(tag));}
export function embedUrl(c){if(!ID.test(c.videoId))throw new Error('bad video id');return `https://www.youtube-nocookie.com/embed/${c.videoId}?autoplay=1&rel=0`;}
