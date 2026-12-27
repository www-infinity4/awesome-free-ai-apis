// Isolated public text only. Never forward incoming headers, history or tools.
export async function freeText(request, send = fetch) {
 const fail = (status,error) => ({status,body:{ok:false,error}});
 if (!/^application\/json(?:;|$)/i.test(request.headers.get('content-type') || ''))
  return fail(415,'json_required');
 if (request.headers.has('authorization') || request.headers.has('cookie'))
  return fail(400,'public_only');
 if (Number(request.headers.get('content-length')) > 16000) return fail(413,'too_large');
 let prompt;
 try {
  const reader = request.body.getReader();
  const bytes = new Uint8Array(16000);
  let size = 0;
  while (true) {
   const {done,value} = await reader.read();
   if (done) break;
   if (size + value.length > bytes.length) {
    await reader.cancel();
    return fail(413,'too_large');
   }
   bytes.set(value,size);
   size += value.length;
  }
  const data = JSON.parse(new TextDecoder().decode(bytes.subarray(0,size)));
  if (Object.keys(data).length !== 1 || typeof data.prompt !== 'string')
   return fail(400,'prompt_only');
  prompt = data.prompt.trim();
  if (!prompt || prompt.length > 2500) return fail(400,'invalid_prompt');
 } catch { return fail(400,'invalid_input'); }
 try {
  const reply = await send('https://blockrun.ai/api/v1/chat/completions',{
   method:'POST',redirect:'error',credentials:'omit',
   headers:{'Content-Type':'application/json'},
   signal:AbortSignal.timeout(25000),
   body:JSON.stringify({model:'nvidia/nemotron-3.5-bolt',max_tokens:768,
    messages:[{role:'user',content:prompt}]})
  });
  if (reply.status === 429) return fail(429,'busy');
  if (!reply.ok) return fail(503,'unavailable');
  const data = await reply.json();
  const choice = data?.choices?.[0];
  const msg = choice?.message;
  if (choice?.finish_reason !== 'stop' || msg?.tool_calls?.length || msg?.function_call ||
      typeof msg?.content !== 'string' || !msg.content.trim())
   return fail(502,'no_complete_reply');
  return {status:200,body:{ok:true,answer:msg.content.trim().slice(0,12000),
   model:typeof data.model === 'string' ? data.model.slice(0,100) : ''}};
 } catch { return fail(503,'unavailable'); }
}
