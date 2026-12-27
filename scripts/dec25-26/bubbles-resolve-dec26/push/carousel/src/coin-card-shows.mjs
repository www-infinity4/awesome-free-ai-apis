// Coin & card show entrance cards — Kris Dec 24. Great entertainment, good visuals
// of cards and coins, not just walk-around. Data only; render via Quick Card/lite-youtube.
const ID=/^[A-Za-z0-9_-]{11}$/;
export const COIN_CARD_SHOW_CARDS=Object.freeze([
 {id:'coin-show-1',kind:'youtube',videoId:'7T7TDVreZus',title:'Coin Show — close-up coins',tags:['coin','show','entrance','visuals']},
 {id:'coin-show-2',kind:'youtube',videoId:'2JnBblhFkqc',title:'Coin Show — dealer cases',tags:['coin','show','entrance','visuals']},
 {id:'coin-show-3',kind:'youtube',videoId:'KgVm4744vcM',title:'Coin Show — rare finds',tags:['coin','show','entrance','visuals']},
 {id:'card-show-1',kind:'youtube',videoId:'31NBZYoQ2TM',title:'Card Show — close-up cards',tags:['card','show','entrance','visuals']},
 {id:'card-show-2',kind:'youtube',videoId:'tU2Y7xhVOt4',title:'Card Show — showcase picks',tags:['card','show','entrance','visuals']},
 {id:'card-show-3',kind:'youtube',videoId:'O9Jx5XH-yHY',title:'Card Show — vintage gems',tags:['card','show','entrance','visuals']},
].map(c=>Object.freeze({...c,tags:Object.freeze(c.tags)})));
export function validCards(cards=COIN_CARD_SHOW_CARDS){return cards.every(c=>ID.test(c.videoId)&&c.title&&c.tags.length);}
export function byTag(tag){return COIN_CARD_SHOW_CARDS.filter(c=>c.tags.includes(tag));}
export function embedUrl(c){if(!ID.test(c.videoId))throw new Error('bad video id');return `https://www.youtube-nocookie.com/embed/${c.videoId}?autoplay=1&rel=0`;}
