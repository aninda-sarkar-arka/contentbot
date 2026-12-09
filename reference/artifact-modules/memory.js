/* ---------- memory: whole-word index, learned phrases and names ---------- */
// The bot reads every transcript into a word index. Nothing here is a trained model: the index, the
// phrases and the names are rebuilt from your own SRTs whenever one is added, so the memory only grows.
const STOPWORDS = new Set(("a about above after again all also am an and any are as at be because been before being below between both but by can cannot could did do does doing down during each few for from further had has have having he her here hers him his how i if in into is it its just me more most my no nor not now of off on once only or other our out over own same she should so some such than that the their them then there these they this those through to too under until up us very was we were what when where which while who whom why will with would yeah you your yours um uh okay oh really got gonna dont isnt arent cant wont im ive youre thats theres whats lets like get going thing things lot know think say said").split(" "));
const ASK_STOP = new Set("tell give make write find show want need please reel reels post posts idea ideas script scripts clip clips video videos shabab new mention mentions mentioned anything everything something".split(" "));
// @@stem
// Only the endings that change a word's form (plurals, -ed, -ing, final e) are folded together. Words that just look alike stay apart:
// rate, rates, rated and rating are one word; strategy, general and generate are not.
const stem = (() => {
  const c = "[^aeiou]", v = "[aeiouy]", C = c + "[^aeiouy]*", V = v + "[aeiou]*";
  const mgr0 = new RegExp("^(" + C + ")?" + V + C), meq1 = new RegExp("^(" + C + ")?" + V + C + "(" + V + ")?$"),
    mgr1 = new RegExp("^(" + C + ")?" + V + C + V + C), sv = new RegExp("^(" + C + ")?" + v), cvc = new RegExp("^" + C + v + "[^aeiouwxy]$");
  function porter(w){
    let m;
    const y = w[0] === "y"; if (y) w = "Y" + w.slice(1);
    if ((m = /^(.+?)(ss|i)es$/.exec(w))) w = m[1] + m[2];
    else if ((m = /^(.+?)([^s])s$/.exec(w))) w = m[1] + m[2];
    if ((m = /^(.+?)eed$/.exec(w))){ if (mgr0.test(m[1])) w = w.slice(0,-1); }
    else if ((m = /^(.+?)(ed|ing)$/.exec(w)) && sv.test(m[1])){
      w = m[1];
      if (/(at|bl|iz)$/.test(w)) w += "e";
      else if (/([^aeiouylsz])\1$/.test(w)) w = w.slice(0,-1);
      else if (cvc.test(w)) w += "e";
    }
    if ((m = /^(.+?)y$/.exec(w)) && sv.test(m[1])) w = m[1] + "i";
    if ((m = /^(.+?)e$/.exec(w)) && (mgr1.test(m[1]) || (meq1.test(m[1]) && !cvc.test(m[1])))) w = m[1];
    if (/ll$/.test(w) && mgr1.test(w)) w = w.slice(0,-1);
    return y ? "y" + w.slice(1) : w;
  }
  const seen = new Map();
  return w => {
    let r = seen.get(w);
    if (r === undefined){ r = (w.length < 3 || /[^a-z]/.test(w)) ? w : porter(w); seen.set(w, r); }
    return r;
  };
})();
// @@end
const TOKEN_RE = /[\p{L}\p{N}\p{M}]+(?:['’][\p{L}]+)*/gu;
// words, not letters: "rate" and "strategy" share letters but are different words, "rates" and "rating" are the same word
function tokenize(text){
  const out = []; let m; TOKEN_RE.lastIndex = 0;
  while ((m = TOKEN_RE.exec(text))){
    const r = m[0], w = r.toLowerCase().replace(/['’]s$/,"").replace(/['’]/g,"");
    if (w) out.push({w, s:stem(w), r, i:m.index, e:m.index + r.length, cap:/^\p{Lu}/u.test(r) && !(r.length > 1 && r === r.toUpperCase())});
  }
  return out;
}
const stemsOf = text => tokenize(text).map(t => t.s);

let IXC = null, ixGen = -1, cacheGen = 0;
{ const wipe = cache.clear.bind(cache); cache.clear = () => { cacheGen++; wipe(); }; }
// the index is only rebuilt when words in a transcript, title or summary really changed, not on every save of a log or a brief
let IXSIG = "";
function dataSig(){
  let h = 0; const mix = s => { for (let i=0; i<s.length; i++) h = (h*31 + s.charCodeAt(i)) | 0; };
  for (const p of S.parts.values()){ mix(p.d); h = (h*31 + p.n) | 0; }
  for (const [id,v] of S.videos){ mix(id); mix(v.title||""); mix(v.summary||""); for (const n of v.names || []) mix(String(n && n.n)); }
  return S.videos.size+":"+S.parts.size+":"+h;
}
function ix(){
  if (!IXC || ixGen !== cacheGen){
    const sig = dataSig();
    if (!IXC || sig !== IXSIG){ IXC = buildIndex(); IXSIG = sig; }
    ixGen = cacheGen;
  }
  return IXC;
}
function buildIndex(){
  const vlist = videosNewest().map(v => v.id).reverse();   // oldest first
  const sid = new Map(), stems = [], forms = [], names = new Map();
  const tok = [], brk = [], cueAt = [], cueVid = [], cueNo = [], cueFirst = [], vidBase = [], vidCount = [];
  for (let vi=0; vi<vlist.length; vi++){
    const cues = cuesOf(vlist[vi]);
    vidBase.push(cueVid.length); vidCount.push(cues.length);
    let ended = true;   // the last cue ended a sentence
    for (let n=0; n<cues.length; n++){
      const g = cueVid.length, text = cues[n].t, ts = tokenize(text);
      cueVid.push(vi); cueNo.push(n); cueFirst.push(tok.length);
      for (let k=0; k<ts.length; k++){
        const t = ts[k];
        let id = sid.get(t.s);
        if (id === undefined){ id = stems.length; sid.set(t.s, id); stems.push(t.s); forms.push(new Map()); }
        tok.push(id); cueAt.push(g);
        brk.push(k === 0 ? (ended || /^\s*>>/.test(text) ? 1 : 0) : (/[.!?]|>>/.test(text.slice(ts[k-1].e, t.i)) ? 1 : 0));
        forms[id].set(t.w, (forms[id].get(t.w) || 0) + 1);
        let nm = names.get(t.w); if (!nm){ nm = {w:t.w, all:0, cap:0, mid:0, vids:null, form:""}; names.set(t.w, nm); }
        nm.all++;
        if (t.cap){
          nm.cap++; (nm.vids || (nm.vids = new Set())).add(vi);
          if (k > 0 && !/[.!?]|>>/.test(text.slice(ts[k-1].e, t.i))){ nm.mid++; if (!nm.form) nm.form = t.r.replace(/['’]s$/,""); }
        }
      }
      ended = /[.!?]["')\]]*\s*$/.test(text);
    }
    tok.push(-1); cueAt.push(-1); brk.push(1);
  }
  const post = stems.map(() => []);
  for (let p=0; p<tok.length; p++) if (tok[p] >= 0) post[tok[p]].push(p);
  return {vlist, vindex:new Map(vlist.map((id,i) => [id,i])), sid, stems, forms, names, post,
    tok:Int32Array.from(tok), brk:Uint8Array.from(brk), cueAt:Int32Array.from(cueAt), cueVid:Int32Array.from(cueVid), cueNo:Int32Array.from(cueNo), cueFirst:Int32Array.from(cueFirst),
    vidBase, vidCount, nCues:cueVid.length, memo:{}};
}
const topForm = id => { let best = "", n = -1; for (const [f,c] of ix().forms[id]) if (c > n){ best = f; n = c; } return best; };
const formsOf = id => [...ix().forms[id]].sort((a,b) => b[1]-a[1]);
const idsOf = ss => ss.map(s => ix().sid.has(s) ? ix().sid.get(s) : -1);
const vidOfPos = p => { const I = ix(); return I.vlist[I.cueVid[I.cueAt[p]]]; };
function isCapAt(p){
  const I = ix(), g = I.cueAt[p], c = cuesOf(I.vlist[I.cueVid[g]])[I.cueNo[g]];
  const t = tokenize(c.t)[p - I.cueFirst[g]];
  return !!(t && t.cap);
}
// where a run of words starts, in the whole library; runs never cross from one video into the next
function phraseStarts(ids){
  const I = ix(), n = ids.length;
  if (!n || ids.some(id => id == null || id < 0)) return [];
  let best = 0;
  for (let k=1; k<n; k++) if (I.post[ids[k]].length < I.post[ids[best]].length) best = k;
  const out = [];
  for (const p of I.post[ids[best]]){
    const s = p - best; let ok = s >= 0;
    for (let k=0; ok && k<n; k++) if (I.tok[s+k] !== ids[k]) ok = false;
    if (ok) out.push(s);
  }
  return out;
}

/* ---------- names the team keeps ---------- */
const entRows = () => [...S.ents].map(([id,e]) => ({id, ...e}));
function entKeys(e){
  const k = stemsOf(e.name || ""); if (!k.length) return [];
  return k.length > 1 && (e.kind || "person") === "person" ? [k, [k[0]]] : [k];
}
const entVariants = e => (e.also || []).map(stemsOf).filter(a => a.length);
// videos whose title or summary names the person: a misheard spelling only counts inside these (or everywhere, if asked)
function featuredIds(e){
  const I = ix(), memo = I.memo.feat || (I.memo.feat = new Map());
  const key = (e.id||"") + "|" + e.name + "|" + (e.vids||[]).join(",");
  if (!memo.has(key)){
    const keys = entKeys(e).map(k => " " + k.join(" ") + " "), out = new Set(e.vids || []);
    for (const [id,v] of S.videos){
      const about = " " + stemsOf((v.title||"") + " " + (v.summary||"")).join(" ") + " ";
      if (keys.some(k => about.includes(k))) out.add(id);
    }
    memo.set(key, out);
  }
  return memo.get(key);
}
const scopeOf = e => e.everywhere ? null : featuredIds(e);
function entFor(t){
  for (const e of entRows()) if (entKeys(e).some(k => k.length === 1 && k[0] === t.s)) return e;
  return null;
}
// every line that names the person, with lines where the subtitles misheard the name marked
function entHits(e){
  const I = ix(), out = new Map();
  const add = (p, alias) => {
    const g = I.cueAt[p]; if (g < 0) return;
    const vid = I.vlist[I.cueVid[g]]; let m = out.get(vid); if (!m) out.set(vid, m = new Map());
    if (!m.has(I.cueNo[g])) m.set(I.cueNo[g], alias);
  };
  for (const k of entKeys(e)) for (const p of phraseStarts(idsOf(k))) add(p, false);
  const scope = scopeOf(e);
  for (const vv of entVariants(e)) for (const p of phraseStarts(idsOf(vv))){
    if (scope && !scope.has(vidOfPos(p))) continue;
    if (isCapAt(p)) add(p, true);
  }
  return out;
}

/* ---------- search ---------- */
function mkUnit(ts, exact){
  const stems = ts.map(t => t.s);
  return {words:ts.map(t => t.w), stems, ids:idsOf(stems), exact:!!exact, alts:[], scope:null, ent:null};
}
function parseQuery(raw){
  const exactUnits = [];
  const rest = raw.replace(/["“]([^"”]*)["”]?/g, (m, a) => { const ts = tokenize(a); if (ts.length) exactUnits.push(mkUnit(ts, true)); return " "; });
  const loose = tokenize(rest);
  const keep = loose.length > 1 ? loose.filter(t => !STOPWORDS.has(t.w)) : loose;
  const looseUnits = (keep.length ? keep : loose).map(t => mkUnit([t], false));
  for (const u of looseUnits){
    const e = entFor({s:u.stems[0]});
    if (e){ u.ent = e; u.alts = entVariants(e).map(idsOf); u.altStems = entVariants(e); u.scope = scopeOf(e); }
  }
  return {units:[...exactUnits, ...looseUnits], exact:exactUnits.length > 0, allIds:exactUnits.length ? [] : idsOf(loose.map(t => t.s))};
}
function unitOcc(u){
  const out = [];
  for (const p of phraseStarts(u.ids)) out.push({p, len:u.ids.length, alias:false});
  for (const a of u.alts) for (const p of phraseStarts(a)){
    if (u.scope && !u.scope.has(vidOfPos(p))) continue;
    if (isCapAt(p)) out.push({p, len:a.length, alias:true});
  }
  return out.sort((x,y) => x.p-y.p);
}
function closest(list, p, W){
  let a = 0, b = list.length-1;
  while (a < b){ const mid = (a+b) >> 1; if (list[mid].p < p) a = mid+1; else b = mid; }
  let best = null;
  for (const k of [a-1, a, a+1]){ const m = list[k]; if (m && Math.abs(m.p-p) <= W && (!best || Math.abs(m.p-p) < Math.abs(best.p-p))) best = m; }
  return best;
}
// all the words within a short stretch of each other, in any order (newest videos first, and no more than a few thousand)
function nearHits(units, W){
  const occs = units.map(unitOcc);
  if (occs.some(o => !o.length)) return [];
  const order = occs.map((o,i) => i).sort((a,b) => occs[a].length - occs[b].length), rest = order.slice(1), anchors = occs[order[0]], out = [];
  for (let k=anchors.length-1; k>=0 && out.length < 6000; k--){
    const o = anchors[k];
    let lo = o.p, hi = o.p + o.len - 1, ok = true, alias = o.alias;
    for (const j of rest){
      const m = closest(occs[j], o.p, W); if (!m){ ok = false; break; }
      lo = Math.min(lo, m.p); hi = Math.max(hi, m.p + m.len - 1); if (m.alias) alias = true;
    }
    if (ok) out.push({p0:lo, p1:hi, alias});
  }
  return out;
}
const KIND_RANK = {phrase:3, near:2, word:1};
function searchWords(raw){
  const I = ix(), q = parseQuery(raw), units = q.units, raw0 = [];
  const res = {units, hits:[], q};
  if (!units.length) return res;
  const push = (p0, p1, kind, alias) => {
    const g0 = I.cueAt[p0], g1 = I.cueAt[p1];
    if (g0 < 0 || g1 < 0 || I.cueVid[g0] !== I.cueVid[g1]) return;
    raw0.push({vi:I.cueVid[g0], a:I.cueNo[g0], b:I.cueNo[g1], g0, g1, kind, alias:!!alias});
  };
  if (units.length === 1){
    for (const o of unitOcc(units[0])) push(o.p, o.p + o.len - 1, units[0].ids.length > 1 ? "phrase" : "word", o.alias);
  } else {
    if (!q.exact && q.allIds.length > 1) for (const s of phraseStarts(q.allIds)) push(s, s + q.allIds.length - 1, "phrase", false);
    for (const h of nearHits(units, 14)) push(h.p0, h.p1, "near", h.alias);
  }
  // one result per stretch of lines, the strongest kind first
  raw0.sort((x,y) => KIND_RANK[y.kind] - KIND_RANK[x.kind] || x.g0 - y.g0);
  const used = new Set(), hits = [];
  for (const h of raw0){
    let clash = false; for (let g=h.g0; g<=h.g1; g++) if (used.has(g)){ clash = true; break; }
    if (clash) continue;
    for (let g=h.g0; g<=h.g1; g++) used.add(g);
    hits.push(h);
  }
  const words = new Set(units.flatMap(u => u.words)), N = Math.max(1, I.vlist.length - 1);
  for (const h of hits){
    const vid = I.vlist[h.vi], v = S.videos.get(vid), cues = cuesOf(vid);
    let exact = 0;
    if (hits.length <= 1500) for (let n=h.a; n<=h.b && !exact; n++) for (const t of tokenize(cues[n].t)) if (words.has(t.w)){ exact = 0.5; break; }
    h.vid = vid;
    h.score = ({phrase:3, near:1.5, word:1})[h.kind] + exact + (isShabab(v, cues[h.a]) === true ? 0.25 : 0) - (h.alias ? 0.2 : 0) + 0.3 * h.vi / N;
  }
  res.hits = hits.slice(0, 6000);
  res.total = hits.length;
  return res;
}
const ID_STOP = id => { const I = ix(); if (!I.memo.stopId) I.memo.stopId = new Map(); let r = I.memo.stopId.get(id); if (r === undefined){ r = STOPWORDS.has(topForm(id)) || STOPWORDS.has(I.stems[id]) || /^\d+$/.test(I.stems[id]); I.memo.stopId.set(id, r); } return r; };
// phrases that contain the word, learned from how it is used in the videos
function relatedPhrases(ids, limit){
  const I = ix(), L = ids.length, starts = phraseStarts(ids).slice(0, 4000), counts = new Map();
  if (starts.length < 3 || ids.some(id => id < 0)) return [];
  for (const p of starts) for (const [lo,hi] of [[-1,0],[0,1],[-2,0],[-1,1],[0,2],[-3,0],[-2,1]]){
    const a = p + lo, b = p + L - 1 + hi;
    if (a < 0 || b >= I.tok.length) continue;
    let ok = true; for (let k=a; k<=b; k++) if (I.tok[k] < 0 || (k > a && I.brk[k])){ ok = false; break; }
    if (!ok || ID_STOP(I.tok[a]) && lo < 0 || ID_STOP(I.tok[b]) && hi > 0) continue;
    const key = Array.from(I.tok.subarray(a, b+1)).join(",");
    counts.set(key, (counts.get(key) || 0) + 1);
  }
  const rows = [...counts].filter(([,n]) => n >= 2).map(([k,n]) => ({ids:k.split(",").map(Number), n}));
  rows.sort((x,y) => y.n - x.n || y.ids.length - x.ids.length);
  const out = [];
  for (const r of rows){
    if (out.some(o => o.n >= r.n * 0.8 && o.ids.length > r.ids.length && o.ids.join(",").includes(r.ids.join(",")))) continue;
    out.push({text:r.ids.map(topForm).join(" "), n:r.n, ids:r.ids});
    if (out.length >= limit) break;
  }
  return out;
}
function lev(a, b, max){
  if (Math.abs(a.length - b.length) > max) return max + 1;
  let prev = Array.from({length:b.length+1}, (_,i) => i);
  for (let i=1; i<=a.length; i++){
    const cur = [i]; let low = i;
    for (let j=1; j<=b.length; j++){ cur[j] = Math.min(prev[j]+1, cur[j-1]+1, prev[j-1] + (a[i-1] === b[j-1] ? 0 : 1)); low = Math.min(low, cur[j]); }
    if (low > max) return max + 1;
    prev = cur;
  }
  return prev[b.length];
}
// words in the videos that look almost like a word nobody said, so a misspelling or a mishearing can be found
function similarWords(word, limit){
  const I = ix(), max = word.length <= 4 ? 1 : 2, out = [];
  for (let id=0; id<I.stems.length; id++) for (const [f,n] of I.forms[id]){
    if (f === word || f.length < 3) continue;
    const d = lev(word, f, max); if (d <= max) out.push({w:f, n, d});
  }
  return out.sort((x,y) => x.d - y.d || y.n - x.n).slice(0, limit);
}
function highlightWords(text, units){
  const stems = new Set(), alias = new Set();
  for (const u of units){ u.stems.forEach(s => stems.add(s)); for (const a of u.altStems || []) a.forEach(s => alias.add(s)); }
  const out = []; let at = 0;
  for (const t of tokenize(text)){
    if (stems.has(t.s) || (alias.has(t.s) && t.cap)){ if (t.i > at) out.push(text.slice(at, t.i)); out.push(el("mark",{}, text.slice(t.i, t.e))); at = t.e; }
  }
  if (at < text.length) out.push(text.slice(at));
  return out;
}
function renderSearch(){
  const sel = $("fPlatform"), chosen = sel.value;
  sel.replaceChildren(el("option",{value:""},"All platforms"), ...[...new Set(videosNewest().map(v=>v.platform))].map(p => el("option",{value:p},p)));
  sel.value = chosen; if (sel.selectedIndex < 0) sel.value = "";
  const raw = $("q").value, box = $("results"), info = $("searchInfo"), hints = $("searchHints");
  box.replaceChildren(); hints.replaceChildren(); clearTimeout(S.noteT); renderRecentSearch();
  if (!S.videos.size){ info.textContent = "No videos yet. Add SRT files in Library."; return; }
  if (raw.replace(/["“”\s]/g,"").length < 2){ info.textContent = "Type a word or a phrase. Put quotes around an exact phrase. "+plural(S.videos.size,"video")+" to search."; return; }
  const I = ix(), R = searchWords(raw), shabab = $("fShabab").checked, best = $("fSort").value !== "new";
  const list = R.hits.filter(h => {
    const v = S.videos.get(h.vid);
    if (sel.value && v.platform !== sel.value) return false;
    return !shabab || cuesOf(h.vid).slice(h.a, h.b+1).every(c => isShabab(v,c) === true);
  });
  list.sort(best ? (x,y) => y.score - x.score || y.vi - x.vi || x.a - y.a : (x,y) => y.vi - x.vi || x.a - y.a);
  info.textContent = list.length + (list.length === 1 ? " match" : " matches") + (R.total > R.hits.length ? " (counted up to "+R.hits.length+")" : "") + (list.length > 150 ? ", showing the "+(best ? "best 150" : "newest 150") : "");
  // a search counts for the history once it has stayed on screen for a moment
  if (raw.trim().toLowerCase() !== S.notedSearch) S.noteT = setTimeout(() => noteRecent("search", raw, "", list.length), 2500);
  // what the bot understood about the words
  const chip = (label, q) => el("button",{class:"small", onclick:() => { $("q").value = q; renderSearch(); }}, label);
  const single = R.units.filter(u => !u.exact && u.ids.length === 1 && u.ids[0] >= 0);
  const notes = [];
  for (const u of single){
    const more = formsOf(u.ids[0]).filter(([f]) => f !== u.words[0]).slice(0, 4);
    if (more.length) notes.push("Counts "+u.words[0]+" with "+more.map(([f,n]) => f+" ("+n+")").join(", ")+" as the same word.");
  }
  const aliased = R.hits.filter(h => h.alias).length, named = R.units.find(u => u.ent);
  if (named && (named.ent.also||[]).length) notes.push(aliased ? "Includes "+plural(aliased,"line")+" where the subtitles write "+named.ent.name+" as "+named.ent.also.join(", ")+"." : "Also looks for "+named.ent.name+" written as "+named.ent.also.join(", ")+" in the videos about them.");
  if (R.units.length > 1 && !R.q.exact) notes.push("Exact phrase first, then lines where all the words sit close together.");
  if (notes.length) hints.append(el("p",{class:"muted"}, notes.join(" ")));
  const focus = R.q.exact ? (R.units[0] && R.units[0].ids) : (R.q.allIds.length ? R.q.allIds : null);
  const rel = focus && focus.every(id => id >= 0) && focus.length <= 3 ? relatedPhrases(focus, 8) : [];
  if (rel.length) hints.append(el("div",{class:"row"}, el("span",{class:"muted"},"Phrases it learned from your videos:"), rel.map(r => chip(r.text+" ("+r.n+")", '"'+r.text+'"'))));
  if (list.length < 3){
    const sims = R.units.filter(u => !u.ent && u.words.length === 1 && u.ids[0] < 0 || (u.words.length === 1 && u.ids[0] >= 0 && I.post[u.ids[0]].length < 2)).flatMap(u => similarWords(u.words[0], 6));
    if (sims.length) hints.append(el("div",{class:"row"}, el("span",{class:"muted"},list.length ? "Few matches. Words that look similar:" : "No match. Words in your videos that look similar (subtitles often mishear names):"), sims.slice(0,8).map(s => chip(s.w+" ("+s.n+")", s.w))));
  }
  const LABEL = {phrase:"exact phrase", near:"all the words, close together", word:""};
  for (const h of list.slice(0,150)){
    const v = S.videos.get(h.vid), cues = cuesOf(h.vid), span = cues.slice(h.a, h.b+1), text = span.map(c => c.t).join(" ");
    const range = fmt(span[0].s)+" to "+fmt(span[span.length-1].e);
    const copyBtn = el("button",{class:"small", onclick:() => copy('"'+text+'" ('+v.title+", "+range+", "+postedOn(v)+")", copyBtn)},"Copy line");
    const label = (R.units.length > 1 ? LABEL[h.kind] : "") + (h.alias ? (R.units.length > 1 && LABEL[h.kind] ? ", " : "")+"name heard differently" : "");
    box.append(el("div",{class:"card"},
      videoLine({id:h.vid, ...v}),
      el("div",{}, el("span",{class:"time"}, range), " ", el("span",{class:"muted"}, [...new Set(span.map(c => who(v,c)))].join(", ")), label ? el("span",{class:"tag"}, " · "+label) : null),
      el("p",{}, highlightWords(text, R.units)),
      el("div",{class:"row"}, copyBtn, el("button",{class:"small", onclick:() => openViewer(h.vid, h.a, h.b)},"See in transcript"))
    ));
  }
}

/* ---------- names the bot finds by itself ---------- */
const INTRO = /\b(?:I am|I'm|I’m|my name is|name is|this is|myself,? I am)\s+(\p{Lu}[\p{L}'’]{2,})/u;
// names a title or summary gives: "Loch's Story" in a title, or a capital letter in the middle of a summary sentence
function metaNames(){
  const I = ix();
  if (I.memo.meta) return I.memo.meta;
  const out = new Map();
  const add = (r, id) => {
    const w = tokenize(r)[0].w, nm = I.names.get(w);
    if (w.length < 3 || STOPWORDS.has(w) || (nm && nm.cap < nm.all * 0.5)) return;
    const m = out.get(w) || {w, name:r, vids:new Set()}; m.vids.add(id); out.set(w, m);
  };
  for (const [id,v] of S.videos){
    for (const m of ((v.title||"")+" "+(v.file||"")).matchAll(/(\p{Lu}[\p{L}]{2,})['’]s\b/gu)) add(m[1], id);
    for (const n of v.names || []) if (n && n.n && tokenize(n.n).length) add(n.n.split(/\s+/)[0], id);
    const sm = v.summary || "", ts = tokenize(sm);
    // a capital letter in the middle of a sentence, or a name that opens the summary ("Loch, a former client...")
    ts.forEach((t,k) => { if (t.cap && (k > 0 ? !/[.!?]/.test(sm.slice(ts[k-1].e, t.i)) : /^\s*(,|['’]s\b)/.test(sm.slice(t.e)))) add(t.r.replace(/['’]s$/,""), id); });
  }
  return I.memo.meta = out;
}
function nameCandidates(){
  const I = ix();
  if (!I.memo.names){
    const out = new Map();
    for (const nm of I.names.values()){
      if (nm.w.length < 3 || STOPWORDS.has(nm.w) || /^\d/.test(nm.w)) continue;
      if (nm.mid >= 2 && nm.mid >= 0.75 * nm.all) out.set(nm.w, {w:nm.w, name:nm.form || nm.w, all:nm.all, vids:nm.vids ? nm.vids.size : 0, meta:false});
    }
    for (const [w,m] of metaNames()){
      const nm = I.names.get(w), cur = out.get(w);
      if (cur) cur.meta = true; else out.set(w, {w, name:m.name, all:nm ? nm.all : 0, vids:nm && nm.vids ? nm.vids.size : 0, meta:true});
    }
    I.memo.names = [...out.values()].sort((x,y) => (y.meta - x.meta) || y.all - x.all);
  }
  const kept = new Set(); for (const e of entRows()){ for (const k of entKeys(e)) k.forEach(s => kept.add(s)); for (const a of e.also || []) kept.add(stem(tokenize(a)[0] ? tokenize(a)[0].w : a)); }
  return I.memo.names.filter(c => !kept.has(stem(c.w)));
}
// "I am Lodge" in a video titled "Loch's story", or a name the sort read with its misheard spelling: probably the same name, heard wrong
function misheardProposals(){
  let skip = new Set(); try { skip = new Set(JSON.parse(localStorage.getItem("ppp-no-same") || "[]")); } catch {}
  const out = [], seen = new Set(), meta = metaNames(), ents = entRows();
  const offer = (name, heard, id) => {
    const w = (tokenize(name)[0] || {w:""}).w, key = w+"|"+heard.toLowerCase();
    if (!w || w === heard.toLowerCase() || seen.has(key) || skip.has(key)) return;
    if (ents.some(e => stemsOf(e.name)[0] === stem(w) && (e.also||[]).some(a => a.toLowerCase() === heard.toLowerCase()))) return;
    seen.add(key); out.push({name, heard, vid:id, key});
  };
  for (const [id,v] of S.videos){
    for (const n of v.names || []) if (n && n.n) for (const h of n.h || []) offer(n.n, h, id);
    const cues = cuesOf(id), m = INTRO.exec(cues.slice(0,30).map(c => c.t).join(" "));
    if (!m) continue;
    const heard = m[1].replace(/['\u2019]s$/,"");
    for (const nm of meta.values()){
      if (!nm.vids.has(id) || nm.w[0] !== heard[0].toLowerCase()) continue;
      if (cues.some(c => tokenize(c.t).some(t => t.w === nm.w))) continue;
      offer(nm.name, heard, id);
    }
  }
  return out;
}
// capital-letter words in the videos about a person that start like their name, so other mishearings can be added in one click
function maybeAlso(e){
  const first = tokenize(e.name)[0]; if (!first) return [];
  const known = new Set([...entKeys(e).flat(), ...entVariants(e).flat()]);
  const starts = [first.w, ...(e.also||[]).map(a => (tokenize(a)[0]||{w:""}).w)].filter(Boolean).map(w => w.slice(0,2));
  const counts = new Map();
  for (const id of featuredIds(e)) if (S.videos.has(id)) for (const c of cuesOf(id)) for (const t of tokenize(c.t)){
    if (!t.cap || t.w.length < 3 || STOPWORDS.has(t.w) || known.has(t.s) || !starts.includes(t.w.slice(0,2))) continue;
    const c0 = counts.get(t.w) || {name:t.r.replace(/['’]s$/,""), n:0}; c0.n++; counts.set(t.w, c0);
  }
  return [...counts.values()].sort((x,y) => y.n - x.n).slice(0, 4);
}
function topPhrases(limit){
  const I = ix();
  if (!I.memo.top){
    const counts = new Map(), T = I.tok;
    for (let p=0; p<T.length-1; p++){
      const a = T[p]; if (a < 0 || ID_STOP(a)) continue;
      const b = T[p+1];
      if (b < 0 || I.brk[p+1]) continue;
      if (!ID_STOP(b)) counts.set(a+","+b, (counts.get(a+","+b) || 0) + 1);
      const c = p+2 < T.length ? T[p+2] : -1;
      if (c >= 0 && !I.brk[p+2] && !ID_STOP(c)) counts.set(a+","+b+","+c, (counts.get(a+","+b+","+c) || 0) + 1);
    }
    const rows = [...counts].filter(([,n]) => n >= 4).map(([k,n]) => ({ids:k.split(",").map(Number), n})).sort((x,y) => y.n - x.n || y.ids.length - x.ids.length);
    const out = [];
    for (const r of rows){
      if (out.some(o => o.n >= r.n * 0.7 && o.ids.length > r.ids.length && o.ids.join(",").includes(r.ids.join(",")))) continue;
      out.push({text:r.ids.map(topForm).join(" "), n:r.n, ids:r.ids});
    }
    I.memo.top = out;
  }
  return I.memo.top.slice(0, limit);
}

/* ---------- what Ask knows ---------- */
// For one question: which kept or found names it mentions, a profile of each built from the videos, and a score for every
// stretch of lines so the lines that matter are sent first.
function askMemory(request){
  const I = ix(), toks = tokenize(request), asked = new Set(toks.map(t => t.s)), found = [];
  const seq = (arr, key) => key.length === 1 ? arr.includes(key[0]) : arr.some((_,i) => key.every((s,k) => arr[i+k] === s));
  const askArr = toks.map(t => t.s);
  for (const e of entRows()){
    if (entKeys(e).some(k => seq(askArr, k)) || entVariants(e).some(vv => vv.length === 1 && toks.some(t => t.cap && t.s === vv[0]))) found.push(e);
  }
  for (const c of nameCandidates()) if (asked.has(stem(c.w)) && !found.some(e => entKeys(e).some(k => k[0] === stem(c.w)))) found.push({id:"", name:c.name, kind:"name", also:[], temp:true});
  const terms = [...new Set(toks.filter(t => t.w.length > 2 && !STOPWORDS.has(t.w) && !ASK_STOP.has(t.w)).map(t => t.s))];
  const cueScore = new Float32Array(I.nCues), missing = [], termIds = [];
  for (const s of terms){
    const id = I.sid.get(s);
    if (id === undefined){ if (!found.some(e => entKeys(e).some(k => k.includes(s)))) missing.push(toks.find(t => t.s === s).w); continue; }
    const w = Math.log(1 + I.tok.length / (1 + I.post[id].length));
    termIds.push([id, w]);
    for (const p of I.post[id]) cueScore[I.cueAt[p]] += w;
  }
  for (const e of found){
    for (const [vid,m] of entHits(e)){ const base = I.vidBase[I.vindex.get(vid)]; for (const n of m.keys()) cueScore[base+n] += 8; }
    for (const vid of featuredIds(e)){ const vi = I.vindex.get(vid); if (vi === undefined) continue; for (let n=0; n<I.vidCount[vi]; n++) cueScore[I.vidBase[vi]+n] += 1; }
  }
  const wanted = new Set(terms);
  const parts = found.map(profileOf);
  const sims = missing.flatMap(w => similarWords(w, 4).map(s => s.w+" ("+s.n+")"));
  if (missing.length) parts.push("NOT FOUND in any subtitles: "+missing.join(", ")+"."+(sims.length ? " Similar words that are there: "+sims.join(", ")+". These may be mishearings of the same word, so say so rather than assume." : ""));
  const kept = entRows().map(e => e.name+((e.also||[]).length ? " (subtitles also write it as "+e.also.join(", ")+")" : "")+(e.note ? ": "+e.note : "")).join("\n");
  const often = nameCandidates().slice(0, 25).map(c => c.name).join(", ");
  return {
    found, missing, wanted,
    chunk(vid, a, b){
      const vi = I.vindex.get(vid); if (vi === undefined) return 0;
      let s = 0; for (let n=a; n<b && n<I.vidCount[vi]; n++) s += cueScore[I.vidBase[vi]+n];
      return s;
    },
    meta(text){ let s = 0; const have = new Set(stemsOf(text)); for (const s0 of terms) if (have.has(s0)) s += 1.5; return s; },
    text: (parts.join("\n\n")+"\n\nNAMES THE TEAM KEEPS:\n"+(kept || "(none yet)")+"\nNames found often in the subtitles: "+(often || "(none)")).slice(0, 22000),
    note: found.length ? "Memory used: "+found.map(e => { const h = entHits(e); return e.name+" ("+plural(h.size,"video")+")"; }).join(", ")+"." : ""
  };
}
function profileOf(e){
  const hits = entHits(e), feat = featuredIds(e);
  const ids = [...new Set([...hits.keys(), ...feat])].filter(id => S.videos.has(id));
  const vs = ids.map(id => ({id, v:S.videos.get(id)})).sort((a,b) => (b.v.date||"").localeCompare(a.v.date||""));
  const out = ["## "+e.name+(e.temp ? " (a name found in the subtitles, not yet confirmed by the team)" : "")];
  if ((e.also||[]).length) out.push("The subtitles also spell this name: "+e.also.join(", ")+". Those lines are about the same person.");
  if (e.note) out.push("Team note: "+e.note);
  if (!vs.length){ out.push("No video mentions this name."); return out.join("\n"); }
  out.push("Appears in "+plural(vs.length,"video")+":");
  let left = 40;
  for (const {id,v} of vs){
    const mine = hits.get(id) || new Map(), cues = cuesOf(id);
    out.push("V"+v.code+" | "+v.title+(feat.has(id) ? " | this video is about them" : "")+(v.summary ? " | "+v.summary : ""));
    const me = (v.names || []).find(n => n && n.w && stemsOf(n.n)[0] === stemsOf(e.name)[0]);
    if (me) out.push("- who they are in this video: "+me.w);
    if (feat.has(id)) for (const n of notesOf(v).slice(0,14)) out.push("- notes on lines "+n.a+"-"+n.b+": "+n.p);
    for (const [n,alias] of [...mine].sort((x,y) => x[0]-y[0])){
      if (left-- <= 0) break;
      out.push("  line "+(n+1)+(alias ? " (name misheard)" : "")+": "+cues[n].t.slice(0,220));
    }
  }
  return out.join("\n");
}

/* ---------- the Memory tab ---------- */
async function saveEnt(id, patch){
  try { await put("ents", id, {...(S.ents.get(id)||{}), ...patch}); }
  catch(e){ saveError(e); }
}
function fillEntForm(e){
  S.entEdit = e ? e.id : null;
  $("entName").value = e ? e.name : ""; $("entHeard").value = e ? (e.also||[]).join(", ") : ""; $("entNote").value = e ? (e.note||"") : "";
  $("entKind").value = e ? (e.kind||"person") : "person"; $("entEvery").checked = !!(e && e.everywhere);
  $("entSave").textContent = e ? "Save changes" : "Save name"; $("entMsg").textContent = e ? "Editing "+e.name : "";
  if (e){ $("entForm").open = true; $("entName").scrollIntoView({block:"center"}); }
}
async function submitEnt(){
  const name = clean($("entName").value, 60), msg = $("entMsg");
  if (!name){ msg.textContent = "Type a name first."; return; }
  const also = $("entHeard").value.split(/[,;\n]/).map(x => clean(x, 40)).filter(Boolean);
  const key = stemsOf(name).join(" "), old = (S.entEdit && S.ents.has(S.entEdit)) ? {id:S.entEdit, ...S.ents.get(S.entEdit)} : entRows().find(e => stemsOf(e.name).join(" ") === key);
  const id = old ? old.id : uid("e");
  const merged = [...new Set((S.entEdit ? also : [...(old && old.also || []), ...also]).filter(a => stemsOf(a).join(" ") !== key))];
  $("entSave").disabled = true;
  try {
    await put("ents", id, {name:(old && !S.entEdit) ? old.name : name, kind:$("entKind").value, also:merged, note:clean($("entNote").value, 300) || (S.entEdit ? "" : (old && old.note) || ""), everywhere:$("entEvery").checked, vids:(old && old.vids) || [], added:(old && old.added) || Date.now()});
    await addLog("learned", name, merged.length ? "Subtitles also write it as "+merged.join(", ") : "Name saved");
    fillEntForm(null); msg.textContent = "Saved. Search and Ask use it now.";
  } catch(e){ saveError(e); }
  $("entSave").disabled = false;
}
function askAbout(name){ $("msg").value = "What do you know about "+name+"?"; remember(); S.picked = true; show("ask"); $("msg").focus(); window.scrollTo(0,0); }
function findLines(name){ $("q").value = name; remember(); S.picked = true; show("search"); window.scrollTo(0,0); }
function entCard(e){
  const hits = entHits(e), nl = [...hits.values()].reduce((n,m) => n + m.size, 0), maybe = maybeAlso(e), also = e.also || [];
  return el("div",{class:"card"},
    el("div",{class:"row"}, el("strong",{}, e.name), el("span",{class:"muted"}, nl ? plural(nl,"line")+" in "+plural(hits.size,"video") : "Not found in any video yet")),
    e.note ? el("p",{}, e.note) : null,
    also.length ? el("div",{class:"row"}, el("span",{class:"muted"},"Subtitles also write it as"), also.map(a => el("button",{class:"small", title:"Remove this spelling", onclick:() => saveEnt(e.id, {also:also.filter(x => x !== a)})}, a+" ×"))) : null,
    maybe.length ? el("div",{class:"row"}, el("span",{class:"muted"},"May also be this name:"), maybe.map(m => el("button",{class:"small", onclick:() => saveEnt(e.id, {also:[...also, m.name]})}, "+ "+m.name+" ("+m.n+")"))) : null,
    el("div",{class:"row", style:"margin-top:8px"}, el("button",{class:"small", onclick:() => askAbout(e.name)},"Ask about "+e.name), el("button",{class:"small", onclick:() => findLines(e.name)},"Find lines"),
      el("button",{class:"small", onclick:() => fillEntForm(e)},"Edit"), confirmDelete("Remove", async () => { try { await del("ents", e.id); } catch(x){ saveError(x); } })));
}
function renderMemory(){
  const body = $("memA"), tail = $("memB"); body.replaceChildren(); tail.replaceChildren();
  if (!S.videos.size){ body.append(el("p",{class:"muted"},"Nothing learned yet. Add SRT files in Library and this page fills in.")); return; }
  const I = ix(), kept = entRows().sort((a,b) => a.name.localeCompare(b.name));
  body.append(el("p",{class:"muted"}, plural(S.videos.size,"video")+", "+I.nCues.toLocaleString("en-AU")+" lines and "+I.stems.length.toLocaleString("en-AU")+" different words read. This page is rebuilt from your transcripts whenever one is added, so it only grows. It is an index of your own videos, not a trained model, and nothing leaves this page until you ask Claude something."));
  const props = misheardProposals();
  if (props.length){
    body.append(el("h3",{},"Possible misheard names"));
    for (const p of props.slice(0,6)){
      const v = S.videos.get(p.vid), yes = el("button",{class:"small primary", onclick:async () => {
        yes.disabled = true;
        const old = entRows().find(e => stemsOf(e.name)[0] === stem(tokenize(p.name)[0].w));
        await saveEnt(old ? old.id : uid("e"), old ? {also:[...new Set([...(old.also||[]), p.heard])]} : {name:p.name, kind:"person", also:[p.heard], note:"", everywhere:false, vids:[], added:Date.now()});
        await addLog("learned", p.name, "Subtitles write it as "+p.heard+" in "+v.title);
      }}, "Yes, same name");
      const no = el("button",{class:"small", onclick:() => { try { const a = JSON.parse(localStorage.getItem("ppp-no-same")||"[]"); a.push(p.key); localStorage.setItem("ppp-no-same", JSON.stringify(a)); } catch {} renderMemory(); }}, "No");
      body.append(el("div",{class:"card"}, el("p",{}, el("strong",{}, "\""+v.title+"\""), " mentions "+p.name+", but the subtitles say \""+p.heard+"\" when the speaker introduces themselves. Is that the same name?"), el("div",{class:"row"}, yes, no)));
    }
  }
  body.append(el("h3",{},"People and names it keeps"));
  if (!kept.length) body.append(el("p",{class:"muted"},"None yet. Keep a name it found below, or teach it one."));
  for (const e of kept) body.append(entCard(e));
  const found = nameCandidates(), shown = S.shown.names || 12;
  tail.append(el("h3",{},"Names found in the subtitles"), el("p",{class:"muted"},"Capitalised words it keeps meeting in the middle of sentences, and names in video titles. Keep the ones that matter."));
  if (!found.length) tail.append(el("p",{class:"muted"},"Nothing new found yet."));
  for (const c of found.slice(0, shown)){
    const k = el("button",{class:"small", onclick:() => saveEnt(uid("e"), {name:c.name, kind:"person", also:[], note:"", everywhere:false, vids:[], added:Date.now()})}, "Keep");
    tail.append(el("div",{class:"card"}, el("div",{class:"row"}, el("strong",{}, c.name), el("span",{class:"muted"}, c.all ? plural(c.all,"time")+" in "+plural(c.vids,"video") : "In a video title or summary, not in the lines"),
      el("span",{style:"margin-left:auto", class:"row"}, el("button",{class:"small", onclick:() => askAbout(c.name)},"Ask"), el("button",{class:"small", onclick:() => findLines(c.name)},"Find lines"), k))));
  }
  if (found.length > shown) tail.append(el("button",{class:"small", onclick:() => { S.shown.names = shown + 12; renderMemory(); }}, "Show "+Math.min(12, found.length-shown)+" more of "+(found.length-shown)));
  tail.append(el("h3",{},"Phrases that keep coming up"));
  if (!I.memo.top){ tail.append(el("p",{class:"muted"},"Working out the phrases...")); setTimeout(() => { topPhrases(1); if (S.tab === "memory") renderMemory(); }, 40); return; }
  const top = topPhrases(30);
  if (!top.length) tail.append(el("p",{class:"muted"},"Nothing repeats often enough yet."));
  else tail.append(el("div",{class:"row"}, top.map(t => el("button",{class:"small", onclick:() => findLines('"'+t.text+'"')}, t.text+" ("+t.n+")"))));
}
function wireMemory(){
  $("entSave").addEventListener("click", submitEnt);
  $("entClear").addEventListener("click", () => fillEntForm(null));
}
