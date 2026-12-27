// Public diagnostics are closed vocabularies, never exception text or stacks.
const phases=new Set(['runner_dispatch','consent','assist_insert','assist_read','assist_result_read','assist_claim','assist_execution','assist_history_read','assist_result_write']);
const codes=new Set(['bridge_storage_capacity_exhausted','bridge_storage_schema_unavailable','bridge_storage_unavailable','bridge_storage_configuration_invalid','bridge_storage_operation_denied','bridge_consent_unavailable','bridge_transport_timeout','bubbles_tools_binding_missing','bridge_transport_unavailable']);
export function bridgeFailure(error,phase='runner_dispatch'){
 const at=phases.has(error?.bridgePhase)?error.bridgePhase:phases.has(phase)?phase:'runner_dispatch';
 const message=typeof error?.message==='string'?error.message:'';
 let code=codes.has(error?.bridgeCode)?error.bridgeCode:null;
 if(!code){
  if(/exceeded\s+maximum\s+(?:db|database)\s+size|maximum\s+(?:total\s+)?account\s+storage|account\s+storage\s+(?:limit|quota|capacity)(?:\s+(?:has been|is))?\s+(?:exceeded|reached|exhausted)/i.test(message))code='bridge_storage_capacity_exhausted';
  else if(/\bno such (?:table|column)\b/i.test(message))code='bridge_storage_schema_unavailable';
  else if(message==='signed_storage_configuration_invalid')code='bridge_storage_configuration_invalid';
  else if(message==='signed_storage_operation_denied')code='bridge_storage_operation_denied';
  else if(/^signed_storage_(?:unavailable|assignment_conflict|original_row_exists)$/.test(message))code='bridge_storage_unavailable';
  else if(message==='bubbles_tools_binding_missing')code=message;
  else if(['TimeoutError','AbortError'].includes(error?.name))code='bridge_transport_timeout';
  else code=at==='consent'?'bridge_consent_unavailable':'bridge_transport_unavailable';
 }
 return {ok:false,error:code,status:503,phase:at};
}
export async function bridgePhase(phase,operation){
 try{return await operation();}catch(error){
  const failure=bridgeFailure(error,phase);
  throw Object.assign(Error(failure.error),{bridgeCode:failure.error,bridgePhase:failure.phase});
 }
}
