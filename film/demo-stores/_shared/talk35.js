// v35: the agent visibly TALKS in each home loop (mouth, body, the widget's speaking pulses), on the recorder's
// virtual clock: the mouth is pinned to a syllable envelope, the body plays exaggerated_talking.
(() => {
  let proxies = []; let open = 0; let shape = 'D'; let started = false;
  // the tunnel stores fly past for about a second each: there the agent talks from the first frame and nothing is typed
  const FROM0 = Boolean(window.__TALK_FROM0);
  if (FROM0 && window.__STORE) window.__STORE.question = '';
  const START = FROM0 ? 0 : 1.18;   // as store24.js: the agent answers once the question is sent
  // Gen 2.0: the face is three meshes (head, mouth, teeth) with the same mouth shapes, A (lips closed) to X (rest). All
  // three are pinned, and each syllable opens in another vowel.
  const SHAPES = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'X'];
  const VOWELS = ['D', 'C', 'E', 'D', 'B', 'E', 'C'];
  function pin(m) {
    const dict = m.morphTargetDictionary;
    const at = new Map(SHAPES.filter((k) => dict[k] != null).map((k) => [dict[k], k]));
    const original = m.morphTargetInfluences;
    const value = (k) => (k === shape ? 0.95 * open : 0);
    m.morphTargetInfluences = new Proxy(original, { set(target, prop, v) { const k = at.get(Number(prop)); target[prop] = k ? value(k) : v; return true; } });
    return { apply() { at.forEach((k, i) => { original[i] = value(k); }); } };
  }
  // speech-like: ~4.6 syllables/s, each a quick open-close, with a phrase-level swell and a short breath
  function envelope(t) {
    const u = t - START;
    if (u < 0) return 0;
    const syl = Math.max(0, Math.sin(2 * Math.PI * 4.6 * u)) ** 0.8;
    const phrase = 0.62 + 0.38 * Math.sin(2 * Math.PI * 0.85 * u + 0.6);
    const breath = u % 1.25 > 1.08 ? 0.15 : 1;
    return Math.min(1, syl * phrase * breath);
  }
  const orig = window.__frame;
  window.__frame = (t) => {
    orig(t);
    if (t >= START && !started) {
      started = true;
      window.dispatchEvent(new CustomEvent('avatar-animation', { detail: { name: 'exaggerated_talking', lifecycle: { times: 3, when: null, duration_in_ms: null }, toolCallId: 'demo-talk' } }));
      try { window.AvatarVoicechat.setSpeaking(true); } catch (e) {}
    }
    if (!proxies.length) proxies = [...new Set(window.__morphMeshes || [])].filter((m) => m.isMesh && m.morphTargetInfluences && m.morphTargetDictionary && m.morphTargetDictionary.D != null).map(pin);
    open = envelope(t);
    shape = VOWELS[Math.max(0, Math.floor((t - START) * 4.6)) % VOWELS.length];
    proxies.forEach((p) => p.apply());
    window.__talkState = { meshes: proxies.length, shape, open: Number(open.toFixed(3)) };
  };
})();
