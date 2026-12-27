// Quick Card — Lush Cup O' Coffee, Kris Dec 26.
// Product verified on merchant page Dec 26 2026: "Cup O' Coffee Face And Body Mask | LUSH",
// JSON-LD offer 18 USD, InStock at check time. Card carries no price/stock
// guarantee: price null, stock 'not-guaranteed'; merchant page is authority.
// Tracking parameter from Kris's link stripped; canonical merchant URL kept.
const DISCLAIMER='Ad — check merchant for current price, stock, and delivery/pickup availability.';
function card(c){return Object.freeze({section:'beauty',kind:'product-ad',price:null,stock:'not-guaranteed',disclaimer:DISCLAIMER,...c,tags:Object.freeze(c.tags)});}
export const LUSH_QUICK_CARDS=Object.freeze([
 card({id:'lush-cup-o-coffee',merchant:'Lush',title:"Cup O' Coffee Face and Body Mask — Lush",query:"Lush Cup O' Coffee face and body mask",url:'https://www.lush.com/us/en_us/p/cup-o-coffee-face-and-body-mask',adLabel:'Ad — Lush',description:'Exfoliating coffee face and body mask with organic agave, vanilla and cocoa.',tags:['beauty','lush','coffee','mask','face','body','exfoliating']}),
]);
export function validCards(cards=LUSH_QUICK_CARDS){return cards.every(c=>c.id&&c.title&&c.merchant&&c.adLabel&&c.url&&c.url.startsWith('https://www.lush.com/')&&!c.url.includes('srsltid')&&c.price===null&&c.stock==='not-guaranteed'&&c.disclaimer);}
export function byTag(tag){return LUSH_QUICK_CARDS.filter(c=>c.tags.includes(tag));}
