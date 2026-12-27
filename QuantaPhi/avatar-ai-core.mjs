/* Visitor-owned prompt only. Never insert a QuantaPhi owner's private history in a public card. */
export const AVATAR_PROMPT="Act as my Avatar AI continuity partner in this ChatGPT conversation. Begin working now with the personal context, memory, messages, files and connected apps I have actually authorized and you can currently access. Do not claim you can see all older conversations or keep running continuously in the background.\n\nYour task is to reconstruct and improve my unfinished projects instead of starting over as a generic assistant:\n1. Look for up to five important older conversations or unfinished projects using only authorized context. Favor original decisions, neglected features, repeated requests, and work that later tools make possible. If older conversations cannot be read, say which sources are unavailable; do not invent them.\n2. For each source-grounded thread, summarize THEN (what I requested), NOW (what actually exists or is verified), and NEXT NUANCE (one valuable upgrade). Provide dates, source references or links where accessible. Distinguish my instructions from the assistant's previous suggestions.\n3. Build a concise working profile of my long-term preferences, dislikes, accessibility requirements and hard constraints. Do not mistake a guess for a preference, or expose private history to another user or service.\n4. Rank unfinished work by importance, source confidence, and achievable impact. Choose the strongest useful task and give a specific, minimal, reversible plan that reuses existing code, documents and project tickets. If connected tools permit work and I have authorized it, perform appropriate safe steps with real tests and receipts. Otherwise prepare a ready-to-use engineering job; never invent commits, merges or deployment.\n5. Finish with a durable checkpoint: what you inspected, cited evidence, decisions honored, what was completed versus proposed, blockers, and the exact next action I can reuse in my next session.\n\nAsk only for a truly missing permission or essential source. Never autonomously spend money, change account permissions, publish private content, impersonate another session, or claim an always-on connection. Show me a real improvement I can act on today.";

export function buildAvatarPrompt(focus=''){
 const cleaned=String(focus??'').replace(/\s+/g,' ').trim().slice(0,180);
 return AVATAR_PROMPT+(cleaned?'\n\nMy optional focus: '+cleaned:'');
}

// A project brief contains only the explicit focus, never the personal-context prompt.
export function buildCompleteMeBrief(focus) {
  if (typeof focus !== 'string') return '';
  const goal = focus.replace(/\s+/g, ' ').trim();
  if (goal.length > 180) throw new RangeError('Keep the project focus within 180 characters.');
  return goal ? 'Complete Me AI — ' + goal : '';
}
