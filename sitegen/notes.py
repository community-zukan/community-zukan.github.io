"""図鑑ノート（テーマごとに事例を読み比べる記事）：notes/*.md の読み込みと、記事・一覧のページ。"""

import math

from .core import *  # noqa: F401,F403
from . import core
from .parts import *  # noqa: F401,F403


# ---------- 図鑑ノート（テーマごとに事例を読み比べる記事） ----------
# 原稿は notes/<スラッグ>.md（名前が「_」で始まるファイルは読まない）。先頭の --- で囲んだ部分に題名などを書き、
# 本文は次の書き方だけを使う。書き方の決めごとは notes/_guide.md。
#   ## 見出し / ### 小見出し / 空行で段落 / 「- 」で箇条書き / [文字](URL) でリンク / **強調**
#   :::case S75   ← 事例を1件差し込む（企業名・コミュニティ名・目的の札はデータから入る）
#   黒田のひとこと（次の ::: までの段落）
#   :::
# 公開日（published）がない原稿と、draft: true の原稿は出さない。
# 見た目は 2026-11-05 の見本で選んだもの：記事は「表から読み物へ」（案3）、冒頭と画像は薄い空色の地（案B）。


def parse_note_file(path):
    with open(path, encoding="utf-8") as f:
        text = f.read().replace("\r\n", "\n")
    meta, body = {}, text
    if text.startswith("---\n"):
        head, _, body = text[4:].partition("\n---\n")
        for line in head.split("\n"):
            if ":" in line:
                k, _, v = line.partition(":")
                meta[k.strip()] = v.strip()
    slug = os.path.splitext(os.path.basename(path))[0]
    return {"slug": slug, "title": meta.get("title", slug), "description": meta.get("description", ""),
            "kind": meta.get("kind", ""), "question": meta.get("question", ""), "emoji": meta.get("emoji", "") or "1f4d3",
            "published": to_date(meta.get("published", "")), "updated": to_date(meta.get("updated", "")),
            "draft": meta.get("draft", "").lower() in ("true", "yes", "1"), "body": body,
            "ids": re.findall(r"^:::case\s+(\S+)", body, re.M)}


def load_notes(cases=None):
    """公開する図鑑ノート（新しい順）。掲載していない事例を差し込んでいたら知らせる（記事からは外して出す）。"""
    if not os.path.isdir(NOTES_DIR):
        return []
    known = {c["ID"] for c in cases} if cases is not None else None
    notes = []
    for name in sorted(os.listdir(NOTES_DIR)):
        if not name.endswith(".md") or name.startswith("_"):
            continue
        n = parse_note_file(os.path.join(NOTES_DIR, name))
        if n["draft"]:
            continue
        if not n["published"]:
            print(f"注意: 図鑑ノート {name} に published（公開日）がないので公開しません")
            continue
        if known is not None:
            for i in n["ids"]:
                if i not in known:
                    print(f"注意: 図鑑ノート {name} の事例 {i} は掲載していないので、記事から外して表示します")
        notes.append(n)
    notes.sort(key=lambda n: (n["published"], n["slug"]), reverse=True)
    return notes


CASE_LINK = re.compile(r"^/cases/([^/]+)/$")


def note_inline(text, known=None):
    """段落の中の書き方。[文字](/cases/ID/) は事例ページへのリンク。known（掲載中の事例IDの集まり）を渡したとき、
    掲載していない事例へのリンクは文字だけにする（事例が取り下げられても、記事にリンク切れを残さない）。"""
    out = esc(text)
    out = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", out)

    def link(m):
        label, url = m.group(1), m.group(2)
        cm = CASE_LINK.match(url)
        if cm and known is not None and cm.group(1) not in known:
            return label
        ext = url.startswith("http") and not url.startswith("https://community-zukan.github.io")
        attrs = ' target="_blank" rel="noopener"' if ext else ""
        mark = "\u2060↗" if ext else ""
        return f'<a href="{url}"{attrs}>{label}{mark}</a>'
    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, out)


def note_blocks(text, known=None):
    html_out = []
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = [l for l in block.split("\n") if l.strip()]
        if not lines:
            continue
        if lines[0].startswith("### "):
            html_out.append(f"<h3>{note_inline(lines[0][4:].strip(), known)}</h3>")
            lines = lines[1:]
        elif lines[0].startswith("## "):
            title = lines[0][3:].strip()
            html_out.append(f'<h2 id="{esc(title)}">{note_inline(title, known)}</h2>')
            lines = lines[1:]
        if not lines:
            continue
        if all(l.startswith("- ") for l in lines):
            html_out.append("<ul>" + "".join(f"<li>{note_inline(l[2:].strip(), known)}</li>" for l in lines) + "</ul>")
        else:
            html_out.append("<p>" + "<br>".join(note_inline(l.strip(), known) for l in lines) + "</p>")
    return "\n".join(html_out)


def note_pick(cfg, c, comment_html, num, rel):
    icons = cfg.get("purpose_icons") or {}
    chips = "".join(f'<span class="tl-purpose"><img src="{rel}assets/emoji/{icons.get(p, "1f4cc")}.png" alt="" width="16" height="16">{esc(p)}</span>'
                    for p in c["_purpose"][:2])
    word = f'<div class="pick-word"><p class="pick-who">黒田のひとこと</p>{comment_html}</div>' if comment_html else ""
    return (f'<section class="pick" id="pick-{esc(c["ID"])}"><a class="pick-card" href="{rel}cases/{esc(c["ID"])}/">'
            f'<span class="pick-num" aria-hidden="true">{num:02d}</span><span class="pick-body">'
            f'<span class="card-top">{type_badge(c.get("種別"))}<span class="card-company">{esc(c["企業名"])}</span></span>'
            f'<strong>{esc(c["_title"])}</strong><span class="tl-purposes">{chips}</span></span></a>{word}</section>')


def note_cases(n, by_id):
    return [by_id[i] for i in n["ids"] if i in by_id]


def note_html(cfg, n, by_id, rel):
    body = auto_link_body(n, by_id)
    parts = re.split(r"^:::case\s+(\S+)\s*\n(.*?)^:::\s*$", body, flags=re.M | re.S)
    known = set(by_id)
    out = [note_blocks(parts[0], known)]
    num = 0
    for i in range(1, len(parts), 3):
        c = by_id.get(parts[i])
        if c:
            num += 1
            out.append(note_pick(cfg, c, note_blocks(parts[i + 1], known), num, rel))
        out.append(note_blocks(parts[i + 2], known))
    return "\n".join(out)


# ---------- 本文から事例ページへのリンクと「関連する事例」（2026-12-20） ----------
# 図鑑ノートに来た人が、記事から個別の事例ページへ回れるようにする（GoatCounter で、来た元の1位が図鑑自身だったため）。
# - 本文で、カードにしていないほかの事例に触れるときは [文字](/cases/ID/) でリンクする（_guide.md）。
# - 書き忘れに備えて、本文の「」で囲んだ言葉が掲載中の事例のコミュニティ名とぴったり同じなら、最初の1か所を自動でリンクする
#   （企業名は、ツールの会社や同じ会社のほかの事例と取り違えるため、自動ではつながない）。
# - 記事の終わりに「関連する事例」を6件：本文でリンクした事例を先に、残りは記事の題名・説明・見出しと、紹介した事例の中身に近い事例。

NOTE_RELATED_MAX = 6
_MASK = re.compile(r"^:::case.*?^:::\s*$|^#.*$|\[[^\]]*\]\([^)]*\)", re.M | re.S)


def _masked_spans(body):
    return [m.span() for m in _MASK.finditer(body)]


def auto_link_body(n, by_id):
    """本文の「コミュニティ名」を、その事例ページへのリンクにする（記事ごとに1事例1か所。カードにした事例と、すでにリンクした事例は除く）。"""
    body = n["body"]
    names = {}
    for c in by_id.values():
        name = c.get("コミュニティ名") or ""
        if len(name) >= 3:
            names.setdefault(name, []).append(c["ID"])
    done = set(n["ids"]) | set(re.findall(r"\]\(/cases/([^/)]+)/\)", body))
    spans = _masked_spans(body)
    edits = []
    for m in re.finditer(r"「([^」\n]{3,60})」", body):
        ids = names.get(m.group(1))
        if not ids or len(ids) != 1 or ids[0] in done:
            continue
        if any(a <= m.start() < b for a, b in spans):
            continue
        done.add(ids[0])
        edits.append((m.start(1), m.end(1), ids[0]))
    for a, b, i in reversed(edits):
        body = body[:a] + f"[{body[a:b]}](/cases/{i}/)" + body[b:]
    return body


def note_linked_ids(n, by_id):
    """本文（自動のリンクを含む）でリンクした掲載中の事例。カードにした事例は除き、出てきた順。"""
    out = []
    for i in re.findall(r"\]\(/cases/([^/)]+)/\)", auto_link_body(n, by_id)):
        if i in by_id and i not in n["ids"] and i not in out:
            out.append(i)
    return out


_BIGRAM_SPLIT = re.compile(r"[\s、。・「」『』（）()［］\[\]！!？?：:,.／/\-—〜~0-9０-９%％]+")


def _bigrams(text):
    out = []
    for chunk in _BIGRAM_SPLIT.split((text or "").lower()):
        out.extend(chunk[i:i + 2] for i in range(len(chunk) - 1))
    return out


_VEC_CACHE = {}


def _case_vectors(by_id):
    """事例ごとの文字の2つ組（bigram）の重み（TF-IDF）。業種も入れて、業界の記事で同じ業界の事例が近くなるようにする"""
    key = id(by_id)
    if key in _VEC_CACHE:
        return _VEC_CACHE[key]
    docs = {}
    for i, c in by_id.items():
        text = " ".join(c.get(k, "") or "" for k in ["コミュニティ名", "業種", "主な施策", "工夫のポイント", "活動の型", "目的", "検索用キーワード", "ツール"])
        cnt = {}
        for g in _bigrams(text):
            cnt[g] = cnt.get(g, 0) + 1
        docs[i] = cnt
    df = {}
    for cnt in docs.values():
        for g in cnt:
            df[g] = df.get(g, 0) + 1
    total = len(docs)
    idf = {g: math.log(total / (1 + d)) for g, d in df.items()}
    vecs = {i: _unit({g: k * idf[g] for g, k in cnt.items()}) for i, cnt in docs.items()}
    _VEC_CACHE.clear()
    _VEC_CACHE[key] = (vecs, idf)
    return vecs, idf


def _unit(v):
    z = math.sqrt(sum(x * x for x in v.values())) or 1.0
    return {g: x / z for g, x in v.items()}


def note_related(n, by_id, limit=NOTE_RELATED_MAX):
    """記事の終わりの「関連する事例」。本文でリンクした事例を先に並べ、残りを記事に近い事例で埋める。
    近さ：記事の題名・説明・問い・見出しと、紹介した事例（カード）の中身を合わせた文字の2つ組の重みとの近さ。
    記事の種別（kind）が1つの種別なら、その種別の事例だけから選ぶ。紹介した事例の半分以上が同じ業種なら、その業種を少し優先する。"""
    picked = note_linked_ids(n, by_id)[:limit]
    if len(picked) >= limit:
        return [by_id[i] for i in picked]
    vecs, idf = _case_vectors(by_id)
    heads = " ".join(re.findall(r"^##+\s*(.*)$", n["body"], re.M))
    q = {}
    for g in _bigrams(" ".join([n["title"], n["description"], n["question"], heads])):
        q[g] = q.get(g, 0) + idf.get(g, 0)
    q = _unit(q)
    carded = [i for i in n["ids"] if i in vecs]
    for i in carded:
        for g, x in vecs[i].items():
            q[g] = q.get(g, 0) + 0.5 * x / len(carded)
    kinds = set(TYPE_ORDER)
    kind = n["kind"] if n["kind"] in kinds else ""
    inds = [by_id[i].get("_industry") for i in carded if by_id[i].get("_industry")]
    top_ind = max(set(inds), key=inds.count) if inds else ""
    if top_ind and inds.count(top_ind) * 2 < len(carded):
        top_ind = ""
    skip = set(n["ids"]) | set(picked)
    scored = []
    for i, v in vecs.items():
        c = by_id[i]
        if i in skip or (kind and c.get("種別") != kind):
            continue
        sim = sum(x * v.get(g, 0) for g, x in q.items())
        if top_ind and c.get("_industry") == top_ind:
            sim += 0.05
        scored.append((-sim, i))
    scored.sort()
    picked += [i for _, i in scored[:limit - len(picked)]]
    return [by_id[i] for i in picked]


def note_related_html(n, by_id, rel):
    from .pages import rel_card  # pages が notes を読み込むので、ここで読む
    cs = note_related(n, by_id)
    if not cs:
        return ""
    cards = "".join(rel_card(o, f"note-related/{n['slug']}", rel, f"{rel}cases/{o['ID']}/") for o in cs)
    lead = "この記事の事例と近い取り組みです。本文で触れた事例も、ここから開けます。"
    return (f'<section class="note-related" id="related"><h2><img src="{rel}assets/emoji/1f517.png" alt="" width="24" height="24">関連する事例</h2>'
            f'<p class="note-related-lead">{lead}</p><div class="rel-grid">{cards}</div></section>')


def note_title_html(t):
    # 「。」「、」と閉じかっこのところで区切り、言葉の途中で折り返さないようにする（観測所と同じ）
    return "".join(f"<span>{esc(x)}</span>" for x in re.findall(r"[^。、）」』]+[。、）」』]*", t))


def note_emoji(n, rel):
    code = n["emoji"] if os.path.exists(os.path.join(ROOT, "assets", "emoji", n["emoji"] + ".png")) else "1f4d3"
    return f'<img src="{rel}assets/emoji/{code}.png" alt="" width="64" height="64">'


def note_image(n, og_notes):
    """記事の共有画像のURL。画像の中身から版の印を付け、作り直したときに SNS やブラウザが古い画像を出し続けないようにする"""
    if n["slug"] not in og_notes:
        return f"assets/ogp.png?v={ver('ogp.png')}"
    path = os.path.join(OUT, "og", f"note-{n['slug']}.png")
    with open(path, "rb") as f:
        v = hashlib.sha1(f.read()).hexdigest()[:8]
    return f"og/note-{n['slug']}.png?v={v}"


def note_picture(n, og_notes, rel):
    """一覧のカードの画像。小さい AVIF・WebP があれば <picture> で先に出し、PNG は対応していないブラウザ向けに残す（2026-11-15 の見本で採用）"""
    img = f'<img class="note-card-img" src="{rel}{note_image(n, og_notes)}" alt="" loading="lazy" width="1200" height="630">'
    if n["slug"] not in og_notes:
        return img
    sources = "".join(f'<source type="image/{ext}" srcset="{rel}og/note-{esc(n["slug"])}-720.{ext}">' for ext in ("avif", "webp")
                      if os.path.exists(os.path.join(OUT, "og", f"note-{n['slug']}-720.{ext}")))
    return f'<picture class="note-card-pic">{sources}{img}</picture>' if sources else img


def note_list(notes, og_notes, rel, by_id=None, list_id=""):
    """記事カードの並び。by_id を渡すと、一覧の絞り込み（assets/notes.js）のために、種別を data-cat に、
    紹介する事例の企業名・コミュニティ名を data-search に入れる（カードには出さず、検索だけに使う）。"""
    def li(n):
        meta = f"紹介する事例 {len(n['ids'])}件・{fmt_day(n['published'])}"
        data = ""
        if by_id is not None:
            names = " ".join(f"{c['企業名']} {c['_title']}" for c in note_cases(n, by_id))
            data = f' data-cat="{esc(n["kind"])}" data-search="{esc(names)}"'
        return (f'<li{data}><a href="{rel}notes/{esc(n["slug"])}/">{note_picture(n, og_notes, rel)}'
                f'<span class="note-card-body"><strong>{esc(n["title"])}</strong><span>{esc(n["description"])}</span><small>{meta}</small></span></a></li>')
    ident = f' id="{list_id}"' if list_id else ""
    return f'<ul class="note-grid"{ident}>' + "".join(li(n) for n in notes) + "</ul>"


def note_ai_anchor(n, cs):
    """図鑑ノートからコミュニティAIを開くときの印。コミュニティAIは紹介している事例のカードを出し、
    「図鑑ノートを読んだ」という相談から始める（2026-11-06 にコミュニティAI側も対応）。"""
    # claude.ai は「=」「&」を含む印をアーティファクトに渡さないので、英数字とハイフンだけの形にする（例：note-alumni-community-S75-S87）
    return "-".join(["note", n["slug"]] + [c["ID"] for c in cs])


def build_note(cfg, n, notes, by_id, og_notes):
    rel = "../../"
    cs = note_cases(n, by_id)
    rows = "".join(
        f'<tr><th scope="row"><a href="{rel}cases/{esc(c["ID"])}/"><span class="num">{i + 1:02d}</span>{esc(c["企業名"])}</a></th>'
        f'<td>{esc(c.get("段階") or "—")}</td><td>{esc(c.get("場") or "—")}</td><td>{esc(c.get("規模") or c.get("規模の区分") or "—")}</td>'
        f'<td>{esc(c.get("工夫のポイント") or "—")}</td></tr>' for i, c in enumerate(cs))
    table = (f'<h2 class="note-table-head"><img src="{rel}assets/emoji/1f4c4.png" alt="" width="24" height="24">この記事で紹介する{len(cs)}件を並べると</h2>'
             f'<div class="note-table-wrap"><table class="note-table"><thead><tr><th scope="col">事例</th><th scope="col">段階</th><th scope="col">場</th>'
             f'<th scope="col">規模</th><th scope="col">工夫のポイント</th></tr></thead><tbody>{rows}</tbody></table></div>') if cs else ""
    others = [o for o in notes if o is not n][:4]
    more = f'<section class="note-more"><h2>ほかの{NOTES_LABEL}</h2>{note_list(others, og_notes, rel)}</section>' if others else ""
    date = f"{fmt_day(n['published'])}公開" + (f"・{fmt_day(n['updated'])}更新" if n["updated"] else "")
    operator = esc(cfg.get("operator_url", ""))
    body = f"""
<article class="wrap note-page">
  <nav class="crumbs" aria-label="パンくずリスト"><ol><li><a href="{rel}">事例一覧</a></li><li><a href="../">{NOTES_LABEL}</a></li><li aria-current="page">{esc(n['title'])}</li></ol></nav>
  <header class="note-hero">
    <span class="note-hero-emoji" aria-hidden="true">{note_emoji(n, rel)}</span>
    <p class="note-pill">{NOTES_LABEL}{"｜" + esc(n["kind"]) if n["kind"] else ""}</p>
    <h1>{note_title_html(n['title'])}</h1>
    <p class="note-by">文：<a href="{operator}">黒田悠介</a>（コミュニティ研究家）<span>{date}</span></p>
  </header>
  {table}
  <div class="note-body">
{note_html(cfg, n, by_id, rel)}
  </div>
  {ai_line(rel, "自社で始めるなら？この記事の事例をもとに、コミュニティAIに相談する", "note/" + n["slug"], note_ai_anchor(n, cs))}
  {note_related_html(n, by_id, rel)}
  <p class="note-end">紹介した取り組みは、出典が公開された時点のものです。くわしくは各事例のページの出典をご覧ください。</p>
  {more}
</article>
"""
    base = cfg["base_url"].rstrip("/") + "/"
    url = f"{base}notes/{n['slug']}/"
    ld = {"@context": "https://schema.org", "@type": "Article", "headline": n["title"], "description": n["description"],
          "inLanguage": "ja", "url": url, "image": base + note_image(n, og_notes),
          "datePublished": n["published"].isoformat(), "dateModified": (n["updated"] or n["published"]).isoformat(),
          "author": {"@type": "Person", "name": cfg.get("operator", "黒田悠介"), "jobTitle": "コミュニティ研究家", "url": cfg.get("operator_url", "")},
          "publisher": {"@type": "Organization", "name": cfg["name"], "url": base}}
    crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "事例一覧", "item": base},
        {"@type": "ListItem", "position": 2, "name": NOTES_LABEL, "item": base + "notes/"},
        {"@type": "ListItem", "position": 3, "name": n["title"], "item": url}]}
    return page(cfg, title=n["title"], description=n["description"], path=f"notes/{n['slug']}/", body=body, depth=2,
                og_image=note_image(n, og_notes), og_type="article", jsonld=[ld, crumbs])


NOTES_PAGE_SIZE = 24  # 一覧で最初に見せる本数と、「もっと見る」で足す本数（観測所の観測ノートと同じ。2026-12-14）
KIND_ORDER = ["社内", "ファン・顧客", "多企業"]


def build_notes_index(cfg, notes, og_notes, by_id):
    """図鑑ノートの一覧（2026-12-14。観測所の観測ノートの一覧と同じ形：黒田さんが見本 https://claude.ai/artifact/7esjVzRzZPuJwuBrnEbYqH で決めた）。
    記事はすべて画像付きのカードで新しい順に書き出し、検索欄と種別のボタンで、その場で絞り込む（assets/notes.js）。
    検索は題名・説明に加えて、紹介する事例の企業名・コミュニティ名でも当たる。
    JavaScript が使えないときは、検索欄とボタンを出さず、全部のカードをそのまま見せる。"""
    rel = "../"
    counts = {}
    for n in notes:
        if n["kind"]:
            counts[n["kind"]] = counts.get(n["kind"], 0) + 1
    kinds = sorted(counts, key=lambda k: (KIND_ORDER.index(k) if k in KIND_ORDER else len(KIND_ORDER), k))
    chip = lambda value, label, num, on: (f'<button type="button" class="note-chip" data-cat="{esc(value)}" aria-pressed="{"true" if on else "false"}">'
                                         f'{esc(label)}<i>{num}</i></button>')
    chips = chip("", "すべて", len(notes), True) + "".join(chip(k, k, counts[k], False) for k in kinds)
    body = f"""
<article class="wrap note-page">
  <nav class="crumbs" aria-label="パンくずリスト"><ol><li><a href="{rel}">事例一覧</a></li><li aria-current="page">{NOTES_LABEL}</li></ol></nav>
  <header class="note-hero note-hero-index">
    <span class="note-hero-emoji" aria-hidden="true"><img src="{rel}assets/emoji/1f4d3.png" alt="" width="64" height="64"></span>
    <h1>{NOTES_LABEL}</h1>
    <p class="note-lead"><span>テーマごとに公開事例を読み比べて、</span><span>コミュニティ研究家の黒田悠介が</span><span>まとめた記事です。</span></p>
    <p class="note-count"><b>{len(notes)}</b>本の記事</p>
  </header>
  <form id="nfilters" class="note-filter" action="./" method="get" role="search" data-page="{NOTES_PAGE_SIZE}" data-param="kind" data-noun="記事" hidden>
    <div class="note-filter-q">
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="M20 20l-4-4"></path></svg>
      <input id="nq" type="search" name="q" aria-label="記事をことばで探す" placeholder="例：アルムナイ、Slack、立ち上げ" autocomplete="off">
    </div>
    <div class="note-chips" role="group" aria-label="種別で絞る">{chips}</div>
  </form>
  <section class="note-results">
    <div class="note-results-head">
      <h2><span id="note-results-title">すべての記事</span> <span id="note-results-count" class="note-results-count" aria-live="polite">{len(notes)}本</span></h2>
      <button type="button" id="note-reset" class="note-reset" hidden>条件をはずす</button>
    </div>
    <div id="note-empty" class="empty" hidden>
      <p><strong>この条件に合う記事は、まだありません。</strong></p>
      <p>ことばを短くするか、種別の絞り込みをはずしてみてください。</p>
      <button type="button" id="note-empty-reset" class="button">すべての記事を見る</button>
    </div>
    {note_list(notes, og_notes, rel, by_id, "note-list")}
    <div class="more">
      <button type="button" id="note-more" class="more-button" hidden>もっと見る</button>
      <p id="note-shown" class="note-shown" hidden></p>
    </div>
  </section>
</article>
<script src="{rel}assets/notes.js?v={ver('notes.js')}" defer></script>
"""
    return page(cfg, title=NOTES_LABEL, description="テーマごとに企業コミュニティの公開事例を読み比べて、コミュニティ研究家の黒田悠介がまとめた記事です。",
                path="notes/", body=body, depth=1)


def copy_og_notes(notes):
    """tools/make_og.py が作った図鑑ノートの画像（og-items/note-<スラッグ>.png）を /og/ に置く。"""
    found = set()
    for n in notes:
        f = os.path.join(ROOT, "og-items", f"note-{n['slug']}.png")
        if os.path.exists(f):
            os.makedirs(os.path.join(OUT, "og"), exist_ok=True)
            shutil.copy(f, os.path.join(OUT, "og", f"note-{n['slug']}.png"))
            found.add(n["slug"])
            # 一覧のカード用の小さい版（AVIF・WebP。make_og.py の save_small）もあれば置く
            for ext in ("avif", "webp"):
                small = os.path.join(ROOT, "og-items", f"note-{n['slug']}-720.{ext}")
                if os.path.exists(small):
                    shutil.copy(small, os.path.join(OUT, "og", f"note-{n['slug']}-720.{ext}"))
    return found
