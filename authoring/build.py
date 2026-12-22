"""Build the homepage, problem lists, roadmaps and learning cards for every topic."""
import json, re, html
from pathlib import Path
import categories, gcategories, tcategories, bkcategories, pscategories, importlib
import roadmap_page, learn_page

AUTHORING = Path(__file__).resolve().parent
SITE = AUTHORING.parent / "site"

def slug(t):
    s = t.lower().replace("'", "")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")

def rows_from(path):
    out = []
    for line in (AUTHORING / path).open(encoding="utf-8"):
        if line.strip():
            i, t, a, d = line.rstrip("\n").split("|")
            out.append((int(i), t, d))
    return out

SITES = {
    "dp": dict(
        file="dp.html", mod=categories, rows=rows_from("problems.txt"), dir="practice", solv="solvable.json",
        title="DP Problems by Pattern", name="Dynamic programming", noun="dynamic programming",
        list_url="https://leetcode.com/problem-list/dynamic-programming/", list_name="Dynamic Programming list",
        note="Categories are my own grouping by solution technique; many problems mix two patterns and sit under the main one. "
             "Problems numbered roughly 3300 and above are newer, and their placement is a best guess from title and constraints. "
             "Problem links are built from titles, so an odd one may need a search on LeetCode. The in-page problems are my own "
             "write-ups, with my own tests checked against reference solutions; their input limits are often smaller than LeetCode's."),
    "graph": dict(
        file="graph.html", mod=gcategories, rows=rows_from("graph_problems.txt") + list(gcategories.EXTRA), dir="gpractice",
        solv="gsolvable.json", title="Graph Problems by Pattern", name="Graphs", noun="graph",
        list_url="https://leetcode.com/problem-list/graph/", list_name="Graph Theory list",
        note="Categories are my own grouping by solution technique; many problems mix two patterns and sit under the main one. "
             "LeetCode does not tag classic grid problems such as Number of Islands as Graph Theory, so 26 of them were added to "
             "Flood fill and BFS. Problems numbered roughly 3300 and above are newer, and their placement is a best guess from the "
             "title. The in-page problems are my own write-ups, with my own tests checked against reference solutions; their input "
             "limits are often smaller than LeetCode's."),
    "tree": dict(
        file="tree.html", mod=tcategories, rows=rows_from("tree_problems.txt"), dir="tpractice",
        solv="tsolvable.json", title="Tree Problems by Pattern", name="Trees", noun="tree",
        list_url="https://leetcode.com/problem-list/tree/", list_name="Tree list",
        note="Categories are my own grouping by solution technique; many problems mix two patterns and sit under the main one. "
             "Three problems that need a segment tree, Fenwick tree or balanced BST (3515, 3526, 3841) are left out. "
             "Problems numbered roughly 3300 and above are newer, and their placement is a best guess from the title. "
             "Problems shared with the DP and graph pages reuse the same write-ups. The in-page problems are my own write-ups, "
             "with my own tests checked against reference solutions; their input limits are often smaller than LeetCode's."),
    "backtracking": dict(
        file="backtracking.html", mod=bkcategories, rows=rows_from("backtracking_problems.txt"), dir="bkpractice",
        solv="bksolvable.json", title="Backtracking Problems by Pattern", name="Backtracking", noun="backtracking",
        list_url="https://leetcode.com/problem-list/backtracking/", list_name="Backtracking list",
        note="Categories are my own grouping by solution technique; many problems mix two patterns and sit under the main one. "
             "Within subsets, combinations and permutations, watch three switches: whether an item may be reused, whether the "
             "input has duplicates to skip, and whether the size is fixed. Problems numbered roughly 3300 and above are newer, "
             "and their placement is a best guess from the title. Problems shared with the DP, graph and tree pages reuse the "
             "same write-ups. The in-page problems are my own write-ups, with my own tests checked against reference solutions; "
             "their input limits are often smaller than LeetCode's."),
    "prefix": dict(
        file="prefix.html", mod=pscategories, rows=rows_from("prefix_problems.txt"), dir="pspractice",
        solv="pssolvable.json", title="Prefix Sum Problems by Level", name="Prefix sums", noun="prefix sum",
        list_url="https://leetcode.com/problem-list/prefix-sum/", list_name="Prefix Sum list", levels=True,
        learn=dict(file="prefix-learn.html", source="prefix-basics.html", title="Prefix sum basics", practice=[
            (1480, "The running total itself."),
            (303, "Build pre once, then answer with pre[r + 1] − pre[l]."),
            (724, "Prefix and suffix from one total."),
            (1991, "The same split point, asked another way."),
            (2574, "Left and right sums at every index."),
            (1413, "Track the lowest point of a running total."),
            (238, "Prefix and suffix products, built as two passes."),
        ]),
        lead="Every problem on LeetCode's Prefix Sum list that isn't also tagged Dynamic Programming (those are on the DP page)",
        note="Patterns are ordered as levels, from a single running total up to prefix sums inside bigger techniques; "
             "within a level, problems run from Easy to Hard. Levels 7 to 10 are the ones that need a hash map. "
             "Many problems mix two patterns and sit under the main one. Problems numbered roughly 3300 and above are newer, "
             "and their placement is a best guess from the title. The in-page problems are my own write-ups, with my own tests "
             "checked against reference solutions; their input limits are often smaller than LeetCode's."),
}

# The newer topic pages share one shape: problem list, categories module, practice folder and LeetCode tag lists.
NOTE_NEW = ("Patterns are ordered from basic to advanced and are my own grouping by solution technique; many problems mix two "
            "patterns and sit under the main one. Problems numbered roughly 3300 and above are newer, and their placement is a "
            "best guess from the title. Problems shared with other pages reuse the same write-ups. The in-page problems are my "
            "own write-ups, with my own tests checked against reference solutions; their input limits are often smaller than LeetCode's.")
for key, file, mod, pdir, title, name, noun, tags in [
    ("window", "window.html", "wcategories", "wpractice", "Two Pointer and Sliding Window Problems by Pattern", "Two pointers & sliding window", "two pointer and sliding window",
     [("two-pointers", "Two Pointers"), ("sliding-window", "Sliding Window")]),
    ("bsearch", "binary-search.html", "bscategories", "bspractice", "Binary Search Problems by Pattern", "Binary search", "binary search", [("binary-search", "Binary Search")]),
    ("stack", "stack.html", "skcategories", "skpractice", "Stack Problems by Pattern", "Stacks", "stack", [("stack", "Stack"), ("monotonic-stack", "Monotonic Stack")]),
    ("heap", "heap.html", "hpcategories", "hppractice", "Heap Problems by Pattern", "Heaps", "heap", [("heap-priority-queue", "Heap (Priority Queue)")]),
    ("linked", "linked-list.html", "llcategories", "llpractice", "Linked List Problems by Pattern", "Linked lists", "linked list", [("linked-list", "Linked List")]),
    ("trie", "trie.html", "trcategories", "trpractice", "Trie Problems by Pattern", "Tries", "trie", [("trie", "Trie")]),
    ("bits", "bits.html", "bmcategories", "bmpractice", "Bit Manipulation Problems by Pattern", "Bit manipulation", "bit manipulation", [("bit-manipulation", "Bit Manipulation")]),
    ("greedy", "greedy.html", "gycategories", "gypractice", "Greedy Problems by Pattern", "Greedy", "greedy", [("greedy", "Greedy")]),
]:
    links = " and ".join(f'<a href="https://leetcode.com/problem-list/{t}/" target="_blank" rel="noopener noreferrer">{n}</a>' for t, n in tags)
    SITES[key] = dict(file=file, mod=importlib.import_module(mod), rows=rows_from(f"{key}_problems.txt"), dir=pdir,
                      solv=f"{pdir[:-8]}solvable.json", title=title, name=name, noun=noun,
                      lead_html=f"Every problem on LeetCode's {links} list{'s' if len(tags) > 1 else ''} that isn't also tagged Dynamic Programming (those are on the DP page)",
                      note=NOTE_NEW)

def tabs(key, s, current):
    links = [(s["file"], "Problems"), (f"{key}-roadmap.html", "Roadmap"), (f"{key}-learn.html", "Learn")]
    a = "".join(f'<a href="{h}"' + (' aria-current="page"' if h == current else "") + f'>{t}</a>' for h, t in links)
    return f'<nav class="tabs" aria-label="View">{a}</nav>'


TEMPLATE = (AUTHORING / "template.html").read_text(encoding="utf-8")
summary = {}
solvs = {}
for key, s in SITES.items():
    CATS, CLASSICS = s["mod"].CATS, s["mod"].CLASSICS
    cat_of = {i: k for k, v in CATS.items() for i in v[2]}
    rows = sorted(s["rows"], key=(lambda r: ("EMH".index(r[2]), r[0])) if s.get("levels") else None)
    probs = [[i, t, 0, d, cat_of[i], slug(t), 1 if i in CLASSICS else 0] for i, t, d in rows]
    cats = [[k, (f"Level {n} · " if s.get("levels") else "") + v[0], v[1]] for n, (k, v) in enumerate(CATS.items(), 1)]
    solv = sorted(int(k) for k in json.loads((AUTHORING / s["solv"]).read_text(encoding="utf-8"))) if (AUTHORING / s["solv"]).exists() else []
    n, nc, ns = len(probs), len(cats), len(solv)
    link = f'<a href="{s["list_url"]}" target="_blank" rel="noopener noreferrer">{s["list_name"]}</a>' if "list_url" in s else ""
    lead = s["lead_html"] if "lead_html" in s else s["lead"].replace(s["list_name"], link) if "lead" in s else f"Every problem on LeetCode's {link}"
    intro = (f'{lead}, filed under the technique that solves it. '
             'Problems labelled <b>Classic</b> are the ones to do first in each pattern. Problems with a <b>Solve</b> button '
             f'({ns} of {n}) can be solved right here in Python or JavaScript, judged against hidden tests. '
             'Tick problems off as you go: progress and your code are saved in this browser.')
    h = (TEMPLATE.replace("__TITLE__", s["title"])
         .replace("__H1__", f'{n} {s["noun"]} problems, sorted into {nc} {"levels" if s.get("levels") else "patterns"}')
         .replace("__INTRO__", intro).replace("__NAME__", s["name"]).replace("__TABS__", tabs(key, s, s["file"])).replace("__NOTE__", s["note"]).replace("__DIR__", s["dir"]).replace("__TOPIC__", key)
         .replace("/*DATA*/", "const P=" + json.dumps(probs, ensure_ascii=False) + ";const C=" + json.dumps(cats, ensure_ascii=False)
                  + ";const S=" + json.dumps(solv) + ";"))
    (SITE / s["file"]).open("w", encoding="utf-8").write(h)
    summary[key] = (n, nc, ns, cats, probs)
    solvs[key] = solv
    print(f"{s['file']}: {n} problems, {nc} patterns, {ns} solvable")

# ---------- homepage ----------
style = TEMPLATE[TEMPLATE.index("<style>"):TEMPLATE.index("</style>") + len("</style>")]
style = style.replace("</style>", """
.topics{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,300px),1fr));gap:12px}
.topic{position:relative;display:flex;flex-direction:column;border:1px solid var(--line);border-radius:12px;padding:18px 20px 16px;color:var(--ink);
background:linear-gradient(180deg,var(--raise),var(--panel) 60%);transition:border-color .15s}
.topic:hover{border-color:var(--line2)}
.topic:has(.stretch:focus-visible){box-shadow:0 0 0 3px var(--coSoft);border-color:var(--co)}
.stretch{color:inherit;text-decoration:none}.stretch:focus-visible{outline:none}
.stretch::after{content:"";position:absolute;inset:0;border-radius:12px}
.topic h2{font-size:17px;letter-spacing:-.015em}
.topic p{color:var(--mute);margin:6px 0 14px;font-size:13.5px;line-height:1.5}
.topic .foot{margin:auto 0 0;display:flex;align-items:center;gap:12px;color:var(--faint);font-size:12.5px;font-variant-numeric:tabular-nums}
.topic .foot span{flex:1;text-wrap:balance}
.rml{position:relative;z-index:1;color:var(--mute);text-decoration:none;padding:3px 9px;border:1px solid var(--line2);border-radius:6px;background:var(--panel);font-weight:500}
.rml:hover{color:var(--ink);border-color:var(--co)}
.dots{display:flex;gap:2px;height:4px;border-radius:2px;overflow:hidden;margin-bottom:12px}
.dots i{display:block;height:100%;border-radius:2px}
.hero.home-hero{padding-bottom:36px}
main.home{padding-top:0}
</style>""")

def card(key, href, blurb):
    n, nc, ns, cats, probs = summary[key]
    cnt = {d: sum(1 for p in probs if p[3] == d) for d in "EMH"}
    bar = "".join(f'<i class="i{d.lower()}" style="width:{100 * cnt[d] / n:.2f}%"></i>' for d in "EMH")
    unit = "levels" if SITES[key].get("levels") else "patterns"
    return (f'<div class="topic"><h2><a class="stretch" href="{href}">{SITES[key]["name"]}</a></h2>'
            f'<p>{blurb}</p>'
            f'<div class="dots" role="img" aria-label="{cnt["E"]} easy, {cnt["M"]} medium, {cnt["H"]} hard">{bar}</div>'
            f'<p class="foot"><span>{n} problems · {nc} {unit}</span><a class="rml" href="{key}-learn.html">Learn</a><a class="rml" href="{key}-roadmap.html">Roadmap</a></p></div>')

THEME_HEAD = '<script src="progress.js"></script><script>try{const t=localStorage.getItem("dpTheme");if(t)document.documentElement.dataset.theme=t}catch(e){}</script>'
THEME_JS = '<script>{const thb=document.getElementById("theme");\nconst curT=()=>document.documentElement.dataset.theme||"dark";\nconst setT=()=>{thb.textContent=curT()==="dark"?"Light":"Dark";thb.setAttribute("aria-label","Switch to "+thb.textContent.toLowerCase()+" theme")};setT();\nthb.addEventListener("click",()=>{const n=curT()==="dark"?"light":"dark";document.documentElement.dataset.theme=n;try{localStorage.setItem("dpTheme",n)}catch(e){}setT()})}</script>'

home = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>LeetCode Problems by Pattern</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
{style}
{THEME_HEAD}
</head>
<body>
<nav class="top" aria-label="Site"><div class="wrap">
<a class="brand" href="index.html"><span class="logo" aria-hidden="true"></span>Patterns</a>
<button class="theme" id="theme" type="button">Light</button>
</div></nav>
<header class="band hero home-hero"><div class="wrap">
<h1>LeetCode problems, sorted by pattern</h1>
<p>Pick a topic, learn its patterns in order, and solve problems right here. The offline app also supports Java and C++.</p>
<div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-top:16px">
<button class="theme" style="margin:0" id="export-progress">Export progress</button>
<button class="theme" style="margin:0" id="import-progress">Import progress</button>
<input hidden type="file" id="progress-file" accept=".json,application/json">
<span id="progress-status" role="status" style="font-size:13px;color:var(--mute)">JSON backup of completed problems, code and custom inputs</span>
</div>
</div></header>
<main class="band home"><div class="wrap topics">
{card("dp", "dp.html", "Build answers from overlapping subproblems.")}
{card("graph", "graph.html", "Traversal, shortest paths, topological order, union-find.")}
{card("tree", "tree.html", "Traversals, subtree aggregates, construction, LCA.")}
{card("backtracking", "backtracking.html", "Choose, recurse, undo: subsets, permutations, puzzles.")}
{card("prefix", "prefix.html", "Running totals, 2-D sums, difference arrays, hash-map counts.")}
{card("window", "window.html", "Pairs from both ends, fast and slow pointers, sliding windows.")}
{card("bsearch", "binary-search.html", "Sorted arrays, rotated arrays, binary search on the answer.")}
{card("stack", "stack.html", "Bracket matching, expressions, monotonic stacks.")}
{card("heap", "heap.html", "Top k, merging sorted inputs, medians, scheduling.")}
{card("linked", "linked-list.html", "Dummy heads, reversal, fast and slow pointers, merging.")}
{card("trie", "trie.html", "Prefix lookups, wildcard search, binary tries for XOR.")}
{card("bits", "bits.html", "XOR tricks, masks as sets, building answers bit by bit.")}
{card("greedy", "greedy.html", "Sorting, intervals and exchange arguments.")}
</div></main>
{THEME_JS}
</body>
</html>
"""
(SITE / "index.html").open("w", encoding="utf-8").write(home)
print("index.html: homepage")

for key, s in SITES.items():
    out = f"{key}-roadmap.html"
    (SITE / out).open("w", encoding="utf-8").write(roadmap_page.render(key, s, summary[key][4], solvs[key], style, THEME_HEAD, THEME_JS, tabs(key, s, out)))
    print(f"{out}: roadmap")
    learn_file = f"{key}-learn.html"
    (SITE / learn_file).write_text(learn_page.render(key, s, summary[key][4], solvs[key], style,
                                  THEME_HEAD, THEME_JS, tabs(key, s, learn_file)), encoding="utf-8")
    print(f"{learn_file}: learning cards")
