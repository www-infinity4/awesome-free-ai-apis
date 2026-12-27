import {verifyParticipationVoucher} from './participation-voucher.mjs';
import {bitCreditSchema} from './bubble-bit-credit.mjs';
export const customerBitSchema=[
 'CREATE TABLE IF NOT EXISTS customer_bit_operations(operation_id TEXT PRIMARY KEY,user_id TEXT NOT NULL,request_id TEXT NOT NULL,tool TEXT NOT NULL,receipt_id TEXT NOT NULL UNIQUE,UNIQUE(user_id,request_id,tool))',
 "CREATE TRIGGER IF NOT EXISTS customer_bit_operations_no_update BEFORE UPDATE ON customer_bit_operations BEGIN SELECT RAISE(ABORT,'immutable_bit_operation'); END",
 "CREATE TRIGGER IF NOT EXISTS customer_bit_operations_no_delete BEFORE DELETE ON customer_bit_operations BEGIN SELECT RAISE(ABORT,'immutable_bit_operation'); END"
];
export async function redeemParticipationVoucher(env,voucher,userId,credentialHash){
 if(env.BUBBLE_BITS_ENABLED!=='1'||!env.DB)throw Object.assign(Error('bubble_bits_unavailable'),{status:503});
 let input;try{input=await verifyParticipationVoucher(env,voucher)}catch{throw Object.assign(Error('participation_voucher_rejected'),{status:403})}
 if(input.recipientHash!==credentialHash){
  const device=await env.IDENTITY_DB.prepare('SELECT account_id FROM account_devices WHERE token_hash=?1 AND account_id=?2').bind(input.recipientHash,userId).first();
  if(device?.account_id!==userId)throw Object.assign(Error('participation_recipient_mismatch'),{status:403});
 }
 for(const sql of [...bitCreditSchema,...customerBitSchema])await env.DB.prepare(sql).run();
 const operationId='cbop_'+[...new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(JSON.stringify([userId,input.requestId,input.tool]))))].map(x=>x.toString(16).padStart(2,'0')).join('');
 await env.DB.batch([
  env.DB.prepare('INSERT OR IGNORE INTO customer_bit_operations(operation_id,user_id,request_id,tool,receipt_id) VALUES(?1,?2,?3,?4,?5)').bind(operationId,userId,input.requestId,input.tool,input.receiptId),
  env.DB.prepare('INSERT OR IGNORE INTO bubble_bit_credits(receipt_id,user_id,tool,criteria_hash,packet_json,created_at) SELECT ?1,?2,?3,?4,?5,?6 WHERE EXISTS(SELECT 1 FROM customer_bit_operations WHERE operation_id=?7 AND receipt_id=?1)').bind(input.receiptId,userId,input.tool,input.criteriaHash,JSON.stringify(input),Date.now(),operationId)
 ]);
 const operation=await env.DB.prepare('SELECT receipt_id FROM customer_bit_operations WHERE operation_id=?1').bind(operationId).first();
 const row=await env.DB.prepare('SELECT user_id,packet_json FROM bubble_bit_credits WHERE receipt_id=?1').bind(operation?.receipt_id||'').first();
 let previous;try{previous=JSON.parse(row?.packet_json)}catch{}
 if(row?.user_id!==userId||previous?.source!==input.source||previous?.tool!==input.tool||previous?.criteriaHash!==input.criteriaHash)throw Object.assign(Error('bit_receipt_conflict'),{status:409});
 return {ok:true,asset:'BUBBLE_BIT',receiptId:input.receiptId,creditId:operation.receipt_id,amount:1};
}
