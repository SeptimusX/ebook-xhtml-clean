#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
epub_clean_dedao_html.py — 得到（中华书局）早期导出：normaltext/yinwen + 跨文件 popup 注 + 行内字图（profile AB）

适用特征（源文件，Text/ 下）:
  <html xmlns="…">（部分无 xmlns:epub）、<link href="../../stylesheet.css"/> + "../../page_styles2.css"
  <body class="calibre3">（封面 body.calibre17）
  h1.calibre5（自序）/ h1.calibre4（前言）/ h1.bqbt（版权信息）
  h1.only（卷扉）：<span class="xiao">卷一</span><br class="calibre6"/>齊周舊事
  h2.calibre7|9|11|13 id="bNNN"（篇目）
  p.normaltext / normaltext1 / normaltext2（正文，仅上边距不同）
  p.yinwen / p.yinwen1（仿宋引文，连续段）
  p.right / p.right1（篇末「（1997年）」写作年份）
  p.information（版权页各行）、p.yingwen（COPYRIGHT）
  span.border（带框强调，去壳留字）
  img.inline / img.hnt（行内字图，≈1em 高）
  脚注：正文 <a id="wN"></a><a epub:type="noteref" … id="dedao-popup-ref-K"
        href="dedao-popup-notes.xhtml#dedao-popup-note-K"><img class="epub-footnote"
        src="../Images/dedao_annotation.png"/></a>
        注文集中在 dedao-popup-notes.xhtml：<aside epub:type="footnote" id="dedao-popup-note-K"><p>注文</p></aside>

映射:
  css -> 同目录 styles.css；html 补 xmlns:epub
  h1.calibre5/calibre4/bqbt/only -> h1（保留 id）；h2.calibre7|9|11|13 -> h2（保留 id）
  卷扉 h1：span.xiao -> span.subtitle，<br class="calibre6"/> -> <br/>
  normaltext* -> bodytext；right/right1 -> right；information -> bodytext-noindent；yingwen -> center
  yinwen/yinwen1 连续段 -> 一个裸 blockquote（块内 p.bodytext）
  span.border -> 去壳；<a id="wN"></a> 空锚 -> 删除
  行内字图 img.inline / img.hnt -> <img class="image-inline" src=… alt=""/>
  注：ref -> <sup><a epub:type="noteref" href="#foot-N" id="back-N">[N]</a></sup>（每文件 1..N）
      注文取 dedao-popup-notes.xhtml 对应 aside，</body> 前补 <hr/> + <p class="fnote" id="foot-N">…
  封面 coverpage：body.calibre17 -> body.cover，div/img 解包为单个 <img>
  收尾 -> postprocess()

子命令: analyze <dir> [-o REPORT] / process <dir> [--dry-run] / verify <dir>
"""
import argparse
import datetime
import glob
import html
import json
import os
import re
import shutil
import sys
import xml.etree.ElementTree as ET

from epub_clean_common import postprocess, ensure_styles, count_fnote_tight

CONFIG = {
    "css_href": "styles.css",
    "notes_file": "dedao-popup-notes.xhtml",
    "skip_files": ("dedao-popup-notes.xhtml",),
}


def list_files(d):
    out = []
    for pat in ("*.xhtml", "*.html"):
        out += [f for f in glob.glob(os.path.join(d, pat)) if not f.endswith(".bak")]

    def key(p):
        b = os.path.basename(p)
        m = re.search(r"chapter(\d+)", b)
        if m:
            return (0, int(m.group(1)))
        m = re.search(r"front(\d+)", b)
        if m:
            return (1, int(m.group(1)))
        return (2, b)
    return sorted(set(out), key=key)


def read(fp):
    with open(fp, encoding="utf-8", newline="") as f:
        return f.read().replace("\r\n", "\n").replace("\r", "\n")


def write(fp, c):
    with open(fp, "w", encoding="utf-8", newline="") as f:
        f.write(c)


# ---------- 步骤 ----------

def step_css(c, name, ctx):
    c, n = re.subn(r'[ \t]*<link[^>]*href="[^"]*(?:stylesheet|page_styles)[^"]*"[^>]*/>[ \t]*\n?', "", c)
    ctx["css"] = ctx.get("css", 0) + n
    if 'href="%s"' % CONFIG["css_href"] not in c:
        c = re.sub(r"([ \t]*)</head>",
                   r'\1<link href="%s" rel="stylesheet" type="text/css"/>\n\1</head>' % CONFIG["css_href"],
                   c, count=1)
    return c


def step_html(c, name, ctx):
    m = re.search(r"<html\b[^>]*>", c)
    if m and "xmlns:epub" not in m.group(0):
        c = c[:m.start()] + m.group(0)[:-1] + ' xmlns:epub="http://www.idpf.org/2007/ops">' + c[m.end():]
        ctx["html"] = ctx.get("html", 0) + 1
    c = re.sub(r"<body[^>]*>", "<body>", c)
    return c


def _clean_head(inner):
    inner = re.sub(r"\s+", " ", inner).strip()
    inner = re.sub(r"\s*<br\s*/?>\s*", "<br/>", inner)
    inner = re.sub(r">\s+", ">", inner)
    inner = re.sub(r"\s+<", "<", inner)
    return inner


def step_headings(c, name, ctx):
    def repl(m):
        attrs, inner = m.group(2), m.group(3)
        cls = re.search(r'class="([^"]*)"', attrs)
        keep = re.search(r'\bid="([^"]+)"', attrs)
        v = cls.group(1) if cls else ""
        if v in ("calibre5", "calibre4", "bqbt", "only"):
            level = "1"
        elif v in ("calibre7", "calibre9", "calibre10", "calibre11", "calibre13"):
            level = "2"
        else:
            return m.group(0)
        inner = re.sub(r'<span class="xiao">\s*(.*?)\s*</span>', r'<span class="subtitle">\1</span>', inner, flags=re.S)
        inner = _clean_head(inner)
        ctx["heads"] = ctx.get("heads", 0) + 1
        return "<h%s%s>%s</h%s>" % (level, ' id="%s"' % keep.group(1) if keep else "", inner, level)

    c = re.sub(r"<h([1-6])\b([^>]*)>(.*?)</h\1>", repl, c, flags=re.S)
    c = re.sub(r"<br\s+class=\"calibre6\"\s*/>", "<br/>", c)
    return c


QUOTE = re.compile(r'<p class="(?:yinwen1?|normaltext-?yinwen)">(.*?)</p>', re.S)


def step_quotes(c, name, ctx):
    ms = list(re.finditer(r'<p class="yinwen1?">(.*?)</p>', c, re.S))
    if not ms:
        return c
    groups, cur = [], [ms[0]]
    for prev, m in zip(ms, ms[1:]):
        if c[prev.end():m.start()].strip() == "":
            cur.append(m)
        else:
            groups.append(cur)
            cur = [m]
    groups.append(cur)
    for g in reversed(groups):
        parts = ['<p class="bodytext">%s</p>' % _clean_head(m.group(1)) for m in g]
        block = "<blockquote>\n%s\n</blockquote>" % "\n".join(parts)
        c = c[:g[0].start()] + block + c[g[-1].end():]
        ctx["quotes"] = ctx.get("quotes", 0) + 1
    return c


def step_body(c, name, ctx):
    def para(m, newcls):
        attrs = m.group(1)
        keep = re.search(r'\bid="([^"]+)"', attrs)
        return '<p class="%s"%s>%s</p>' % (newcls, ' id="%s"' % keep.group(1) if keep else "",
                                           _clean_head(m.group(2)))

    c = re.sub(r'<p class="normaltext\d?"([^>]*)>(.*?)</p>', lambda m: para(m, "bodytext"), c, flags=re.S)
    c = re.sub(r'<p class="right1?"([^>]*)>(.*?)</p>', lambda m: para(m, "right"), c, flags=re.S)
    c = re.sub(r'<p class="information"([^>]*)>(.*?)</p>', lambda m: para(m, "bodytext-noindent"), c, flags=re.S)
    c = re.sub(r'<p class="yingwen"([^>]*)>(.*?)</p>', lambda m: para(m, "center"), c, flags=re.S)
    c = re.sub(r'<i class="calibre12">(.*?)</i>', r"<i>\1</i>", c, flags=re.S)
    c = re.sub(r'<b class="calibre13">(.*?)</b>', r"<b>\1</b>", c, flags=re.S)
    c = re.sub(r'<span class="border">(.*?)</span>', r"\1", c, flags=re.S)
    c = re.sub(r'<a id="w\d+"></a>', "", c)
    # 行内字图：有 glyph_map.json 就换成实际字符，否则保留图片
    gmap = ctx.get("glyph_map") or {}

    def inline(m):
        src = re.search(r'src="([^"]*)"', m.group(1))
        name = os.path.basename(src.group(1)) if src else ""
        if name in gmap:
            if not gmap[name]:
                ctx["glyph_del"] = ctx.get("glyph_del", 0) + 1
                return ""
            ctx["glyph_chars"] = ctx.get("glyph_chars", 0) + 1
            return gmap[name]
        ctx["glyphs"] = ctx.get("glyphs", 0) + 1
        return '<img class="image-inline" src="%s" alt=""/>' % (src.group(1) if src else "")
    c = re.sub(r'<img\b([^>]*class="(?:inline|hnt)"[^>]*)/>', inline, c)

    # 已清洗过的书（图片已改成 image-inline）：按映射再替换一次
    def inline2(m):
        src = re.search(r'src="([^"]*)"', m.group(0))
        name = os.path.basename(src.group(1)) if src else ""
        if name in gmap:
            ctx["glyph_chars"] = ctx.get("glyph_chars", 0) + 1
            return gmap[name]
        return m.group(0)
    c = re.sub(r'<img class="image-inline" src="[^"]*" alt=""/>', inline2, c)
    return c


def step_cover(c, name, ctx):
    if "Cover.jpg" not in c:
        return c
    m = re.search(r'<img\b[^>]*src="([^"]*Cover\.jpg)"[^>]*/>', c)
    if not m:
        return c
    body = '<body class="cover">\n<p class="center"><img src="%s" alt=""/></p>\n</body>' % m.group(1)
    c = re.sub(r"<body[^>]*>.*</body>", body, c, flags=re.S)
    ctx["cover"] = 1
    return c


def step_notes(c, name, ctx):
    notes = ctx.get("note_map") or {}
    if not notes:
        return c
    used = []

    def repl(m):
        href = re.search(r'href="[^"]*#([^"]+)"', m.group(0))
        nid = href.group(1) if href else ""
        if nid not in notes:
            return ""
        used.append(notes[nid])
        k = len(used)
        return '<sup><a epub:type="noteref" href="#foot-%d" id="back-%d">[%d]</a></sup>' % (k, k, k)

    c = re.sub(r'<a\b[^>]*epub:type="noteref"[^>]*>\s*<img[^>]*epub-footnote[^>]*/>\s*</a>', repl, c)
    ctx["notes"] = ctx.get("notes", 0) + len(used)
    if used:
        lines = ['<p class="fnote" id="foot-%d"><a href="#back-%d">[%d]</a> %s</p>' % (i + 1, i + 1, i + 1, t)
                 for i, t in enumerate(used)]
        c = c.replace("</body>", "<hr/>\n" + "\n".join(lines) + "\n</body>")
    return c


def step_tidy(c, name, ctx):
    def para(m):
        return "<p%s>%s</p>" % (m.group(1), _squeeze_html(m.group(2)))
    c = re.sub(r"<p\b([^>]*)>(.*?)</p>", para, c, flags=re.S)
    c = re.sub(r"\n(?:[ \t]*\n){2,}", "\n\n", c)
    c = re.sub(r"[ \t]+\n", "\n", c)
    c = re.sub(r"<body>\s*\n+", "<body>\n", c)
    c = re.sub(r"\n+[ \t]*</body>", "\n</body>", c)
    return c


CJK = "\u3000-\u303f\u4e00-\u9fff\uff00-\uffef"


def _squeeze_text(s):
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"(?<=[%s])\s+(?=[%s])" % (CJK, CJK), "", s)
    return s


def _squeeze_html(h):
    parts = re.split(r"(<[^>]+>)", h)
    for i in range(0, len(parts), 2):
        parts[i] = _squeeze_text(parts[i])
    s = "".join(parts)
    s = re.sub(r"(?<=[%s])\s+(?=<)" % CJK, "", s)
    s = re.sub(r"(?<=>)\s+(?=[%s])" % CJK, "", s)
    s = re.sub(r"^ +| +$", "", s)
    return s


STEPS = [("css", step_css), ("html", step_html), ("cover", step_cover),
         ("headings", step_headings), ("quotes", step_quotes), ("body", step_body),
         ("tidy", step_tidy), ("notes", step_notes)]

RESIDUAL = [
    (r'class="(?:normaltext\d?|yinwen1?|right1|information|yingwen|border|only|bqbt|xiao|inline|hnt|epub-footnote)"',
     "残留源 class"),
    (r'class="calibre\d+"', "残留 calibre class"),
    (r'href="[^"]*page_styles|stylesheet\.css', "残留旧 css 链接"),
    (r'<a id="w\d+"></a>', "残留空锚"),
    (r"style=\"", "残留内联 style"),
]


def load_notes(dirpath):
    p = os.path.join(dirpath, CONFIG["notes_file"])
    if not os.path.exists(p):
        return {}
    c = read(p)
    out = {}
    for m in re.finditer(r'<aside\b[^>]*id="([^"]+)"[^>]*>(.*?)</aside>', c, re.S):
        t = re.sub(r"<[^>]+>", "", m.group(2))
        t = re.sub(r"\s+", " ", html.unescape(t)).strip()
        t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        out[m.group(1)] = t
    return out


def verify_content(c, name):
    probs, info = [], []
    try:
        ET.fromstring(c.encode("utf-8"))
    except Exception as e:
        return ["XML 解析失败: %s" % e], []
    for pat, msg in RESIDUAL:
        if re.search(pat, c):
            probs.append(msg)
    if ('href="%s"' % CONFIG["css_href"]) not in c:
        probs.append("缺少 %s 链接" % CONFIG["css_href"])
    ids = re.findall(r'\bid="([^"]+)"', c)
    dups = sorted(set(i for i in ids if ids.count(i) > 1))
    if dups:
        probs.append("重复 id: %s" % dups[:3])
    for h in re.findall(r'href="#([^"]+)"', c):
        if h not in ids:
            probs.append("悬空链接 #%s" % h)
    nref = len(re.findall(r'epub:type="noteref"', c))
    nfn = len(re.findall(r'<p class="fnote"', c))
    if nref != nfn:
        probs.append("noteref(%d) != fnote(%d)" % (nref, nfn))
    if count_fnote_tight(c):
        probs.append("fnote 序号后缺空格")
    info.append("bodytext=%d fnote=%d h1=%d h2=%d bq=%d" % (
        c.count('class="bodytext"'), nfn, len(re.findall(r"<h1", c)),
        len(re.findall(r"<h2", c)), len(re.findall(r"<blockquote", c))))
    return probs, info


def analyze(d, out=None):
    L = ["# analyze(dedao html): %s" % d, ""]
    for fp in list_files(d):
        c = read(fp)
        name = os.path.basename(fp)
        L.append("%-46s 注=%-2d 段=%-4d 引文=%-3d 字图=%-2d h1=%-2d h2=%-2d" % (
            name, len(re.findall(r"dedao-popup-ref", c)), c.count('class="normaltext'),
            len(re.findall(r'class="yinwen', c)), len(re.findall(r'class="(?:inline|hnt)"', c)),
            len(re.findall(r"<h1\b", c)), len(re.findall(r"<h2\b", c))))
    rep = "\n".join(L) + "\n"
    if out:
        open(out, "w", encoding="utf-8", newline="").write(rep)
        print("report -> %s" % out)
    else:
        sys.stdout.write(rep)


def process(d, dry=False):
    files = list_files(d)
    if not files:
        print("!! 未找到 xhtml/html")
        sys.exit(1)
    ensure_styles(d)
    note_map = load_notes(d)
    print("注文条目:", len(note_map))
    gm = os.path.join(d, "glyph_map.json")
    glyph_map = json.load(open(gm, encoding="utf-8")) if os.path.exists(gm) else {}
    print("字图映射:", len(glyph_map))
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    base = os.path.join(os.environ.get("TEMP", "."), "opencode", "epub-clean",
                        "%s-%s" % (os.path.basename(os.path.normpath(d)), stamp))
    outdir = os.path.join(base, "out") if dry else base
    os.makedirs(outdir, exist_ok=True)
    print("备份/输出目录: %s" % outdir)
    ok = True
    tot = {"notes": 0, "glyphs": 0, "glyph_chars": 0, "quotes": 0}
    for fp in files:
        name = os.path.basename(fp)
        if name in CONFIG["skip_files"]:
            continue
        c = read(fp)
        if not dry:
            shutil.copy2(fp, os.path.join(base, name))
        ctx = {"note_map": note_map, "glyph_map": glyph_map}
        try:
            for sname, fn in STEPS:
                c = fn(c, name, ctx)
            c = postprocess(c)
        except Exception as e:
            ok = False
            print("%-46s FAIL: %s" % (name, e))
            continue
        probs, _ = verify_content(c, name)
        if probs:
            ok = False
            print("%-46s FAIL: %s" % (name, "; ".join(probs)))
            continue
        write(os.path.join(outdir, name) if dry else fp, c)
        for k in tot:
            tot[k] += ctx.get(k, 0)
        print("%-46s 注=%-2d 字图=%-2d 引文=%-2d 头=%d 解包=%d" % (
            name, ctx.get("notes", 0), ctx.get("glyphs", 0), ctx.get("quotes", 0),
            ctx.get("heads", 0), ctx.get("html", 0)))
    print("合计:", tot)
    print("RESULT:", "OK" if ok else "FAIL（有文件未通过校验，未写回）")
    sys.exit(0 if ok else 1)


def verify_dir(d):
    ok = True
    for fp in list_files(d):
        name = os.path.basename(fp)
        if name in CONFIG["skip_files"]:
            continue
        probs, info = verify_content(read(fp), name)
        if probs:
            ok = False
            print("%-46s FAIL: %s" % (name, "; ".join(probs)))
        else:
            print("%-46s OK %s" % (name, " ".join(info)))
    print("RESULT:", "PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


def main():
    ap = argparse.ArgumentParser(description="得到早期导出（normaltext/yinwen + popup 注）")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for nm in ("analyze", "process", "verify"):
        sp = sub.add_parser(nm)
        sp.add_argument("dir")
        if nm == "analyze":
            sp.add_argument("-o", "--out")
        if nm == "process":
            sp.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    d = os.path.abspath(a.dir)
    if not os.path.isdir(d):
        print("!! 目录不存在: %s" % d)
        sys.exit(1)
    if a.cmd == "analyze":
        analyze(d, getattr(a, "out", None))
    elif a.cmd == "process":
        process(d, dry=a.dry_run)
    else:
        verify_dir(d)


if __name__ == "__main__":
    main()
