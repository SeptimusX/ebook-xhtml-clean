#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
epub_clean_pingfang.py — 微信读书/多看混合导出（header0/part + 内联 PingFang 样式 + duokan 注）（profile AC）

识别特征:
  <head> 只有 <title>，无 css 链接
  <body>
    <div id="SectionNNNN.xhtml"></div>          ← 空壳，删
    <div class="header0"><h1><span id="sigil_toc_id_N" style="…PingFang SC…"><b>第</b><b>一</b><b>章</b></span></h1></div>
    <div class="part"> <p><span style="font-size:16px;font-family:'PingFang SC';">正文</span></p> … </div>
  楷体署名：<span style="…font-family:'FZKai-Z03';display: block;text-align:right;">伶子</span>
  仿宋引文：<span style="…font-family:'FZFangSong-Z02';…">
  脚注：<aside epub:type="footnote" id="footnote-2-144"><ol class="duokan-footnote-content">
          <li class="duokan-footnote-item" id="footnote-2-144">注文</li></ol></aside>
        正文 <sup><a class="duokan-footnote" epub:type="noteref" href="#footnote-2-144">
             <img width="11" src="../Images/image_000.png" alt="注文" zy-footnote="注文"/></a></sup>

映射:
  css -> styles.css（无链接时补）
  删空 div#SectionNNNN.xhtml；解包 div.header0 / div.part
  h1：span + 逐字 <b> -> <h1 id="sigil_toc_id_N">第一章</h1>（id 保留）
  <p><span PingFang>…</span></p> -> p.bodytext
  <p><span FZKai + text-align:right>…</span></p> -> p.right
  <p><span FZFangSong>…</span></p> -> p.bodytext > span.kai
  <p><span 粗体小字>…</span></p> -> p.center（加 <b>）
  其余 span 去壳；版权页逐字 <b>COPYRIGHT</b> 合并成纯文本
  注：ref -> <sup><a epub:type="noteref" href="#foot-N" id="back-N">[N]</a></sup>；aside -> 章末 <hr/> + p.fnote
  版权页 p -> bodytext-noindent；封面 -> <body class="cover"><img/>
  收尾 -> postprocess()

子命令: analyze / process / verify
"""
import argparse
import datetime
import glob
import html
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


def _txt(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s)).strip()


def step_css(c, name, ctx):
    if 'href="%s"' % CONFIG["css_href"] not in c:
        c = re.sub(r"([ \t]*)</head>",
                   r'\1<link href="%s" rel="stylesheet" type="text/css"/>\n\1</head>' % CONFIG["css_href"],
                   c, count=1)
    return c


def step_shell(c, name, ctx):
    c = re.sub(r'[ \t]*<div id="[^"]*\.x?html">\s*</div>\s*\n?', "", c)
    for cls in ("header0", "part"):
        while True:
            m = re.search(r'<div class="%s">' % cls, c)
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


def step_headings(c, name, ctx):
    def repl(m):
        inner = m.group(2)
        hid = re.search(r'\bid="([^"]+)"', m.group(1)) or re.search(r'\bid="([^"]+)"', inner)
        t = _txt(inner)
        ctx["heads"] = ctx.get("heads", 0) + 1
        return "<h1%s>%s</h1>" % (' id="%s"' % hid.group(1) if hid else "", t)

    c = re.sub(r"<h1\b([^>]*)>(.*?)</h1>", repl, c, flags=re.S)
    return c


def step_notes(c, name, ctx):
    notes = []

    def asid(m):
        t = html.unescape(_txt(m.group(2)))
        notes.append((m.group(1), t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")))
        return ""

    c = re.sub(r'<aside\b[^>]*id="([^"]+)"[^>]*>\s*<ol class="duokan-footnote-content"[^>]*>\s*'
               r'<li class="duokan-footnote-item"[^>]*>(.*?)</li>\s*</ol>\s*</aside>\s*',
               asid, c, flags=re.S)
    note_map = dict(notes)
    idx = {}

    def ph(m):
        nid = m.group(1)
        if nid not in idx:
            idx[nid] = len(idx) + 1
        k = idx[nid]
        return '<sup><a epub:type="noteref" href="#foot-%d" id="back-%d">[%d]</a></sup>' % (k, k, k)

    c = re.sub(r'<sup><a\b[^>]*class="duokan-footnote"[^>]*href="#([^"]+)"[^>]*>.*?</a></sup>',
               ph, c, flags=re.S)
    ctx["notes"] = ctx.get("notes", 0) + len(idx)
    if idx:
        lines = ['<p class="fnote" id="foot-%d"><a href="#back-%d">[%d]</a> %s</p>' % (k, k, k, note_map.get(nid, ""))
                 for nid, k in idx.items()]
        c = c.replace("</body>", "<hr/>\n" + "\n".join(lines) + "\n</body>")
    return c


CJK = "\u3000-\u303f\u4e00-\u9fff\uff00-\uffef"


def _squeeze(h):
    parts = re.split(r"(<[^>]+>)", h)
    for i in range(0, len(parts), 2):
        s = re.sub(r"\s+", " ", parts[i])
        s = re.sub(r"(?<=[%s])\s+(?=[%s])" % (CJK, CJK), "", s)
        parts[i] = s
    s = "".join(parts)
    s = re.sub(r"(?<=[%s])\s+(?=<)" % CJK, "", s)
    s = re.sub(r"(?<=>)\s+(?=[%s])" % CJK, "", s)
    return s.strip()


def _depth_before(c, pos):
    return c[:pos].count("<blockquote") - c[:pos].count("</blockquote>")


def _quote_runs(c, marker, ctx):
    """连续 marker 段（p 内唯一 span）→ 一个 blockquote；已在 blockquote 内的只去壳。"""
    pat = re.compile(r'<p>\s*<span\b[^>]*style="[^"]*%s[^"]*"[^>]*>(.*?)</span>\s*</p>' % marker, re.S)
    ms = list(pat.finditer(c))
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
        parts = ['<p class="bodytext">%s</p>' % _squeeze(m.group(1)) for m in g]
        body = "\n".join(parts)
        if _depth_before(c, g[0].start()) > 0:
            repl = body
            ctx["kai_in_bq"] = ctx.get("kai_in_bq", 0) + len(g)
        else:
            repl = "<blockquote>\n%s\n</blockquote>" % body
            ctx["quotes"] = ctx.get("quotes", 0) + 1
            ctx["quote_paras"] = ctx.get("quote_paras", 0) + len(g)
        c = c[:g[0].start()] + repl + c[g[-1].end():]
    return c


def step_body(c, name, ctx):
    # 逐字 <b>2</b><b>月</b>… 合并
    c = re.sub(r"(?:<b>([^<])</b>){2,}",
               lambda m: "<b>" + re.sub(r"</?b>", "", m.group(0)) + "</b>", c)
    c = re.sub(r'<p>\s*<span\b[^>]*style="[^"]*FZKai[^"]*text-align:right[^"]*"[^>]*>(.*?)</span>\s*</p>',
               lambda m: '<p class="right">%s</p>' % _squeeze(m.group(1)), c, flags=re.S)
    # 仿宋（楷体）引文段：连续若干段 → 一个 <blockquote>，块内 p.bodytext；已在块内的只去壳
    c = _quote_runs(c, "FZFangSong", ctx)
    c = re.sub(r'<span class="kai">(.*?)</span>', r"\1", c, flags=re.S)

    def bold(m):
        ctx["boldp"] = ctx.get("boldp", 0) + 1
        return '<p class="center"><b>%s</b></p>' % re.sub(r"</?b>", "", _squeeze(m.group(1)))

    c = re.sub(r'<p>\s*<span\b[^>]*style="[^"]*font-weight: bold[^"]*"[^>]*>(.*?)</span>\s*</p>', bold, c, flags=re.S)
    c = re.sub(r'<p>\s*<span\b[^>]*style="[^"]*"[^>]*>(.*?)</span>\s*</p>',
               lambda m: '<p class="bodytext">%s</p>' % _squeeze(m.group(1)), c, flags=re.S)
    c = re.sub(r'<span\b[^>]*style="[^"]*"[^>]*>(.*?)</span>', r"\1", c, flags=re.S)
    c = re.sub(r'<span class="">(.*?)</span>', r"\1", c, flags=re.S)
    return c


def step_copyright(c, name, ctx):
    if "magic_copyright_title" not in c:
        return c
    c = re.sub(r"(?:<b>.</b>){2,}", lambda m: re.sub(r"</?b>", "", m.group(0)), c)
    c = re.sub(r"<p>\s*<span[^>]*>(.*?)</span>\s*</p>",
               lambda m: '<p class="bodytext-noindent">%s</p>' % _squeeze(m.group(1)), c, flags=re.S)
    return c


def step_cover(c, name, ctx):
    m = re.search(r'<img\b[^>]*src="([^"]*)"[^>]*/>', c)
    if not m or "cover" not in name.lower():
        return c
    body = '<body class="cover">\n<p class="center"><img src="%s" alt=""/></p>\n</body>' % m.group(1)
    c = re.sub(r"<body[^>]*>.*</body>", body, c, flags=re.S)
    ctx["cover"] = 1
    return c


def step_tidy(c, name, ctx):
    c = re.sub(r"(?m)^[ \t]+", "", c)
    c = re.sub(r"\n(?:[ \t]*\n){2,}", "\n\n", c)
    c = re.sub(r"[ \t]+\n", "\n", c)
    c = re.sub(r"<body>\s*\n+", "<body>\n", c)
    c = re.sub(r"\n+[ \t]*</body>", "\n</body>", c)
    return c


STEPS = [("css", step_css), ("shell", step_shell), ("headings", step_headings),
         ("cover", step_cover), ("notes", step_notes), ("copyright", step_copyright),
         ("body", step_body), ("tidy", step_tidy)]

RESIDUAL = [
    (r'class="(?:header0|part|duokan-footnote[^"]*)"', "残留源 class"),
    (r'style="', "残留内联 style"),
    (r"<aside\b", "残留 aside"),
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
    info.append("bodytext=%d fnote=%d h1=%d right=%d center=%d" % (
        c.count('class="bodytext"'), nfn, len(re.findall(r"<h1", c)),
        c.count('class="right"'), c.count('class="center"')))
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
    tot = {"notes": 0, "unwrap": 0, "boldp": 0}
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
            print("%-20s FAIL: %s" % (name, e))
            continue
        probs, _ = verify_content(c, name)
        if probs:
            ok = False
            print("%-20s FAIL: %s" % (name, "; ".join(probs)))
            continue
        write(os.path.join(outdir, name) if dry else fp, c)
        for k in tot:
            tot[k] += ctx.get(k, 0)
        print("%-20s 注=%-2d 解包=%d 粗体段=%d 标题=%d" % (
            name, ctx.get("notes", 0), ctx.get("unwrap", 0), ctx.get("boldp", 0), ctx.get("heads", 0)))
    print("合计:", tot)
    print("RESULT:", "OK" if ok else "FAIL（有文件未通过校验，未写回）")
    sys.exit(0 if ok else 1)


def verify_dir(d):
    ok = True
    for fp in list_files(d):
        probs, info = verify_content(read(fp), os.path.basename(fp))
        if probs:
            ok = False
            print("%-20s FAIL: %s" % (os.path.basename(fp), "; ".join(probs)))
        else:
            print("%-20s OK %s" % (os.path.basename(fp), " ".join(info)))
    print("RESULT:", "PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


def analyze(d, out=None):
    L = ["# analyze(pingfang): %s" % d, ""]
    for fp in list_files(d):
        c = read(fp)
        L.append("%-20s 注=%-2d aside=%-2d 内联span=%-4d h1=%-2d" % (
            os.path.basename(fp), len(re.findall(r'class="duokan-footnote"', c)),
            len(re.findall(r"<aside", c)), len(re.findall(r"<span style=", c)),
            len(re.findall(r"<h1", c))))
    rep = "\n".join(L) + "\n"
    if out:
        open(out, "w", encoding="utf-8", newline="").write(rep)
        print("report -> %s" % out)
    else:
        sys.stdout.write(rep)


def main():
    ap = argparse.ArgumentParser(description="微信读书/多看混合导出清洗")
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
