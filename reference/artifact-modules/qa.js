function qaLines(v, cues, q){
  const name = (q.name||"").toLowerCase();
  // the asker's introduction is not content; their name is shown in the heading instead
  const intro = c => name && c.t.length < 45 && c.t.toLowerCase().includes(name) && /(name is|name's|i'm|i am)/i.test(c.t);
  return {question:cues.slice(q.qa-1, q.qb).filter(c => useful(c) && !intro(c)), answer:cues.slice(q.aa-1, q.ab).filter(useful)};
}
async function setAnswerer(id, q, label){
  const v = S.videos.get(id); if (!v) return;
  const cues = cuesOf(id).map(c => ({...c}));
  for (let i=q.aa-1; i<q.ab; i++) if (cues[i]) cues[i].sp = label;
  try { await saveVideo(id, v, cues); await addLog("edit", v.title, label === "Shabab" ? "Answer marked as Shabab" : "Answer marked as not Shabab"); }
  catch(e){ saveError(e); }
}
function renderQA(body){
  const groups = videosNewest().filter(v => (v.qa||[]).length);
  const heading = v => v.title+" | posted "+v.date+" | "+v.platform;
  const rows = (v, lines) => lines.map(c => el("div",{class:"clipline"}, el("span",{class:"time"}, fmt(c.s)), el("span",{}, c.t)));
  const asText = (v, q) => {
    const cues = cuesOf(v.id), {question, answer} = qaLines(v, cues, q), line = c => "["+fmt(c.s)+"] "+who(v,c)+": "+c.t;
    return "QUESTION"+(q.name ? " from "+q.name : "")+"\n"+question.map(line).join("\n")+"\nANSWER\n"+answer.map(line).join("\n");
  };
  const copyAll = el("button",{class:"small", onclick:() => copy(groups.map(v => heading(v)+"\n"+v.qa.map(q => asText(v,q)).join("\n\n")).join("\n\n"), copyAll)},"Copy all");
  body.append(el("h2",{},"Audience questions"),
    el("p",{class:"muted"}, plural(qaCount(),"question")+" from "+plural(groups.length,"video")+". The bot works out who asked and who answered from the words, so check each one."),
    el("div",{class:"row"}, copyAll, groups.length > 1 ? allButtons(groups.map(v => "q:"+v.id), renderTopics) : null));
  for (const v of groups){
    const cues = cuesOf(v.id);
    body.append(foldCard("q:"+v.id, videoLine(v), v.qa.map(q => {
      const {question, answer} = qaLines(v, cues, q), spoken = cues.slice(q.aa-1, q.ab);
      const his = spoken.every(c => isShabab(v,c) === true);
      const range = lines => lines.length ? fmt(lines[0].s)+" to "+fmt(lines[lines.length-1].e) : "";
      const copyBtn = el("button",{class:"small", onclick:() => copy(heading(v)+"\n"+asText(v,q), copyBtn)},"Copy");
      return el("div",{class:"passage"},
        el("div",{}, el("span",{class:"tag"}, "Question"+(q.name ? " from "+q.name : " from the audience")), " ", el("span",{class:"time"}, range(question))),
        el("div",{class:"muted"}, rows(v, question)),
        el("div",{style:"margin-top:8px"}, el("span",{class:"tag"}, "Answer by "+(his ? "Shabab" : [...new Set(spoken.map(c => who(v,c)))].join(", "))), " ", el("span",{class:"time"}, range(answer))),
        rows(v, answer),
        el("div",{class:"row", style:"margin-top:6px"}, copyBtn,
          el("button",{class:"small", onclick:() => openViewer(v.id, q.qa-1, q.ab-1)},"See in transcript"),
          el("button",{class:"small", onclick:() => setAnswerer(v.id, q, his ? "Other" : "Shabab")}, his ? "Not Shabab's answer" : "This is Shabab's answer")));
    })));
  }
}
