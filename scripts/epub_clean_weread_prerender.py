#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
epub_clean_weread_prerender.py — 微信读书预渲染导出（prerendercontent + p.content/secondtitle）（profile AD）

识别特征:
  <html xmlns="…">（无 xmlns:epub）；<link href="stylesheet.css"/> + "page_styles.css"
  <body class="calibre">
    <div class="prerendercontent" data-chapter-title="…" data-chapter-level="N" id="calibre_pb_N">
      <div data-wr-bd="1" class="calibre1">
        <h2 class="secondtitle" id="id_1">第一章…</h2>
        <h3 class="thirdtitle sigil_not_in_toc">小节</h3>
        <p class="content">正文</p>
        <p class="quotation">引文（连续多段）</p>
        <p class="right-info">落款 / 日期</p>
        <p class="letters">陛下，我的兄弟，</p>      ← 信件称呼
        <p class="text-letters">信件正文</p>
        <div class="qrbodypic"><img …/><p class="imgdescript">图注</p></div>
        <a href="#ft36" id="fn36"><sup>[36]</sup></a>   ← 正文注号
        …
      </div>
    </div>
    <hr/><p class="note"><a href="#fn1" id="ft1">[1]</a> 注文</p>…
  另有 <h1 class="frontcover" id="calibre_pb_1"><img …/></h1>（卷封面），titlepage.xhtml（calibre SVG 封面）

映射:
  css -> styles.css；html 补 xmlns:epub
  解包 div.prerendercontent / div.calibre1[data-wr-bd]
  h2.secondtitle -> h2（保留 id）；h3.thirdtitle -> h3（去 sigil_not_in_toc）
  h1.frontcover(>img) -> <div class="chatu" id="…"><p class="image"><img/></p></div>
  p.content -> p.bodytext；p.quotation 连续段 -> blockquote(p.bodytext)
  p.right-info -> p.right；p.letters -> p.left；p.text-letters -> p.bodytext
  div.qrbodypic -> div.chatu（p.image + p.caption；img 去 data-*/class）
  注号 <a href="#ftN" id="fnN"><sup>[N]</sup></a> -> <sup><a epub:type="noteref" href="#ftN" id="fnN">[N]</a></sup>
  <p class="note"> -> <p class="fnote">（保持章末 <hr/> 与原有 fn/ft id）
  titlepage.xhtml -> <body class="cover"> + <img src="cover1.jpeg"/>
  收尾 -> postprocess()

子命令: analyze / process / verify
"""
import argparse
import datetime
import glob
import os
import re
import shutil
import sys
import xml.etree.ElementTree as ET

from epub_clean_common import postprocess, ensure_styles, count_fnote_tight

CONFIG = {"css_href": "styles.css"}


def list_files(d):
    out = []
    for pat in ("*.xhtml", "*.html"):
        out += [f for f in glob.glob(os.path.join(d, pat)) if not f.endswith(".bak")]

    def key(p):
        b = os.path.basename(p)
        m = re.search(r"(\d+)", b)
        return (0, int(m.group(1))) if m else (1, b)
    return sorted(set(out), key=key)


def read(fp):
    with open(fp, encoding="utf-8", newline="") as f:
        return f.read().replace("\r\n", "\n").replace("\r", "\n")


def write(fp, c):
    with open(fp, "w", encoding="utf-8", newline="") as f:
        f.write(c)


def _unwrap_div(c, pattern, ctx):
    while True:
        m = re.search(pattern, c)
        if not m:
            break
        depth, i = 0, m.end()
        while i < len(c):
            if c.startswith("<div", i):
                depth += 1
                i += 4
            elif c.startswith("</div>", i):
                if depth == 0:
                    break
                depth -= 1
                i += 6
            else:
                i += 1
        if i >= len(c):
            break
        c = c[:m.start()] + c[m.end():i] + c[i + 6:]
        ctx["unwrap"] = ctx.get("unwrap", 0) + 1
    return c


def step_css(c, name, ctx):
    c, n = re.subn(r'[ \t]*<link[^>]*href="(?:stylesheet|page_styles)[^"]*"[^>]*/>[ \t]*\n?', "", c)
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
    c = re.sub(r"<body[^>]*>", "<body>", c)
    return c


def _img_attrs(tag):
    src = re.search(r'(?<![\w-])src="([^"]*)"', tag)
    alt = re.search(r'(?<![\w-])alt="([^"]*)"', tag)
    return (src.group(1) if src else ""), (alt.group(1) if alt else "")


def step_cover(c, name, ctx):
    # calibre 封面 titlepage.xhtml：SVG + cover1.jpeg
    if "calibre:cover" in c or ("<svg" in c and "cover1" in c):
        c = re.sub(r"[ \t]*<style\b.*?</style>[ \t]*\n?", "", c, flags=re.S)
        body = '<body class="cover">\n<p class="center"><img src="cover1.jpeg" alt=""/></p>\n</body>'
        c = re.sub(r"<body[^>]*>.*</body>", body, c, flags=re.S)
        ctx["cover"] = 1
        return c
    # 卷封面 h1.frontcover > img
    def fc(m):
        src, alt = _img_attrs(m.group(0))
        hid = re.search(r'\bid="([^"]+)"', m.group(1))
        ctx["volcover"] = ctx.get("volcover", 0) + 1
        return '<div class="chatu"%s>\n<p class="image"><img src="%s" alt="%s"/></p>\n</div>' % (
            ' id="%s"' % hid.group(1) if hid else "", src, alt)
    c = re.sub(r'<h1\b([^>]*class="[^"]*frontcover[^"]*"[^>]*)>.*?</h1>', fc, c, flags=re.S)
    return c


def step_figures(c, name, ctx):
    # 紧跟在图块 div 之后的 imgdescript（表注）并回图块内
    c = re.sub(r'(<div class="qrbodypic">.*?)</div>\s*((?:<p class="imgdescript">.*?</p>\s*)+)',
               lambda m: m.group(1) + "\n" + m.group(2).strip() + "\n</div>", c, flags=re.S)

    def rep(m):
        inner = m.group(1)
        imgs = re.findall(r"<img\b[^>]*/>", inner)
        caps = [re.sub(r"\s+", " ", x).strip() for x in re.findall(r'<p class="imgdescript">(.*?)</p>', inner, re.S)]
        parts = []
        for t in imgs:
            src, alt = _img_attrs(t)
            parts.append('<p class="image"><img src="%s" alt="%s"/></p>' % (src, alt))
        if caps:
            parts.append('<p class="caption">%s</p>' % "<br/>".join(c for c in caps if c))
        ctx["chatu"] = ctx.get("chatu", 0) + 1
        return '<div class="chatu">\n%s\n</div>' % "\n".join(parts)
    c = re.sub(r'<div class="qrbodypic">(.*?)</div>', rep, c, flags=re.S)
    return c


def step_headings(c, name, ctx):
    def h2(m):
        hid = re.search(r'\bid="([^"]+)"', m.group(1))
        ctx["h2"] = ctx.get("h2", 0) + 1
        return "<h2%s>%s</h2>" % (' id="%s"' % hid.group(1) if hid else "", m.group(2).strip())
    c = re.sub(r'<h2\b([^>]*class="[^"]*secondtitle[^"]*"[^>]*)>(.*?)</h2>', h2, c, flags=re.S)

    def h3(m):
        ctx["h3"] = ctx.get("h3", 0) + 1
        return "<h3>%s</h3>" % m.group(1).strip()
    c = re.sub(r'<h3\b[^>]*class="[^"]*thirdtitle[^"]*"[^>]*>(.*?)</h3>', h3, c, flags=re.S)
    return c


def step_notes(c, name, ctx):
    # 注号：<a href="#ftN" id="fnN"><sup>[N]</sup></a> -> <sup><a epub:type="noteref" href="#ftN" id="fnN">[N]</a></sup>
    def ref(m):
        ctx["refs"] = ctx.get("refs", 0) + 1
        return '<sup><a epub:type="noteref" href="#%s" id="%s">%s</a></sup>' % (
            m.group(1), m.group(2), m.group(3))
    c = re.sub(r'<a\b[^>]*href="#(ft\d+)"[^>]*id="(fn\d+)"[^>]*>\s*<sup>(.*?)</sup>\s*</a>', ref, c, flags=re.S)
    # 注文段：p.note -> p.fnote
    c, n = re.subn(r'<p class="note">', '<p class="fnote">', c)
    ctx["fn"] = ctx.get("fn", 0) + n
    return c


def step_body(c, name, ctx):
    def para(m, cls):
        return '<p class="%s">%s</p>' % (cls, m.group(1).strip())
    c = re.sub(r'<p class="content">(.*?)</p>', lambda m: para(m, "bodytext"), c, flags=re.S)
    c = re.sub(r'<p class="right-info">(.*?)</p>', lambda m: para(m, "right"), c, flags=re.S)
    c = re.sub(r'<p class="letters">(.*?)</p>', lambda m: para(m, "left"), c, flags=re.S)
    c = re.sub(r'<p class="text-letters">(.*?)</p>', lambda m: para(m, "bodytext"), c, flags=re.S)

    # quotation 连续段 -> 一个 blockquote
    pat = re.compile(r'<p class="quotation">(.*?)</p>', re.S)
    ms = list(pat.finditer(c))
    if ms:
        groups, cur = [], [ms[0]]
        for prev, m in zip(ms, ms[1:]):
            if c[prev.end():m.start()].strip() == "":
                cur.append(m)
            else:
                groups.append(cur)
                cur = [m]
        groups.append(cur)
        for g in reversed(groups):
            parts = ['<p class="bodytext">%s</p>' % m.group(1).strip() for m in g]
            block = "<blockquote>\n%s\n</blockquote>" % "\n".join(parts)
            c = c[:g[0].start()] + block + c[g[-1].end():]
            ctx["quotes"] = ctx.get("quotes", 0) + 1
            ctx["quote_paras"] = ctx.get("quote_paras", 0) + len(g)
    return c


def step_shell(c, name, ctx):
    c = _unwrap_div(c, r'<div class="prerendercontent"[^>]*>', ctx)
    c = _unwrap_div(c, r'<div data-wr-bd="1"[^>]*class="calibre1"[^>]*>', ctx)
    c = _unwrap_div(c, r'<div[^>]*class="calibre1"[^>]*>', ctx)
    return c


def step_tidy(c, name, ctx):
    c = re.sub(r"(?m)^[ \t]+", "", c)
    c = re.sub(r"\n(?:[ \t]*\n){2,}", "\n\n", c)
    c = re.sub(r"[ \t]+\n", "\n", c)
    c = re.sub(r"<body>\s*\n+", "<body>\n", c)
    c = re.sub(r"\n+[ \t]*</body>", "\n</body>", c)
    # 压掉 <p> 内部换行
    c = re.sub(r"<p\b([^>]*)>\s*\n\s*", lambda m: "<p%s>" % m.group(1), c)
    c = re.sub(r"\s*\n\s*</p>", "</p>", c)
    return c


STEPS = [("css", step_css), ("html", step_html), ("cover", step_cover),
         ("figures", step_figures), ("headings", step_headings), ("notes", step_notes),
         ("body", step_body), ("shell", step_shell), ("tidy", step_tidy)]

RESIDUAL = [
    (r'class="(?:prerendercontent|calibre1|content|quotation|note|secondtitle|thirdtitle|sigil_not_in_toc|right-info|letters|text-letters|qrbodypic|imgdescript|frontcover|calibre2)"',
     "残留源 class"),
    (r'data-wr-bd=|data-chapter-|data-ratio=|data-src=|data-w-', "残留 data-* 属性"),
    (r'href="(?:stylesheet|page_styles)\.css"', "残留旧 css 链接"),
    (r"<style\b", "残留 <style>"),
    (r"<svg\b", "残留 svg"),
]


def verify_content(c, name):
    probs, info = [], []
    try:
        ET.fromstring(c.encode("utf-8"))
    except Exception as e:
        return ["XML 解析失败: %s" % e], []
    for pat, msg in RESIDUAL:
        if re.search(pat, c):
            probs.append(msg)
    if 'href="%s"' % CONFIG["css_href"] not in c:
        probs.append("缺少 styles.css")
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
    info.append("bodytext=%d fnote=%d h1=%d h2=%d h3=%d bq=%d chatu=%d" % (
        c.count('class="bodytext"'), nfn, len(re.findall(r"<h1", c)), len(re.findall(r"<h2", c)),
        len(re.findall(r"<h3", c)), len(re.findall(r"<blockquote", c)), c.count('<div class="chatu"')))
    return probs, info


def process(d, dry=False):
    files = list_files(d)
    if not files:
        print("!! 未找到 xhtml/html")
        sys.exit(1)
    ensure_styles(d)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    base = os.path.join(os.environ.get("TEMP", "."), "opencode", "epub-clean",
                        "%s-%s" % (os.path.basename(os.path.normpath(d)), stamp))
    outdir = os.path.join(base, "out") if dry else base
    os.makedirs(outdir, exist_ok=True)
    print("备份/输出目录: %s" % outdir)
    ok = True
    tot = {"refs": 0, "fn": 0, "chatu": 0, "quotes": 0}
    for fp in files:
        name = os.path.basename(fp)
        c = read(fp)
        if not dry:
            shutil.copy2(fp, os.path.join(base, name))
        ctx = {}
        try:
            for sname, fn in STEPS:
                c = fn(c, name, ctx)
            c = postprocess(c)
        except Exception as e:
            ok = False
            print("%-22s FAIL: %s" % (name, e))
            continue
        probs, _ = verify_content(c, name)
        if probs:
            ok = False
            print("%-22s FAIL: %s" % (name, "; ".join(probs[:3])))
            continue
        write(os.path.join(outdir, name) if dry else fp, c)
        for k in tot:
            tot[k] += ctx.get(k, 0)
        if ctx.get("refs") or ctx.get("chatu"):
            print("%-22s ref=%-3d fn=%-3d chatu=%-2d bq=%-2d h2=%d" % (
                name, ctx.get("refs", 0), ctx.get("fn", 0), ctx.get("chatu", 0),
                ctx.get("quotes", 0), ctx.get("h2", 0)))
    print("合计:", tot)
    print("RESULT:", "OK" if ok else "FAIL（有文件未通过校验，未写回）")
    sys.exit(0 if ok else 1)


def verify_dir(d):
    ok = True
    for fp in list_files(d):
        probs, info = verify_content(read(fp), os.path.basename(fp))
        if probs:
            ok = False
            print("%-22s FAIL: %s" % (os.path.basename(fp), "; ".join(probs[:4])))
    print("RESULT:", "PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


def analyze(d, out=None):
    L = ["# analyze(weread prerender): %s" % d, ""]
    for fp in list_files(d):
        c = read(fp)
        L.append("%-22s 注=%-4d 引文=%-3d 图=%-3d h2=%-2d h3=%-2d" % (
            os.path.basename(fp), len(re.findall(r'class="note"', c)),
            len(re.findall(r'class="quotation"', c)), len(re.findall(r"qrbodypic", c)),
            len(re.findall(r"<h2\b", c)), len(re.findall(r"<h3\b", c))))
    rep = "\n".join(L) + "\n"
    if out:
        open(out, "w", encoding="utf-8", newline="").write(rep)
        print("report -> %s" % out)
    else:
        sys.stdout.write(rep)


def main():
    ap = argparse.ArgumentParser(description="微信读书预渲染导出清洗")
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
