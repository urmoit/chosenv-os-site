"""The todo pages: every file of the OS repository's todo/ tree, in full.

``os/todo/`` is a copy made by scripts/import_os.py. Each file becomes one page
under ``/todo/``; ``/todo/`` itself lists every domain, file and section with its
status and a filter. Section statuses come from ``implementation-plan.md``, which
the OS repository derives, so the numbers here are the project's own.

Rendering 13 MB of Markdown takes a while, so files are rendered in parallel and
each result is cached in build/ under a hash of its text and of this code.
"""
from __future__ import annotations

import hashlib
import html
import json
import os
import posixpath
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from urllib.parse import quote, unquote

import build as B

SRC = B.ROOT / "os" / "todo"
TEMPLATE = B.SITE_SRC / "todo-template.html"
CACHE = B.REPO / "build" / "todo-cache"
PLAN = "implementation-plan.md"
FILE_RE = re.compile(r"\d\d-[a-z0-9-]+/TODO-(?:\d+|[A-Z])-[^/]*\.md")
PLAN_ROW_RE = re.compile(r"^\|\s*\[(.)\]\s*\|\s*`D(\d+) T(\d+|[A-Z]) §(\d+)`\s*\|\s*(.*?)\s*\|\s*([^|]*?)\s*\|\s*(\d+)\s*\|\s*$", re.M)
STATES = {"x": ("done", "Done"), "X": ("done", "Done"), " ": ("open", "To do"), "/": ("part", "In progress"),
          "~": ("part", "In progress"), "-": ("skip", "Dropped")}
OWNED_RE = re.compile(r"\bowned by\b")
BOX_RE = re.compile(r"\[([ xX/~-])\](?=\s|$)")


def available() -> set[str]:
    """Paths under todo/ that have a page."""
    return {f.relative_to(SRC).as_posix() for f in SRC.rglob("*.md")} if SRC.is_dir() else set()


def url(rel: str) -> str:
    """Site path of a todo file, below todo/."""
    d, name = posixpath.split(rel)
    if name == "INDEX.md":
        return d + "/"
    return rel[:-3] + ".html"


def site_target(repo_rel: str, pages: set[str]) -> str | None:
    """Site path for a repository path under todo/ (file or directory), or None."""
    if repo_rel.rstrip("/") == "todo":
        return "todo/"
    rel = repo_rel.removeprefix("todo/").rstrip("/")
    if rel == repo_rel:
        return None
    if rel in pages:
        return "todo/" + url(rel)
    return "todo/" + rel + "/" if f"{rel}/INDEX.md" in pages else None


def relative(target: str, here: str) -> str:
    """Link from the page at site path ``here`` to site path ``target``."""
    rel = posixpath.relpath(B.out_path(target), posixpath.dirname(B.out_path(here)) or ".")
    if rel == "index.html" or rel.endswith("/index.html"):
        rel = rel[: -len("index.html")] or "./"
    return quote(rel, safe="/")


def box(mark: str) -> str:
    cls, label = STATES[mark]
    return f'<span class="box {cls}" role="img" aria-label="{label}" title="{label}"></span>'


def frontmatter(text: str) -> tuple[dict[str, str], str]:
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not m:
        return {}, text
    meta = {k.strip(): v.strip().strip('"') for k, _, v in (ln.partition(":") for ln in m[1].splitlines()) if v}
    return meta, text[m.end():]


def link(href: str, rel: str, here: str, pages: set[str], files: set[str]) -> str | None:
    """Where a link in todo file ``rel`` goes on the site. None when its target is
    only in the source tree, which visitors cannot open: its text stays, unlinked."""
    if not href or href.startswith("#") or B.has_scheme(href):
        return href or None
    path, _, frag = href.partition("#")
    repo_rel = posixpath.normpath(posixpath.join("todo", posixpath.dirname(rel), unquote(path)))
    target = site_target(repo_rel, pages)
    if target is None and repo_rel.startswith("docs/") and repo_rel in files and repo_rel.endswith(".md"):
        target = B.DOCS_BASE + B.page_url(repo_rel[len("docs/"):])
    return None if target is None else relative(target, here) + (f"#{frag}" if frag else "")


def render(rel: str, text: str, pages: set[str], files: set[str]) -> dict:
    """One todo file: its HTML, headings, first paragraph and item counts."""
    meta, text = frontmatter(text.replace("\0", ""))
    here = "todo/" + url(rel)
    md = B.make_md()
    env: dict = {}
    tokens = md.parse(text, env)
    slugger, toc, sections = B.Slugger(), [], {}
    title = goal = ""
    counts = {"done": 0, "part": 0, "open": 0, "skip": 0}
    left: dict[str, int] = {}        # section number: checklist items not ticked yet
    section = ""
    for i, tok in enumerate(tokens):
        if tok.type == "html_block":     # text such as `<name>` is shown as written; comments are not
            shown = re.sub(r"<!--.*?-->", "", tok.content, flags=re.S).strip()
            tok.content = f"<p>{html.escape(shown)}</p>\n" if shown else ""
        if tok.type == "heading_open":
            name = B.heading_title(tokens[i + 1]).strip()
            slug = slugger.slug(B.heading_title(tokens[i + 1]))
            tok.attrSet("id", slug)
            if tok.tag == "h1" and not title:
                title = name
            if tok.tag == "h2":
                toc.append((slug, name))
                m = re.match(r"(\d+)\.\s", name)
                section = m[1] if m else ""
                if m:
                    left.setdefault(section, 0)
                    sections.setdefault(m[1], slug)
        if tok.type != "inline":
            continue
        kids = tok.children or []
        plain = "".join(c.content if c.type in ("text", "code_inline") else " " if "break" in c.type else "" for c in kids)
        if not goal and tokens[i - 1].type == "paragraph_open" and len(plain) > 40 and not plain.startswith("[!"):
            goal = re.sub(r"^Goal:\s*", "", " ".join(plain.split()))
        dead = []
        for c in kids:
            if c.type == "html_inline":
                c.content = "" if c.content.startswith("<!--") else html.escape(c.content)
            elif c.type == "link_open":
                to = link(str(c.attrGet("href") or ""), rel, here, pages, files)
                dead.append(to is None)
                if to is None:
                    c.type, c.content, c.tag = "html_inline", '<span class="src">', ""
                else:
                    c.attrSet("href", to)
            elif c.type == "link_close" and dead.pop():
                c.type, c.content, c.tag = "html_inline", "</span>", ""
            elif c.type == "image":      # no todo file needs a picture from the private tree
                c.type, c.content = "text", c.content
        first = kids[0] if kids and kids[0].type == "text" else None
        m = BOX_RE.match(first.content) if first else None
        if m and i > 1 and tokens[i - 2].type == "list_item_open":
            counts[STATES[m[1]][0]] += 1
            # A partly done item that another section owns is not left over in this one.
            if section and (m[1] == " " or STATES[m[1]][0] == "part" and not OWNED_RE.search(plain)):
                left[section] += 1
            tokens[i - 2].attrSet("class", "task")
        elif m and not (tokens[i - 1].type in ("td_open", "th_open") and first.content.strip() == m[0]):
            m = None
        if m:
            first.content = first.content[m.end():]
            mark = B.Token("html_inline", "", 0)
            mark.content = box(m[1])
            kids.insert(0, mark)
    B.mark_alerts_and_tasks(tokens)
    return {"title": title or meta.get("title") or Path(rel).stem, "goal": goal, "toc": toc, "sections": sections,
            "left": left, "counts": counts, "status": meta.get("status", ""), "html": md.renderer.render(tokens, md.options, env)}


def _version() -> str:
    h = hashlib.sha256()
    for f in (Path(__file__), Path(B.__file__), B.OS_MANIFEST):
        h.update(f.read_bytes())
    return h.hexdigest()


def _job(args: tuple[str, str, str]) -> tuple[str, dict]:
    rel, text, cached = args
    out = render(rel, text, available(), B.fileset()[0])
    dest = Path(cached)
    tmp = dest.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(out), encoding="utf-8")
    tmp.replace(dest)
    return rel, out


def render_all() -> dict[str, dict]:
    CACHE.mkdir(parents=True, exist_ok=True)
    version, out, jobs, keep = _version(), {}, [], set()
    for rel in sorted(available()):
        text = (SRC / rel).read_text(encoding="utf-8", errors="replace")
        dest = CACHE / (hashlib.sha256(f"{version}\0{rel}\0{text}".encode()).hexdigest() + ".json")
        keep.add(dest.name)
        try:
            out[rel] = json.loads(dest.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            jobs.append((rel, text, str(dest)))
    if jobs:
        jobs.sort(key=lambda j: -len(j[1]))      # the largest files first, so none is left running alone
        with ProcessPoolExecutor(max_workers=max(1, min(6, (os.cpu_count() or 2) - 1))) as pool:
            out.update(pool.map(_job, jobs))
    for f in CACHE.glob("*.json"):
        if f.name not in keep:
            f.unlink(missing_ok=True)
    return out


def plan_sections() -> dict[tuple[str, str], list[dict]]:
    """{(domain number, file number): its sections in number order} from the plan."""
    text = (SRC / PLAN).read_text(encoding="utf-8")
    out: dict[tuple[str, str], list[dict]] = {}
    for mark, d, t, n, title, needs, items in PLAN_ROW_RE.findall(text):
        out.setdefault((d, t), []).append({"n": int(n), "state": STATES[mark][0], "title": title.replace("\\|", "|"),
                                           "needs": "" if needs == "none" else needs, "items": int(items)})
    for rows in out.values():
        rows.sort(key=lambda r: r["n"])
    return out


def short(text: str, size: int) -> str:
    return text if len(text) <= size else text[:size].rsplit(" ", 1)[0].rstrip(" ,;:-") + "..."


def inline(text: str) -> str:
    """Plan titles use code spans; everything else in them is plain text."""
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", html.escape(text))


def nice(domain: str) -> str:
    return " ".join(w.upper() if w in ("sdk", "ui") else w.capitalize() for w in domain[3:].split("-"))


def bar(done: int, part: int, total: int) -> str:
    if not total:
        return ""
    return (f'<span class="bar" role="img" aria-label="{done} of {total} sections done">'
            f'<i class="done" style="width:{100 * done / total:.1f}%"></i>'
            f'<i class="part" style="width:{100 * part / total:.1f}%"></i></span>')


# A blog post links a feature to its todo section as ../../todo/<area>/<file>.html#<number>-<name>.
POST_LINK_RE = re.compile(r"\]\(\.\./\.\./todo/([^)#\s]+)\.html#((\d+)-[^)\s]+)\)")
RECENT_POSTS = 3
# What a section waits for or still lacks where its items do not say it: (the label, or "" for
# the computed one; a sentence after it). Ignored once the section is done.
NOTES = {
    ("08-graphics-ui/TODO-12-clock-time.md", "3"): ("", "Still to do: its own right-click menu and tooltip."),
    ("01-boot-platform/TODO-14-boot-diagnostics.md", "6"): ("Built, waiting for a scan with a real phone", ""),
}


def recent(todos: dict[str, dict], rows_of, errors: list[str]) -> str:
    """What the newest blog posts announced, by the state of its todo section: done, built
    with none of its own items open but not through its final review, or in progress."""
    import blog
    finished, built, going, seen, used = [], [], [], set(), 0
    for post in blog.load_posts([]):     # blog.build reports what is wrong with the posts themselves
        links = POST_LINK_RE.findall(post.intro)
        for page, anchor, n in links:
            rel = f"{page}.md"
            row = next((r for r in rows_of(rel) if r["n"] == int(n)), None)
            if row is None or todos[rel]["sections"].get(n) != anchor:
                errors.append(f"{post.intro_src}: no todo section {page}.html#{anchor}")
                continue
            if used >= RECENT_POSTS or (rel, n) in seen:
                continue
            seen.add((rel, n))
            ticked = todos[rel]["left"].get(n) == 0
            done = row["state"] == "done"
            name, note = ("", "") if done else NOTES.get((rel, n), ("", ""))
            label = name or ("Done" if done else "Built, waiting for final review" if ticked else
                             "In progress" if row["state"] == "part" else "Partly built")
            (finished if done else built if ticked else going).append(
                f'<li><span class="box {row["state"]}" aria-hidden="true"></span><a href="{url(rel)}#{anchor}">{inline(row["title"])}</a> '
                f'<span class="tag">{label}</span> <small>from <a href="../{post.url}">{blog.long_date(post.date)}</a>.{" " + note if note else ""}</small></li>')
        used += bool(links)
    out = ""
    if finished:
        out += f'<h2>Recently finished</h2>\n<ul class="sections">{"".join(finished)}</ul>\n'
    if built:
        out += ('<h2>Built, waiting for final review</h2>\n<p>These work in the newest builds. They count as in progress, not as '
                f'done, until their final review is finished.</p>\n<ul class="sections">{"".join(built)}</ul>\n')
    if going:
        out += ('<h2>New, with work left</h2>\n<p>These work in the newest builds and still have open items.</p>\n'
                f'<ul class="sections">{"".join(going)}</ul>\n')
    return f'<section class="recent">\n{out}</section>\n' if out else ""


def build(facts: dict, errors: list[str]) -> dict[str, tuple[bytes, str]]:
    if not available():
        errors.append("os/todo/ is missing: run python scripts/import_os.py --os <CHOSENV OS checkout>")
        return {}
    import blog   # its one-pass %NAME% substitution
    tpl = B.render_template(TEMPLATE.read_text(encoding="utf-8"), facts, "site-pages/todo-template.html", errors)
    site = facts["site_url"].rstrip("/")
    todos, plan = render_all(), plan_sections()
    if not plan:
        errors.append(f"os/todo/{PLAN}: no section rows found; its table format changed")
    said = re.search(r"\*\*(\d+) of (\d+) sections complete", (SRC / PLAN).read_text(encoding="utf-8"))
    counted = [r["state"] for rows in plan.values() for r in rows]
    if not said or (int(said[1]), int(said[2])) != (counted.count("done"), len(counted)):
        errors.append(f"os/todo/{PLAN}: says {said[0] if said else 'nothing'!r}, "
                      f"its rows count {counted.count('done')} of {len(counted)}")
    out: dict[str, tuple[bytes, str]] = {}

    def emit(path: str, title: str, about: str, body: str, wide: str) -> None:
        here = f"todo/{path}"
        out[B.out_path(here)] = (blog.page(tpl, {
            "TITLE": html.escape(title), "DESCRIPTION": html.escape(short(about, 200)),
            "CANONICAL": html.escape(f"{site}/{here}"), "ROOT": "../" * here.count("/"), "BODY": body, "KIND": wide,
        }), "")

    def rows_of(rel: str) -> list[dict]:
        m = re.match(r"(\d\d)-[^/]+/TODO-(\d+|[A-Z])-", rel)
        return plan.get((m[1], m[2]), []) if m else []

    def tally(rows: list[dict]) -> tuple[int, int, int]:
        return (sum(r["state"] == "done" for r in rows), sum(r["state"] == "part" for r in rows), len(rows))

    def section_list(rel: str, base: str) -> str:
        ids, items = todos[rel]["sections"], []
        for r in rows_of(rel):
            label = STATES[{"done": "x", "part": "/"}.get(r["state"], " ")][1]
            extra = f'{r["items"]} item{"s" if r["items"] != 1 else ""}' + (f', needs {html.escape(r["needs"])}' if r["needs"] else "")
            anchor = ids.get(str(r["n"]))
            items.append(f'<li data-s="{r["state"]}"><span class="box {r["state"]}" role="img" aria-label="{label}"></span>'
                         f'<a href="{base}{"#" + anchor if anchor else ""}">{r["n"]}. {inline(r["title"])}</a> <small>{extra}</small></li>')
        return "".join(items)

    # One page per file.
    for rel, t in todos.items():
        domain = rel.split("/")[0] if "/" in rel else ""
        here, rows = "todo/" + url(rel), rows_of(rel)
        crumbs = f'<a href="{relative("todo/", here)}">Todo</a>'
        if domain and not rel.endswith("/INDEX.md"):
            crumbs += f' / <a href="{relative(f"todo/{domain}/", here)}">{nice(domain)}</a>'
        head = f'<p class="crumbs">{crumbs}</p>\n'
        if rows:
            done, part, total = tally(rows)
            c = t["counts"]
            items = sum(c.values())
            head += (f'<div class="facts">{bar(done, part, total)}<p><strong>{done} of {total}</strong> sections done'
                     + (f', {part} in progress' if part else "")
                     + (f'. <strong>{c["done"]:,} of {items:,}</strong> checklist items ticked' if items else "")
                     + (f'. Status: {html.escape(t["status"])}' if t["status"] else "") + ".</p></div>\n")
            nav = f'<ol class="sections">{section_list(rel, "")}</ol>'
        else:
            nav = '<ul class="sections">' + "".join(
                f'<li><a href="#{html.escape(s)}">{html.escape(n)}</a></li>' for s, n in t["toc"]) + "</ul>"
        if len(t["toc"]) > 2:
            head += f'<details class="contents"><summary>Sections on this page</summary>{nav}</details>\n'
        if "<h1" not in t["html"]:
            head += f'<h1>{html.escape(t["title"])}</h1>\n'
        emit(url(rel), t["title"], t["goal"] or f"{t['title']}, from the {facts['name']} todo list.", head + t["html"], "file")

    # The todo page itself.
    every = [r for rows in plan.values() for r in rows]
    done, part, total = tally(every)
    files = [r for r in todos if FILE_RE.fullmatch(r)]
    items_done = sum(todos[r]["counts"]["done"] for r in files)
    items_all = sum(sum(todos[r]["counts"].values()) for r in files)
    domains = sorted({r.split("/")[0] for r in todos if "/" in r})
    blocks = []
    for d in domains:
        mine = [r for r in sorted(todos) if r.startswith(d + "/") and not r.endswith("/INDEX.md")]
        dd, dp, dt = tally([x for r in mine for x in rows_of(r)])
        cards = []
        for rel in mine:
            rows = rows_of(rel)
            fd, fp, ft = tally(rows)
            page = url(rel)
            title = re.sub(r"^TODO-\w+\s*--\s*", "", todos[rel]["title"])
            tag = re.search(r"TODO-(\w+?)-", rel)
            cards.append(
                f'<details class="todo"><summary><span class="num">{html.escape(tag[1] if tag else "")}</span>'
                f'<span class="name">{html.escape(title)}</span>'
                + (f'<span class="count">{fd}/{ft}</span>{bar(fd, fp, ft)}' if ft else '<span class="count">reference</span>')
                + f'</summary><div class="inside"><p>{html.escape(short(todos[rel]["goal"], 420))}</p>'
                f'<p><a class="button" href="{page}">Read the full text</a></p>'
                + (f'<ol class="sections">{section_list(rel, page)}</ol>' if rows else "") + "</div></details>")
        blocks.append(f'<section class="domain" id="{d}"><h2><a href="{d}/">{nice(d)}</a> <span class="count">{f"{dd} of {dt} done" if dt else "no todo files yet"}</span></h2>'
                      f'{bar(dd, dp, dt)}{"".join(cards)}</section>')
    extra = [r for r in sorted(todos) if "/" not in r]
    left = total - done - part
    pct = round(100 * done / total) if total else 0
    body = (f'<h1>Todo</h1>\n<p class="lead">Everything planned, in progress and finished in {html.escape(facts["name"])}, '
            f'with the full text of every todo file. Taken from the project on {blog.long_date(B.os_manifest()["date"])}.</p>\n'
            f'<ul class="stats"><li><strong>{pct}%</strong><span>of sections done</span></li>'
            f'<li><strong>{done:,}</strong><span>sections done</span></li>'
            f'<li><strong>{part:,}</strong><span>in progress</span></li>'
            f'<li><strong>{left:,}</strong><span>to do</span></li>'
            f'<li><strong>{items_done:,}</strong><span>of {items_all:,} checklist items ticked, in {len(files)} files</span></li></ul>\n'
            + recent(todos, rows_of, errors)
            + '<form class="filter" role="search" hidden><label for="q">Search titles and sections</label>'
            '<input id="q" type="search" autocomplete="off" placeholder="For example: clipboard, USB, taskbar">'
            '<fieldset><legend class="visually-hidden">Show</legend>'
            + "".join(f'<label><input type="radio" name="s" value="{v}"{" checked" if not v else ""}> {n}</label>'
                      for v, n in (("", "All"), ("open", "To do"), ("part", "In progress"), ("done", "Done")))
            + '</fieldset><p class="found" role="status"></p></form>\n'
            + '<nav class="jump" aria-label="Areas">' + "".join(f'<a href="#{d}">{nice(d)}</a>' for d in domains) + "</nav>\n"
            + "\n".join(blocks)
            + '\n<section class="domain" id="project-files"><h2>Plan, decisions and notes</h2><ul class="extra">'
            + "".join(f'<li><a href="{url(r)}">{html.escape(todos[r]["title"])}</a></li>' for r in extra) + "</ul></section>")
    emit("", "Todo", f"Every planned, open and finished piece of {facts['name']}: {done} of {total} sections done.", body, "list")
    return out
