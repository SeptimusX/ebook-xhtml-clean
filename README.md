# ebook-xhtml-clean

把各类来源的电子书章节 XHTML 清洗为统一的语义化格式（`bodytext` / `fnote` / `chatu` / `blockquote` + `styles.css`）。
An opencode skill / CLI for cleaning EPUB xhtml from twenty-two common Chinese e-book sources.

## 支持的源格式（三十套 profile）

| # | profile | 脚本 | 典型特征 |
|---|---|---|---|
| A | 得到 / 中华书局 | `scripts/epub_clean.py` | `<aside epub:type="footnote">注文</aside>`、仿宋引文、`<p><span style="…">` 内联样式 |
| B | calibre + 多看(duokan) | `scripts/epub_clean_calibre.py`（**配置驱动**：`<dir>/clean_config.json`，`calibreNN` 类号逐书不同） | `calibreN` 类、duokan 脚注 `<ol><li>`、`<div class="calibre13">` 图 |
| C | 微信读书 / QQ阅读 | `scripts/epub_clean_weread.py` | `readerChapterContent`、`data-wr-footernote`、`p.content` / `p.quotation` |
| D | KADOKAWA 竖排 / 固定版式 | `scripts/epub_clean_kadokawa.py` | `book-style.css`、`kfont` 引文、`key1`/`key2` 注释锚点 |
| E | 多看原生（图片式注释标记） | `scripts/epub_clean_duokan.py` | `p.text`、`h2.chapter-title2`、`../Styles/*.css`、`a.duokan-footnote` + `note.png` |
| F | InDesign / Adept | `scripts/epub_clean_indesign.py` | `<h1 class="f_" id="_idParaDest-N">`、`p.f_1`/`f_2`/`f_4`、`_idfootnotelink`、`<div type="footnote">`、`<div class="mg_l_*">` 图 |
| G | 人民邮电 / 得到（`p.content` 系） | `scripts/epub_clean_ptpress.py` | `h1.firstTitle#sigil_toc_id_N`、`p.content` / `content_100..110`、`div.pic`+`imgtitle`、`span.kt_104`、`span.super[id=refN]`+`p.noindent[id=annotN]` |
| H | 多看原生 · 内文/标题（`neiwen`/`biaoti`） | `scripts/epub_clean_duokan_biaoti.py` | `p>span.neiwen`（变体 `neiwen2/2_1/3/4/5/6`）、`h1>span.biaoti1`+`biaoti2`、`h2>span.biaoti3`/`biaoti5`、`div.duokan-image-single`+`maintitle`/`subtitle`、`a.duokan-footnote`+`note.png`、`ol.duokan-footnote-content`、`hr.xian`、`p.whitespace` |
| I | Kobo 导出 · 多看式（`koboSpan`） | `scripts/epub_clean_kobo.py` | `style.kobostylehacks` + `../Styles/css.css`、`div#book-columns>div#book-inner`、每段文字被 `span.koboSpan[id=kobo.N.M]` 包裹、`h1.h2`(章)/`h1.h1`(后记)/`h2`(节)、`p.kh`(楷体引文)、`p.no.fs`(年表)、`div.hr`(题词)、`a.duokan-footnote`+`06.png`、`aside`+`ol.duokan-footnote-content` |
| J | InDesign→calibre 繁中重注本（`_idParaDest`） | `scripts/epub_clean_indesign_calibre.py` | `body#story-N.calibre2` + `div.calibre3`、`h1[id=_idParaDest-N].calibre4>span.small`、`h5.calibre8`/`h6.h6_b`、`p.calibre5`/`p_`/`calibre11`、`p.end`/`end_k`、`p.kai_n`/`kai_nb`、`div.container`+`img.fit`+`p.caption`、`table.calibre9`、`img.pw`(生僻字图)、`div.foot`+`hr.calibre6`+`p.footnote`+`a.ref1`(章内注)、`a.calibre7`(跨文件引用注) |
| K | 掌阅 ZHANGYUE（`text-title-*`，已语义化稿） | `scripts/epub_clean_zhangyue.py` | `h1.text-title-1-c/-r`、`div.zhangyue-c80>h2.text-title-2[id=sigil_toc_id_N]`、`h3.text-title-3`、`p.bodytext`(本已语义化)、`sup>a[href=#note_N][id=noteref_N]` + 文末 `pre>code` `[注释]`、`p.bodytext>span>a[id=note_N]`、`div.zhangyue-c>img.zhangyue-img`+`p.bodytext-no`+`p.img-note`、`span.fangsong`、`../Styles/Style0001.css`+`jianrong.css`、内联 style |
| L | Kindle-cn 亚马逊中国（`kindle-cn-*`） | `scripts/epub_clean_kindle_cn.py` | `body.calibre`、`../stylesheet.css`+`../page_styles1.css`、`h1.kindle-cn-heading[id=calibre_pb_0]`、`h2.kindle-cn-heading2`(内嵌空锚 `a[id=sec001].calibre6`)、`h3.kindle-cn-heading3`、`p.calibre1`/`p.kindle-cn-para-2em-indent`/`-no-indent(1)`、`p.kindle-cn-poem-left`、`p.kindle-cn-signature(1)`、尾注 `a[id=chN-back][href=file#chN]>sup.calibre5` + `p.fnote>a[id=chN]`、`div.empty`+20×U+2014、`div.kindle-cn-toc-level(1)`、`div.kindle-cn-bodycontent-div-alone`、`img.kindle-cn-inline-character`、`div.chatu_img`+`gaiword.png` |
| M | InDesign EPUB3 新版（`ff_serif/fz_*/ti_*`） | `scripts/epub_clean_indesign_epub3.py` | `body#BK7026X-N` + 无 class 外层 `div`、`css/YYYY.N.h.css`、`h1.ff_serif.fz_1-9em.ta_left[id=_idParaDest-N]`、`p.ff_serif.fz_1-0em.ti_2em`、`p.ff_cursive.fz_1-0em.mg-str_2-0em`、`ta_right`、`p.ff_serif.fz_1-6em`、`p.ff_sans.fz_1-0em.ta_center`、`span.ff_serif/ff_sans.fw_900`、`span.ff_cursive.fs_italic`、`a._idFootnoteLink[role=doc-noteref]` + `hr.HorizontalRule-1` + `section._idFootnotes>ol>li._idFootnote>a._idFootnoteAnchor`、`div.mg-str_10pr.mg-end_10pr`、`div[class~=box]`、`<p>　</p>` |
| N | bookcrafter 生成版（磨铁 / Z-Library） | `scripts/epub_clean_bookcrafter.py` | `../Styles/style.css` + 内联 `<style>`(duokan-text-indent)、`h1[style]`、`p.bookcrafter-body-paragraph`、**纯文本编号脚注**（正文 `(1)`、章末 `p.bookcrafter-body-paragraph` 以 `(N)` 开头）、目录页 `div.toc-list` |
| O | 文景 / 上海人民（`bodyContent-1`，跨文件注） | `scripts/epub_clean_bodycontent.py` | `../Styles/stylesheet.css`+`stylesheet-1.css`、`h1.chaptertitle-c/parttitle-c/prefacetitle-c/backtitle-c[id=isbn…]`、`h3.txtheading-1-c`/`h4.txtheading-2-c`、`p.bodyContent-1(-top/-top-2/-c)`、`p.noindent-copyContent-1`、`p.hang-bodyContent-1`、`p.bodyContent-2-kaiti(-top-4)`、跨文件注 `a[href=partNNNN.xhtml#jz_X][id=jzyy_X]>sup.(N)` + `p.fnContent-1>a[id=jz_X]`、`div.chatu_img/title_img>img.pic-img`、`p.contents-1/2/3` |
| P | 八旗文化（繁中 InDesign，`p.kai`/`ol.footnote`） | `scripts/epub_clean_baqi.py` | `../Styles/Style.css`(+`Copyright.css`)、`h1/h2[title]` 内 `span.num`+`span.num2`、`h3.h3.sigil_not_in_toc`、正文 `<p>` 无 class、`p.kai`/`div.kai`、`p.sec`、`div.pic/pic-c>img+span.caption`、`a.footnote[href=#fnX-N][id=fX-N]` + `ol.footnote>li[id=fnX-N]`(+`img.pw` 回链箭头)、`p.ref`、`p.title`+`p.item`、`div.boxend`、`<p><br/></p>` |
| Q | Kindle（AZW3 经 calibre 转码，`calibre_4/7/13/18`） | `scripts/epub_clean_kindle_calibre.py` | `body.calibre`、`stylesheet.css`+`page_styles.css`、无 h 标签（`p.calibre_4` 内 `span.bold`=标题 / 内 `img`=插图、`p.calibre_7` 正文内层 `span.calibre_18` 为整段壳、`p.calibre_13` 落款、`p.calibre_9` 书内目录、`p.calibre_3` 空 `fileposN` 锚点块须保留）、`div.calibre_14`/`div.mbp_pagebreak`、`titlepage.xhtml` 内联 `<style>@page` 封面（转 `body.cover`）、ref 为同一张「注」圆圈图标（**无数字**，按出现顺序编号）+ `ol.calibre_15/17>li[value=1]` 注文（value 恒为 1，按 `ol` 顺序重排 `[1]..[M]`）、章标题常拆成 `第N章`／`章名`／`副标题` 多条（用 `<br/>` 合并）、无注文文件里的文字 `sup` 是表格上标数字残渣（须原样解包，不加 `[N]`） |
| R | 旧成果收尾（legacy `content`/`picture`/`fnotecontent`） | `scripts/epub_clean_legacy.py` | `p.content`、`div.picture`+`p.imgIntro`、`sup>a[id=chN][href=file#chN-back]` + 章末 `hr`+`p.fnotecontent`、`p.contents1/2`、`p.inscribe`、`div.copyright.margin-left2`、书名页 `bookTitle/booksubname/author/publish`、`style0001.css` |
| S | Kindle-cn 三联/学术注释版（`p.calibre8` + `kindle-cn-noindent`） | `scripts/epub_clean_kindle_cn2.py` | `body.calibre`+id、`p.calibre8`/`kindle-cn-para-no-indent`/`-2em-indent` 正文、`p.kindle-cn-noindent` 小节（年表年行同 class）、`div.kindle-cn-toc-level1` 正文外壳、`h2.calibre6`、`a#chN-back`+`p.fnote` 尾注、`div.kindle-cn-bodycontent-div-alone` 图页（可嵌套）、`p.kindle-cn-picture-txt-*` 图注、`table.kindle-cn-picture-parallel` 双图、`p.kindle-cn-copyright-text`、`span.kindle-cn-bold/hei/kai1`、`img.kindle-cn-inline-image1` |
| T | Google Books 增强版（GBS，`ops:switch` 固定版式页） | `scripts/epub_clean_gbs.py` | opf 里 `<meta content="GoogleEbooks" name="GBSEpubSource"/>` + `_page_map_.xml` + spine `page-map`、正文夹 4000+ 个扫描页码锚点 `<a id="GBS.0059.02"/>` 与 `<div style="display:none;">…</div>`、封面/书名页/部扉页是 `<ops:switch><ops:case><svg><image xlink:href="image/part01.jpg"/></svg></ops:case><ops:default><img src="inserted_file_…_svg_raster.jpeg"/></ops:default></ops:switch>`、正文 `<p>` 无 class、引文 `p.sans0/sans/skai`、插图 `div.picbox>p.pic>img.w100`+`p.caption`、尾注 `p.footnote[id=foot-N]`+正文 `a.ref[id=back-N]`、章首 `p.leading`（第一/第二/第三）+`h2`、书内目录 `p.chapter`（篇）/`p.part`（章）/`p`（节）、`h3.p0` 目次 |
| U | Kindle→calibre 第二套类号（`blockquote.calibre_13/15` 标题） | `scripts/epub_clean_kindle_calibre2.py` | 32` / `div.mbp_pagebreak` |
| V | calibre 简类号社科书（`p.note` 注文 + `p.block` 引文） | `scripts/epub_clean_calibre_simple.py` | `<html … xml:lang="zh-CN">` + `../Styles/style0001.css`、正文 `<p>` 无 class、引文/条文 `<p class="block">`、图 `<p class="center"><img/></p>`(+`<p class="img">图注</p>`)、题词 `p.center1`+`p.lk`、脚注 `<a id="wN"></a><a href="文件#mN"><sup>[N]</sup></a>` + 章末 `<hr/>` + `<p class="note"><a id="mN"></a>…`、书内目录 `<ul><li><a href="partNNNN.xhtml#aNNN">`（可嵌套）、封面 `cover_page.xhtml`（内联 `<style>`+SVG）、前折口/书名页/后折口/封底 纯图页、CIP 版权页独立文件 |
| W | 竖排 EPUB3（`vrtl/hltr`+`tcy`+`noteref/footnote`） | `scripts/epub_clean_vertical.py` | `html.vrtl/hltr`、`body.bodymatter`、`p` 无 class、`h1#toc_index_N`(tcy+small)、`span.tcy`、`p.kfont`(+text-right)、`p.t4 kfont`、`p.sep`、`img.full`、`a#fnref_N`+`div.footnotes`、整页图版 `<svg><image><title>` |
| X | calibre 拆篇日记体（按 h1 合并） | `scripts/epub_clean_calibre_diary.py` | 上百个 `index-1_split_NNN.html`、`h1.calibre1`（年/单元）+ `h2.calibre4|5`（日期）、`p.calibre2`、`hr.calibre3`、`titlepage.xhtml` 封面、源里偶有坏标签 |
| Y | calibre 繁体 + 书末跨文件注（`p.footnote` + `a.ref`） | `scripts/epub_clean_calibre_endnotes.py` | `body.calibre3`、书根 `stylesheet.css`、`p.calibre5` 正文、`p.t > span.kfont` 诗行、注释集中在书末「注释」章（`h6.calibre6` 按章分组）、跨文件 `a.ref`/`p#foot-*` |
| Z | InDesign 竖排（`vrtl` + 版式类 + `aside` 章末注） | `scripts/epub_clean_indesign_vrtl.py` | `html.vrtl`、`body.p-text|p-image|p-colophon|p-reference`、`start-4em/indent--2em/align-center`、`span.big-h1/small-h3`、`aside epub:type="footnote"` + `span.ref`、`svg.fit` 图版 |
| AA | 掌阅·行内图片注（`img.zhangyue-footnote` + `zy-footnote`） | `scripts/epub_clean_zhangyue_note.py` | `text-title-1-c/2-c/3` 标题、`span.content-word-small` 篇/章号、`p.bodytext-kt-*` 楷体引文组、`p.preface-text`、`p.inscribed-right`、注文写在 `img[zy-footnote]` 属性里（无锚点） |
| AB | 得到（中华书局）早期导出（`normaltext`/`yinwen` + popup 注 + 行内字图） | `scripts/epub_clean_dedao_html.py` | `p.normaltext/1/2`、`p.yinwen/yinwen1`、`h1.calibre5/calibre4/bqbt/only`、`h2.calibre7|9|10|11|13#bNNN`、`p.right/right1`、`p.information`、`img.inline|hnt`、`a[epub:type=noteref] > img.epub-footnote` + 独立 `dedao-popup-notes.xhtml` |
| AC | 微信读书/多看混合（`header0`/`part` + 内联 PingFang + `duokan-footnote`） | `scripts/epub_clean_pingfang.py` | `SectionNNNN.xhtml`、`div.header0/part`、`p > span[style*=PingFang]`、`FZKai` 右对齐署名、`FZFangSong` 引文、`aside > ol.duokan-footnote-content` + `a.duokan-footnote > img[zy-footnote]` |
| AD | 微信读书预渲染导出（`prerendercontent` + `secondtitle` + `qrbodypic`） | `scripts/epub_clean_weread_prerender.py` | `div.prerendercontent`、`div[data-wr-bd]`、`h2.secondtitle`、`h3.thirdtitle`、`p.content/quotation/right-info/letters/text-letters`、`div.qrbodypic>img+p.imgdescript`、`a[href=#ftN][id=fnN]>sup` + 章末 `p.note`、`h1.frontcover>img`、calibre `titlepage.xhtml` |

先跑 `analyze` 判断属于哪一套，再选脚本。类名对不上时：改该脚本顶部的 `CONFIG`（若能覆盖）或另立一套。

## 输出规范（所有 profile 统一）

- **只做语义化 + 同目录 `styles.css`**；不内联 CSS、不留源 class（`calibre*` / `kindle-cn-*` / `ff_*` / `fz_*` / `zhangyue-*` …）
- **正文** → `<p class="bodytext">`；顶格段 → `bodytext-noindent`；右对齐署名 → `p.right`；章首作者行 → `p.author`
- **脚注 → 章末尾注**：正文 `<sup><a epub:type="noteref" href="#foot-N" id="back-N">[N]</a></sup>`，
  章末 `<hr/>` + `<p class="fnote" id="foot-N"><a href="#back-N">[N]</a> 注文</p>`，**双向回链成对**
- **引文 → `<blockquote>`**：连续引文段合并成一个块；楷体引文不加 `span.kai`；题词/引文 + `──落款` → `<blockquote class="intro">`（落款留在块外）；诗句 → `<blockquote class="poem">`
- **插图 → `<div class="chatu"><p class="image"><img/></p>…</div>`**；图注 → `p.caption`；图片页同格式；
  **两个 `chatu` 之间不放 `p.sprt`**（有则删）；**正文中重复的 chatu（同图同注）只留首次**，
  **彩图页（整页插图墙）不计入去重** —— 均由 `scripts/epub_clean_common.py` 统一处理
- **标题**：章 `h1`、节 `h2`/`h3`（按源层级归一到 h1–h4）；`span.subtitle` **只在"分行"时用**（标签 span 后紧跟 `<br/>`，或以 `──`/`──` 开头的副题）；`<h1><span>前言</span></h1>` 这类一律拆成纯文本
- **空行段**：保留源书空行（`<p class="bodytext"><br/></p>`），但**连续多个折一个**、**blockquote 前后紧邻的删掉**
- **编号**：同一本书两套脚注用**不同数字体系**区分（如文件内小写罗马 / 跨文件阿拉伯）；单一体系时每文件（= 每章）从 `[1]` 重排
- **锚点必须保留**：`_idParaDest-N` / `secNNN` / `sigil_toc_id_N` / `calibre_pb_0` / `_idContainer*`（后者可随解包消失）——`toc` / `ncx` 按它们跳转
- **正字与细节**：`○`(U+25CB) → `〇`(U+3007)（全篇替换：正文/脚注/图注/目录/alt 都改）；`<img>` 一律自闭合并统一属性顺序；必要处给 `<html>` 补 `xmlns:epub`
- **排版规范化**（`epub_clean_common.normalize_typography`）：NBSP→空格、**`○`→`〇`**、中英文之间不留空格、缩写点前空格去掉、逐字 `<i>` 合并、一段一行
- **blockquote 内 `<p>` 一律 `class="bodytext"`**（`blockquote_bodytext()` 自动补；`blockquote.poem/menu` 由 css 覆盖）

## 通用机制与校验

每套脚本子命令一致：`analyze`（只读体检）｜`process`（自动备份 + 校验，`--dry-run` 试跑到临时目录）｜`verify`（独立复检）。
**校验不过就不写回**；原文件备份到 `%TEMP%/opencode/`，目录里的 `.bak` 只读跳过。

校验项：XML 良构、无残留源 class / 内联 style、id 唯一、**源 id 一个不丢**（J/K/L/M 有）、`ref↔fnote` 配对、`styles.css` 已链。
另有库外的**全文文本完整性**比对（逐字 diff，允许预期新增：如生僻字替换）。

## 主要能力

- **脚注 → 尾注**：`[N]` 编号 + 双向回链；符号注（`[*]`、`[†]`…）自动分组
- **插图 → chatu**：装饰性重复小图自动删除（或降级为 `sprt`），真插图保留图注
- **引文 → blockquote**：连续引文段合并；块内每行独立成 `p.bodytext`
- **正文 → bodytext**：章副标题并入 `h1`、`h` 标签去 `b`、CSS 链接统一为 `styles.css`
- **杂项**：内嵌 SVG/图片生僻字图替换为实际字符、全角字母/数字转半角、注释编号方括号化

## 两条工作流（需要人参与的部分）

**① 按 h1 合并章节**（源常是"一页一文件"，如 `BK7026X-1..106.xhtml`）：
按 `h1` 分组 → 各文件正文拼接、**每个文件的 `<hr/>`+尾注 section 统一收到章末** → 删掉其余文件 →
同步 `content.opf`（删 manifest item 与 spine itemref）→ 复核 `toc.xhtml`/`toc.ncx` 只引用保留文件。
**注意**：`_split_000` 之类不一定是垃圾——`text00014_split_000/001` 就是一整章被拆两半（ref 在 _000、注在 _001，编号跨文件共享）；
只有整篇只剩空 body 的才是广告残片。

**② 生僻字图人工确认**：拼成带编号的对照表（PIL，每张 5×5、放大到 240px）**自查字形** →
生成**交互式确认页**（一行一张图：图 ｜ 判定+线索+上下文 ｜ 勾选确认 / 输入框填正确字，顶部有进度、全选、**导出结果**）→
浏览器面板用 `python -m http.server` 提供 http 地址打开（`file://` 不被接受）→ 收回确认结果写成 `<dir>/rare_map.json`
（键是 **img 的 `src` 全名**如 `Image00003.jpg`）→ 重跑 profile 即替换并计数。

## 已知边界

- 各 profile 靠**特征类名**匹配；新变体要另立 profile 或改 `CONFIG`（B、M 的 `CONFIG` 较完整）
- **生僻字增补平面字**（U+2xxxx）在部分阅读器/字体中无字形、会显示成方框——可把这些改回保留图片
- **删广告残片**后 `opf`/`ncx` 需同步；**指向被删文件的目录条目要"改指"真实内容文件，不能连带删**（否则整章丢出目录）
- 清洗完仍建议在 Sigil 里过一遍（TOC 重排、字体嵌入、`opf` 校验）

## 用法

放进 opencode 的 skills 目录（`~/.config/opencode/skills/`）并重启，即可用自然语言触发
（例如「按 2do.md 处理 xhtml」「清洗微信读书导出的 EPUB」）。

也可以直接当命令行工具用：

```bash
python scripts/epub_clean.py analyze <dir>           # 体检（只读），输出结构报告
python scripts/epub_clean.py process <dir> --dry-run # 试处理到临时目录
python scripts/epub_clean.py process <dir>           # 正式处理（自动备份 + 校验，不过就不写回）
python scripts/epub_clean.py verify  <dir>           # 独立复检
```

把 `epub_clean.py` 换成上表对应的 profile 脚本即可；子命令完全一致。
KADOKAWA 的 Kobo 导出版本额外加 `--strip-kobo --drop-scripts --drop-kobo-style`。

通用后处理（对任意已清洗目录补跑共同规则，例如「删 chatu 之间的 `p.sprt`」）：

```bash
python scripts/epub_clean_fix.py process <dir> [--dry-run]
python scripts/epub_clean_fix.py verify  <dir>
```

## 要求

- Python 3（只用标准库，无第三方依赖；生僻字拼图自查需 Pillow）
- 各 profile 会 `from epub_clean_common import strip_sprt_between_chatu`，**请连同 `scripts/epub_clean_common.py` 一起安装**（`epub_clean_fix.py` 同样依赖它）
- 目标目录为书籍解包后的文本目录
- **`styles.css` 由 skill 提供**：`assets/styles.css` 是规范版（**以此为准**）。各 profile 的 `process()`
  已内置 `ensure_styles(dirpath)`：缺则复制、不同则覆盖、相同不动（日志出现 `styles.css: copied/updated`
  即生效）。**不要在书里另维护一份 css**
- 脚本会自动把原文件备份到系统临时目录；目录里的 `.bak` 只读跳过

## 文档

完整约定（各 profile 的处理顺序、默认输出格式、已知陷阱）见 [`SKILL.md`](SKILL.md)。

## 人工精修（脚本不自动做，见到照办）

- 居中题记/献词 → `<p class="center">`；信件称呼 → `<p class="left">`
- 作者简介「人名 + 外文名」→ `<h3>人名<br/><span class="subtitle">外文名（生卒）</span></h3>`
- 报纸标题+正文、邀请函、手稿片段等**引文整体包 `<blockquote>`**，块内标题/落款用 `p.center`
- 逐字拆开的拉丁词（`i P a d`、`V-2 火箭`）→ `iPad`、`V-2火箭`


## 变更记录（本轮）

- **集中后的注释仍按章节分组（2026-12-15）**：`notes.html` 顶部 `<h1>注释</h1>`，每章注文前插入该章原标题作 `<h3>章节名</h3>`（取各章 h2 文本，共 88 组）；注文顺序、全局序号 `ft-K` 与跨文件回链不变
- **章末注集中全书最后（2026-12-15）**：《西方会战》3360 条章末注剪出，汇成 `notes.html` 放 spine 末尾；正文注号改成跨文件 `notes.html#ft-K`（全局序号），注文回链 `SectionNNNN.html#fn-K`，原章末 `hr`/`p.note` 删除；opf 加 `notes` 项与 itemref，双向链接 3360/3360 全通
- **新增 profile AD**（微信读书预渲染导出，`epub_clean_weread_prerender.py`）：《西方世界的决定性会战及其对历史的影响》（富勒）。`prerendercontent`/`calibre1` 解包、`secondtitle/thirdtitle` 标题、`content→bodytext`、`quotation→blockquote`、`qrbodypic→chatu`（图注可在图前或紧跟 div 之后）、3360 条 `a[href=#ftN]` 注 + `p.note→p.fnote`、卷封面 `h1.frontcover` 与 calibre `titlepage.xhtml`；opf 换 `styles.css`。文本与源逐字一致
- **`p>span.kai` → `blockquote`（2026-11-29）**：《黄油》39 处 `span.kai` 全部去壳；其中本就该独立成块的仿宋引文段包进 `<blockquote>`（连续段落合并为一个块），已在人工 `blockquote` 内的只去壳不重复套。profile AC 同步：`FZFangSong` 连续段自动生成 `blockquote`，并清理残留 `span.kai`
- **新增 profile AC**（微信读书/多看混合导出，`epub_clean_pingfang.py`）：《黄油》。`header0`/`part` 解包、内联 PingFang 样式清理、楷体署名→`p.right`、仿宋引文→`span.kai`、日期小标题→`p.center`、8 条 duokan aside 注→章末 `[N]` 回链；opf 补 `Text/styles.css`。文本与源逐字一致
- **语义化重命名（2026-11-28）**：《樹新義室筆談》83 个文件按 spine 顺序改成 `NN_语义名.html`（`01_cover`、`02_copyright`、`03_preface`、`04_author_preface`、`05_vol01_qi_zhou_jiu_shi`、`06_v01_01_gao_huan_fu_zi_yong_wen_shi_yi`…）；篇名用 `pypinyin` 由 h2 标题生成，卷名去「卷N」、保留「上/中/下」；opf 的 item id/href 与 ncx src 同步
- **按 h2 拆篇（2026-11-28）**：《樹新義室筆談》改为一篇一文件 —— 71 个 `h2` 各成 `chapterNNN-NN.html`，8 个卷 `h1` 单独成页（不含 h2）；尾注随引用迁到对应篇末并重编号；opf 新增 71 项、spine 83 项，ncx 篇目改指新文件。拆分前后正文逐字一致、注文一致
- **新增 profile AB**（得到早期导出，`epub_clean_dedao_html.py`）：《樹新義室筆談》。`normaltext*`/`yinwen*` 正文与引文、`h1.only` 卷扉 `span.xiao` → `span.subtitle`、`p.right` 写作年份、版权页 `information`/`yingwen`；10 条 popup 注从 `dedao-popup-notes.xhtml` 抽到各章末（双向回链）；8 个卷扉页按用户口径并入下一章（ncx/opf 同步）；73 张行内字图先转 `image-inline`，其余 24 张由用户逐条核定：13 处补入实际字符（𩜶/𩟁/癡/恒/𡿨/勑/㿉，含 Ext-B），10 处确认为重复碎片删除，1 张（0283-1）按要求保留图片；`glyph_map.json` 里空字符串表示删除该图
- **尾注序号后补空格（2026-11-17）**：`<p class="fnote"><a …>[N]</a> 注文`，`</a>` 与注文之间留一个空格。`epub_clean_common.ensure_fnote_space()` 并入 `postprocess()`（也兼容 `</a><a id="x"></a>注文`、`</a><span class="italic">…` 两种变体）；全库 5 本、21 个文件共补 186 处
- **新增 profile AA**（掌阅·行内图片注，`epub_clean_zhangyue_note.py`）：《意识形态与美国外交政策》。标题同 profile K，但脚注是行内符号图、注文写在 `zy-footnote` 属性里（904 条）；脚本抽注文 → `[N]` 双向回链 + 章末 `p.fnote`，`bodytext-kt-*` 楷体引文组转 `blockquote`，篇/章号 `span.content-word-small` → `span.subtitle`，版权页按 bodytext-noindent。README 表同时补齐遗漏的 X/Y/Z 行
- **多则题词合并**（2026-10-31 用户手改《发现丝绸》`bodymatter_0_17.xhtml` 确认）：同一页多条题词放进**一个** `blockquote.intro`，条间插 `<p class="bodytext"><br/></p>`，每条 `p.bodytext` + `p.right` 落款。写入 SKILL.md「人工精修清单」
- **标题级别按 nav 层级（2026-10-31，profile W）**：`nav.xhtml` 顶层条目用 `h1`，部下面的章（`<ol>` 深度 ≥ 2）改 `h2`；id 与内部 `span.subtitle` 不动。《发现丝绸》27 个章文件已由 h1 改 h2（8 个部扉仍为 h1）
- **朝代/皇帝对照改两列表格（2026-10-31）**：《发现丝绸》`bodymatter_1_3.xhtml` 里「朝代」段与「皇帝」段交替，改成 `<table>`（表头 `朝代`/`皇帝`），每朝一行；每段开头的 `<b>皇帝</b><br/>` 与段间空行段删除。口径写进 SKILL.md「人工精修清单」
- **html 语言统一 zh-CN（2026-10-31）**：`<html>` 上 `zh-TW` / `zh-Hant` / `zh-Hans` / `zh-HK` / `zh-cn` （`lang` 与 `xml:lang`）一律改 `zh-CN`，纯 `zh` 保持。`epub_clean_common.normalize_lang()` 并入 `postprocess()`；全库 12 本、347 个文件、448 个属性（zh-TW 160、zh-Hans 58、zh-Hant 38、zh-cn 192）已改，`epub_clean_fix.py` 的 process/verify 也会检查。`content.opf` 的 `dc:language` 未动
- **部扉纯图片页加 `h1`（2026-10-31，profile W）**：`<svg id="toc_index_1">` 这类整页图片，按 `nav.xhtml` 目录链接文字包成 `<h1 id="toc_index_1" title="One　前奏"><svg …/></h1>`；id 从 svg 移到 h1，nav/ncx 锚点不变。只取带 `#锚点` 的目录项（landmarks 的「封面」「內文」不算），有可见文字或已有 h1 的页面跳过。《发现丝绸》8 个部扉页已处理
- **删段首全角空格（2026-10-31）**：源书用「　　」手工缩进，一律去掉 —— `styles.css` 的 `text-indent` 已负责两格，留着会变四格。`epub_clean_common.postprocess()` 新增 `strip_indent_spaces()`；`epub_clean_fix.py process` 可对旧成果补跑、`verify` 会报残留。`center/left/right/poem/caption/toc/sprt/image/fnote/author/title/subtitle/logo/cover` 保留段首空格。全库 84 本已扫过：14 本、80 个文件共删 1249 处
- **新增 profile W**（竖排 EPUB3：`vrtl/hltr` + `tcy` + `noteref/footnote`，`epub_clean_vertical.py`）：首用于《發現絲綢、白銀與鴉片》。按用户口径**转横排**（去 `vrtl/hltr`/`bodymatter`、`span.tcy` 去壳留数字、清内联 `<style>` / `<meta viewport>` / `conmi/flex` 包装）；**整页图版保留 `<svg><image>`**，只清外层类与属性。`p.kfont` 题词 → `blockquote.intro` + `p.right`，紧跟 `h1` 的已有 `<blockquote>` 也标 `intro`；`h1` 内 `span.tcy`/`<small>` → `span.subtitle`；`p.t4 kfont` → `bodytext`；`p.sep` → `sprt`；`img.full` → `chatu`；1042 条尾注双向化（noteref == fnote）。`nav.xhtml` 只轻处理（去 `vrtl`、去 `tcy`、换 css），保留 EPUB3 nav。
- **README 表整理**：把此前被追加到「人工精修」小节的 R/S 行并回主表，补 T（GBS）/U（Kindle→calibre 第二套类号）/V（calibre 简类号）/W（竖排 EPUB3），现为 A–W 共 23 行，与 SKILL.md 一致；命令速查里被粘在一起的注释也一并拆开。
- **`assets/styles.css` 换版（2026-10-28）**：以《意外的國度》手工修改为准（6087 B / MD5 `44902CE72304D3D3E8698560CE24EB78`）：`.caption/.image` 字号 0.9em→0.95em、行高 1.2→1.4，并加 `max-width:90%`、`margin:0 auto`（图注/图版不再贴版心边缘）；另把《无畏之海》用过的嵌套列表规则并进来（`ul ul, ol ol, ul ol, ol ul` 只留 .5em 缩进、去掉上下 padding）。原《秦崩》版（5716 B / `8C24BC37…`）作废；12 本只用规范类的书已统一到新版（其余书自带的 `c01/c02/konghang`、`sigil_not_in_toc`、`calibre*` 等类需逐本合并，暂未动）。

- **ssets/styles.css 换版**：以《秦崩》	ext/styles.css 为准（含 ody.cover，新增行内字图用的 .image-inline { height:1.4em; vertical-align:middle }）
- **两条新口径**（来自《秦崩》手工修改）：① 章首「小节标题 + 一句话提要」列表整块 → `<blockquote class="intro">`，标题 `<p class="center"><b>…</b></p>`、提要 `p.bodytext`，块内不用 `h3`；② 插图一律不用 `<table>` 包裹（双图并排 → 一个 chatu 里两条 `p.image`），数据表保留。profile S 已实现（`step_intro` 与新 `table→chatu` 分支，提要块用「标题是否与后文 h2 同名」做安全判定）
- **新增 profile S**（Kindle-cn 三联/学术注释版，`epub_clean_kindle_cn2.py`）：与 profile L 同源但 calibre 类号不同（正文 `p.calibre8`、小节 `p.kindle-cn-noindent`、`div.kindle-cn-toc-level1` 在正文里是段落外壳），另增图注、双图表格、版权页、年表年行、**嵌套图页**（一个图块里多张图）、行内字图（`rare_map.json`）处理；按人工精修口径：年表年行「`<p class="bodytext"><b>年份</b><span class="kai">·纪年</span></p>`」、小节 `h3`、图注纯文本
- **学习《秦谜》手工精修口径**（写进「人工精修清单」+ profile B 的编辑判断）：① 正文引用的古籍原文 → 裸 `blockquote`（不用 `intro`、不用 `span.kai`、块内不换行）；② 章首题词 → `blockquote.intro` + 落款 `p.right`；③ 「原文+今译」列传体 → 原文 `p.bodytext`、今译 `p.bodytext > span.kai`，中间插 `<p class="bodytext"><br/></p>`；④ 年表/大事记 → `<p class="bodytext"><b>年份</b></p>` + 条目 `p.bodytext` + 空行段，**不做 h3/h4、不用 bodytext-noindent**；⑤ 参考文献条目用 `p.bodytext`；⑥ 节标题「一、xxx」编号并入一行 `<h2>`，只有真副题才用 `span.subtitle`；⑦ 图注只放纯文本；⑧ 无 class 的 `<p>书分享V：XXXX</p>` 盗版水印整段删
- **profile B（calibre）增补**：① 支持 `<dir>/custom_clean.py` 钩子（`extra_steps()` + `custom_steps_position`，与 profile A 一致，位置可为内置步骤名 / `pre` / `post`）；② `aside` 的 `<ol><li>` 之间允许空白（源里 `</li> </ol> </aside>` 这种写法以前匹配不到，导致 `noteref(1) != aside(0)`）

- **profile A（得到/中华书局）增补两条通用规则**：① 新增内置步骤 `merge_emphasis`（`unwrap` 之后、`h1_subtitle` 之前），把逐字包裹的 `<b>似</b><b>是</b>`、`<i>S</i><i>o</i>` 合并为 `<b>似是</b>`、`<i>So</i>`（嵌套 `<b><i>x</i></b>` 也收敛）；② `chatu` 步骤兼容 `style="&gt;display: block;text-align:center;"` 变体（源文件里 style 值前多一个 `&gt;`）
- **新增 profile Q**（Kindle AZW3 经 calibre 转码）：标题/图/正文全压在 `p.calibre_4/7/13` 上（靠内层 `span.bold`、`img` 分辨）、章标题跨 `第N章`／`章名`／`副标题` 多条时用 `<br/>` 合并、ref 为同一张「注」圆圈图标按出现顺序编号、`ol.calibre_15/17>li[value=1]` 注文按 `ol` 顺序重排 `[1]..[M]`、**无注文文件里的文字 `sup` 是表格上标数字残渣**（原样解包，不误加 `[N]`）、`p.calibre_3` 空 `fileposN` 锚点块保留（书内目录链接目标）、封面页内联 `<style>@page` → `body.cover`
- `assets/styles.css` 增补 `body.cover`（封面页整页居中、零页边距）

- **`styles.css` 收进 skill**：新增 `assets/styles.css`（规范版，以此为准）+ `epub_clean_common.ensure_styles(dirpath)`；
  30 个 profile 的 `process()` 都会在处理前自动复制/覆盖到目标目录（缺则复制、不同则覆盖、相同不动），**书里不再另维护 css**
- **排版规范化**（`normalize_typography`）：NBSP→空格、中英文之间不留空格、缩写点前空格去掉、逐字 `<i>` 合并、两段不挤一行；新增「人工精修清单」（center / left / 作者名 h3+subtitle / 引文包 blockquote）
- **通用规则：`chatu` 处理** —— ① 两个 `chatu` 之间不放 `p.sprt`（有则删）；② 正文中同一 (img src + 图注) 的 `chatu` 只保留首次出现（跨文件），**彩图页（整页插图墙）整体跳过不计**。实现于 `scripts/epub_clean_common.py`，30 个 profile 写出前自动调用；旧成果可用 `scripts/epub_clean_fix.py process <dir>` 补跑
- **新增 profile P**（八旗文化 繁中 InDesign）：无 class 的 `<p>` 正文、`span.num/num2`→subtitle 分行、`p.kai`/`div.kai`→blockquote、`ol.footnote`+`img.pw` 回链箭头→`hr`+fnote、`p.sec`→sprt、`p.ref/item/title`→bodytext-noindent
- **新增 profile O**（文景/上海人民 `bodyContent-1`）：跨文件 `jz_X`/`jzyy_X` 脚注原样保留并双向化、楷体引文→blockquote、`contents-1/2`→toc1/toc2（三级只留前两级）、标题保持 h1/h3/h4 原层级；新增**目录级跨文件锚点校验**
- **新增 profile N**（bookcrafter 生成版 / 磨铁·Z-Library）：`p.bookcrafter-body-paragraph`、纯文本 `(N)` 脚注（含孤儿注保留不回链）、占位标题 `正文 28`→`28`、`div.toc-list` → `p.toc1`
- **新增 profile J**（InDesign→calibre 繁中重注本）、**K**（掌阅）、**L**（Kindle-cn，含 `rare_map.json`）、**M**（InDesign EPUB3 新版）
- 脚注编号体系：文件内 vs 跨文件用不同数字体系区分；注文去掉外层 `<p>` 与 `：`
- 章首作者行 → `p.author`；h1 内 `span.subtitle` 收紧为"仅分行"；引文/图注/脚注内不用 `span.kai`
- 空行段：保留 + 连续折叠 + blockquote 旁删除；双 `<hr/>` 去重
- `○`(U+25CB) → `〇`(U+3007) 整体替换
- 删除广告残片时同步 `opf`/`ncx`，并把指向它的目录条目改指真实内容
- 各脚本新增"**源 id 不丢**"守护；`process` 日志补充兜底类清单，便于补规则
