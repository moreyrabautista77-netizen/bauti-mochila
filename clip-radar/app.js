/* Clip Radar — todo corre en el navegador, sin internet. */
'use strict';
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const toast = (m) => { const t = $('#toast'); t.textContent = m; t.classList.add('show'); clearTimeout(toast._t); toast._t = setTimeout(() => t.classList.remove('show'), 2200); };
const fmt = (s) => { s = Math.max(0, Math.round(s)); const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = s % 60; return (h ? h + ':' + String(m).padStart(2, '0') : m) + ':' + String(x).padStart(2, '0'); };
const parseT = (v) => { const p = String(v).trim().split(':').map(Number); if (p.some(isNaN)) return NaN; return p.reduce((a, b) => a * 60 + b, 0); };
const esc = (s) => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

/* ---------------- pestañas ---------------- */
$$('#tabs button').forEach(b => b.onclick = () => {
  $$('#tabs button').forEach(x => x.classList.toggle('active', x === b));
  $$('.view').forEach(v => v.classList.toggle('active', v.id === 'view-' + b.dataset.view));
  if (b.dataset.view === 'moments') drawTimeline();
  if (b.dataset.view === 'log') renderLog();
});

/* =====================================================================
   1. BUSCAR MOMENTOS
   ===================================================================== */
const video = $('#video');
const S = { file: null, win: 0.5, exc: null, aud: null, chat: null, cands: [], start: 0, end: 0, sel: -1, chatMsgs: [], cues: [] };

/* ---------- carga de archivos ---------- */
function loadFile(f) {
  if (!f) return;
  S.file = f; S.exc = S.aud = S.chat = null; S.cands = []; S.sel = -1;
  video.src = URL.createObjectURL(f);
  $('#btnExport').disabled = $('#btnExportAll').disabled = false;
  $('#drop span').textContent = f.name;
  $('#anStatus').textContent = (f.size / 1e9).toFixed(2) + ' GB' + (f.size > 1.6e9 ? ' — muy pesado para analizar el audio. Usá solo el chat (destildá "Usar audio") o cortalo en partes.' : '');
  if (f.size > 1.6e9 && S.chatMsgs.length) $('#useAudio').checked = false;
  updAnalyzeBtn(); renderCands(); drawTimeline();
}
function updAnalyzeBtn() { $('#btnAnalyze').disabled = !(S.file || S.chatMsgs.length); }
$('#fileIn').onchange = e => loadFile(e.target.files[0]);
const drop = $('#drop');
drop.ondragover = e => { e.preventDefault(); drop.classList.add('over'); };
drop.ondragleave = () => drop.classList.remove('over');
drop.ondrop = e => {
  e.preventDefault(); drop.classList.remove('over');
  for (const f of e.dataTransfer.files) {
    if (/\.(srt|vtt)$/i.test(f.name)) loadSubs(f);
    else if (/\.(json|txt|log|csv)$/i.test(f.name)) loadChat(f);
    else loadFile(f);
  }
};
video.onloadedmetadata = () => { if (!S.cands.length) setCut(0, Math.min(video.duration, +$('#clipLen').value)); drawTimeline(); };
video.ontimeupdate = () => { drawTimeline(); if (S.previewing && video.currentTime >= S.end) { video.pause(); S.previewing = false; } };

/* ---------- chat ---------- */
// Formatos: TwitchDownloader (.json), yt-dlp live_chat (.json por línea), texto "[0:12:34] usuario: mensaje"
function parseChat(text) {
  const out = []; text = text.replace(/^﻿/, '');
  try {
    const j = JSON.parse(text);
    const arr = Array.isArray(j) ? j : j.comments;
    if (arr) for (const c of arr) {
      const t = c.content_offset_seconds ?? c.offset ?? c.time ?? c.t;
      const m = c.message?.body ?? (typeof c.message === 'string' ? c.message : null) ?? c.text ?? c.body ?? '';
      if (t != null) out.push({ t: +t, txt: String(m) });
    }
    if (out.length) return out;
  } catch (_) { /* no es un JSON único */ }
  for (const line of text.split(/\r?\n/)) {
    const L = line.trim(); if (!L) continue;
    if (L[0] === '{') { // yt-dlp live_chat.json
      try {
        const o = JSON.parse(L), r = o.replayChatItemAction; if (!r) continue;
        const t = +r.videoOffsetTimeMsec / 1000;
        for (const a of r.actions || []) {
          const it = a.addChatItemAction?.item; const rd = it?.liveChatTextMessageRenderer || it?.liveChatPaidMessageRenderer; if (!rd) continue;
          const txt = (rd.message?.runs || []).map(x => x.text ?? (x.emoji?.shortcuts?.[0] || '')).join('');
          out.push({ t, txt, paid: !!it.liveChatPaidMessageRenderer });
        }
      } catch (_) { }
      continue;
    }
    const m = L.match(/^\[?(\d{1,2}:\d{2}(?::\d{2})?(?:[.,]\d+)?)\]?\s+(.*)$/);
    if (m) { const t = parseT(m[1].replace(',', '.')); if (!isNaN(t)) out.push({ t, txt: m[2].replace(/^[^:]{1,40}:\s*/, '') }); }
  }
  return out;
}
async function loadChat(f) {
  if (!f) return;
  const msgs = parseChat(await f.text()).filter(m => m.t >= 0).sort((a, b) => a.t - b.t);
  if (!msgs.length) { $('#chatInfo').textContent = 'No reconocí el formato del chat. Mirá el LEEME.'; return; }
  S.chatMsgs = msgs;
  $('#chatInfo').textContent = `${msgs.length.toLocaleString('es-AR')} mensajes · hasta ${fmt(msgs[msgs.length - 1].t)}`;
  updAnalyzeBtn();
}
$('#chatIn').onchange = e => loadChat(e.target.files[0]);

/* ---------- subtítulos / transcripción ---------- */
function parseSubs(text) {
  const cues = []; const tt = s => { s = s.trim().replace(',', '.'); const p = s.split(':').map(Number); return p.reduce((a, b) => a * 60 + b, 0); };
  const blocks = text.replace(/\r/g, '').split(/\n\n+/);
  let prevLast = '';
  for (const b of blocks) {
    const lines = b.split('\n'); const i = lines.findIndex(l => l.includes('-->')); if (i < 0) continue;
    const [a, z] = lines[i].split('-->'); const s = tt(a), e = tt(z.trim().split(/\s+/)[0]);
    if (!(e - s > 0.05)) continue; // cues de 10 ms de los subtítulos automáticos de YouTube
    let tx = lines.slice(i + 1).map(l => l.replace(/<[^>]+>/g, '').replace(/&nbsp;/g, ' ').trim()).filter(Boolean);
    if (tx.length > 1 && tx[0] === prevLast) tx = tx.slice(1); // líneas repetidas del auto-caption
    if (!tx.length) continue;
    prevLast = tx[tx.length - 1];
    const txt = tx.join(' ').replace(/\s+/g, ' ').trim(); if (txt) cues.push({ s, e, txt });
  }
  return cues;
}
async function loadSubs(f) {
  if (!f) return;
  S.cues = parseSubs(await f.text());
  $('#subInfo').textContent = S.cues.length ? `${S.cues.length} líneas · hasta ${fmt(S.cues[S.cues.length - 1].e)}` : 'No se encontraron subtítulos en el archivo.';
  $('#burnSubs').checked = !!S.cues.length; renderTranscript();
}
$('#subIn').onchange = e => loadSubs(e.target.files[0]);

/* ---------- análisis ---------- */
const KW = /k+e+k+w|\blu+l\b|lmao|\bj[ae]j[ae]|jsjs|ksks|\bxd+\b|\bomg\b|pog|\bclip|\bn+o{2,}\b|wtf|monka|\bgg\b|\?{2,}|!{2,}|\bdios\b|\buf+\b|\ba{3,}\b|😂|🤣|😱|💀|🔥/i;
const STOP = new Set('de la el que y a en lo los las un una es no si se me te le por con para al del mas más pero ya o como q mi tu su eso esto este esta hay muy bien jaja'.split(' '));

$('#btnAnalyze').onclick = async () => {
  const st = $('#anStatus'); $('#btnAnalyze').disabled = true;
  try {
    S.aud = S.chat = null;
    if ($('#useAudio').checked && S.file) {
      st.textContent = 'Leyendo archivo…';
      const buf = await S.file.arrayBuffer();
      st.textContent = 'Decodificando audio (puede tardar 1–2 min en VODs largos)…';
      const SR = 8000; // alcanza para medir volumen y ahorra memoria
      const audio = await new OfflineAudioContext(1, SR, SR).decodeAudioData(buf);
      S.aud = audioCurve(audio);
    }
    if (S.chatMsgs.length) S.chat = chatCurve();
    if (!S.aud && !S.chat) { st.textContent = 'Cargá un video (con "Usar audio") o un chat.'; return; }
    st.textContent = 'Buscando picos…'; await new Promise(r => setTimeout(r));
    combine();
    const src = [S.aud && 'audio', S.chat && 'chat'].filter(Boolean).join(' + ');
    st.textContent = `Listo (${src}): ${S.cands.length} candidatos.`;
  } catch (err) {
    console.error(err);
    st.textContent = 'No se pudo leer el audio (' + (err.message || err) + '). Probá con MP4/WEBM o analizá solo con el chat.';
  } finally { updAnalyzeBtn(); }
};

function rollingMedian(arr, half, step = 4) {
  const n = arr.length, out = new Float32Array(n); let last = 0;
  for (let i = 0; i < n; i++) {
    if (i % step === 0) { const a = Math.max(0, i - half), b = Math.min(n, i + half); const s = Array.from(arr.subarray(a, b)).sort((x, y) => x - y); last = s[s.length >> 1]; }
    out[i] = last;
  }
  return out;
}
function smooth(arr, k) {
  const n = arr.length, out = new Float32Array(n), cs = new Float64Array(n + 1);
  for (let i = 0; i < n; i++) cs[i + 1] = cs[i] + arr[i];
  for (let i = 0; i < n; i++) { const a = Math.max(0, i - k), b = Math.min(n, i + k + 1); out[i] = (cs[b] - cs[a]) / (b - a); }
  return out;
}
function audioCurve(audio) {
  const sr = audio.sampleRate, hop = Math.round(sr * S.win), n = Math.floor(audio.length / hop);
  const chans = []; for (let c = 0; c < audio.numberOfChannels; c++) chans.push(audio.getChannelData(c));
  const db = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    let sum = 0; const o = i * hop;
    for (let j = 0; j < hop; j++) { let v = 0; for (const ch of chans) v += ch[o + j]; v /= chans.length; sum += v * v; }
    db[i] = 10 * Math.log10(sum / hop + 1e-10);
  }
  // nivel "normal" = mediana de ±60 s; la emoción es lo que sobresale
  const base = rollingMedian(db, Math.round(60 / S.win)), raw = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    const jump = i ? Math.max(0, db[i] - db[i - 1] - 4) : 0; // golpes repentinos (grito, risa)
    raw[i] = db[i] < -60 ? 0 : Math.max(0, db[i] - base[i]) + jump * 0.5;
  }
  return smooth(raw, Math.round(1.5 / S.win));
}
function chatCurve() {
  const delay = +$('#chatDelay').value || 0, last = S.chatMsgs[S.chatMsgs.length - 1].t;
  const dur = Math.max(video.duration || 0, last), n = Math.ceil(dur / S.win) + 1, cnt = new Float32Array(n);
  for (const m of S.chatMsgs) {
    const i = Math.floor((m.t - delay) / S.win); if (i < 0 || i >= n) continue;
    cnt[i] += 1 + (KW.test(m.txt) ? 1.5 : 0) + (m.paid ? 3 : 0);
  }
  const rate = smooth(cnt, Math.round(2.5 / S.win)), base = rollingMedian(rate, Math.round(120 / S.win)), out = new Float32Array(n);
  for (let i = 0; i < n; i++) out[i] = Math.max(0, (rate[i] - base[i]) / (base[i] + 0.15));
  return out;
}
function p99(a) { const s = Array.from(a).filter(v => v > 0).sort((x, y) => x - y); return s.length ? s[Math.floor(s.length * 0.99)] || s[s.length - 1] : 1; }
function combine() {
  const A = S.aud, C = S.chat, n = Math.max(A ? A.length : 0, C ? C.length : 0);
  const na = A ? p99(A) : 1, nc = C ? p99(C) : 1, exc = new Float32Array(n);
  const wa = A && C ? 0.45 : 1, wc = A && C ? 0.55 : 1;
  for (let i = 0; i < n; i++) {
    const a = A && i < A.length ? Math.min(1.5, A[i] / na) : 0, c = C && i < C.length ? Math.min(1.5, C[i] / nc) : 0;
    exc[i] = wa * a + wc * c;
  }
  S.exc = exc; findCandidates();
}

function findCandidates() {
  if (!S.exc) return;
  const len = +$('#clipLen').value, want = +$('#nCand').value || 10, exc = S.exc, n = exc.length;
  const dur = video.duration || n * S.win, used = new Uint8Array(n), out = [], lenW = Math.round(len / S.win);
  let thr = 0; for (const v of exc) thr = Math.max(thr, v); thr *= 0.12;
  while (out.length < want) {
    let bi = -1, bv = thr;
    for (let i = 0; i < n; i++) if (!used[i] && exc[i] > bv) { bv = exc[i]; bi = i; }
    if (bi < 0) break;
    const peak = bi * S.win;
    // el pico cae a un ~35 % del clip: poco contexto antes, reacción después
    let end = Math.min(dur, Math.max(0, peak - len * 0.35) + len), start = Math.max(0, end - len);
    const a = Math.round(start / S.win), b = Math.min(n, a + lenW);
    let s = 0; for (let i = a; i < b; i++) s += exc[i];
    out.push({ start, end, peak, val: bv * 0.6 + (s / Math.max(1, b - a)) * 1.4, why: reasons(start, end) });
    for (let i = Math.max(0, bi - lenW); i < Math.min(n, bi + lenW); i++) used[i] = 1;
  }
  const mx = Math.max(...out.map(c => c.val), 1e-6);
  out.forEach(c => c.score = Math.round(100 * c.val / mx));
  out.sort((x, y) => y.score - x.score);
  S.cands = out; S.sel = -1; renderCands(); drawTimeline();
}
function reasons(start, end) {
  const why = [];
  const a = Math.floor(start / S.win), b = Math.ceil(end / S.win);
  if (S.aud) { let m = 0; for (let i = a; i < Math.min(b, S.aud.length); i++) m = Math.max(m, S.aud[i]); if (m > 3) why.push(`audio +${Math.round(m)} dB`); }
  if (S.chatMsgs.length) {
    const delay = +$('#chatDelay').value || 0, inWin = S.chatMsgs.filter(m => m.t - delay >= start && m.t - delay < end);
    const last = S.chatMsgs[S.chatMsgs.length - 1].t, avg = S.chatMsgs.length / Math.max(1, last) * (end - start);
    if (inWin.length && avg) why.push(`chat x${(inWin.length / avg).toFixed(1)}`);
    const freq = {}; for (const m of inWin) for (const w of new Set(m.txt.toLowerCase().split(/[^\p{L}\p{N}?!]+/u))) if (w.length > 1 && !STOP.has(w)) freq[w] = (freq[w] || 0) + 1;
    const top = Object.entries(freq).sort((x, y) => y[1] - x[1]).slice(0, 3).filter(x => x[1] > 2).map(x => x[0]);
    if (top.length) why.push('"' + top.join(', ') + '"');
  }
  return why.join(' · ');
}
$('#clipLen').onchange = () => { if (S.exc) findCandidates(); else setCut(S.start, S.start + +$('#clipLen').value); };
$('#nCand').onchange = () => findCandidates();
$('#chatDelay').onchange = () => { if (S.exc && S.chatMsgs.length) { S.chat = chatCurve(); combine(); } };

function renderCands() {
  const el = $('#candList');
  if (!S.cands.length) { el.innerHTML = '<div class="empty">' + (S.exc ? 'No se encontraron picos claros.' : 'Todavía no hay análisis.') + '</div>'; return; }
  el.innerHTML = S.cands.map((c, i) => `<div class="cand${i === S.sel ? ' sel' : ''}" data-i="${i}">
    <div class="n">${i + 1}</div>
    <div class="meta"><div>${fmt(c.start)} → ${fmt(c.end)} <span class="hint">pico ${fmt(c.peak)}</span></div>
    ${c.why ? `<div class="why">${esc(c.why)}</div>` : ''}
    <div class="bar" style="width:${c.score}%"></div></div>
    <div class="pill">${c.score}</div></div>`).join('');
  $$('.cand', el).forEach(d => d.onclick = () => selectCand(+d.dataset.i, true));
}
function selectCand(i, play) {
  S.sel = i; const c = S.cands[i]; setCut(c.start, c.end); renderCands();
  if (play) preview();
}
function setCut(a, b) {
  const d = video.duration || 1e9;
  S.start = Math.max(0, Math.min(a, d)); S.end = Math.max(S.start + 1, Math.min(b, d));
  $('#cutStart').value = fmt(S.start); $('#cutEnd').value = fmt(S.end);
  const L = Math.round(S.end - S.start);
  $('#cutDur').textContent = L + ' s' + (L < 61 ? ' · no entra en pagos de TikTok (+1 min)' : '');
  renderTranscript(); drawTimeline();
}
$('#cutStart').onchange = e => { const v = parseT(e.target.value); if (!isNaN(v)) setCut(v, S.end); };
$('#cutEnd').onchange = e => { const v = parseT(e.target.value); if (!isNaN(v)) setCut(S.start, v); };
$$('[data-nudge]').forEach(b => b.onclick = () => {
  const [w, d] = b.dataset.nudge.split(':'); if (w === 'start') setCut(S.start + +d, S.end); else setCut(S.start, S.end + +d);
});
$('#btnSetIn').onclick = () => setCut(video.currentTime, Math.max(S.end, video.currentTime + 5));
$('#btnSetOut').onclick = () => setCut(S.start, video.currentTime);
function preview() { if (!video.src) return; video.currentTime = S.start; S.previewing = true; video.play(); }
$('#btnPreview').onclick = preview;

/* ---------- lo que se dice ---------- */
function clipText() { return S.cues.filter(c => c.e > S.start && c.s < S.end).map(c => c.txt).join(' '); }
function renderTranscript() {
  const el = $('#transcript'); if (!el) return;
  if (!S.cues.length) { el.innerHTML = '<span class="hint">Cargá los subtítulos (.srt / .vtt) del video para ver y buscar lo que se dice.</span>'; return; }
  el.textContent = clipText() || '(no se habla en este tramo)';
}
$('#subSearch').oninput = () => {
  const q = $('#subSearch').value.trim().toLowerCase(), el = $('#subHits');
  if (q.length < 2) { el.innerHTML = ''; return; }
  const norm = s => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
  const hits = S.cues.filter(c => norm(c.txt).includes(norm(q))).slice(0, 40);
  const src = S.chatMsgs.length && !hits.length ? 'chat' : 'subs';
  const list = src === 'subs' ? hits.map(c => ({ t: c.s, txt: c.txt })) : S.chatMsgs.filter(m => norm(m.txt).includes(norm(q))).slice(0, 40);
  el.innerHTML = list.length ? list.map(h => `<div class="hit" data-t="${h.t}"><b>${fmt(h.t)}</b> ${esc(h.txt)}</div>`).join('') : '<span class="hint">Sin resultados.</span>';
  $$('.hit', el).forEach(d => d.onclick = () => { const t = +d.dataset.t, L = +$('#clipLen').value; setCut(Math.max(0, t - L * 0.3), Math.max(0, t - L * 0.3) + L); preview(); });
};
$('#btnToCopy').onclick = () => {
  const t = clipText(); if (!t) return toast('No hay texto para este tramo.');
  $('#cpQuote').value = t.slice(0, 400); $$('#tabs button').find(b => b.dataset.view === 'copy').click(); toast('Texto enviado a Títulos.');
};

/* ---------- línea de tiempo ---------- */
const tl = $('#timeline');
function drawTimeline() {
  const w = tl.clientWidth || 800, h = 90, dpr = devicePixelRatio || 1;
  if (tl.width !== w * dpr) { tl.width = w * dpr; tl.height = h * dpr; }
  const g = tl.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, w, h);
  const dur = video.duration || (S.exc ? S.exc.length * S.win : 0);
  if (!dur) { g.fillStyle = '#9a9aa8'; g.font = '12px Segoe UI, sans-serif'; g.fillText('La curva de emoción del stream aparece acá después de analizar.', 12, 48); return; }
  const X = t => t / dur * w;
  const curve = (arr, color) => {
    if (!arr) return; const nm = p99(arr) * 1.3 || 1, n = arr.length, step = Math.max(1, Math.floor(n / w));
    g.beginPath(); g.moveTo(0, h);
    for (let i = 0; i < n; i += step) { let m = 0; for (let j = i; j < Math.min(n, i + step); j++) m = Math.max(m, arr[j]); g.lineTo(X(i * S.win), h - 4 - Math.min(1, m / nm) * (h - 14)); }
    g.lineTo(X(n * S.win), h); g.closePath(); g.fillStyle = color; g.fill();
  };
  curve(S.aud, '#ff7a1a55'); curve(S.chat, '#7a8cff55');
  S.cands.forEach((c, i) => {
    g.fillStyle = i === S.sel ? '#ff7a1a' : '#ffffff22'; g.fillRect(X(c.start), 0, Math.max(2, X(c.end) - X(c.start)), 10);
    g.fillStyle = '#fff'; g.font = 'bold 10px Segoe UI, sans-serif'; g.fillText(i + 1, X(c.start) + 2, 9);
  });
  g.fillStyle = '#3ccf7a44'; g.fillRect(X(S.start), 10, Math.max(2, X(S.end) - X(S.start)), h - 10);
  g.fillStyle = '#fff'; g.fillRect(X(video.currentTime || 0), 0, 1.5, h);
  if (S.aud && S.chat) { g.font = '10px Segoe UI, sans-serif'; g.fillStyle = '#ffa45c'; g.fillText('■ audio', w - 90, 22); g.fillStyle = '#9aa6ff'; g.fillText('■ chat', w - 45, 22); }
}
tl.onclick = e => { const dur = video.duration; if (!dur) return; const r = tl.getBoundingClientRect(); video.currentTime = (e.clientX - r.left) / r.width * dur; };
addEventListener('resize', drawTimeline);

/* ---------- exportar: graba en tiempo real con MediaRecorder ---------- */
let audioCtx = null, audioDest = null;
function pickMime() {
  const opts = ['video/mp4;codecs=avc1.640028,mp4a.40.2', 'video/mp4', 'video/webm;codecs=vp9,opus', 'video/webm'];
  return opts.find(m => window.MediaRecorder && MediaRecorder.isTypeSupported(m)) || '';
}
async function exportClip(label) {
  const mode = $('#expMode').value, hook = $('#hookText').value.trim(), subs = $('#burnSubs').checked && S.cues.length, st = $('#expStatus');
  if (!audioCtx) {
    audioCtx = new AudioContext();
    const src = audioCtx.createMediaElementSource(video);
    audioDest = audioCtx.createMediaStreamDestination();
    src.connect(audioDest); src.connect(audioCtx.destination);
  }
  await audioCtx.resume();
  const W = mode === 'orig' ? video.videoWidth : 1080, H = mode === 'orig' ? video.videoHeight : 1920;
  const cv = document.createElement('canvas'); cv.width = W; cv.height = H; const g = cv.getContext('2d');
  const draw = () => {
    const vw = video.videoWidth, vh = video.videoHeight;
    if (mode === 'orig') g.drawImage(video, 0, 0, W, H);
    else if (mode === 'crop') {
      const sc = Math.max(W / vw, H / vh), dw = vw * sc, dh = vh * sc, fx = +$('#cropX').value / 100;
      g.drawImage(video, -(dw - W) * fx, (H - dh) / 2, dw, dh);
    } else {
      const sc = Math.max(W / vw, H / vh);
      g.filter = 'blur(40px) brightness(.55)'; g.drawImage(video, (W - vw * sc) / 2, (H - vh * sc) / 2, vw * sc, vh * sc); g.filter = 'none';
      const dh = vh * W / vw; g.drawImage(video, 0, (H - dh) / 2, W, dh);
    }
    if (hook) drawHook(g, hook, W, H);
    if (subs) drawSubs(g, video.currentTime, W, H, mode !== 'orig');
  };
  const stream = new MediaStream([...cv.captureStream(30).getVideoTracks(), ...audioDest.stream.getAudioTracks()]);
  const mime = pickMime(); const rec = new MediaRecorder(stream, mime ? { mimeType: mime, videoBitsPerSecond: 8e6 } : {});
  const chunks = []; rec.ondataavailable = e => e.data.size && chunks.push(e.data);
  const done = new Promise(res => rec.onstop = () => {
    const blob = new Blob(chunks, { type: rec.mimeType || 'video/webm' });
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob);
    a.download = `clip_${fmt(S.start).replace(/:/g, '-')}.${(rec.mimeType || '').includes('mp4') ? 'mp4' : 'webm'}`; a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 60000); res();
  });
  S.previewing = false; video.pause(); video.currentTime = S.start;
  await new Promise(r => video.addEventListener('seeked', r, { once: true }));
  draw(); rec.start(500); await video.play();
  await new Promise(res => {
    const loop = () => {
      if (S.cancel) { video.pause(); rec.stop(); return res(); }
      draw(); st.textContent = `${label || 'Grabando'}… ${fmt(video.currentTime - S.start)} / ${fmt(S.end - S.start)}`;
      if (video.currentTime >= S.end || video.ended) { video.pause(); rec.stop(); return res(); }
      requestAnimationFrame(loop);
    };
    loop();
  });
  await done;
}
async function runExport(list) {
  if (!video.src || S.recording) return;
  S.recording = true; S.cancel = false; $('#btnExport').disabled = $('#btnExportAll').disabled = true; $('#btnCancel').hidden = false;
  try {
    if (!list) await exportClip();
    else for (let k = 0; k < list.length && !S.cancel; k++) { selectCand(list[k], false); await exportClip(`Clip ${k + 1} de ${list.length}`); }
    $('#expStatus').textContent = S.cancel ? 'Cancelado.' : list ? `Listo: ${list.length} clips descargados.` : 'Clip descargado.';
  } catch (err) { console.error(err); $('#expStatus').textContent = 'Error al exportar: ' + (err.message || err); }
  S.recording = false; $('#btnExport').disabled = $('#btnExportAll').disabled = false; $('#btnCancel').hidden = true;
}
$('#btnExport').onclick = () => runExport();
$('#btnExportAll').onclick = () => {
  if (!S.cands.length) return toast('Primero analizá el video.');
  const k = Math.min(S.cands.length, +$('#nExport').value || 5);
  runExport([...Array(k).keys()]);
};
$('#btnCancel').onclick = () => { S.cancel = true; };

function wrapLines(g, text, maxW) {
  const words = text.split(/\s+/), lines = []; let cur = '';
  for (const w of words) { const t = cur ? cur + ' ' + w : w; if (g.measureText(t).width > maxW && cur) { lines.push(cur); cur = w; } else cur = t; }
  if (cur) lines.push(cur); return lines;
}
function outlined(g, txt, x, y, size, fill) {
  g.lineWidth = size * 0.18; g.strokeStyle = '#000'; g.lineJoin = 'round'; g.strokeText(txt, x, y); g.fillStyle = fill; g.fillText(txt, x, y);
}
function drawHook(g, text, W, H) {
  const size = Math.round(W * 0.07); g.font = `900 ${size}px Impact, "Arial Black", sans-serif`; g.textAlign = 'center';
  const lines = wrapLines(g, text.toUpperCase(), W * 0.88), y0 = H * 0.16 - (lines.length - 1) * size * 0.55;
  lines.forEach((l, i) => outlined(g, l, W / 2, y0 + i * size * 1.1, size, '#fff'));
}
// subtítulos de 3 palabras con la palabra que se dice en amarillo
function drawSubs(g, t, W, H, vertical) {
  const c = S.cues.find(c => t >= c.s && t < c.e); if (!c) return;
  const words = c.txt.split(/\s+/).filter(Boolean); if (!words.length) return;
  const per = (c.e - c.s) / words.length, idx = Math.min(words.length - 1, Math.floor((t - c.s) / per)), g0 = Math.floor(idx / 3) * 3;
  const grp = words.slice(g0, g0 + 3).map(w => w.toUpperCase());
  const size = Math.round(vertical ? W * 0.085 : H * 0.075); g.font = `900 ${size}px Impact, "Arial Black", sans-serif`; g.textAlign = 'left';
  const sp = g.measureText(' ').width, widths = grp.map(w => g.measureText(w).width);
  let total = widths.reduce((a, b) => a + b, 0) + sp * (grp.length - 1), sc = 1;
  if (total > W * 0.9) { sc = W * 0.9 / total; g.font = `900 ${Math.round(size * sc)}px Impact, "Arial Black", sans-serif`; }
  let x = W / 2 - total * sc / 2; const y = vertical ? H * 0.72 : H * 0.88;
  grp.forEach((w, i) => { outlined(g, w, x, y, size * sc, g0 + i === idx ? '#ffe600' : '#fff'); x += (widths[i] + sp) * sc; });
}

/* =====================================================================
   2. PUNTAJE DEL CLIP
   ===================================================================== */
const QS = [
  { id: 'hook', t: '¿Cuándo pasa lo fuerte?', max: 20, o: [['En el segundo 0–1', 20], ['En los primeros 3 s', 12], ['Arranca con contexto, lo fuerte llega después', 3]],
    fix: 'Cortá el inicio: el clip tiene que arrancar en el momento fuerte o a 1 s de él. El contexto va en el texto de pantalla, no en los primeros segundos.' },
  { id: 'trend', t: '¿El tema está en tendencia?', max: 18, o: [['Explotando hoy', 18], ['Creciendo esta semana', 12], ['Nicho estable', 6], ['Ya pasó', 1]],
    fix: 'Elegí momentos de temas que estén subiendo ahora (mirá la pestaña Explorar de TikTok y las tendencias de YouTube antes de clipear).' },
  { id: 'fresh', t: '¿Hace cuánto pasó?', max: 12, o: [['Menos de 6 h', 12], ['Menos de 24 h', 9], ['1–3 días', 5], ['Más', 2]],
    fix: 'En clipping gana el que sube primero. Apuntá a publicar en menos de 6 h desde que pasó.' },
  { id: 'who', t: '¿Qué tan conocido es el protagonista?', max: 10, o: [['Muy conocido', 10], ['Mediano', 6], ['Chico', 3], ['Desconocido', 1]],
    fix: 'Los clips de gente conocida se buscan y se comparten más. Si es chico, compensá con un momento que se entienda solo.' },
  { id: 'emo', t: 'Emoción principal', max: 10, o: [['Polémica / pelea', 10], ['Risa', 9], ['Sorpresa / fail', 9], ['Épico / logro', 7], ['Dato útil', 6], ['Emotivo', 6], ['Nada claro', 1]],
    fix: 'Si el clip no tiene una emoción clara (risa, bronca, sorpresa), probablemente no es el momento. Buscá otro pico.' },
  { id: 'ctx', t: '¿Se entiende sin haber visto el stream?', max: 8, o: [['Sí', 8], ['Más o menos', 4], ['No', 0]],
    fix: 'Agregá un texto arriba que explique en 6 palabras qué está pasando.' },
  { id: 'subs', t: 'Subtítulos', max: 6, o: [['Grandes y animados', 6], ['Básicos', 3], ['No tiene', 0]],
    fix: 'Poné subtítulos grandes: mucha gente mira sin sonido.' },
  { id: 'end', t: '¿Cómo termina?', max: 6, o: [['Remate o loop', 6], ['Normal', 3], ['Se corta flojo', 0]],
    fix: 'Terminá justo después del remate, o hacé que el final empalme con el inicio (loop): sube la retención.' },
  { id: 'fmt', t: 'Vertical y con la cara visible', max: 5, o: [['Sí', 5], ['Una de las dos', 2], ['No', 0]],
    fix: 'Pasalo a 9:16 con la cara o la acción grande en el centro (la pestaña 1 lo hace).' },
  { id: 'txt', t: 'Texto gancho en pantalla', max: 5, o: [['Sí, genera curiosidad', 5], ['Sí, pero descriptivo', 2], ['No', 0]],
    fix: 'Agregá un texto arriba que abra una pregunta ("No puede ser lo que hizo…"), no que cuente el final.' },
  { id: 'sat', t: '¿Cuántos ya subieron este mismo clip?', max: 0, min: -12, o: [['Nadie todavía', 0], ['Algunos', -5], ['Está en todos lados', -12]],
    fix: 'El clip ya está repetido. O sos más rápido, o le agregás algo propio (reacción, comentario, recopilado) para que no sea uno más.' },
];
const MONO = [
  { id: 'raw', t: 'Solo lo recorté, no le agregué nada mío', w: 3 },
  { id: 'voice', t: 'Agregué mi voz, comentario o reacción', w: -2 },
  { id: 'edit', t: 'Edición propia: zooms, subtítulos, efectos, texto', w: -1 },
  { id: 'comp', t: 'Es un recopilado / ranking con varios momentos y narración', w: -1 },
  { id: 'perm', t: 'Tengo permiso del creador o es una campaña de clipping paga', w: -2 },
  { id: 'music', t: 'Tiene música con copyright de fondo', w: 2 },
  { id: 'tv', t: 'Es de TV, deporte o película (no de un streamer)', w: 3 },
];
const SC = JSON.parse(localStorage.getItem('cr_score') || '{}');
function renderQs() {
  $('#qs').innerHTML = QS.map(q => `<div class="q"><div class="qt">${q.t}</div><div class="opts">${q.o.map((o, i) =>
    `<button data-q="${q.id}" data-i="${i}" class="${SC[q.id] === i ? 'on' : ''}">${o[0]}</button>`).join('')}</div></div>`).join('');
  $$('#qs .opts button').forEach(b => b.onclick = () => { SC[b.dataset.q] = +b.dataset.i; saveSc(); renderQs(); computeScore(); });
  $('#monoQs').innerHTML = MONO.map(m => `<label class="chk"><input type="checkbox" data-m="${m.id}" ${SC['m_' + m.id] ? 'checked' : ''}><span>${m.t}</span></label>`).join('');
  $$('#monoQs input').forEach(c => c.onchange = () => { SC['m_' + c.dataset.m] = c.checked; saveSc(); computeScore(); });
}
function saveSc() { SC.name = $('#scName').value; SC.plat = $('#scPlat').value; SC.dur = $('#scDur').value; localStorage.setItem('cr_score', JSON.stringify(SC)); }
['#scName', '#scPlat', '#scDur'].forEach(s => $(s).addEventListener('input', () => { saveSc(); computeScore(); }));

function computeScore() {
  let total = 0, answered = 0; const rows = [], lost = [];
  for (const q of QS) {
    const i = SC[q.id];
    if (i == null) { rows.push({ t: q.t, v: null, q }); continue; }
    answered++; const v = q.o[i][1]; total += v; rows.push({ t: q.t, v, q });
    const gap = q.max - v; if (gap > 0 || v < 0) lost.push({ q, gap: gap || -v });
  }
  const plat = $('#scPlat').value, dur = +$('#scDur').value || 0;
  // duración: penaliza clips largos para Shorts y fuera de rango
  let durPen = 0; const durNotes = [];
  if (plat !== 'tiktok' && dur > 180) { durPen = -15; durNotes.push('YouTube Shorts acepta hasta 3 min: este clip no se publica como Short.'); }
  if (dur > 90) { durPen -= 4; durNotes.push('Más de 90 s: la retención suele caer. Recortá todo lo que no sea el momento.'); }
  if (dur < 12) { durPen -= 3; durNotes.push('Menos de 12 s: casi no hay tiempo para construir el momento.'); }
  total = Math.max(0, Math.min(100, total + durPen));
  $('#scNum').textContent = answered ? total : '–';
  const lbl = !answered ? ['Contestá las preguntas', ''] : total >= 75 ? ['Alto potencial', 'Publicalo rápido.'] : total >= 55 ? ['Potencial medio', 'Arreglá lo de abajo antes de subir.'] : total >= 35 ? ['Flojo', 'Así como está probablemente no despega.'] : ['Muy flojo', 'Buscá otro momento.'];
  $('#scLabel').textContent = lbl[0];
  $('#scSub').textContent = (answered < QS.length && answered ? `Faltan ${QS.length - answered} respuestas. ` : '') + lbl[1];
  drawGauge(answered ? total : 0);
  lost.sort((a, b) => b.gap - a.gap);
  $('#fixes').innerHTML = [...durNotes, ...lost.slice(0, 4).map(l => l.q.fix)].map(f => `<li>${esc(f)}</li>`).join('') || '<li class="hint">Nada urgente.</li>';
  $('#breakdown').innerHTML = rows.map(r => {
    const neg = r.q.min != null; const pct = r.v == null ? 0 : neg ? (r.v / r.q.min) * 100 : (r.v / r.q.max) * 100;
    return `<div class="br"><span>${r.t}</span><div class="track"><div class="fill${neg ? ' neg' : ''}" style="width:${pct}%"></div></div><span>${r.v == null ? '—' : r.v + (neg ? '' : ' / ' + r.q.max)}</span></div>`;
  }).join('') + (durPen ? `<div class="br"><span>Duración</span><div class="track"><div class="fill neg" style="width:${Math.min(100, -durPen * 5)}%"></div></div><span>${durPen}</span></div>` : '');
  computeMono(plat, dur);
  S.lastScore = answered ? total : null;
}
function computeMono(plat, dur) {
  let r = 0; const notes = [];
  for (const m of MONO) if (SC['m_' + m.id]) r += m.w;
  if (SC.m_raw && (SC.m_voice || SC.m_edit || SC.m_comp)) r -= 3; // marcó las dos cosas: vale lo agregado
  if (SC.m_music) notes.push('La música con copyright puede silenciar el video o mandar los ingresos al dueño. Usá sonidos de la biblioteca de la plataforma.');
  if (SC.m_tv) notes.push('TV, deportes y películas tienen reclamos automáticos (Content ID): el riesgo de bajada o strike es alto.');
  if (SC.m_raw && !SC.m_voice && !SC.m_comp) notes.push('Solo recortado = "contenido reutilizado" para YouTube y "no original" para TikTok. Sirve para crecer, pero no para cobrar.');
  if (SC.m_perm) notes.push('Con permiso o en una campaña de clipping, el riesgo de reclamo baja (no el de "reutilizado" en YouTube si no transformás).');
  if ((plat === 'tiktok' || plat === 'ambas') && dur < 61) notes.push('TikTok paga (Creator Rewards) solo videos de más de 1 minuto.');
  const lvl = r >= 3 ? 'alto' : r >= 0 ? 'medio' : 'bajo';
  const txt = { alto: 'Riesgo alto: probablemente no monetiza o lo reclaman.', medio: 'Riesgo medio: depende de cuánto aporte propio se note.', bajo: 'Riesgo bajo: hay transformación propia.' }[lvl];
  $('#monoOut').innerHTML = `<div class="risk ${lvl}"><b>${txt}</b>${notes.length ? '<ul>' + notes.map(n => `<li>${esc(n)}</li>`).join('') + '</ul>' : ''}</div>
    <p class="hint">Esto es orientativo y las reglas cambian: revisá las políticas vigentes de YouTube (Programa de socios) y TikTok (Creator Rewards) antes de contar con esa plata.</p>`;
}
function drawGauge(v) {
  const g = $('#gauge').getContext('2d'), cx = 110, cy = 118, R = 95;
  g.clearRect(0, 0, 220, 130); g.lineWidth = 16; g.lineCap = 'round';
  g.strokeStyle = '#ffffff14'; g.beginPath(); g.arc(cx, cy, R, Math.PI, 2 * Math.PI); g.stroke();
  g.strokeStyle = v >= 75 ? '#3ccf7a' : v >= 55 ? '#ffc53d' : v >= 35 ? '#ff7a1a' : '#ff4d4d';
  if (v > 0) { g.beginPath(); g.arc(cx, cy, R, Math.PI, Math.PI + Math.PI * v / 100); g.stroke(); }
}
$('#btnLogScore').onclick = () => {
  if (S.lastScore == null) return toast('Contestá las preguntas primero.');
  const L = getLog(); L.unshift({ d: new Date().toISOString().slice(0, 10), name: $('#scName').value || 'Sin nombre', plat: $('#scPlat').value, score: S.lastScore, views: '' });
  setLog(L); toast('Guardado. Cargá las vistas en 48 h.');
};

/* =====================================================================
   3. TÍTULOS Y DESCRIPCIÓN
   ===================================================================== */
const TPL = {
  base: [
    '{W} {Q} y nadie lo vio venir', 'Lo que hizo {W} {T?en }{T} no tiene explicación', 'Nadie habla de lo que {W} {Q}',
    'El momento exacto en que {W} {Q}', '{W} {Q} 😳', 'Esto pasó en vivo: {W} {Q}', '¿Viste cuando {W} {Q}?',
    'No puedo creer que {W} {Q}', '{T}: {W} {Q}', 'Mirá hasta el final: {W} {Q}',
  ],
  risa: ['{W} no pudo parar de reírse 😂', 'Lo más gracioso de {W}{T? en }{T} 😂', 'Me tenté con {W} cuando {Q} 😂', '{W} {Q} y el chat explotó 😂'],
  polemica: ['{W} se cansó y lo dijo todo', '{W} explotó en vivo 😡', 'La respuesta de {W} que nadie esperaba', '{W} fue directo y se armó lío{T? en }{T}', 'Se pudrió todo: {W} {Q}'],
  sorpresa: ['{W} no lo podía creer 😱', 'Nadie esperaba esto de {W}', 'El peor momento de {W} en vivo', '{W} {Q}… y salió todo mal'],
  epico: ['{W} hizo historia{T? en }{T} 🔥', 'El momento más épico de {W}', '{W} {Q} y se volvió loco 🔥', 'Así fue como {W} {Q}'],
  info: ['Lo que dijo {W} sobre {T} te va a servir', '{W} explicó {T} en 1 minuto', 'El dato de {W} que nadie conocía', '{W} reveló cómo {Q}'],
  emotivo: ['{W} no aguantó las lágrimas 🥹', 'El momento más lindo de {W}', 'Lo que hizo {W} te va a emocionar', '{W} {Q} y me rompió 🥹'],
};
TPL.quote = ['"{F}" — {W}', '{W}: "{F}"', '"{F}" 😳 {W}{T? en }{T}', 'Cuando {W} dijo "{F}"', '{W} dijo "{F}" y el chat explotó'];
// elige la frase más "titulable" de lo que se dice: corta, con ! o ?, o con palabras fuertes
function pickPhrases(text) {
  const sents = text.replace(/\s+/g, ' ').split(/(?<=[.!?…])\s+|\s+(?=[¡¿])|\s*[,;]\s*/).map(x => x.trim().replace(/^[¡¿"'«]+|["'»]+$/g, '')).filter(Boolean);
  const strong = /no puede ser|qu[eé] (hiciste|pas[oó]|es esto)|mir[aá]|nunca|jam[aá]s|incre[ií]ble|loco|boludo|dios|basta|te lo juro|perd[ií]|gan[eé]|mentira|en serio/i;
  return sents.map(x => { const n = x.split(' ').length; let sc = (n >= 3 && n <= 9 ? 3 : n <= 12 ? 1 : -3) + (/[!?]/.test(x) ? 2 : 0) + (strong.test(x) ? 3 : 0); return [x, sc]; })
    .filter(x => x[1] > 0 && x[0].length <= 70).sort((a, b) => b[1] - a[1])
    .map(([x]) => /!$/.test(x) ? '¡' + x : /\?$/.test(x) ? '¿' + x : x);
}
let tplSeed = 0;
function fillTpl(t, d) {
  // {T? texto } solo aparece si hay tema
  t = t.replace(/\{T\?([^}]*)\}/g, (_, s) => d.T ? s : '');
  return t.replace(/\{F\}/g, d.F || '').replace(/\{W\}/g, d.W).replace(/\{Q\}/g, d.Q).replace(/\{T\}/g, d.T).replace(/\s+/g, ' ').replace(/^: /, '').trim();
}
function slugTag(s) { return '#' + s.normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^\w]/g, '').toLowerCase(); }
function genCopy(reshuffle) {
  if (reshuffle) tplSeed++;
  const plat = $('#cpPlat').value, emo = $('#cpEmo').value;
  const d = { W: $('#cpWho').value.trim() || 'Este streamer', Q: $('#cpWhat').value.trim(), T: $('#cpTopic').value.trim() };
  const phrases = pickPhrases($('#cpQuote').value);
  let pool = [...TPL[emo], ...TPL.base].filter(t => (d.T || !/\{T\}/.test(t.replace(/\{T\?[^}]*\}\{T\}/g, ''))) && (d.Q || !/\{Q\}/.test(t)));
  // mezcla determinística para que "Otras ideas" cambie
  pool = pool.map((t, i) => [t, Math.sin((i + 1) * 9301 + tplSeed * 49297) % 1]).sort((a, b) => a[1] - b[1]).map(x => x[0]);
  const max = plat === 'shorts' ? 100 : 150, seen = new Set(), out = [];
  // hasta 3 títulos con frases reales del clip, primero (las citas textuales suelen rendir más que las plantillas)
  phrases.slice(0, 3).forEach((F, i) => {
    let s = fillTpl(TPL.quote[(i + tplSeed) % TPL.quote.length], { ...d, F });
    if (plat === 'shorts' && s.length + 8 <= max) s += ' #shorts';
    if (!seen.has(s)) { seen.add(s); out.push(s); }
  });
  for (const t of pool) {
    let s = fillTpl(t, d); s = s.charAt(0).toUpperCase() + s.slice(1);
    if (plat === 'shorts' && !/#shorts/i.test(s) && s.length + 8 <= max) s += ' #shorts';
    if (!seen.has(s)) { seen.add(s); out.push(s); }
    if (out.length >= 8) break;
  }
  $('#titles').innerHTML = out.map(s => `<div class="title-item"><span class="tx">${esc(s)}</span>
    <span class="len${s.length > max ? ' bad' : ''}">${s.length}/${max}</span><button data-t="${esc(s)}">Copiar</button></div>`).join('');
  $$('#titles button').forEach(b => b.onclick = () => copyText(b.dataset.t));

  const tags = [];
  if (d.W !== 'Este streamer') tags.push(slugTag(d.W));
  if (d.T) tags.push(slugTag(d.T));
  tags.push(...{ risa: ['#humor', '#risas'], polemica: ['#polemica', '#drama'], sorpresa: ['#fail', '#nolopuedocreer'], epico: ['#epico', '#highlights'], info: ['#datos', '#aprende'], emotivo: ['#emocionante'] }[emo]);
  tags.push('#clips', '#stream');
  if (plat === 'shorts') tags.unshift('#shorts');
  $('#cpTags').value.split(/[\s,]+/).filter(Boolean).forEach(t => tags.push(t.startsWith('#') ? t : '#' + t));
  const uniq = [...new Set(tags.filter(t => t.length > 1))].slice(0, plat === 'shorts' ? 6 : 8);
  $('#tags').value = uniq.join(' ');

  const at = $('#cpAt').value.trim();
  const hook = out[0] ? out[0].replace(/\s*#shorts/i, '') : '';
  const lines = [
    hook,
    '',
    `${d.Q ? d.W + ' ' + d.Q + (d.T ? ' (' + d.T + ')' : '') + '. ' : ''}${plat === 'tiktok' ? '¿Vos qué hubieras hecho? 👇' : '¿Qué opinás? Dejalo en los comentarios 👇'}`,
    '',
    at ? `🎥 Clip de ${at.startsWith('@') ? at : '@' + at} — todo el crédito al creador. Seguilo para ver el stream completo.` : '🎥 Todo el crédito al creador original.',
    plat === 'shorts' ? '🔔 Suscribite para más clips de lo que está pasando hoy.' : '➕ Seguime para más clips de lo que está pasando hoy.',
    '',
    uniq.join(' '),
  ];
  $('#desc').value = lines.join('\n');
}
function copyText(t) { navigator.clipboard.writeText(t).then(() => toast('Copiado'), () => toast('No se pudo copiar')); }
$('#btnGen').onclick = () => genCopy(false);
$('#btnMore').onclick = () => genCopy(true);
$$('[data-copy]').forEach(b => b.onclick = () => copyText($('#' + b.dataset.copy).value));

/* =====================================================================
   4. MIS RESULTADOS
   ===================================================================== */
const getLog = () => JSON.parse(localStorage.getItem('cr_log') || '[]');
const setLog = (L) => localStorage.setItem('cr_log', JSON.stringify(L));
function renderLog() {
  const L = getLog();
  $('#logBody').innerHTML = L.map((r, i) => `<tr><td>${esc(r.d)}</td><td>${esc(r.name)}</td><td>${esc(r.plat)}</td><td>${r.score}</td>
    <td><input type="number" min="0" data-i="${i}" value="${esc(r.views)}" placeholder="vistas"></td>
    <td><button data-del="${i}" class="danger">✕</button></td></tr>`).join('') || '<tr><td colspan="6" class="hint">Guardá clips desde la pestaña 2.</td></tr>';
  $$('#logBody input').forEach(inp => inp.onchange = () => { const L2 = getLog(); L2[+inp.dataset.i].views = inp.value; setLog(L2); renderCalib(); });
  $$('#logBody [data-del]').forEach(b => b.onclick = () => { const L2 = getLog(); L2.splice(+b.dataset.del, 1); setLog(L2); renderLog(); });
  renderCalib();
}
function renderCalib() {
  const pts = getLog().filter(r => r.views !== '' && !isNaN(+r.views)).map(r => [r.score, Math.log10(+r.views + 1), +r.views]);
  const box = (t, v, s = '') => `<div class="box"><div class="hint">${t}</div><div class="big">${v}</div><div class="hint">${s}</div></div>`;
  if (pts.length < 3) { $('#calib').innerHTML = box('Clips con vistas', pts.length, 'Necesitás al menos 3 (ideal 15+).'); return; }
  const n = pts.length, mx = pts.reduce((a, p) => a + p[0], 0) / n, my = pts.reduce((a, p) => a + p[1], 0) / n;
  let sxy = 0, sxx = 0, syy = 0; for (const [x, y] of pts) { sxy += (x - mx) * (y - my); sxx += (x - mx) ** 2; syy += (y - my) ** 2; }
  const r = sxx && syy ? sxy / Math.sqrt(sxx * syy) : 0;
  const med = (a) => { if (!a.length) return '—'; a = a.slice().sort((x, y) => x - y); return Math.round(a[a.length >> 1]).toLocaleString('es-AR'); };
  const hi = pts.filter(p => p[0] >= 60).map(p => p[2]), lo = pts.filter(p => p[0] < 60).map(p => p[2]);
  const verdict = n < 15 ? 'Pocos datos todavía' : r > 0.4 ? 'Sí, predice bastante' : r > 0.15 ? 'Predice algo' : 'No predice: revisá los pesos';
  $('#calib').innerHTML = box('Clips con vistas', n) + box('Correlación puntaje ↔ vistas', r.toFixed(2), verdict) +
    box('Mediana vistas, puntaje ≥ 60', med(hi), hi.length + ' clips') + box('Mediana vistas, puntaje < 60', med(lo), lo.length + ' clips');
}
$('#btnCsv').onclick = () => {
  const rows = [['fecha', 'clip', 'plataforma', 'puntaje', 'vistas_48h'], ...getLog().map(r => [r.d, r.name, r.plat, r.score, r.views])];
  const csv = rows.map(r => r.map(v => '"' + String(v).replace(/"/g, '""') + '"').join(',')).join('\n');
  const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob(['﻿' + csv], { type: 'text/csv' })); a.download = 'clip-radar.csv'; a.click();
};
$('#btnClear').onclick = () => { if (confirm('¿Borrar todo el registro?')) { setLog([]); renderLog(); } };

/* inicio */
$('#scName').value = SC.name || ''; if (SC.plat) $('#scPlat').value = SC.plat; if (SC.dur) $('#scDur').value = SC.dur;
renderQs(); computeScore(); drawTimeline();
