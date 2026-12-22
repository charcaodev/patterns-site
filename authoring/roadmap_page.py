"""Render <topic>-roadmap.html from roadmaps.ROADMAPS. Called by build.py."""
import html, json
from roadmaps import ROADMAPS

E = html.escape
LV = {"E": "Easy", "M": "Medium", "H": "Hard"}
MIN_STARTERS = 3

CSS = """
.cta{display:flex;flex-wrap:wrap;align-items:center;gap:10px 16px;margin-top:28px}
a.run{display:inline-flex;align-items:center;text-decoration:none}
#rmstat{font-size:13px;color:var(--faint);font-variant-numeric:tabular-nums}
.meter{width:120px;height:4px;border-radius:2px;background:var(--line2);overflow:hidden}
.meter i{display:block;height:100%;width:var(--p,0%);background:var(--co)}
@media(prefers-reduced-motion:no-preference){.meter i{transition:width .4s ease}}
.rm{max-width:880px}
.stage{margin-bottom:28px}
.sh .learn{margin-top:10px;font-size:14px}.sh .learn a{color:var(--coText);font-weight:500;text-underline-offset:3px}
.sh{padding:0 0 14px 44px}
.sh .sn{font-size:13px;font-weight:500;color:var(--coText)}
.sh h2{font-size:22px;letter-spacing:-.02em;margin-top:2px}
.sh p{margin:6px 0 0;color:var(--mute);font-size:14.5px;max-width:64ch}
.steps{list-style:none;margin:0;padding:0}
.step{position:relative;display:grid;grid-template-columns:28px minmax(0,1fr);gap:16px;padding-bottom:16px;scroll-margin-top:80px}
.step::before{content:"";position:absolute;left:13.5px;top:24px;bottom:-4px;width:1px;background:var(--line2)}
.stage:last-child .step:last-child::before{display:none}
.step[data-state=done]::before{background:color-mix(in srgb,var(--co) 60%,var(--line2))}
.node{width:28px;height:28px;margin-top:14px;border-radius:50%;display:grid;place-items:center;position:relative;z-index:1;background:var(--bg)}
.node::before{content:"";width:16px;height:16px;border-radius:50%;
background:conic-gradient(var(--co) var(--p,0%),var(--line2) 0);
-webkit-mask:radial-gradient(circle,transparent 4px,#000 4.5px);mask:radial-gradient(circle,transparent 4px,#000 4.5px);
box-shadow:inset 0 0 0 1.5px var(--faint)}
.step[data-state=part] .node::before{box-shadow:inset 0 0 0 1.5px var(--line2)}
.step[data-state=done] .node::before{-webkit-mask:none;mask:none;box-shadow:none;background:var(--co) no-repeat center/9px url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 10 10' fill='none' stroke='white' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M2 5.2 4.2 7.4 8 3'/%3E%3C/svg%3E")}
.step.next .node{box-shadow:0 0 0 4px var(--coSoft)}
.card{border:1px solid var(--line);border-radius:12px;background:var(--panel);overflow:hidden}
.step.next .card{border-color:color-mix(in srgb,var(--co) 45%,var(--line))}
.ch{padding:16px 18px 14px;display:grid;grid-template-columns:minmax(0,1fr) auto;gap:2px 16px;align-items:baseline}
.ch h3{margin:0;font-size:17px;font-weight:600;letter-spacing:-.012em}
.ch h3 .num{color:var(--faint);font-weight:500;margin-right:10px;font-variant-numeric:tabular-nums}
.ch .prog{font-size:12.5px;color:var(--faint);font-variant-numeric:tabular-nums;white-space:nowrap}
.ch .idea{grid-column:1/-1;margin:4px 0 0;color:var(--ink2);font-size:14.5px}
.ch .why{grid-column:1/-1;margin:8px 0 0;color:var(--mute);font-size:14px;max-width:70ch}
.deps{grid-column:1/-1;display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin:12px 0 0;font-size:12.5px;color:var(--faint)}
.chip{display:inline-flex;align-items:center;gap:6px;padding:1px 9px 1px 7px;border:1px solid var(--line2);border-radius:999px;color:var(--ink2);text-decoration:none;font-weight:500}
.chip:hover{color:var(--ink);background:var(--hover)}
.chip::before{content:"";width:6px;height:6px;border-radius:50%;border:1.5px solid var(--faint)}
.chip.done::before{background:var(--co);border-color:var(--co)}
.card table{border-top:1px solid var(--line)}
.card td.ck{padding-left:18px}
.all{display:block;padding:11px 18px;border-top:1px solid var(--line);font-size:13px;color:var(--mute);text-decoration:none}
.all:hover{color:var(--ink);background:var(--hover)}
a.solve{display:inline-flex;align-items:center;text-decoration:none}
@media(max-width:600px){.step{grid-template-columns:20px minmax(0,1fr);gap:10px}.step::before{left:9.5px}.node{width:20px}.sh{padding-left:30px}.ch{padding:14px}}
"""


def starters(ids, probs_by_id, classics):
    order = lambda i: ("EMH".index(probs_by_id[i][3]), i)
    picked = sorted((i for i in ids if i in classics), key=order)
    if len(picked) < MIN_STARTERS:
        rest = sorted((i for i in ids if i not in classics), key=order)
        picked += rest[:MIN_STARTERS - len(picked)]
    return picked


def render(key, site, probs, solv, style, theme_head, theme_js, tabs):
    mod = site["mod"]
    CATS, CLASSICS = mod.CATS, mod.CLASSICS
    by_id = {p[0]: p for p in probs}
    in_cat = {k: [p[0] for p in probs if p[4] == k] for k in CATS}
    S = set(solv)
    step_no = {}
    n = 0
    for _, _, steps in ROADMAPS[key]:
        for k, _, _ in steps:
            n += 1
            step_no[k] = n
    name = lambda k: CATS[k][0]

    def row(i):
        p = by_id[i]
        lc = f"https://leetcode.com/problems/{E(p[5])}/"
        go = (f'<a class="solve" href="{site["file"]}#p-{i}">Solve</a>' if i in S else
              '')
        return (f'<tr data-row="{i}"><td class="ck"><input type="checkbox" data-id="{i}" aria-label="Mark {E(p[1])} done"></td>'
                f'<td class="num id">{i}</td><td class="t"><a href="{lc}" target="_blank" rel="noopener noreferrer">{E(p[1])}</a></td>'
                f'<td><span class="lv {p[3]}">{LV[p[3]]}</span></td><td class="go">{go}</td></tr>')

    learn = (f'<p class="learn"><a href="{site["learn"]["file"]}">New to this? Read {E(site["learn"]["title"].lower())}</a>, an animated walk-through of the first steps.</p>' if "learn" in site else "")
    total = 0
    parts = []
    for si, (title, blurb, steps) in enumerate(ROADMAPS[key], 1):
        lis = []
        for k, why, deps in steps:
            st = starters(in_cat[k], by_id, CLASSICS)
            total += len(st)
            chips = "".join(f'<a class="chip" data-dep="{d}" href="#s-{d}">{step_no[d]}. {E(name(d))}</a>' for d in deps)
            dep_html = f'<p class="deps">Builds on {chips}</p>' if deps else '<p class="deps">No prerequisites: start here.</p>' if step_no[k] == 1 else ""
            lis.append(
                f'<li class="step" id="s-{k}" data-key="{k}" data-ids="{",".join(map(str, st))}" data-state="todo">'
                f'<span class="node" aria-hidden="true"></span><div class="card">'
                f'<div class="ch"><h3><span class="num">{step_no[k]}</span>{E(name(k))}</h3><span class="prog"></span>'
                f'<p class="idea">{E(CATS[k][1])}</p><p class="why">{E(why)}</p>{dep_html}'
                f'<a class="lesson-link" href="{key}-learn.html#lesson-{k}" aria-label="Learn {E(name(k))}">Learn this pattern ↗</a></div>'
                f'<table><caption class="sr">Starter problems for {E(name(k))}</caption><tbody>{"".join(row(i) for i in st)}</tbody></table>'
                f'<a class="all" href="{site["file"]}#c-{k}">All {len(in_cat[k])} {E(name(k))} problems</a></div></li>')
        parts.append(f'<section class="stage" aria-labelledby="st{si}"><header class="sh"><span class="sn">Stage {si}</span>'
                     f'<h2 id="st{si}">{E(title)}</h2><p>{E(blurb)}</p>{learn if si == 1 else ""}</header><ol class="steps">{"".join(lis)}</ol></section>')

    nstages = len(ROADMAPS[key])
    first = ROADMAPS[key][0][2][0][0]
    unit = "levels" if site.get("levels") else "patterns"
    intro = (f"The {n} {site['noun']} {unit} in the order to learn them, grouped into {nstages} stages. "
             "Each step says why it comes at that point and which earlier steps it builds on. "
             f"Work through the {total} starter problems, the classics first; every pattern links to its full list. "
             "Progress is shared with the problems page.")
    css = style.replace("</style>", CSS + ".sr{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}\n</style>")
    js = """<script>{
const done=(()=>{try{return JSON.parse(localStorage.getItem("dpDone")||"{}")}catch(e){return {}}})();
const steps=[...document.querySelectorAll(".step")];
function paint(){
  let all=0,dn=0,next=null;
  for(const s of steps){
    const ids=s.dataset.ids.split(",").filter(Boolean),d=ids.filter(i=>done[i]).length;all+=ids.length;dn+=d;
    const full=d===ids.length;
    s.dataset.state=full?"done":d?"part":"todo";
    s.querySelector(".node").style.setProperty("--p",(ids.length?d/ids.length*100:0)+"%");
    s.querySelector(".prog").textContent=`${d} of ${ids.length} done`;
    for(const tr of s.querySelectorAll("tr[data-row]")){const on=!!done[tr.dataset.row];tr.classList.toggle("done",on);tr.querySelector("input").checked=on}
    s.classList.remove("next");if(!full&&!next)next=s;
  }
  for(const c of document.querySelectorAll(".chip[data-dep]"))c.classList.toggle("done",document.getElementById("s-"+c.dataset.dep).dataset.state==="done");
  const a=document.getElementById("next");
  if(next){next.classList.add("next");const h=next.querySelector("h3");a.href="#"+next.id;
    a.textContent=(dn?"Continue with step ":"Start with step ")+h.querySelector(".num").textContent+": "+h.lastChild.textContent}
  else{a.href="#"+steps[0].id;a.textContent="Roadmap complete: review from step 1"}
  document.getElementById("rmstat").textContent=`${dn} of ${all} starter problems done`;
  document.getElementById("meter").style.setProperty("--p",(all?dn/all*100:0)+"%");
}
document.addEventListener("change",e=>{const id=e.target.dataset&&e.target.dataset.id;if(!id)return;if(e.target.checked)done[id]=1;else delete done[id];practiceProgress.check(id,!!done[id]);paint()});
addEventListener("storage",e=>{if(e.key!=="dpDone")return;let n={};try{n=JSON.parse(e.newValue||"{}")}catch(_){}for(const k in done)delete done[k];Object.assign(done,n);paint()});
paint();
}</script>"""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(site["name"])} roadmap</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
{css}
{theme_head}
</head>
<body>
<nav class="top" aria-label="Site"><div class="wrap">
<a class="brand" href="index.html"><span class="logo" aria-hidden="true"></span>Patterns</a><span class="sep" aria-hidden="true">/</span><span class="here">{E(site["name"])}</span>
{tabs}
<button class="theme" id="theme" type="button">Light</button>
</div></nav>
<header class="band hero"><div class="wrap rm">
<h1>{E(site["name"])} roadmap</h1>
<p>{E(intro)}</p>
<div class="cta"><a class="run pri" id="next" href="#s-{first}">Start with step 1: {E(name(first))}</a><span class="meter" aria-hidden="true"><i id="meter"></i></span><span id="rmstat"></span></div>
</div></header>
<main class="band" style="padding-top:8px"><div class="wrap rm">
{"".join(parts)}
</div></main>
{js}
{theme_js}
</body>
</html>
"""
