"""The CHOSENV OS blog: one post per release or development drop.

Every ``## <title> (YYYY-MM-DD)`` section of ``os/CHANGELOG.md`` (imported from
the OS repository) becomes a post at ``/blog/<date>-<title>/``. The changelog is
the record and is shown as written; a post may add words of its own in
``blog/posts/<slug>.md``, which opens with a small header:

    ---
    title: The desktop grows up
    summary: One sentence for the post list, link previews and the feed.
    image: images/2026-12-19/desktop.jpg
    ---
    Markdown shown above the changelog. Images live under blog/images/ and are
    written relative to the post file: ![The desktop](../images/2026-12-19/desktop.jpg)

All three header keys are optional. The blog index, an Atom feed and the sitemap
entries are generated, newest first. Deterministic: no clock is read.
"""
from __future__ import annotations

import datetime as _dt
import html
import re
from pathlib import Path

import build as B

CHANGELOG = B.ROOT / "os" / "CHANGELOG.md"
BLOG = B.ROOT / "blog"
POSTS = BLOG / "posts"
TEMPLATE = B.SITE_SRC / "blog-template.html"
COVERS = BLOG / "images" / "covers"   # <slug>.jpg title cards, made by scripts/blog_covers.py
IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".webp", ".svg", ".gif")
# parser-allow: the changelog's own release heading shape, `## <title> (YYYY-MM-DD)`
RELEASE_RE = re.compile(r"^##\s+(?P<title>.+?)\s*\((?P<date>\d{4}-\d{2}-\d{2})\)\s*$")
HEADER_KEYS = ("title", "summary", "image")


class Post:
    def __init__(self, heading: str, date: str, body: str):
        self.heading, self.date, self.body = heading, date, body
        self.slug = f"{date}-{B.github_slug(heading).strip('-') or 'release'}"
        self.title = self.summary = self.image = ""
        self.intro = ""
        self.intro_src = ""
        self.cover = ""

    @property
    def url(self) -> str:
        return f"blog/{self.slug}/"


def long_date(iso: str) -> str:
    d = _dt.date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%B')} {d.year}"


def read_changelog(errors: list[str]) -> list[Post]:
    if not CHANGELOG.is_file():
        errors.append("os/CHANGELOG.md is missing: run scripts/import_os.py")
        return []
    posts: list[Post] = []
    cur: tuple[str, str] | None = None
    lines: list[str] = []
    in_fence = False

    def close() -> None:
        if cur is not None:
            body = "\n".join(lines).strip()
            body = re.sub(r"\n-{3,}\s*$", "", body).strip()   # the separator before the next release
            posts.append(Post(cur[0], cur[1], body))

    for line in CHANGELOG.read_text(encoding="utf-8").splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            in_fence = not in_fence
        m = None if in_fence else RELEASE_RE.match(line)
        if m:
            close()
            cur, lines = (m.group("title"), m.group("date")), []
        elif not in_fence and line.startswith("## "):
            close()                       # a level-2 heading with no date ends the release and is not a post
            cur, lines = None, []
        elif cur is not None:
            lines.append(line)
    close()
    seen: dict[str, int] = {}
    for p in posts:                       # two drops under one title on one day: -2, -3, ...
        n = seen.get(p.slug, 0) + 1
        seen[p.slug] = n
        if n > 1:
            p.slug = f"{p.slug}-{n}"
    posts.sort(key=lambda p: p.date, reverse=True)   # stable: same-day drops keep changelog order
    return posts


def read_intro(post: Post, errors: list[str]) -> None:
    src = POSTS / f"{post.slug}.md"
    if not src.is_file():
        return
    rel = src.relative_to(B.ROOT).as_posix()
    text = src.read_text(encoding="utf-8").replace("\r\n", "\n")
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        if end < 0:
            errors.append(f"{rel}: the header opened with --- is never closed")
            return
        for line in text[4:end].splitlines():
            if not line.strip():
                continue
            key, sep, value = line.partition(":")
            key = key.strip()
            if not sep or key not in HEADER_KEYS:
                errors.append(f"{rel}: header line {line!r}: expected one of {', '.join(HEADER_KEYS)}")
                continue
            setattr(post, key, value.strip())
        text = text[end + 5:]
    post.intro, post.intro_src = text.strip(), rel
    if post.image and not (BLOG / post.image).is_file():
        errors.append(f"{rel}: image: {post.image} is not a file under blog/")


def render_md(text: str, base: Path, where: str, errors: list[str], used: dict[str, int] | None = None) -> str:
    """Markdown to HTML, every heading given its GitHub-style id and every relative
    image checked to exist under blog/ (where it is published unchanged)."""
    md = B.make_md()
    tokens = md.parse(text, {})
    used = {} if used is None else used   # shared by the parts of one page, so no id repeats
    for i, tok in enumerate(tokens):
        if tok.type == "heading_open":
            slug = B.github_slug(tokens[i + 1].content)
            n = used.get(slug, 0)
            used[slug] = n + 1
            tok.attrSet("id", slug if n == 0 else f"{slug}-{n}")
        if tok.type == "inline":
            for child in tok.children or []:
                if child.type == "image":
                    src = child.attrGet("src") or ""
                    if src and not B.has_scheme(src) and not src.startswith("/"):
                        target = (base / src).resolve()
                        try:
                            target.relative_to(BLOG.resolve())
                        except ValueError:
                            errors.append(f"{where}: image outside blog/: {src}")
                            continue
                        if not target.is_file():
                            errors.append(f"{where}: missing image: {src}")
                    child.attrSet("loading", "lazy")
    return md.renderer.render(tokens, md.options, {})


def changes_summary(post: Post) -> str:
    groups = re.findall(r"^###\s+(.+?)\s*$", post.body, re.M)
    n = len(re.findall(r"^\s*[-*]\s+", post.body, re.M))
    names = list(dict.fromkeys(groups))
    where = ", ".join(names[:-1]) + (f" and {names[-1]}" if len(names) > 1 else (names[0] if names else ""))
    return f"{n} change{'s' if n != 1 else ''}" + (f" across {where}." if where else ".")


def page(tpl: str, values: dict[str, str]) -> bytes:
    # One pass over the TEMPLATE, so text substituted in is never rescanned.
    return re.sub(r"%([A-Z_]+)%", lambda m: values.get(m.group(1), m.group(0)), tpl).encode("utf-8")


def load_posts(errors: list[str]) -> list[Post]:
    """Every post with its own words read and its title, summary and image settled."""
    posts = read_changelog(errors)
    for p in posts:
        read_intro(p, errors)
        if not p.title:
            p.title = f"{p.heading}: {long_date(p.date)}" if p.heading.lower() != "development" \
                else f"Development drop, {long_date(p.date)}"
        if not p.summary:
            p.summary = changes_summary(p)
        p.cover = f"images/covers/{p.slug}.jpg" if (COVERS / f"{p.slug}.jpg").is_file() else ""
        p.image = p.image or p.cover
    return posts


def build(facts: dict, dates: dict[str, str], errors: list[str]) -> dict[str, tuple[bytes, str]]:
    """{site path: (bytes, source key)}. The source key of a generated page is
    added to ``dates`` so the sitemap gives it the post's date as lastmod."""
    if not TEMPLATE.is_file():
        errors.append("site-pages/blog-template.html is missing")
        return {}
    tpl = B.render_template(TEMPLATE.read_text(encoding="utf-8"), facts, "site-pages/blog-template.html", errors)
    posts = load_posts(errors)
    known = {f"{p.slug}.md" for p in posts}
    for f in sorted(POSTS.glob("*.md")) if POSTS.is_dir() else ():
        if f.name not in known:
            errors.append(f"blog/posts/{f.name}: no changelog release has the slug {f.stem}; "
                          f"known: {', '.join(sorted(p.slug for p in posts)[:6])}")
    site = facts["site_url"].rstrip("/")
    default_image = f"{site}/brand/desktop-screenshot.jpg"
    out: dict[str, tuple[bytes, str]] = {}

    for i, p in enumerate(posts):
        where = p.intro_src or "os/CHANGELOG.md"
        ids: dict[str, int] = {"what-changed": 1}
        intro = render_md(p.intro, POSTS, where, errors, ids) if p.intro else ""
        changes = render_md(p.body, POSTS, f"os/CHANGELOG.md ({p.heading} {p.date})", errors, ids)
        newer, older = (posts[i - 1] if i else None), (posts[i + 1] if i + 1 < len(posts) else None)
        nav = "".join([
            f'<a href="../{older.slug}/">&larr; {html.escape(older.title)}</a>' if older else "<span></span>",
            f'<a href="../{newer.slug}/">{html.escape(newer.title)} &rarr;</a>' if newer else "<span></span>",
        ])
        kicker = "Development drop" if p.heading.lower() == "development" else p.heading
        body = (f'<p class="kicker">{html.escape(kicker)}</p>\n'
                f'<h1>{html.escape(p.title)}</h1>\n'
                f'<p class="meta"><time datetime="{p.date}">{long_date(p.date)}</time> &middot; '
                f'<a href="{html.escape(facts["repo_url"])}/blob/main/CHANGELOG.md">from the changelog</a></p>\n'
                + (f'<div class="intro">\n{intro}</div>\n<h2 id="what-changed">What changed</h2>\n' if intro
                   else f'<figure><img src="../{html.escape(p.image)}" alt="" width="1200" height="630"></figure>\n'
                   if p.image else "")
                + changes
                + f'<nav class="post-nav" aria-label="More posts">{nav}</nav>')
        key = f"blog:{p.slug}"
        dates[key] = p.date
        canonical = f"{site}/{p.url}"
        out[f"{p.url}index.html"] = (page(tpl, {
            "TITLE": html.escape(p.title), "DESCRIPTION": html.escape(p.summary), "CANONICAL": html.escape(canonical),
            "ROOT": "../../", "BODY": body, "OG_TYPE": "article", "BLOG_CURRENT": "",
            "OG_IMAGE": html.escape(f"{site}/blog/{p.image}" if p.image else default_image),
        }), key)
        p.html = (intro + changes)  # type: ignore[attr-defined]

    items = []
    for p in posts:
        cover = (f'<img src="{html.escape(p.image)}" alt="" width="384" height="216" '
                 f'loading="lazy">' if p.image else "")
        items.append(f'<li><a class="card{" has-cover" if cover else ""}" href="{p.slug}/">{cover}'
                     f'<time datetime="{p.date}">{long_date(p.date)}</time>'
                     f'<strong>{html.escape(p.title)}</strong>'
                     f'<span class="summary">{html.escape(p.summary)}</span>'
                     f'<span class="more">Read the post</span></a></li>')
    body = ('<p class="kicker">Blog</p>\n<h1>What\'s new in ' + html.escape(facts["name"]) + '</h1>\n'
            '<p class="lead">One post for every release and development drop, written from the project\'s '
            f'<a href="{html.escape(facts["repo_url"])}/blob/main/CHANGELOG.md">changelog</a>. '
            'Follow along with the <a href="feed.xml">Atom feed</a>.</p>\n'
            + (f'<ul class="posts">{"".join(items)}</ul>' if items else "<p>No posts yet.</p>"))
    dates["blog:index"] = posts[0].date if posts else ""
    out["blog/index.html"] = (page(tpl, {
        "TITLE": "Blog", "DESCRIPTION": html.escape(f"Release notes and development news from {facts['name']}."),
        "CANONICAL": html.escape(f"{site}/blog/"), "ROOT": "../", "BODY": body, "OG_TYPE": "website",
        "BLOG_CURRENT": ' aria-current="page"', "OG_IMAGE": html.escape(default_image),
    }), "blog:index")

    # Atom feed (RFC 4287), newest first, every entry carrying its full post.
    updated = f"{posts[0].date}T00:00:00Z" if posts else "1970-01-01T00:00:00Z"
    entries = "".join(
        "  <entry>\n"
        f"    <title>{html.escape(p.title)}</title>\n"
        f'    <link rel="alternate" type="text/html" href="{html.escape(site)}/{p.url}"/>\n'
        f"    <id>{html.escape(site)}/{p.url}</id>\n"
        f"    <updated>{p.date}T00:00:00Z</updated>\n"
        f"    <summary>{html.escape(p.summary)}</summary>\n"
        f'    <content type="html" xml:base="{html.escape(site)}/{p.url}">{html.escape(p.html)}</content>\n'  # type: ignore[attr-defined]
        "  </entry>\n" for p in posts)
    feed = ('<?xml version="1.0" encoding="utf-8"?>\n<feed xmlns="http://www.w3.org/2005/Atom">\n'
            f"  <title>{html.escape(facts['name'])} blog</title>\n"
            f"  <subtitle>{html.escape(facts['tagline'])}</subtitle>\n"
            f'  <link rel="self" href="{html.escape(site)}/blog/feed.xml"/>\n'
            f'  <link rel="alternate" type="text/html" href="{html.escape(site)}/blog/"/>\n'
            f"  <id>{html.escape(site)}/blog/</id>\n"
            f"  <updated>{updated}</updated>\n"
            f"  <author><name>{html.escape(facts['name'])}</name></author>\n"
            f"  <icon>{html.escape(site)}/brand/logo-256.png</icon>\n"
            + entries + "</feed>\n")
    out["blog/feed.xml"] = (feed.encode("utf-8"), "")

    # Images under blog/images/ are published as they are.
    images = BLOG / "images"
    for f in sorted(images.rglob("*")) if images.is_dir() else ():
        if f.is_file() and f.suffix.lower() in IMAGE_EXTS:
            out[f"blog/{f.relative_to(BLOG).as_posix()}"] = (f.read_bytes(), "")
    return out
