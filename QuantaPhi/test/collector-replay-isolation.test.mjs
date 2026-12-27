import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {DatabaseSync} from 'node:sqlite';
import {handleCollectorRequest, listCollectorMuseum} from '../workers/quanta-phi-ledger/collector-cards.mjs';

function d1(db){
 return {prepare(sql){
  let args=[];
  return {bind(...values){args=values;return this},async first(){return db.prepare(sql).get(...args)||null},
   async all(){return {results:db.prepare(sql).all(...args)}},
   async run(){return {meta:{changes:Number(db.prepare(sql).run(...args).changes)}}}};
 }};
}

test('checkout gates, receipt replay, projection repair and account isolation',async()=>{
 const identity=new DatabaseSync(':memory:'),quant=new DatabaseSync(':memory:');
 identity.exec("CREATE TABLE accounts(id TEXT PRIMARY KEY,star_coins INTEGER,updated_at INTEGER,pending_share_credits INTEGER); CREATE TABLE ledger_events(id TEXT PRIMARY KEY,account_id TEXT,event_type TEXT,amount INTEGER,balance INTEGER,progress_to_next_coin INTEGER,shares_per_coin INTEGER,reference_id TEXT,content_id TEXT,company_id TEXT,actors_json TEXT,attribution_status TEXT,payout_status TEXT,created_at INTEGER);");
 identity.exec(readFileSync(new URL('../workers/quanta-phi-ledger/collector-identity-schema.sql',import.meta.url),'utf8'));
 quant.exec(readFileSync(new URL('../workers/quanta-phi-ledger/collector-quant-schema.sql',import.meta.url),'utf8'));
 identity.exec("INSERT INTO accounts VALUES('alice',2,0,0),('bob',1,0,0)");
 const design='ic_00000000-0000-0000-0000-000000000001';
 identity.prepare('INSERT INTO qp_collector_designs VALUES(?,?,?,?,?,?,?,?,?,?)').run(design,'alice','Artwork','art.png','image/png','hash','render','prompt',1,1);
 const env={IDENTITY_DB:d1(identity),DB:d1(quant)};
 const call=(account,path,body)=>handleCollectorRequest(new Request('https://ledger.test/v1/collector/'+path,{method:body?'POST':'GET',headers:{'content-type':'application/json'},body:body&&JSON.stringify(body)}),env,{user_id:account},'wallet-'+account);
 const body={designId:design,requestId:'request-alice-000001'};
 assert.equal((await call('alice','purchase',body)).payload.error,'collector_checkout_disabled');
 env.COLLECTOR_CHECKOUT_ENABLED='true';
 assert.equal((await call('alice','purchase',body)).payload.error,'collector_storage_not_configured');
 env.COLLECTOR_ART={head:async()=>null};
 assert.equal((await call('alice','purchase',body)).payload.error,'collector_art_unavailable');
 assert.equal(identity.prepare("SELECT star_coins FROM accounts WHERE id='alice'").get().star_coins,2);
 env.COLLECTOR_ART.head=async()=>({});
 const normalDB=env.DB;
 env.DB={prepare(){throw Error('projection unavailable')}};
 const first=await call('alice','purchase',body);
 assert.equal(first.status,201);
 assert.equal(first.payload.receipt.goldEdition,'1/1');
 assert.equal(first.payload.quantDataSynced,false);
 env.DB=normalDB;
 env.COLLECTOR_CHECKOUT_ENABLED='false';
 delete env.COLLECTOR_ART;
 const replay=await call('alice','purchase',body);
 assert.equal(replay.payload.replayed,true);
 assert.equal(replay.payload.receipt.receiptId,first.payload.receipt.receiptId);
 assert.equal(replay.payload.quantDataSynced,true);
 const otherDesign='ic_00000000-0000-0000-0000-000000000002';
 identity.prepare('INSERT INTO qp_collector_designs VALUES(?,?,?,?,?,?,?,?,?,?)').run(otherDesign,'bob','Other','other.png','image/png','other-hash','render','prompt',2,1);
 assert.equal((await call('alice','purchase',{...body,designId:otherDesign})).payload.error,'request_id_reused_for_different_design');
 assert.equal(quant.prepare('SELECT COUNT(*) AS n FROM quant_collector_receipts').get().n,1);
 assert.equal(identity.prepare("SELECT star_coins FROM accounts WHERE id='alice'").get().star_coins,1);
 assert.equal(identity.prepare('SELECT COUNT(*) AS n FROM ledger_events').get().n,1);
 assert.equal((await call('bob','copies')).payload.copies.length,0);
 assert.equal((await call('alice','copies')).payload.copies.length,1);
 const publicCard=(await listCollectorMuseum(env,new Request('https://ledger.test/v1/collector/museum'))).payload.cards.find(card=>card.designId===design);
 assert.equal(publicCard.artUrl,null);
 assert.equal(publicCard.sold,null);
 env.COLLECTOR_CHECKOUT_ENABLED='true';
 env.COLLECTOR_ART={head:async()=>({})};
 const second=await call('bob','purchase',{designId:design,requestId:'request-bob-00000001'});
 assert.equal(second.payload.receipt.goldEdition,'1/2');
 assert.equal((await call('bob','purchase',{designId:design,requestId:'request-bob-00000002'})).payload.error,'insufficient_star_coins');
 assert.equal(identity.prepare('SELECT COUNT(*) AS n FROM ledger_events').get().n,2);
 assert.equal(identity.prepare("SELECT star_coins FROM accounts WHERE id='bob'").get().star_coins,0);
});
