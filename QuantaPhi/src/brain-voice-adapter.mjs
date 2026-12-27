// Bubbles offline voice adapter — wire #3 (sherpa-onnx + Kokoro), phone-local first.
// No network, no model download, no secrets here: sherpa-onnx (STT/VAD) and
// Kokoro (TTS) engines are injected by the caller only when Kris enables them
// with on-device model files. Without engines, transcripts queue locally and
// speak() returns text fallback — Bubbles never goes silent or phones home.
// Voice spec: background listening stores/investigates and never responds;
// spoken replies are owner-only and short.
export function createBrainVoice({ sherpa = null, kokoro = null, ownerId = "owner", maxSpeakChars = 280 } = {}) {
  const queue = []; // {id, ownerId, text, ts, source}
  let seq = 0;
  const cap = Math.max(40, Math.min(maxSpeakChars, 1000));
  return {
    engines() { return { stt: !!sherpa?.transcribe, tts: !!kokoro?.synthesize, offline: true }; },
    // Background path: store transcript, never speak back.
    async listen(audio, { source = "background" } = {}) {
      if (!audio) return { ok: false, reason: "empty_audio" };
      if (!sherpa?.transcribe) return { ok: false, reason: "stt_not_enabled", queued: false };
      let text;
      try { text = await sherpa.transcribe(audio); } catch { return { ok: false, reason: "stt_failed" }; }
      text = String(text || "").trim();
      if (!text) return { ok: false, reason: "no_speech" };
      const rec = { id: `v${++seq}`, ownerId, text, ts: Date.now(), source };
      queue.push(rec);
      return { ok: true, id: rec.id, text, responded: false };
    },
    pending() { return queue.filter(r => r.ownerId === ownerId).map(({ id, text, ts, source }) => ({ id, text, ts, source })); },
    drain() { const mine = this.pending(); for (let i = queue.length - 1; i >= 0; i--) if (queue[i].ownerId === ownerId) queue.splice(i, 1); return mine; },
    // Owner-only spoken reply, short by design; text fallback if Kokoro off/fails.
    async speak(text, { requesterId = ownerId } = {}) {
      if (requesterId !== ownerId) return { ok: false, reason: "owner_only" };
      const clean = String(text || "").trim().slice(0, cap);
      if (!clean) return { ok: false, reason: "empty" };
      if (!kokoro?.synthesize) return { ok: true, mode: "text", text: clean };
      try {
        const audio = await kokoro.synthesize(clean);
        if (!audio) return { ok: true, mode: "text", text: clean };
        return { ok: true, mode: "audio", text: clean, audio };
      } catch { return { ok: true, mode: "text", text: clean }; }
    },
  };
}
