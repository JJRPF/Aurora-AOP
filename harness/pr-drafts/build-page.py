#!/usr/bin/env python3
"""Build drafts.html: every draft PR, issue and post in one page, for review."""
import html, json, pathlib, re

here = pathlib.Path(__file__).resolve().parent
root = here.parent.parent

drafts = [
    dict(id="kernel", step="1", name="Kernel PR", file=root / "harness/vt-kernel/pr-kernel.md",
         where="aurora-silicon/linux ← JJRPF/aurora-silicon-linux:feat/aop-voice-trigger",
         head="4 commits, rebased onto main b60eced5cbdf: head 3ab56b83c6c5 (same patches; tested at bde418c79104, retest at the new head pending)", when="Sent: aurora-silicon/linux#5569"),
    dict(id="issue", step="2", name="New-repo issue", file=here / "issue-new-repo.md",
         where="aurora-silicon/agent-guidelines (repository request)",
         head="Public at github.com/JJRPF/aop-wakeword, 752b52f; local 41b13e5 adds listener state files; ready-made Hey Aurora in training", when="Sent: agent-guidelines#21"),
    dict(id="discord", step="3", name="Discord post", file=here / "discord.md",
         where="Aurora Silicon Discord, maintainers' channel or #dev",
         head="You post it; links filled in (#5569, #21)", when="After 1 and 2 exist"),
    dict(id="alarm", step="4", name="alarm-aurora PR", file=here / "pr-alarm-aurora.md",
         where="aurora-silicon/alarm-aurora ← feat/aurora-aop-wakeword",
         head="1 commit, 4523f11 on origin/main 676c169; pins 752b52f until the model commit, then re-pinned", when="After the repo exists and the kernel PR merges"),
]

for d in drafts:
    text = d["file"].read_text()
    meta = {}
    lines = text.splitlines()
    while lines and re.match(r"^(Repo|Title|Channel):", lines[0]):
        k, v = lines.pop(0).split(":", 1)
        meta[k] = v.strip()
    while lines and not lines[0].strip():
        lines.pop(0)
    d["title"] = meta.get("Title", "")
    d["body"] = "\n".join(lines) + "\n"
    d["placeholders"] = sorted(set(re.findall(r"#NNNN?|NNNN?", d["body"] + d["title"])))

data = json.dumps([{k: d[k] for k in ("id", "title", "body")} for d in drafts]).replace("</", "<\\/")


def card(d):
    ph = (f'<p class="warn">Fill in before sending: {", ".join(html.escape(p) for p in d["placeholders"])} '
          f'(the PR and issue numbers, known once they are open).</p>') if d["placeholders"] else ""
    title = (f'<div class="tline"><span class="lbl">Title</span><code id="t-{d["id"]}">{html.escape(d["title"])}</code>'
             f'<button data-copy="title" data-id="{d["id"]}">Copy title</button></div>') if d["title"] else ""
    return f'''
<section class="band draft" id="{d["id"]}">
 <div class="dhead"><span class="num">{d["step"]}</span><div><h2>{d["name"]}</h2>
 <p class="where">{html.escape(d["where"])}<br><span class="muted">{html.escape(d["head"])} · {html.escape(d["when"])}</span></p></div></div>
 {ph}{title}
 <div class="tabs"><button class="on" data-view="r" data-id="{d["id"]}">Rendered</button><button data-view="m" data-id="{d["id"]}">Markdown</button>
 <button class="copy" data-copy="body" data-id="{d["id"]}">Copy body</button></div>
 <article class="md" id="r-{d["id"]}"></article>
 <pre class="raw" id="m-{d["id"]}" hidden>{html.escape(d["body"])}</pre>
</section>'''


steps = "".join(
    f'<li><a href="#{d["id"]}"><span class="num">{d["step"]}</span><b>{d["name"]}</b>'
    f'<span>{html.escape(d["when"])}</span></a></li>' for d in drafts)

page = f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>AOP wake word: drafts to send</title>
<meta name="claude:search" content="A review page holding draft pull request texts, an issue and a chat post for a kernel driver and its userspace package. Each draft shows rendered and as Markdown with copy buttons, in the order they would be sent, after an attribution check of every commit and text.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600&family=Inter:wght@400;600&family=JetBrains+Mono&display=swap" rel="stylesheet">
<style>
/* VOICE: a calm release checklist, nothing sent until approved.
   IDEA: an outbox — four sealed letters in send order, each opened below.
   PICTURE: the numbered send-order strip with its gate between steps.
   COLOUR and TYPE: ice ground, ink text, one hot pink for the gate; Space Grotesk + Inter.
   LAYOUT: title and strip first, the attribution check, then each draft full width. */
:root{{color-scheme:light dark;--bg:light-dark(#dff1f7,#06222e);--ink:light-dark(#06222e,#dff1f7);--card:light-dark(#fff,#0b3040);--line:light-dark(#b7d5df,#1d4a5c);--muted:light-dark(#3d5c68,#9fc2ce);--hot:#ff2e7e;--ok:light-dark(#0a6b4a,#5fd3a5)}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Inter,system-ui,sans-serif;overflow-x:clip}}
.band{{padding:clamp(28px,4vw,56px) max(5vw,16px);max-width:1240px;margin:0 auto}}
h1,h2,h3{{font-family:"Space Grotesk",Inter,sans-serif;font-weight:600;line-height:1.05;text-wrap:balance;margin:0}}
h1{{font-size:clamp(32px,5vw,50px);max-width:20ch}}h2{{font-size:28px}}
.lede{{max-width:68ch;color:var(--muted);margin:14px 0 0}}
.strip{{list-style:none;padding:0;margin:28px 0 0;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}}
.strip a{{display:flex;flex-direction:column;gap:4px;height:100%;padding:16px;background:var(--card);border:1px solid var(--line);border-radius:10px;color:inherit;text-decoration:none}}
.strip a:hover,.strip a:focus-visible{{border-color:var(--hot);outline:none}}
.strip span:last-child{{color:var(--muted);font-size:14px}}
.num{{display:inline-grid;place-items:center;width:34px;height:34px;border-radius:50%;background:var(--ink);color:var(--bg);font:600 16px "Space Grotesk",sans-serif;flex:none}}
.gate{{margin-top:14px;font-size:14px;color:var(--muted)}}.gate b{{color:var(--hot)}}
.check{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:clamp(18px,3vw,32px)}}
.check h2{{margin-bottom:10px}}
table{{border-collapse:collapse;width:100%;font-size:15px}}td,th{{text-align:left;padding:8px 10px;border-top:1px solid var(--line);vertical-align:top}}th{{font-weight:600}}
.pass{{color:var(--ok);font-weight:600;white-space:nowrap}}.note{{color:var(--hot);font-weight:600;white-space:nowrap}}
.draft{{border-top:1px solid var(--line)}}
.dhead{{display:flex;gap:14px;align-items:flex-start}}.where{{margin:6px 0 0}}.muted{{color:var(--muted);font-size:14px}}
.warn{{border-left:3px solid var(--hot);padding:6px 12px;margin:16px 0 0;background:var(--card)}}
.tline{{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-top:16px}}.lbl{{font-size:14px;color:var(--muted)}}
.tline code{{font:15px "JetBrains Mono",monospace;background:var(--card);padding:6px 10px;border-radius:6px;border:1px solid var(--line);overflow-wrap:anywhere}}
.tabs{{display:flex;flex-wrap:wrap;gap:8px;margin:16px 0 10px}}
button{{font:600 15px Inter,sans-serif;min-height:44px;padding:0 16px;border-radius:8px;border:1px solid var(--line);background:var(--card);color:var(--ink);cursor:pointer}}
button.on{{background:var(--ink);color:var(--bg);border-color:var(--ink)}}button.copy{{margin-left:auto}}
button:focus-visible{{outline:3px solid var(--hot);outline-offset:2px}}
.md,.raw{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:clamp(16px,3vw,28px);margin:0}}
.md{{max-width:none}}.md p,.md li{{max-width:78ch}}.md table{{font-size:14px;display:block;overflow-x:auto}}
.md code,.raw{{font-family:"JetBrains Mono",monospace;font-size:14px}}.md code{{overflow-wrap:anywhere}}
.md details{{margin:14px 0;border:1px solid var(--line);border-radius:8px;padding:8px 14px}}.md summary{{cursor:pointer;font-weight:600;min-height:32px}}
.raw{{white-space:pre-wrap;overflow-wrap:anywhere}}
@media(max-width:820px){{.strip{{grid-template-columns:repeat(2,minmax(0,1fr))}}}}
@media(max-width:600px){{.strip{{grid-template-columns:minmax(0,1fr)}}button.copy{{margin-left:0}}table{{font-size:13px}}
.stack thead{{display:none}}.stack tr{{display:grid;padding-block:10px}}.stack td{{display:flow-root;border:0;padding:3px 0;padding-inline-start:8em;text-align:start}}.stack td::before{{content:attr(data-l);float:inline-start;width:7.5em;margin-inline-start:-8em;font-weight:600}}}}
</style><script>new MutationObserver(()=>{{for(const c of document.querySelectorAll('.stack td:not([data-l])')){{let i=0,p=c;while(p=p.previousElementSibling)i+=p.colSpan;c.dataset.l=c.closest('table').rows[0].cells[i]?.textContent||''}}}}).observe(document,{{childList:true,subtree:true}})</script></head><body>
<header class="band">
<h1>AOP wake word: four drafts ready to send, none carries AI attribution</h1>
<p class="lede">Every PR, issue and post for upstreaming the AOP voice trigger, in send order. Nothing has been pushed, opened or posted. The commits carry only Justin Pfister's <code>Signed-off-by</code>, which is his DCO attestation that he has the right to submit this code.</p>
<ol class="strip">{steps}</ol>
<p class="gate"><b>Gate:</b> each step waits for approval. Step 4 also waits for the new repo to exist and the kernel PR to merge.</p>
</header>
<section class="band"><div class="check">
<h2>Attribution check, against the rulebook as of today</h2>
<p>The rule is <b>no AI attribution anywhere</b> (agent-guidelines <code>AGENTS.md</code> hard rule 5, <code>policy/pr-structure.md</code> rule 3). It took effect on 2026-11-24 and withdrew the earlier rule (2026-11-19) that asked for an <code>Assisted-by</code> trailer. That earlier rule is probably the one you remember. No <code>Assisted-by</code>, no tool <code>Co-Authored-By</code>, no "Generated with", and no model or tool names or session links in commits, PR titles and bodies, comments or reviews. The <code>pr-text</code> CI check enforces it on the title, the body and the author's own commits. The local agent-guidelines copy matches origin/main (dd77b50, 2026-12-01).</p>
<table class="stack"><thead><tr><th>What</th><th>Checked</th><th>Result</th></tr></thead><tbody>
<tr><td>Kernel commits (4)</td><td>Author and committer Justin Pfister &lt;git@jjrpf.com&gt;; trailers; added lines</td><td class="pass">Clean: one Signed-off-by each</td></tr>
<tr><td>aop-wakeword commits (4)</td><td>Same</td><td class="pass">Clean: one Signed-off-by each</td></tr>
<tr><td>alarm-aurora commit (1)</td><td>Same</td><td class="pass">Clean: one Signed-off-by</td></tr>
<tr><td>All four draft texts</td><td>Searched for Claude, Anthropic, Opus, Gemini, Copilot, GPT, "Generated with", session links, Co-Authored-By and Assisted-by</td><td class="pass">Clean. The issue says "three rounds of independent review" and names no tool.</td></tr>
<tr><td>aop-wakeword's AGENTS.md and CLAUDE.md</td><td>Agent pointer files, laid out like kbd-light's</td><td class="pass">Allowed: repo layout, not attribution</td></tr>
<tr><td>CI's own <code>pr-text.sh</code>, run locally</td><td>Fetched from aurora-silicon/.github; running it on the drafts was refused by this session's permission check</td><td class="note">Not run</td></tr>
<tr><td>Mainline (LKML) later</td><td>The rulebook leaves open whether a project's own AI-disclosure tag overrides ours (open question 3)</td><td class="note">Only if sent upstream</td></tr>
</tbody></table>
</div></section>
{"".join(card(d) for d in drafts)}
<footer class="band muted">Built from <code>harness/vt-kernel/pr-kernel.md</code> and <code>harness/pr-drafts/*.md</code> in Aurora-AOP by <code>harness/pr-drafts/build-page.py</code>. The "Repo:" and "Channel:" lines in those files are notes and appear here as the target lines, not in the bodies.</footer>
<script src="https://cdnjs.cloudflare.com/ajax/libs/marked/12.0.2/marked.min.js"></script>
<script>{{
const D={data};
const by=Object.fromEntries(D.map(d=>[d.id,d]));
for(const d of D){{const r=document.getElementById('r-'+d.id);
 if(window.marked){{r.innerHTML=marked.parse(d.body,{{gfm:true,breaks:true}})}}else{{r.textContent=d.body;r.classList.add('raw')}}}}
document.addEventListener('click',async e=>{{const b=e.target.closest('button');if(!b)return;const id=b.dataset.id;
 if(b.dataset.view){{const m=b.dataset.view==='m';document.getElementById('r-'+id).hidden=m;document.getElementById('m-'+id).hidden=!m;
  for(const x of b.parentNode.querySelectorAll('[data-view]'))x.classList.toggle('on',x===b);return}}
 if(b.dataset.copy){{const t=b.dataset.copy==='title'?by[id].title:by[id].body;const was=b.textContent;
  try{{await navigator.clipboard.writeText(t);b.textContent='Copied'}}catch(_){{b.textContent='Copy refused: use Markdown view'}}
  setTimeout(()=>b.textContent=was,1600)}}}});
}}</script>
</body></html>
'''
(here / "drafts.html").write_text(page)
print("wrote", here / "drafts.html", len(page))
