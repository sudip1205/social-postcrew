// Factory > Plans (owner, 2026-11-17): YouTube is made by hand. Type a topic and Plan (research + plans, like the monthly ones); pick a plan
// and Write the script with your instructions; record your voice for it (or skip to dip_puck / am_puck); approve both; Make the video.
// Backend: postcrew/factory_plans.py and postcrew/voice_desk.py. Built from the Factory page's components (ui.js: chip, button, icon, tip).
let VD = null, vdTimer = null;
const VD_THEME = {};   // the theme picked for a plan before Make the video (owner, 2026-11-24)
const VD_OPEN = new Set(), VD_EDIT = new Set();
let VD_OWN_OPEN = false;   // the own-topic form stays open across refreshes while you use it
const VD_VOICE = {
  none: ["pending", "No voice yet"], processing: ["running", "Processing your voice"], ready: ["awaiting_approval", "Listen and approve"],
  approved: ["approved", "Voice approved"], failed: ["failed", "Voice failed"],
};
const VD_MODE = { own: "Your voice, matched to dip_puck", own_us: "American: dip_puck with your pauses", dip_puck: "dip_puck (AI voice)", am_puck: "am_puck (Kokoro AI voice)" };
function vdAiVoice(ep, v) {   // dip_puck / am_puck, generated at once: listen, approve, or say what to change (owner, 2026-11-18)
  const ai = v.ai || {}, last = (ai.feedback || []).slice(-1)[0];
  const rows = ep.lines.map((t, i) => `<li class="flex items-center gap-2 py-1">
      <label class="flex items-center gap-1.5 text-xs text-slate-500 shrink-0 w-14" title="Read this line again">
        <input type="checkbox" class="rounded border-slate-300 text-violet-600" data-vd-redo="${i}" ${v.state === "approved" ? "disabled" : ""}><span>${i + 1}</span></label>
      <span class="flex-1 text-xs text-slate-700 truncate" title="${esc(t)}">${esc(t)}</span>
      ${ep.ai_lines?.[i] ? `<audio controls preload="none" class="h-7 w-48 shrink-0" src="/voice-desk/${ep.ai_lines[i]}?v=${ai.made || 0}"></audio>` : ""}</li>`).join("");
  return `<div class="space-y-3 mb-3" data-vd-ai="${ep.slug}">
    <div class="flex flex-wrap items-center gap-2">
      <span class="text-xs text-slate-500">Whole voice, ${esc(v.mode)} · ${ai.seconds || "?"} s${ai.speed && ai.speed !== 1 ? ` · pace ×${ai.speed}` : ""}</span>
      <audio controls preload="none" class="h-8" src="/voice-desk/${ep.audio.ai}?v=${ai.made || 0}"></audio>
      ${v.state === "ready" ? button("approve", "check", "Approve this voice", `data-vd-voice="${v.mode}" data-slug="${ep.slug}"`) : ""}
    </div>
    ${last ? `<p class="text-xs text-slate-500">Last feedback: “${esc(last.text.slice(0, 160))}”${last.changes?.summary ? ` → ${esc(last.changes.summary)}` : ""}${ai.redone?.length ? ` · lines ${ai.redone.join(", ")} read again` : ""}</p>` : ""}
    <details class="rounded-lg border border-slate-200">
      <summary class="cursor-pointer px-3 py-2 text-xs font-semibold text-slate-700">Listen line by line</summary>
      <ol data-vd-scroll="ai-${esc(ep.slug)}" class="px-3 pb-2 max-h-72 overflow-y-auto divide-y divide-slate-100">${rows}</ol>
    </details>
    ${v.state === "ready" ? `<div class="rounded-lg bg-slate-50 border border-slate-200 p-3 space-y-2">
      <p class="text-xs font-semibold text-slate-700">${tip("Not right?", "Say what is wrong: too fast, a word said wrong (e.g. say SQL as sequel), longer pauses, or which lines sound off. It is turned into changes and only those lines are read again. Or edit the words in the script: the changed lines are read again by themselves.")}</p>
      <textarea data-vd-feedback rows="2" class="w-full text-sm rounded-lg border-slate-300 focus:border-violet-500 focus:ring-violet-500" placeholder="e.g. a bit slower; line 3 sounds flat; say 'LRU' as L R U"></textarea>
      ${button("secondary", "refresh", "Regenerate with feedback", `data-vd-regen="${v.mode}" data-slug="${ep.slug}"`)}
    </div>` : ""}
  </div>`;
}

const VD_LOOK = { stage: "Stage (Full Visual)", iso: "Isometric", sketch: "Sketch Screens", signal: "Signal (blue)", story: "Story", code: "VS Code", "3d": "3D" };

async function vdOpen() {
  clearInterval(vdTimer);
  await vdLoad();
  vdTimer = setInterval(() => { if (!document.getElementById("vd-root")) return clearInterval(vdTimer); vdLoad(); }, 5000);
}

let vdLast = "";
async function vdLoad(force) {
  try {
    const d = await api("/api/voice-desk"), key = JSON.stringify(d);
    if (!force && key === vdLast && document.getElementById("vd-root")?.childElementCount) return;   // nothing changed: no redraw, no flicker
    vdLast = key; VD = d; vdDraw();
  }
  catch (e) { const r = document.getElementById("vd-root"); if (r) r.innerHTML = `<p class="p-5 text-sm text-rose-700">${esc(e.message)}</p>`; }
}

const vdBusy = j => j && !j.done;

// where a plan is: [chip state, word]
function vdState(p) {
  const ep = p.episode, v = ep?.voice || {};
  if (p.state === "writing") return ["running", "Writing the script"];
  if (p.state === "making") return ["running", "Making the video"];
  if (p.state === "editing") return ["awaiting_approval", "Edit and approve the video"];
  if (p.state === "made") return ["approved", "Approved: ready for upload"];   // the video editor (owner, 2026-11-23)
  if (!ep) return ["idle", "Planned"];
  if (ep.script !== "approved") return ["awaiting_approval", "Approve the script"];
  if (v.state === "processing") return ["running", "Processing your voice"];
  if (v.state !== "approved") return ["awaiting_approval", "Add your voice"];
  return ["approved", "Ready to make"];
}

function vdDraw() {
  const root = document.getElementById("vd-root");
  if (!root || !VD) return;
  const a = document.activeElement;
  if (a && root.contains(a) && (a.tagName === "TEXTAREA" || a.tagName === "INPUT" && a.type === "text")) return;   // never redraw over your typing
  if ([...root.querySelectorAll("audio")].some(x => !x.paused)) return;   // never cut off a recording you are listening to
  // keep where you were: the page scroll and every scrolled list (the script lines) survive the redraw
  const pageY = window.scrollY, lists = {};
  root.querySelectorAll("[data-vd-scroll]").forEach(el => { lists[el.dataset.vdScroll] = el.scrollTop; });
  const pl = VD.planning;
  root.style.minHeight = root.offsetHeight + "px";
  root.innerHTML = `
    <div class="px-5 py-4 border-b border-slate-200">
      <div class="flex items-center gap-3 mb-3">
        <span class="w-9 h-9 rounded-lg bg-violet-50 text-violet-600 grid place-items-center">${icon("record_voice_over")}</span>
        <div>
          <h2 class="font-headline font-bold text-slate-900">Plans</h2>
          <p class="text-xs text-slate-500">Nothing is made automatically. Plan a topic, write a plan's script with your instructions, record the ${tip("voice", "Your recording, cleaned (retakes and long gaps removed, your sentence pauses and pronunciation kept) and matched to dip_puck with Seed-VC. Or skip it and let dip_puck or am_puck read the script.")}, approve both, then make the video. A plan stays here until its video is made.</p>
        </div>
      </div>
      <div class="flex flex-wrap items-end gap-2">
        <label class="flex-1 min-w-[16rem]"><span class="block text-xs font-medium text-slate-600 mb-1">Topic</span>
          <input id="vd-topic" type="text" placeholder="e.g. how databases scale, consistent hashing, binary search" class="w-full text-sm rounded-lg border-slate-300 focus:border-violet-500 focus:ring-violet-500"></label>
        <label class="flex-1 min-w-[12rem]"><span class="block text-xs font-medium text-slate-600 mb-1">What you want (optional)</span>
          <input id="vd-hint" type="text" placeholder="angle, audience, what to avoid" class="w-full text-sm rounded-lg border-slate-300 focus:border-violet-500 focus:ring-violet-500"></label>
        <label><span class="block text-xs font-medium text-slate-600 mb-1">Plans</span>
          <select id="vd-count" class="text-sm rounded-lg border-slate-300">${[1, 2, 3, 4, 5].map(n => `<option ${n === 3 ? "selected" : ""}>${n}</option>`).join("")}</select></label>
        <label><span class="block text-xs font-medium text-slate-600 mb-1">Format</span>
          <select id="vd-format" class="text-sm rounded-lg border-slate-300"><option value="short">Short</option><option value="long">Long</option></select></label>
        ${button("primary", "travel_explore", vdBusy(pl) ? "Planning…" : "Plan", `id="vd-plan" ${vdBusy(pl) ? "disabled" : ""}`)}
      </div>
      <details id="vd-own" class="mt-3 rounded-lg border border-slate-200 bg-white" ${VD_OWN_OPEN ? "open" : ""}>
        <summary class="cursor-pointer select-none px-4 py-2.5 text-sm font-semibold text-slate-700 flex items-center gap-2">${icon("edit_square", "text-slate-500")} ${tip("Your own topic", "A video on a topic you choose, without the research step. Every field you fill goes to the Script Writer and to the picture planner.")}</summary>
        <div class="px-4 pb-4 grid gap-3 md:grid-cols-2">
          <label class="block"><span class="block text-xs font-medium text-slate-600 mb-1">Topic</span>
            <input id="vd-own-topic" maxlength="120" class="w-full text-sm rounded-lg border-slate-300 focus:border-violet-500 focus:ring-violet-500" placeholder="e.g. how a CDN serves a video near you"></label>
          <label class="block"><span class="block text-xs font-medium text-slate-600 mb-1">Working Title</span>
            <input id="vd-own-title" maxlength="90" class="w-full text-sm rounded-lg border-slate-300 focus:border-violet-500 focus:ring-violet-500" placeholder="e.g. Why Netflix never buffers"></label>
          <label class="block"><span class="block text-xs font-medium text-slate-600 mb-1">Format</span>
            <select id="vd-own-format" class="w-full text-sm rounded-lg border-slate-300 focus:border-violet-500 focus:ring-violet-500"><option value="short">Short (vertical, 90-120 s)</option><option value="long">Long (16:9)</option></select></label>
          <label class="block md:col-span-2"><span class="block text-xs font-medium text-slate-600 mb-1">${tip("Hook / Opening Line", "The first line the viewer hears. The script opens with it.")}</span>
            <input id="vd-own-hook" maxlength="300" class="w-full text-sm rounded-lg border-slate-300 focus:border-violet-500 focus:ring-violet-500" placeholder="e.g. Your movie is not coming from Netflix."></label>
          <label class="block md:col-span-2"><span class="block text-xs font-medium text-slate-600 mb-1">${tip("Story & Coverage", "How the video goes and what it must cover: the steps, terms, numbers and examples.")}</span>
            <textarea id="vd-own-story" rows="4" maxlength="3000" class="w-full text-sm rounded-lg border-slate-300 focus:border-violet-500 focus:ring-violet-500" placeholder="e.g. start with the far-away server, show why distance is slow, then edge copies, cache hits and misses, end on what it costs"></textarea></label>
          <label class="block md:col-span-2"><span class="block text-xs font-medium text-slate-600 mb-1">Key Visuals</span>
            <textarea id="vd-own-visual" rows="3" maxlength="2000" class="w-full text-sm rounded-lg border-slate-300 focus:border-violet-500 focus:ring-violet-500" placeholder="e.g. a phone asks a server far away, then a box in the same city answers; a map lights up the copies"></textarea></label>
          <label class="block md:col-span-2"><span class="block text-xs font-medium text-slate-600 mb-1">References (links, one per line)</span>
            <textarea id="vd-own-refs" rows="2" maxlength="2000" class="w-full text-sm rounded-lg border-slate-300 focus:border-violet-500 focus:ring-violet-500" placeholder="https://..."></textarea></label>
          <div class="md:col-span-2 flex flex-wrap items-center gap-2">
            ${button("primary", "add", "Add plan", 'id="vd-own-add"')}
            <span id="vd-own-msg" class="text-xs text-slate-500">Then open it below and press Write the script.</span>
          </div>
        </div>
      </details>
      ${vdBusy(pl) ? `<p class="mt-2 text-sm text-slate-600">${icon("progress_activity", "text-sm animate-spin align-middle")} ${esc(pl.step || "Working")} (“${esc(pl.topic || "")}”). About a minute.</p>` : ""}
      ${pl?.error ? `<p class="mt-2 text-sm text-rose-700">${icon("error", "text-sm align-middle")} ${esc(pl.error)}</p>` : ""}
    </div>
    ${!VD.whisper ? `<p class="px-5 py-2 text-sm text-amber-800 bg-amber-50 border-b border-amber-200">faster-whisper is not installed on this computer, so recordings cannot be processed here (pip install faster-whisper). Use the Studio on the lab.</p>` : ""}
    ${!VD.converter ? `<p class="px-5 py-2 text-sm text-amber-800 bg-amber-50 border-b border-amber-200">Seed-VC is not found (~/voicelab/seed-vc): your recording cannot be matched to dip_puck on this computer. Skipping to dip_puck or am_puck still works.</p>` : ""}
    <div class="divide-y divide-slate-100">${VD.plans.map(vdRow).join("") || `<p class="p-5 text-sm text-slate-500">No plans yet. Type a topic above and press Plan.</p>`}</div>
    ${VD.made ? `<p class="px-5 py-3 text-xs text-slate-500 border-t border-slate-100">${VD.made} plan(s) made into videos: they are in the Queue.</p>` : ""}
    ${(VD.thumbnails || []).length ? `<div class="px-5 py-3 border-t border-slate-100"><p class="text-xs font-semibold text-slate-600 mb-2">${tip("Thumbnails", "The designed thumbnail of each made video (1080x1920). Download it and set it on YouTube yourself.")}</p>
      <div class="flex gap-3 overflow-x-auto pb-1">${VD.thumbnails.map(t => `<a href="${esc(t.url)}" download="${esc(t.slug)}-thumbnail.jpg" title="Download: ${esc(t.title)}" class="shrink-0 w-24 group">
        <img src="${esc(t.url)}" alt="" class="w-24 h-[10.66rem] rounded-lg object-cover border border-slate-200 group-hover:ring-2 group-hover:ring-violet-400">
        <span class="mt-1 flex items-center gap-1 text-[11px] font-semibold text-slate-600">${icon("download", "text-sm")}Download</span>
        <span class="block text-[11px] text-slate-500 line-clamp-2">${esc(t.title)}</span></a>`).join("")}</div></div>` : ""}
    ${VD.others?.length ? `<p class="px-5 pt-4 pb-2 text-xs font-semibold uppercase tracking-wide text-slate-500 border-t border-slate-200">Other scripts waiting for your voice (Factory chat, manual runs)</p>
      <div class="divide-y divide-slate-100 border-t border-slate-100">${VD.others.map(ep => vdRow({ id: "", title: ep.title, topic: "", state: "script", slug: ep.slug, episode: ep, other: true })).join("")}</div>` : ""}`;
  vdWire(root);
  root.querySelectorAll("[data-vd-scroll]").forEach(el => { if (lists[el.dataset.vdScroll] != null) el.scrollTop = lists[el.dataset.vdScroll]; });
  root.style.minHeight = "";
  if (Math.abs(window.scrollY - pageY) > 1) window.scrollTo(0, pageY);
}

function vdRow(p) {
  const key = p.id || p.slug, open = VD_OPEN.has(key), [st, word] = vdState(p), r = p.research || {};
  const meta = [p.format === "long" ? "Long" : "Short", p.topic && p.topic !== p.title ? `topic: ${p.topic}` : "",
    r.trend_score != null ? `trend ${r.trend_score}/100` : "", p.looks?.length ? p.looks.map(l => VD_LOOK[l] || l).join(" + ") : ""].filter(Boolean).join(" · ");
  return `
    <div class="flex flex-wrap items-center gap-3 px-5 py-3 cursor-pointer hover:bg-slate-50" data-vd-toggle="${esc(key)}">
      <div class="flex-1 min-w-[14rem]">
        <p class="text-sm text-slate-900 font-medium">${esc(p.title)}</p>
        <p class="text-xs text-slate-500">${esc(meta)}</p>
        ${p.error ? `<p class="text-xs text-rose-700 mt-0.5">${esc(p.error)}</p>` : ""}
      </div>
      ${chip(st, word, "sm")}
      ${p.editable ? button("approve", "movie_edit", "Edit video", `data-vd-edit="${esc(p.slug)}"`) : ""}
      ${button("secondary", "delete", "Delete", `${p.other ? `data-vd-remove-ep="${esc(p.slug)}"` : `data-vd-remove="${p.id}"`} title="Delete it from the Factory" ${p.state === "writing" || p.state === "making" || (vdBusy(p.episode?.job) && p.episode.job.what === "video") ? "disabled" : ""}`)}
      ${icon(open ? "expand_less" : "expand_more", "text-slate-400")}
    </div>` + (open ? vdDetail(p) : "");
}

// the plan's YouTube tags (owner, 2026-11-21: "tag it properly based on the topic; list out tags during topic plan")
function vdTags(p) {
  const tags = p.tags || [];
  return `<div class="mt-3"><div class="flex items-center gap-2 mb-1"><span class="text-xs font-medium text-slate-600">${tip("YouTube tags", "Who the video reaches: written by the Planner from what the top videos on this topic use and what people search. The video's youtube.json starts from them.")}${tags.length ? ` (${tags.length})` : ""}</span>
    <button class="ml-auto text-[11px] font-semibold text-violet-700 hover:underline" data-vd-tags-write="${esc(p.id)}">${tags.length ? "Write again" : "Write tags"}</button></div>
    ${tags.length ? `<div class="flex flex-wrap gap-1 mb-1.5">${tags.map((t) => `<span class="px-2 py-0.5 rounded-full bg-slate-100 text-[11px] text-slate-700">${esc(t)}</span>`).join("")}</div>` : `<p class="text-[11px] text-slate-500 mb-1.5">No tags yet: plans written before 2026-11-21 have none.</p>`}
    <div class="flex gap-1.5"><input class="flex-1 min-w-0 rounded-md border border-slate-300 px-2 py-1 text-xs" data-vd-tags-in="${esc(p.id)}" value="${esc(tags.join(", "))}" placeholder="tags, separated by commas">
    <button class="px-2.5 py-1 rounded-md border border-slate-300 text-xs font-semibold text-slate-700 hover:bg-slate-100" data-vd-tags-save="${esc(p.id)}">Save</button></div></div>`;
}

function vdPlanCard(p) {
  const r = p.research || {};
  const field = (k, label) => p[k] ? `<p class="text-sm text-slate-700"><span class="text-xs font-semibold text-slate-500">${label}:</span> ${esc(p[k])}</p>` : "";
  const busy = p.state === "writing";
  return `
    <div class="rounded-lg border border-slate-200 bg-white p-4 ${p.episode ? "" : "lg:col-span-2"}">
      <h3 class="text-sm font-bold text-slate-900 flex items-center gap-2 mb-2">${icon("lightbulb", "text-slate-500")} Plan</h3>
      <div class="space-y-1">${field("angle", "Angle")}${field("context", p.own ? "Story & Coverage" : "What it is about")}${field("example", "Example")}${field("takeaway", "Takeaway")}${field("hook", "Hook / Opening Line")}${field("visual", "Key Visuals")}${(p.references || []).length ? `<p class="text-sm text-slate-700"><span class="text-xs font-semibold text-slate-500">References:</span> ${p.references.map((u) => `<a class="text-violet-700 underline break-all" href="${esc(u)}" target="_blank" rel="noopener">${esc(u)}</a>`).join(", ")}</p>` : ""}</div>
      ${r.trend_score != null || r.why ? `<div class="mt-2 text-xs text-slate-600 space-y-0.5">
        ${r.trend_score != null ? `<p>${tip("Research", "Read from YouTube when the plan was written: how this subject is doing right now.")}: trend ${r.trend_score}/100${r.label ? ` (${esc(r.label)})` : ""}${r.views_per_day != null ? ` · ${Number(r.views_per_day).toLocaleString()} views/day` : ""}${r.engagement_pct != null ? ` · ${r.engagement_pct}% like` : ""}</p>` : ""}
        ${r.why ? `<p>${esc(r.why)}</p>` : ""}${r.gap ? `<p>Gap to fill: ${esc(r.gap)}</p>` : ""}</div>` : ""}
      ${vdTags(p)}
      <label class="block mt-3"><span class="block text-xs font-medium text-slate-600 mb-1">Instructions for the script (optional)</span>
        <textarea data-vd-instr="${p.id}" rows="3" class="w-full text-sm rounded-lg border-slate-300 focus:border-violet-500 focus:ring-violet-500" placeholder="e.g. open with a bank queue analogy, keep it near 70 s, show the code for the loop">${esc(p.instructions || "")}</textarea></label>
      <p class="text-xs text-slate-500 mt-1">The script is written in the Looks ticked in the Factory chat below.</p>
      <div class="flex flex-wrap gap-2 mt-3">
        ${button("primary", "edit_note", busy ? "Writing…" : p.episode ? "Write the script again" : "Write the script", `data-vd-script="${p.id}" ${busy || p.state === "making" ? "disabled" : ""}`)}
      </div>
      ${busy ? `<p class="mt-2 text-sm text-slate-600">${icon("progress_activity", "text-sm animate-spin align-middle")} The Script Writer is writing it. A few minutes.</p>` : ""}
    </div>`;
}

function vdDetail(p) {
  const ep = p.episode;
  if (!ep) return `<div class="px-5 pb-5 grid grid-cols-1 lg:grid-cols-2 gap-5 bg-slate-50/50">${vdPlanCard(p)}</div>`;
  const editing = VD_EDIT.has(ep.slug), n = ep.lines.length - (ep.outro ? 1 : 0);
  const v = ep.voice || {}, rep = ep.report;
  const [vs, vw] = VD_VOICE[v.state] || VD_VOICE.none;
  const aiMode = v.mode === "dip_puck" || v.mode === "am_puck";
  const lines = ep.lines.map((t, i) => {
    const outro = ep.outro && i === n;
    return `<li class="flex gap-3"><span class="w-6 text-right text-xs text-slate-400 pt-1">${i + 1}</span>${editing && !outro
      ? `<textarea data-vd-line="${i}" rows="2" class="flex-1 text-sm rounded-lg border-slate-300 focus:border-violet-500 focus:ring-violet-500">${esc(t)}</textarea>`
      : `<p class="flex-1 text-sm ${outro ? "text-slate-500 italic" : "text-slate-800"}">${esc(t)}${outro ? " (outro, the same in every video)" : ""}</p>`}</li>`;
  }).join("");
  const scriptOk = ep.script === "approved", ready = scriptOk && v.state === "approved";
  const making = p.state === "making" || (vdBusy(ep.job) && ep.job.what === "video");
  const upOff = !VD.whisper || v.state === "processing" ? "opacity-50 pointer-events-none" : "";
  const listen = (k, label) => ep.audio?.[k] ? `<div class="flex items-center gap-2"><span class="text-xs text-slate-500 w-40">${label}</span><audio controls preload="none" class="h-8" src="/voice-desk/${ep.audio[k]}"></audio></div>` : "";
  const makeAttr = p.other ? `data-vd-make-ep="${ep.slug}"` : `data-vd-make="${p.id}"`;
  return `
  <div class="px-5 pb-5 grid grid-cols-1 lg:grid-cols-2 gap-5 bg-slate-50/50">
    ${p.other ? "" : vdPlanCard(p)}
    <div class="rounded-lg border border-slate-200 bg-white p-4 ${p.other ? "lg:col-span-2" : ""}">
      <div class="flex items-center justify-between mb-3">
        <h3 class="text-sm font-bold text-slate-900 flex items-center gap-2">${icon("description", "text-slate-500")} 1. Script ${chip(scriptOk ? "approved" : "awaiting_approval", scriptOk ? "Approved" : "Draft", "sm")}</h3>
        <span class="text-[11px] text-slate-500">${ep.words} words${ep.style ? ` · ${esc(ep.style)}` : ""}</span>
      </div>
      <p class="text-xs text-slate-500 mb-2">Read it aloud in one take, line by line. Retakes are fine: say the line again and the last take is kept.</p>
      <ol data-vd-scroll="${esc(ep.slug)}" class="space-y-2 max-h-80 overflow-y-auto pr-1">${lines}</ol>
      ${!editing && ep.hook_options?.length > 1 ? `<div class="mt-3 rounded-lg bg-violet-50/60 border border-violet-100 p-3">
        <p class="text-xs font-semibold text-violet-800 mb-1">${tip("Catch lines", "The opening line decides if a viewer keeps watching. The Script Writer wrote these options; the first line of the script is the one it picked.")}</p>
        <ul class="space-y-1">${ep.hook_options.map((h, k) => { const cls = h === ep.lines[0] ? "text-slate-900 font-medium" : "text-slate-700"; return `<li class="flex items-start gap-2 text-sm ${cls}">
          <span class="flex-1">${esc(h)}</span>${h === ep.lines[0] ? chip("approved", "In use", "sm") : button("secondary", "swap_horiz", "Use this", `data-vd-hook="${ep.slug}" data-k="${k}"`)}</li>`; }).join("")}</ul>
      </div>` : ""}
      <div class="flex flex-wrap gap-2 mt-3">
        ${editing ? button("primary", "save", "Save lines", `data-vd-save="${ep.slug}"`) + button("secondary", "close", "Cancel", `data-vd-cancel="${ep.slug}"`)
          : button("secondary", "edit", "Edit lines", `data-vd-lines="${ep.slug}"`)
            + (scriptOk ? button("secondary", "undo", "Take approval back", `data-vd-unapprove="${ep.slug}"`) : button("approve", "check", "Approve script", `data-vd-approve="${ep.slug}"`))}
      </div>
    </div>
    <div class="rounded-lg border border-slate-200 bg-white p-4 lg:col-span-2">
      <div class="flex items-center justify-between mb-3">
        <h3 class="text-sm font-bold text-slate-900 flex items-center gap-2">${icon("mic", "text-slate-500")} 2. Voice ${chip(vs, vw, "sm")}</h3>
        ${v.state === "approved" ? `<span class="text-[11px] text-slate-500">${esc(VD_MODE[v.mode] || v.mode)}</span>` : ""}
      </div>
      ${v.state === "failed" || ep.job?.error ? `<p class="text-sm text-rose-700 mb-2">${esc(v.error || ep.job.error)}</p>` : ""}
      ${v.state === "processing" ? `<p class="text-sm text-slate-600 mb-2">${icon("progress_activity", "text-sm animate-spin align-middle")} ${aiMode
        ? `${esc(v.mode)} is reading the script${v.ai?.feedback?.length ? " again with your feedback" : ""}. About a minute.`
        : "Finding your words, cleaning the take and matching it to dip_puck. Under a minute."}</p>` : ""}
      ${aiMode && v.state !== "processing" && ep.audio?.ai ? vdAiVoice(ep, v) : ""}
      ${rep && (v.mode === "own" || v.mode === "own_us") && v.state !== "processing" ? `
        <div class="text-xs text-slate-600 space-y-1 mb-3">
          <p>${rep.kept_lines} of ${rep.lines} lines found · ${rep.seconds} s · ${rep.huge_gaps_shortened} long gap(s) shortened</p>
          ${rep.removed?.length ? `<p>Cut (not in the script, or an earlier take): <span class="text-slate-500">${rep.removed.slice(0, 8).map(x => `“${esc(x.slice(0, 60))}”`).join(", ")}${rep.removed.length > 8 ? " …" : ""}</span></p>` : ""}
          ${rep.missing?.length ? `<p class="text-amber-800">Not found in the recording (dip_puck reads these): ${rep.missing.map(m => `line ${m.line}`).join(", ")}</p>` : ""}
          ${rep.fixed?.length ? `<div class="text-amber-800"><p>Mispronounced or not finished, and not said again correctly: dip_puck reads these. Record them again if you want your voice there.</p>
            <ul class="list-disc ml-5">${rep.fixed.map(f => `<li>line ${f.line}: “${esc(f.script)}” (${esc((f.words || []).join(", "))})</li>`).join("")}</ul></div>` : ""}
          ${ep.outro && !rep.outro_recorded ? `<p class="text-slate-500">The outro was not recorded: dip_puck reads it.</p>` : ""}
        </div>
        <div class="space-y-2 mb-3">
          <div class="flex flex-wrap items-center gap-2">${listen("american", "American: dip_puck, your pauses (recommended)")}${v.state === "ready" && ep.audio?.american ? button("approve", "check", "Approve this", `data-vd-voice="own_us" data-slug="${ep.slug}"`) : ""}</div>
          <div class="flex flex-wrap items-center gap-2">${listen("converted", "Your voice, matched to dip_puck")}${v.state === "ready" ? button("approve", "check", "Approve this", `data-vd-voice="own" data-slug="${ep.slug}"`) : ""}</div>
          ${listen("cleaned", "Cleaned, your own voice")}
        </div>
        <p class="text-xs text-slate-500 mb-2">${tip("Which one?", "American: dip_puck reads the script, with your pauses between sentences and your way of saying abbreviations (prev → previous): clear, the channel's American sound. Matched: your own recording, cleaned and converted to dip_puck's tone: your delivery, but your accent stays and some words blur.")} Both are cleaned: retakes, stutters, fillers and false starts are cut.</p>` : ""}
      <div class="flex flex-wrap items-center gap-2">
        <label class="${BTN.secondary} cursor-pointer ${upOff}">${icon("upload")}<span>${(v.mode === "own" || v.mode === "own_us") && v.state !== "none" ? "Upload again" : "Upload your recording"}</span>
          <input type="file" accept="audio/*,video/*,.wav,.mp3,.m4a,.aac,.ogg,.opus,.webm,.flac,.mp4,.mov,.caf,.aiff" class="hidden" data-vd-upload="${ep.slug}"></label>
        ${v.state === "approved" ? button("secondary", "undo", "Change voice", `data-vd-reopen="${ep.slug}"`) : ""}
        ${v.state !== "approved" && v.state !== "processing" ? `<span class="text-xs text-slate-500 ml-2">or skip your voice:</span>`
          + button("secondary", "smart_toy", aiMode && v.mode === "dip_puck" ? "Generate dip_puck again" : "Generate with dip_puck", `data-vd-gen="dip_puck" data-slug="${ep.slug}"`)
          + button("secondary", "smart_toy", aiMode && v.mode === "am_puck" ? "Generate am_puck again" : "Generate with am_puck", `data-vd-gen="am_puck" data-slug="${ep.slug}"`) : ""}
      </div>
    </div>
    <div class="lg:col-span-2 flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-200 bg-white px-4 py-3">
      <p class="text-sm text-slate-700">${icon("movie", "text-slate-500 align-middle")} ${making ? "Making the video now. It appears in the Queue when it is done."
        : ready ? `Script and voice approved. It is made in ${p.want && VD_LOOK[p.want === "blue" ? "signal" : p.want] ? `the ${esc(VD_LOOK[p.want === "blue" ? "signal" : p.want])} look (the Looks ticked below)` : "the look its script was written in"}${ep.style ? `; written in ${esc(ep.style)}` : ""}.` : "Approve the script and the voice, then make the video."}</p>
      ${p.editable ? button("approve", "movie_edit", "Edit video", `data-vd-edit="${esc(ep.slug)}" title="Watch it frame by frame and change it by hand or with AI"`) : ""}
      ${!p.other && p.theme && (VD.themes || []).length && !p.editable ? `<label class="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-600">${icon("palette", "text-sm text-slate-400")}<span>${tip("Theme", "The look of the Isometric video: its colours, set and captions. You can change it later in Edit video.")}</span>
        <select data-vd-theme="${p.id}" class="rounded-lg border-slate-300 text-sm py-1.5" ${making ? "disabled" : ""}>${VD.themes.map(t => `<option value="${t.id}" title="${esc(t.what)}" ${(VD_THEME[p.id] || p.theme) === t.id ? "selected" : ""}>${esc(t.label)}</option>`).join("")}</select></label>` : ""}
      ${button("primary", "play_arrow", making ? "Making…" : "Make the video", `${makeAttr} ${ready && !making ? "" : "disabled"}`)}
    </div>
  </div>`;
}

function vdWire(root) {
  root.querySelectorAll("[data-vd-edit]").forEach(b => b.addEventListener("click", () => edOpen(b.dataset.vdEdit)));   // views/editor.js
  const go = async (fn, ok) => { try { await fn(); if (ok) toast(ok); } catch (e) { toast(e.message, true); } await vdLoad(true); };
  const val = id => root.querySelector(id)?.value || "";
  root.querySelector("#vd-own")?.addEventListener("toggle", (e) => { VD_OWN_OPEN = e.target.open; });
  root.querySelector("#vd-own-add")?.addEventListener("click", async (e) => {
    const val = (id) => root.querySelector(id)?.value.trim() || "";
    const body = { topic: val("#vd-own-topic"), title: val("#vd-own-title"), hook: val("#vd-own-hook"), story: val("#vd-own-story"), visual: val("#vd-own-visual"), references: val("#vd-own-refs"), format: root.querySelector("#vd-own-format")?.value || "short" };
    const msg = root.querySelector("#vd-own-msg");
    if (!body.topic && !body.title) { msg.textContent = "Write a topic or a working title."; msg.className = "text-xs text-red-600"; return; }
    e.currentTarget.disabled = true;
    try {
      const item = await post("/api/factory-plans/add", body);
      if (item && item.id) VD_OPEN.add(item.id);
      VD_OWN_OPEN = false;
      toast("Plan added. Open it below and press Write the script.");
      await vdLoad(true);
    } catch (err) {
      msg.textContent = String(err.message || err); msg.className = "text-xs text-red-600";
      e.currentTarget.disabled = false;
    }
  });
  root.querySelector("#vd-plan")?.addEventListener("click", () => {
    const topic = val("#vd-topic").trim();
    if (!topic) return toast("Type a topic first", true);
    const body = { topic, hint: val("#vd-hint"), count: +val("#vd-count"), format: val("#vd-format") };
    root.querySelector("#vd-topic").value = "";
    root.querySelector("#vd-topic").blur();
    go(() => post("/api/factory-plans/plan", body), "Researching the topic on YouTube and writing the plans.");
  });
  root.querySelector("#vd-topic")?.addEventListener("keydown", e => { if (e.key === "Enter") root.querySelector("#vd-plan")?.click(); });
  root.querySelectorAll("[data-vd-toggle]").forEach(el => el.addEventListener("click", e => {
    if (e.target.closest("button,label,input,textarea,audio,select")) return;
    const k = el.dataset.vdToggle; VD_OPEN.has(k) ? VD_OPEN.delete(k) : VD_OPEN.add(k); vdDraw();
  }));
  root.querySelectorAll("[data-vd-script]").forEach(b => b.addEventListener("click", () => {
    const id = b.dataset.vdScript, instr = root.querySelector(`[data-vd-instr="${id}"]`)?.value || "";
    go(() => post("/api/factory-plans/script", { id, instructions: instr }), "Writing the script. It appears here when it is written.");
  }));
  root.querySelectorAll("[data-vd-remove],[data-vd-remove-ep]").forEach(b => b.addEventListener("click", () => {
    // no browser dialogs: a second click confirms, but not a double-click (owner, 2026-11-30: a plan was deleted by accident)
    if (b.dataset.armed === "1" && Date.now() - Number(b.dataset.armedAt || 0) < 1000) return;
    if (b.dataset.armed !== "1") {
      b.dataset.armed = "1"; b.dataset.armedAt = String(Date.now()); b.querySelector("span:last-child").textContent = "Click again to delete";
      setTimeout(() => { if (b.isConnected) { b.dataset.armed = ""; b.querySelector("span:last-child").textContent = "Delete"; } }, 4000);
      return;
    }
    const ep = b.dataset.vdRemoveEp;
    VD_OPEN.delete(ep || b.dataset.vdRemove);
    go(() => ep ? post("/api/voice-desk/delete", { slug: ep }) : post("/api/factory-plans/remove", { id: b.dataset.vdRemove }), ep ? "Script deleted." : "Plan deleted.");
  }));
  root.querySelectorAll("[data-vd-tags-write]").forEach(b => b.addEventListener("click", () => {
    b.disabled = true; b.textContent = "Writing…";
    go(() => post("/api/factory-plans/tags", { id: b.dataset.vdTagsWrite }), "Tags written.");
  }));
  root.querySelectorAll("[data-vd-tags-save]").forEach(b => b.addEventListener("click", () => {
    const inp = root.querySelector(`[data-vd-tags-in="${b.dataset.vdTagsSave}"]`);
    go(() => post("/api/factory-plans/tags", { id: b.dataset.vdTagsSave, tags: inp ? inp.value : "" }), "Tags saved.");
  }));
  root.querySelectorAll("[data-vd-hook]").forEach(b => b.addEventListener("click", () => {
    const all = [...(VD.plans || []), ...(VD.others || []).map(e => ({ episode: e }))];
    const ep = all.map(p => p.episode).find(e => e && e.slug === b.dataset.vdHook); if (!ep) return;
    const n = ep.lines.length - (ep.outro ? 1 : 0), lines = ep.lines.slice(0, n); lines[0] = ep.hook_options[+b.dataset.k];
    go(() => post("/api/voice-desk/lines", { slug: ep.slug, lines }), "Catch line changed. Approve the script again when it reads right.");
  }));
    // its own attribute: "Edit lines" must never open Edit video (owner, 2026-11-30: the voice is not approved yet)
    root.querySelectorAll("[data-vd-lines]").forEach(b => b.addEventListener("click", () => { VD_EDIT.add(b.dataset.vdLines); vdDraw(); }));
  root.querySelectorAll("[data-vd-cancel]").forEach(b => b.addEventListener("click", () => { VD_EDIT.delete(b.dataset.vdCancel); vdDraw(); }));
  root.querySelectorAll("[data-vd-save]").forEach(b => b.addEventListener("click", () => {
    const slug = b.dataset.vdSave, lines = [...b.closest(".rounded-lg").querySelectorAll("[data-vd-line]")].map(t => t.value);
    VD_EDIT.delete(slug);
    go(() => post("/api/voice-desk/lines", { slug, lines }), "Lines saved. Approve the script when it reads right.");
  }));
  root.querySelectorAll("[data-vd-approve]").forEach(b => b.addEventListener("click", () => go(() => post("/api/voice-desk/approve-script", { slug: b.dataset.vdApprove }), "Script approved.")));
  root.querySelectorAll("[data-vd-unapprove]").forEach(b => b.addEventListener("click", () => go(() => post("/api/voice-desk/approve-script", { slug: b.dataset.vdUnapprove, approved: false }))));
  root.querySelectorAll("[data-vd-voice]").forEach(b => b.addEventListener("click", () => go(() => post("/api/voice-desk/voice", { slug: b.dataset.slug, mode: b.dataset.vdVoice }), `Voice approved: ${VD_MODE[b.dataset.vdVoice]}. The plan can now be made.`)));
  root.querySelectorAll("[data-vd-gen]").forEach(b => b.addEventListener("click", () => go(() => post("/api/voice-desk/generate", { slug: b.dataset.slug, voice: b.dataset.vdGen }),
    `${b.dataset.vdGen} is reading the script. Listen to it here in about a minute.`)));
  root.querySelectorAll("[data-vd-regen]").forEach(b => b.addEventListener("click", () => {
    const slug = b.dataset.slug, box = b.closest("[data-vd-ai]");
    const feedback = box.querySelector("[data-vd-feedback]").value.trim();
    const redo = [...box.querySelectorAll("[data-vd-redo]:checked")].map(x => +x.dataset.vdRedo);
    if (!feedback && !redo.length) return toast("Write what to change, or tick the lines to read again.", true);
    go(() => post("/api/voice-desk/generate", { slug, voice: b.dataset.vdRegen, feedback, redo }), "Regenerating with your feedback. About a minute.");
  }));
  root.querySelectorAll("[data-vd-reopen]").forEach(b => b.addEventListener("click", () => go(() => post("/api/voice-desk/reopen", { slug: b.dataset.vdReopen }))));
  root.querySelectorAll("[data-vd-theme]").forEach(sel => sel.addEventListener("change", () => { VD_THEME[sel.dataset.vdTheme] = sel.value; }));
  root.querySelectorAll("[data-vd-make]").forEach(b => b.addEventListener("click", () => {
    const p = VD.plans.find(x => x.id === b.dataset.vdMake) || {}, theme = p.theme ? (VD_THEME[p.id] || p.theme) : undefined;
    go(() => post("/api/factory-plans/make", { id: b.dataset.vdMake, theme }), "Making the video. When it is done, press Edit video on this plan to look at it, change it and approve it.");
  }));
  root.querySelectorAll("[data-vd-make-ep]").forEach(b => b.addEventListener("click", () => go(() => post("/api/voice-desk/make", { slug: b.dataset.vdMakeEp }), "Making the video.")));
  root.querySelectorAll("[data-vd-upload]").forEach(inp => inp.addEventListener("change", async () => {
    const f = inp.files?.[0]; if (!f) return;
    toast(`Uploading ${f.name} …`);
    await go(async () => {
      const res = await fetch(`/api/voice-desk/upload?slug=${encodeURIComponent(inp.dataset.vdUpload)}&name=${encodeURIComponent(f.name)}`,
        { method: "POST", headers: { "X-Postcrew": "1", "Content-Type": "application/octet-stream" }, body: f });
      const r = await res.json().catch(() => ({})); if (!res.ok) throw new Error(r.error || "upload failed");
    }, "Uploaded. Processing your voice: listen to it here when it is ready.");
  }));
}
