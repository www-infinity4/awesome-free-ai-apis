// Quick Card grocery section — Kris Dec 24. Safeway pickup-only ads plus
// Walmart delivery comparables. Ads labeled deliverable vs pickup.
// No price or stock guarantee: price null, stock 'not-guaranteed' on every card.
const DISCLAIMER='Ad — check merchant for current price, stock, and delivery/pickup availability.';
function card(c){return Object.freeze({section:'grocery',kind:'grocery-ad',price:null,stock:'not-guaranteed',disclaimer:DISCLAIMER,...c,tags:Object.freeze(c.tags)});}
export const GROCERY_QUICK_CARDS=Object.freeze([
 // Safeway — pickup only (per Kris Dec 24)
 card({id:'safeway-morel',merchant:'Safeway',fulfillment:'pickup-only',deliverable:false,adLabel:'Pickup only — Safeway',title:'Morel Mushrooms — Safeway',query:'morel mushrooms',tags:['grocery','safeway','pickup','morel','mushroom']}),
 card({id:'safeway-rare-cheese',merchant:'Safeway',fulfillment:'pickup-only',deliverable:false,adLabel:'Pickup only — Safeway',title:'Rare Cheese — Safeway',query:'rare specialty cheese',tags:['grocery','safeway','pickup','cheese']}),
 card({id:'safeway-breads',merchant:'Safeway',fulfillment:'pickup-only',deliverable:false,adLabel:'Pickup only — Safeway',title:'Artisan Breads — Safeway',query:'artisan bread',tags:['grocery','safeway','pickup','bread']}),
 card({id:'safeway-olives',merchant:'Safeway',fulfillment:'pickup-only',deliverable:false,adLabel:'Pickup only — Safeway',title:'Olives — Safeway',query:'olives',tags:['grocery','safeway','pickup','olives']}),
 card({id:'safeway-beet-juice',merchant:'Safeway',fulfillment:'pickup-only',deliverable:false,adLabel:'Pickup only — Safeway',title:'Beet Juice — Safeway',query:'beet juice',tags:['grocery','safeway','pickup','beet','juice']}),
 // Walmart — delivery comparables
 card({id:'walmart-morel',merchant:'Walmart',fulfillment:'delivery',deliverable:true,adLabel:'Deliverable — Walmart',title:'Morel Mushrooms (comparable) — Walmart delivery',query:'dried morel mushrooms',tags:['grocery','walmart','delivery','morel','mushroom']}),
 card({id:'walmart-rare-cheese',merchant:'Walmart',fulfillment:'delivery',deliverable:true,adLabel:'Deliverable — Walmart',title:'Rare Cheese (comparable) — Walmart delivery',query:'specialty cheese',tags:['grocery','walmart','delivery','cheese']}),
 card({id:'walmart-breads',merchant:'Walmart',fulfillment:'delivery',deliverable:true,adLabel:'Deliverable — Walmart',title:'Artisan Breads (comparable) — Walmart delivery',query:'artisan bread',tags:['grocery','walmart','delivery','bread']}),
 card({id:'walmart-pearls-olives',merchant:'Walmart',fulfillment:'delivery',deliverable:true,adLabel:'Deliverable — Walmart',title:'Pearls Specialties Blue Cheese Stuffed Colossal Olives — Walmart delivery',query:'Pearls blue cheese stuffed olives',productId:'13404154304',url:'https://www.walmart.com/ip/Pearls-Specialties-Blue-Cheese-Stuffed-Olives-Colossal-9-5-oz/13404154304',tags:['grocery','walmart','delivery','olives','pearls']}),
 card({id:'walmart-beet-juice',merchant:'Walmart',fulfillment:'delivery',deliverable:true,adLabel:'Deliverable — Walmart',title:'Beet Juice (comparable) — Walmart delivery',query:'beet juice',tags:['grocery','walmart','delivery','beet','juice']}),
 card({id:'walmart-ghana-chocolate',merchant:'Walmart',fulfillment:'delivery',deliverable:true,adLabel:'Deliverable — Walmart',title:'African Chocolate — Ghana — Walmart delivery',query:'Ghana chocolate African',productId:'21429957272',url:'https://www.walmart.com/ip/21429957272',tags:['grocery','walmart','delivery','chocolate','africa','ghana']}),
]);
export function validCards(cards=GROCERY_QUICK_CARDS){return cards.every(c=>c.id&&c.title&&c.merchant&&c.adLabel&&c.price===null&&c.stock==='not-guaranteed'&&c.disclaimer&&((c.fulfillment==='delivery')===c.deliverable));}
export function byFulfillment(f){return GROCERY_QUICK_CARDS.filter(c=>c.fulfillment===f);}
export function deliverableCards(){return GROCERY_QUICK_CARDS.filter(c=>c.deliverable);}
export function pickupCards(){return GROCERY_QUICK_CARDS.filter(c=>!c.deliverable);}
export function byTag(tag){return GROCERY_QUICK_CARDS.filter(c=>c.tags.includes(tag));}
