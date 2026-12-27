// Cloudflare agent tracing custom harness. Payload record approved by owner.
export async function traceAgent(env, {agentName='bubbles-tools', model, messages, run}) {
  const start = Date.now();
  let output, error;
  try { output = await run(); return output; }
  catch (e) { error = e; throw e; }
  finally {
    const span = {name:'invoke_agent', attributes:{'gen_ai.operation.name':'invoke_agent','gen_ai.agent.name':agentName,'gen_ai.request.model':model||'unknown','gen_ai.input.messages':JSON.stringify(messages||[]),'gen_ai.output.messages':JSON.stringify(output||''),'error.message':error?String(error.message||error):''}, startTimeUnixNano:String(start*1000000), endTimeUnixNano:String(Date.now()*1000000)};
    try { await env.OTLP?.ingest?.({resourceSpans:[{scopeSpans:[{spans:[span]}]}]}); } catch {}
  }
}
