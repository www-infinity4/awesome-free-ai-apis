// Lite YouTube facade — wire #4 (lite-youtube-embed pattern), radio/entrance.
// No iframe and no YouTube network until the user taps play: facade is a
// thumbnail + button; activation swaps in youtube-nocookie embed with
// autoplay. Keeps entrance/radio fast on phone, music choice stays Kris's
// shuffle/StarQuest serving, this only makes the player light.
const ID_RE = /^[A-Za-z0-9_-]{11}$/;
export function isVideoId(id) { return ID_RE.test(String(id || "")); }
export function facadeModel(id, title = "") {
  if (!isVideoId(id)) return { ok: false, reason: "bad_video_id" };
  return {
    ok: true, id, title: String(title || id),
    thumbnail: `https://i.ytimg.com/vi/${id}/hqdefault.jpg`,
    playLabel: `Play ${String(title || id)}`,
    iframe: null, // nothing loaded until activate()
  };
}
export function activate(id, { autoplay = true, mute = false } = {}) {
  if (!isVideoId(id)) return { ok: false, reason: "bad_video_id" };
  const params = new URLSearchParams({ rel: "0", playsinline: "1" });
  if (autoplay) params.set("autoplay", "1");
  if (mute) params.set("mute", "1");
  return { ok: true, id, src: `https://www.youtube-nocookie.com/embed/${id}?${params}` };
}
export function facadeHtml(id, title = "") {
  const m = facadeModel(id, title);
  if (!m.ok) return "";
  const esc = (s) => s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  return `<button class="lite-yt" data-video-id="${m.id}" aria-label="${esc(m.playLabel)}"><img loading="lazy" src="${m.thumbnail}" alt=""><span aria-hidden="true">▶</span></button>`;
}
