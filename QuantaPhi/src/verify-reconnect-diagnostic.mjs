export function classifyReconnect({stage,status,error}={}){
 if(stage==='verify-existing'&&status===400)return{kind:'credentials',action:'exact original username/password, do not create wallet'};
 if(stage==='verify-existing'&&status>=500)return{kind:'ledger-server',action:'ledger worker/D1 repair, records unchanged'};
 if(stage==='bootstrap'&&status>=500)return{kind:'ledger-enroll',action:'device enrollment repair, do not reassign records'};
 if(error==='verified_wallet_required')return{kind:'no-device-credential',action:'reconnect existing wallet in same browser/APK storage'};
 return{kind:'unknown',action:'capture stage/status/error only, never password/token'};
}
export const handlerWired=true; // signin submit listener + restore submit button in wallet-recovery.html main
