/* ---------- repeated uploads ---------- */
// Two transcripts are the same when they hold the same words in the same order, whatever the file is
// called and however the timing was exported. Capitalisation, punctuation and speaker labels do not count.
function fingerprint(cues){
  const text = cues.map(c => c.t).join(" ").toLowerCase().replace(/[^\p{L}\p{N}]+/gu, " ").trim();
  if (text.split(" ").length < 5) return "";
  let h1 = 0xdeadbeef, h2 = 0x41c6ce57;
  for (let i = 0; i < text.length; i++){ const ch = text.charCodeAt(i); h1 = Math.imul(h1 ^ ch, 2654435761); h2 = Math.imul(h2 ^ ch, 1597334677); }
  h1 = Math.imul(h1 ^ (h1 >>> 16), 2246822507) ^ Math.imul(h2 ^ (h2 >>> 13), 3266489909);
  h2 = Math.imul(h2 ^ (h2 >>> 16), 2246822507) ^ Math.imul(h1 ^ (h1 >>> 13), 3266489909);
  return (h2 >>> 0).toString(16).padStart(8,"0")+(h1 >>> 0).toString(16).padStart(8,"0")+"-"+text.length;
}
// videos saved before this check was added carry no fingerprint, so work it out once from their stored words
const fpMemo = new Map();
function fpOf(id){
  const v = S.videos.get(id); if (!v) return "";
  if (v.fp) return v.fp;
  if (!fpMemo.has(id)){
    const cues = cuesOf(id);
    if (!v.nCues || cues.length !== v.nCues) return "";
    fpMemo.set(id, fingerprint(cues));
  }
  return fpMemo.get(id);
}
// the copy that stays is the one saved first
const keepOrder = (a,b) => (a.added||0)-(b.added||0) || (a.code||0)-(b.code||0) || (a.id < b.id ? -1 : 1);
function sameAs(fp){
  if (!fp) return null;
  return [...S.videos].map(([id,v]) => ({id, ...v})).filter(v => fpOf(v.id) === fp).sort(keepOrder)[0] || null;
}
function duplicateGroups(){
  const by = new Map();
  for (const [id,v] of S.videos){ const fp = fpOf(id); if (fp) (by.get(fp) || by.set(fp, []).get(fp)).push({id, ...v}); }
  return [...by.values()].filter(g => g.length > 1).map(g => g.sort(keepOrder));
}
async function removeDuplicates(){
  const gone = [];
  for (const g of duplicateGroups()){
    const [keep, ...rest] = g;
    for (const d of rest){
      await removeVideo(d.id); fpMemo.delete(d.id);
      gone.push({title:d.title, kept:keep});
      await addLog("removed", d.title, "Repeated copy of V"+keep.code+", "+keep.title+", deleted");
    }
  }
  return gone;
}
const dupText = gone => plural(gone.length,"repeated copy").replace("copys","copies")+" removed: "+gone.map(g => g.title+" (V"+g.kept.code+" stays)").join("; ")+".";
// a date that was never entered is the day the file was added, and is worded that way everywhere
const postedOn = v => (v.guess ? "added " : "posted ")+(v.date||"unknown");
const platTag = (v, lead) => v.platform && v.platform !== "Not set" ? lead+v.platform : "";

/* ---------- library ---------- */
async function addFiles(list){
  $("uploadMsg").textContent = "";
  const bad = [], same = [];
  for (const f of list){
    const cues = f.size < 3e6 ? parseSubtitles(await f.text()) : [];
    if (!cues.length){ bad.push(f.name); continue; }
    const fp = fingerprint(cues), saved = sameAs(fp), waiting = fp ? S.staged.find(x => x.fp === fp) : null;
    if (saved || waiting){ same.push(f.name+" (same as "+(saved ? "V"+saved.code+", "+saved.title : waiting.file)+")"); continue; }
    const named = (f.name.match(/20\d\d-\d\d-\d\d/)||[""])[0];
    const speakers = [...new Set(cues.map(c=>c.sp).filter(Boolean))];
    S.staged.push({key:uid("s"), cues, fp, speakers, file:f.name, title:f.name.replace(/\.(srt|vtt|txt)$/i,""), summary:"", naming:S.sample ? "pending" : "off",
      touched:false, summaryTouched:false, date:named || today(), guess:!named, platform:"Not set", link:"", solo:""});
  }
  const notes = [];
  if (bad.length) notes.push("No timestamps found in: "+bad.join(", ")+". Use an SRT or VTT export.");
  if (same.length) notes.push("Already uploaded, so not added again: "+same.join("; ")+".");
  $("uploadMsg").textContent = notes.join(" ");
  renderStaging();
  nameStaged();
}
function renderStaging(){
  const box = $("staging"); box.replaceChildren();
  if (!S.staged.length) return;
  for (const f of S.staged){
    const bind = (node, k) => { node.value = f[k]; node.addEventListener("input", () => f[k] = node.value); return node; };
    const needSolo = !f.speakers.length || f.cues.some(c=>!c.sp);
    box.append(foldCard("s:"+f.key, el("strong",{}, f.file),
      el("div",{class:"grid"},
        el("label",{class:"field wide"},"Title", bind(el("input",{type:"text", id:f.key+"t", oninput:() => f.touched = true}),"title")),
        needSolo ? el("label",{class:"field"},"Who speaks?", bind(el("select",{id:f.key+"w"},
          el("option",{value:""},"Choose one"), el("option",{value:"yes"},"Only Shabab"), el("option",{value:"no"},"Other people too")),"solo")) : null
      ),
      el("label",{class:"field", style:"margin-top:10px"},"What it's about", bind(el("textarea",{rows:"2", id:f.key+"s", oninput:() => f.summaryTouched = true}),"summary")),
      el("p",{class:"tag", id:f.key+"n", role:"status"}, NAMING[f.naming]),
      el("p",{class:"muted"}, f.cues.length+(f.cues.length === 1 ? " line, " : " lines, ")+fmt(f.cues[f.cues.length-1].e)+(f.speakers.length ? ". Speakers found: "+f.speakers.join(", ") : ". No speaker labels")),
      el("button",{class:"small", onclick:() => { S.staged = S.staged.filter(x=>x!==f); renderStaging(); }},"Remove")
    ));
  }
  const save = el("button",{class:"primary", id:"stageSave", onclick:async () => {
    const missing = S.staged.filter(f => !f.solo && (!f.speakers.length || f.cues.some(c=>!c.sp)));
    if (missing.length){
      for (const f of missing) S.folded.delete("s:"+f.key);
      renderStaging(); $("uploadMsg").textContent = "Say who speaks in: "+missing.map(f=>f.title).join(", "); return; }
    save.disabled = true; $("uploadMsg").textContent = "Saving..."; S.nameMsg = "";
    const added = [], skipped = [];
    let removed = [];
    try{
      while (S.staged.length){
        const f = S.staged[0], saved = sameAs(f.fp || fingerprint(f.cues));
        if (saved) skipped.push(f.file+" (same as V"+saved.code+")");
        else {
          const code = 1 + Math.max(0, ...[...S.videos.values()].map(v=>v.code||0));
          const id = uid("v"), title = f.title.trim() || f.file.replace(/\.(srt|vtt|txt)$/i,"");
          added.push(id);
          await saveVideo(id, {code, title, summary:f.summary.trim(), file:f.file, manual:f.touched, date:f.date, guess:f.guess, platform:f.platform, link:f.link.trim(), solo:f.solo==="yes", added:Date.now()}, f.cues);
          await addLog("video", title, "From "+f.file+", "+f.cues.length+" lines", id);
        }
        S.staged.shift();
      }
      // two people can save the same file at the same moment, so look again once everything is written
      removed = await removeDuplicates();
      const notes = [];
      if (skipped.length) notes.push("Already uploaded, so not added again: "+skipped.join("; ")+".");
      if (removed.length) notes.push(dupText(removed).replace(/^\w/, c => c.toUpperCase()));
      const kept = added.filter(id => S.videos.has(id));
      $("uploadMsg").textContent = (kept.length ? "Saved."+(S.sample ? " Now reading it into the knowledge base. Keep this page open and see Knowledge." : "") : "")+(notes.length ? (kept.length ? " " : "")+notes.join(" ") : "");
    } catch(e){ saveError(e); $("uploadMsg").textContent = "Not saved yet."; }
    renderStaging();
    queueSort(added.filter(id => S.videos.has(id)));
  }}, "Save "+S.staged.length+" to library");
  box.append(el("div",{class:"row"}, save,
    el("button",{id:"skipNaming", onclick:() => { for (const x of S.staged) if (x.naming === "pending") x.naming = "failed"; if (nameCtl) nameCtl.abort(); showStagedNames(); }},"Skip naming")));
  showStagedNames();
}
