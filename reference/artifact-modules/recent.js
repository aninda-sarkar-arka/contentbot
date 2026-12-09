/* ---------- your last 10 questions and searches ---------- */
// Kept per person: each viewer sees only their own, tagged with an opaque id (never a name). It is stored in the shared
// library, so people who can edit the library data could read it, and the page says so.
const KEEP_RECENT = 10;
const recentOf = kind => [...S.recent].map(([id,r]) => ({id, ...r})).filter(r => r.k === kind && (r.by || "") === (S.me || "")).sort((a,b) => b.t - a.t);
async function noteRecent(kind, q, a, n){
  q = String(q || "").trim().slice(0, 400); if (!q) return;
  if (kind === "search") S.notedSearch = q.toLowerCase();
  try {
    if (S.meP) await S.meP;
    const same = recentOf(kind).find(r => r.q.toLowerCase() === q.toLowerCase());
    await put("recent", same ? same.id : uid("h"), {k:kind, q, t:Date.now(), by:S.me || "", a:a ? String(a).slice(0, 8000) : "", n:n || 0});
    for (const r of recentOf(kind).slice(KEEP_RECENT)) await del("recent", r.id);
  } catch(e){ /* a history is a convenience: never get in the way */ }
}
const recentNote = () => el("p",{class:"muted"}, S.me
  ? "Only you see this list here. It is saved in the shared library, so people who can edit the library data could read it."
  : "This page could not tell who you are, so this list is shared with everyone who opens it.");
const recentWhen = t => shortDay(t)+", "+clock(t);
function renderRecentAsk(){
  const box = $("askRecent"); box.replaceChildren();
  const rows = recentOf("ask"); if (!rows.length) return;
  box.append(el("h3",{}, rows.length === 1 ? "Your last question" : "Your last "+rows.length+" questions"), recentNote());
  for (const r of rows){
    const open = S.openRecent.has(r.id), body = el("div",{});
    if (open){
      renderAnswer(body, r.a || "");
      const c = el("button",{class:"small", onclick:() => copy(draftText(r.a || ""), c)}, "Copy draft");
      body.append(el("div",{class:"row"}, c));
    }
    box.append(el("div",{class:"card"},
      el("p",{style:"white-space:pre-wrap;margin:0 0 4px"}, r.q.length > 300 ? r.q.slice(0,300)+"..." : r.q),
      el("div",{class:"muted"}, recentWhen(r.t)),
      el("div",{class:"row", style:"margin-top:8px"},
        r.a ? el("button",{class:"small", onclick:() => { if (open) S.openRecent.delete(r.id); else S.openRecent.add(r.id); renderRecentAsk(); }}, open ? "Hide answer" : "Show answer") : null,
        el("button",{class:"small", onclick:() => { $("msg").value = r.q; $("msg").scrollIntoView({block:"center"}); $("msg").focus(); }}, "Ask again"),
        confirmDelete("Remove", () => del("recent", r.id).catch(() => banner("Could not remove it. Try again.")), "Click again to remove")),
      open ? body : null));
  }
}
function renderRecentSearch(){
  const box = $("searchRecent"); box.replaceChildren();
  if ($("q").value.trim()) return;
  const rows = recentOf("search"); if (!rows.length) return;
  box.append(el("h3",{}, rows.length === 1 ? "Your last search" : "Your last "+rows.length+" searches"), recentNote());
  for (const r of rows){
    box.append(el("div",{class:"card"}, el("div",{class:"row"},
      el("button",{class:"small", onclick:() => { $("q").value = r.q; renderSearch(); }}, r.q.length > 80 ? r.q.slice(0,80)+"..." : r.q),
      el("span",{class:"muted"}, (r.n ? r.n+(r.n === 1 ? " match" : " matches")+" · " : "")+recentWhen(r.t)),
      el("span",{style:"margin-left:auto"}, confirmDelete("Remove", () => del("recent", r.id).catch(() => banner("Could not remove it. Try again.")), "Click again to remove")))));
  }
}
