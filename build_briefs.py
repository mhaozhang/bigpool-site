#!/usr/bin/env python3
"""build_briefs.py — 把美股科技股与 AI 晚间简报 Markdown 编成 bigpool-site 站的 HTML 合集。

用法：
    python3 build_briefs.py                  # 从全部源文件重建所有简报页 + 首页
    python3 build_briefs.py 2026-12-13.md    # 额外再编一份 md（日期从文件名取）
    python3 build_briefs.py --index-only     # 只按 briefs/*.html 重新生成首页

源文件：
    ~/workspace/goals/goal/briefs/YYYY-MM-DD.md
    ~/workspace/goals/goal/hidden_files/brief-YYYY-MM-DD.md
    ~/workspace/goals/goal/hidden_files/briefing-YYYY-MM-DD.md
    ~/memory/2026-12-05.md（只取其中“19:58 美股科技/AI晚间简报”一节的 5 条要点，
    当日没有独立的简报 md 文件；能干净抽出才纳入）

输出：
    ~/workspace/bigpool-site/briefs/YYYY-MM-DD.html   每期简报页（自包含，无外部依赖）
    ~/workspace/bigpool-site/index.html              目录页（最新一期摘要 + 按月目录 + 精选研报分析入口）

注意：不要把 VLESS 的 UUID、链接或二维码放到任何页面上。
只用 Python 标准库。
"""

import datetime
import html
import os
import re
import sys
from pathlib import Path

HOME = Path.home()
ROOT = HOME / "workspace" / "bigpool-site"
OUT_DIR = ROOT / "briefs"
BRIEFS_DIR = HOME / "workspace" / "goals" / "goal" / "briefs"
HIDDEN_DIR = HOME / "workspace" / "goals" / "goal" / "hidden_files"
MEMORY_DIR = HOME / "memory"

WEEKDAYS = "一二三四五六日"

CSS = """
:root{--bg:#0b0f17;--card:#141b28;--card2:#0f1520;--line:#223047;
--text:#e8eef7;--muted:#93a3b8;--accent:#5ea8ff;--green:#34d399;--amber:#fbbf24;--red:#f87171}
*{box-sizing:border-box}
body{margin:0;min-height:100vh;color:var(--text);line-height:1.75;
font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;
background:radial-gradient(900px 480px at 80% -10%,#1c2f52 0%,transparent 60%),
radial-gradient(700px 380px at -10% 110%,#152a3d 0%,transparent 55%),var(--bg)}
.wrap{max-width:760px;margin:0 auto;padding:28px 20px 48px}
a{color:var(--accent);text-decoration:none}
a:hover{text-decoration:underline}
h1{font-size:25px;line-height:1.45;margin:10px 0 4px}
h2{font-size:20px;margin:32px 0 10px;padding-bottom:8px;border-bottom:1px solid var(--line)}
h3{font-size:17px;margin:26px 0 8px}
p{margin:10px 0}
ul,ol{margin:10px 0;padding-left:22px}
li{margin:6px 0}
li::marker{color:var(--muted)}
blockquote{margin:14px 0;padding:10px 16px;border-left:3px solid var(--accent);
background:rgba(94,168,255,.08);border-radius:0 10px 10px 0;color:var(--muted)}
blockquote p{margin:4px 0}
code{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
background:rgba(94,168,255,.12);color:var(--accent);padding:1px 6px;border-radius:5px;font-size:.88em}
pre{background:var(--card2);border:1px solid var(--line);border-radius:12px;padding:14px 16px;overflow-x:auto}
pre code{background:none;color:var(--text);padding:0}
.table-wrap{overflow-x:auto;margin:14px 0;border:1px solid var(--line);border-radius:12px}
table{border-collapse:collapse;width:100%;font-size:14px;white-space:nowrap}
th,td{padding:8px 12px;border-bottom:1px solid var(--line);text-align:left}
th{background:var(--card);color:var(--muted);font-weight:600}
tr:last-child td{border-bottom:none}
hr{border:none;border-top:1px solid var(--line);margin:28px 0}
.back{display:inline-block;font-size:14px;margin-bottom:4px}
.meta{color:var(--muted);font-size:14px;margin:0 0 6px}
footer{margin-top:36px;padding-top:16px;border-top:1px solid var(--line);color:var(--muted);font-size:13px;line-height:1.8}
.hero{background:linear-gradient(180deg,#182238,#101827);border:1px solid var(--line);
border-radius:18px;padding:22px;margin:24px 0 8px}
.hero .tag{display:inline-block;font-size:12px;letter-spacing:1px;color:var(--accent);
border:1px solid rgba(94,168,255,.4);padding:3px 10px;border-radius:999px;margin-bottom:12px}
.hero h2{border:none;margin:0 0 10px;font-size:21px;line-height:1.5;padding-bottom:0}
.hero ul{margin:8px 0}
.hero .more{display:inline-block;margin-top:10px;font-weight:600}
.month{margin-top:34px}
.entry{display:block;padding:14px 16px;border:1px solid var(--line);border-radius:14px;
margin:10px 0;background:var(--card2);color:var(--text)}
.entry:hover{border-color:var(--accent);text-decoration:none}
.entry .d{font-size:13px;color:var(--muted)}
.entry .s{font-size:15px;margin-top:4px;line-height:1.6}
.node{margin-top:36px;background:var(--card2);border:1px solid var(--line);border-radius:16px;padding:18px 20px}
.node h2{border:none;margin:0 0 10px;padding-bottom:0;font-size:17px}
.node .row{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.node .info{color:var(--muted);font-size:13px;line-height:1.8;margin-top:10px}
.pill{display:inline-flex;align-items:center;gap:8px;padding:5px 12px;border-radius:999px;
font-size:13px;font-weight:600;border:1px solid var(--line);color:var(--muted);background:var(--card)}
.dot{width:9px;height:9px;border-radius:50%;background:var(--muted)}
.pill.on{color:var(--green);border-color:rgba(52,211,153,.4)}
.pill.on .dot{background:var(--green);box-shadow:0 0 10px var(--green)}
.pill.warn{color:var(--amber);border-color:rgba(251,191,36,.4)}
.pill.warn .dot{background:var(--amber)}
.pill.off{color:var(--red);border-color:rgba(248,113,113,.4)}
.pill.off .dot{background:var(--red)}
"""

NODE_JS = """
function fmtUp(s){s=Math.max(0,Math.floor(s||0));var d=Math.floor(s/86400),h=Math.floor(s%86400/3600),m=Math.floor(s%3600/60),sec=s%60;var p=[];if(d)p.push(d+' 天');if(h||d)p.push(h+' 小时');if(m||h||d)p.push(m+' 分');p.push(sec+' 秒');return p.join(' ');}
async function refreshNode(){
  var pill=document.getElementById('pill'),txt=document.getElementById('pillText');
  try{
    var r=await fetch('/_singbox-status',{cache:'no-store'});
    if(!r.ok)throw new Error('HTTP '+r.status);
    var j=await r.json();
    if(j.singbox==='running'){pill.className='pill on';txt.textContent='运行中';}
    else if(j.singbox==='starting'){pill.className='pill warn';txt.textContent='启动中';}
    else if(j.singbox==='disabled'){pill.className='pill';txt.textContent='节点未启用';}
    else{throw new Error('bad state');}
    document.getElementById('nodeVer').textContent=j.version?('sing-box '+j.version):'';
    document.getElementById('nodeUp').textContent=(j.uptimeSeconds!=null)?('已运行 '+fmtUp(j.uptimeSeconds)):'';
  }catch(e){
    pill.className='pill off';txt.textContent='未响应';
    document.getElementById('nodeVer').textContent='';
    document.getElementById('nodeUp').textContent='';
  }
}
refreshNode();
setInterval(refreshNode,30000);
"""

PAGE_TEMPLATE = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title_tag}</title>
<meta name="briefing-date" content="{date}">
<meta name="briefing-summary" content="{summary_attr}">
<style>{css}</style>
</head>
<body>
<div class="wrap">
<a class="back" href="../index.html">&larr; 返回目录</a>
<header>
<h1>{h1}</h1>
<p class="meta">{date_zh}（{weekday}）&middot; 美股科技股与 AI 晚间简报</p>
</header>
<article>
{body}
</article>
<footer>
以上基于公开信息，不构成投资建议。
</footer>
</div>
</body>
</html>
"""

INDEX_TEMPLATE = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>揽月深水夜航</title>
<style>{css}</style>
</head>
<body>
<div class="wrap">
<header>
<h1>揽月深水夜航</h1>
<p class="meta">收盘后的科技股与 AI 判断</p>
<p class="meta">揽月深水夜航是一个聚焦美股科技股与 AI 的晚间判断记录站点。每日约 19:58 更新，在噪声退去之后，梳理关键信号、可能性判断、触发条件与已确认事实。不追热点，不搬运结论，只把白天被淹没的暗线捞上来，留下可复盘的晚间判断札记。</p>
<p class="meta">每日约 19:58（新加坡时间）更新 &middot; 共 {count} 期 &middot; 基于公开信息，不构成投资建议</p>
</header>

<section class="hero">
<span class="tag">最新一期 &middot; {latest_date_zh}（{latest_weekday}）</span>
<h2>{hero_headline}</h2>
{hero_points}
<a class="more" href="briefs/{latest_date}.html">阅读全文 &rarr;</a>
</section>

{months}

<section class="month">
<p class="meta"><a href="archive.html">档案检索与关键日历：查往期简报与研报，看接下来盯什么 &rarr;</a></p>
<h2>揽月深水研析 · 精选研报分析</h2>
<a class="entry" href="research/index.html"><span class="d">栏目</span><span class="s">外资研报精选解读：研报正文为主，视频解读为辅</span></a>
</section>

<footer>
以上基于公开信息，不构成投资建议。<br>
bigpool-site &middot; 简报合集由 build_briefs.py 生成。
</footer>
</div>
</body>
</html>
"""


# ---------------- Markdown 转 HTML（标准库手写，覆盖简报实际用到的语法）----------------

def esc(s):
    return html.escape(s, quote=False)


INLINE_RE = re.compile(r"(\*\*.+?\*\*|\*[^*\n]+?\*|`[^`\n]+?`|\[[^\]]+\]\([^)\s]+\))")


def inline(s):
    """行内：**加粗**、*斜体*、`代码`、[文字](链接)。"""
    out = []
    for part in INLINE_RE.split(esc(s)):
        if len(part) >= 4 and part.startswith("**") and part.endswith("**"):
            out.append("<strong>" + part[2:-2] + "</strong>")
        elif len(part) >= 2 and part.startswith("*") and part.endswith("*"):
            out.append("<em>" + part[1:-1] + "</em>")
        elif len(part) >= 2 and part.startswith("`") and part.endswith("`"):
            out.append("<code>" + part[1:-1] + "</code>")
        elif part.startswith("[") and "](" in part and part.endswith(")"):
            text, url = part[1:].split("](", 1)
            out.append('<a href="' + url[:-1] + '">' + text + "</a>")
        else:
            out.append(part)
    return "".join(out)


def _split_row(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _is_sep_row(line):
    cells = _split_row(line)
    return bool(cells) and all(re.match(r"^:?-+:?$", c) for c in cells)


def md_to_html(md_text):
    lines = md_text.splitlines()
    out = []
    para = []

    def flush_para():
        if para:
            out.append("<p>" + inline(" ".join(x.strip() for x in para)) + "</p>")
            para.clear()

    i, n = 0, len(lines)
    while i < n:
        line = lines[i]
        s = line.strip()
        if not s:
            flush_para()
            i += 1
            continue
        m = re.match(r"^(#{1,4})\s+(.*)$", s)
        if m:
            flush_para()
            lvl = len(m.group(1))
            out.append("<h%d>%s</h%d>" % (lvl, inline(m.group(2).strip()), lvl))
            i += 1
            continue
        if s in ("---", "***", "___"):
            flush_para()
            out.append("<hr>")
            i += 1
            continue
        if s.startswith("```"):
            flush_para()
            buf = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            i += 1
            out.append("<pre><code>" + esc("\n".join(buf)) + "</code></pre>")
            continue
        if s.startswith(">"):
            flush_para()
            items = []
            while i < n and lines[i].strip().startswith(">"):
                items.append("<p>" + inline(lines[i].strip()[1:].strip()) + "</p>")
                i += 1
            out.append("<blockquote>" + "".join(items) + "</blockquote>")
            continue
        if s.startswith("|") and i + 1 < n and _is_sep_row(lines[i + 1]):
            flush_para()
            header = _split_row(s)
            rows = []
            i += 2
            while i < n and lines[i].strip().startswith("|"):
                rows.append(_split_row(lines[i].strip()))
                i += 1
            th = "".join("<th>" + inline(c) + "</th>" for c in header)
            tb = "".join(
                "<tr>" + "".join("<td>" + inline(c) + "</td>" for c in r) + "</tr>"
                for r in rows
            )
            out.append(
                '<div class="table-wrap"><table><thead><tr>'
                + th
                + "</tr></thead><tbody>"
                + tb
                + "</tbody></table></div>"
            )
            continue
        m = re.match(r"^[-*]\s+(.*)$", s)
        if m:
            flush_para()
            items = []
            while i < n:
                mm = re.match(r"^[-*]\s+(.*)$", lines[i].strip())
                if not mm:
                    break
                items.append("<li>" + inline(mm.group(1).strip()) + "</li>")
                i += 1
            out.append("<ul>" + "".join(items) + "</ul>")
            continue
        m = re.match(r"^\d+[.)]\s+(.*)$", s)
        if m:
            flush_para()
            items = []
            while i < n:
                mm = re.match(r"^\d+[.)]\s+(.*)$", lines[i].strip())
                if not mm:
                    break
                items.append("<li>" + inline(mm.group(1).strip()) + "</li>")
                i += 1
            out.append("<ol>" + "".join(items) + "</ol>")
            continue
        para.append(s)
        i += 1
    flush_para()
    return "\n".join(out)


# ---------------- 摘要提取 ----------------

CONCLUSION_KEYS = ("结论先行", "结论先说", "先说结论", "verdict", "可能性")


def _sections(md_text):
    """切成 [(标题或None, 级别, 正文行)]。"""
    secs = []
    cur = [None, 0, []]
    for line in md_text.splitlines():
        m = re.match(r"^(#{1,4})\s+(.*)$", line.strip())
        if m:
            secs.append(tuple(cur))
            cur = [m.group(2).strip(), len(m.group(1)), []]
        else:
            cur[2].append(line)
    secs.append(tuple(cur))
    return secs


def _clean_text(s):
    s = re.sub(r"\*\*(.+?)\*\*", r"\1", s)
    s = re.sub(r"\*([^*]+?)\*", r"\1", s)
    s = re.sub(r"`([^`]+?)`", r"\1", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    return s.strip()


def _truncate(s, n=72):
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


def _first_text(lines):
    """取一段正文里第一条有实质内容的行（跳过引用、表格、分隔线）。"""
    for raw in lines:
        s = raw.strip()
        if not s or s.startswith(">") or s.startswith("|") or s in ("---", "***"):
            continue
        m = re.match(r"^[-*]\s+(.*)$", s) or re.match(r"^\d+[.)]\s+(.*)$", s)
        if m:
            return _clean_text(m.group(1))
        return _clean_text(s)
    return ""


def extract_summary(md_text):
    """目录用的一句话：优先取结论小节的标题后半句，其次取该节首条内容。"""
    secs = _sections(md_text)
    for heading, _lvl, body in secs:
        if heading and any(k in heading for k in CONCLUSION_KEYS):
            parts = re.split(r"[：:]", heading, maxsplit=1)
            if len(parts) == 2 and len(parts[1].strip()) >= 20:
                return _truncate(_clean_text(parts[1]))
            text = _first_text(body)
            if text:
                return _truncate(text)
    for _heading, _lvl, body in secs:
        text = _first_text(body)
        if text:
            return _truncate(text)
    return ""


def extract_hero(md_text):
    """最新一期首页摘要：(标题句, [要点1, 要点2])。"""
    secs = _sections(md_text)
    for heading, _lvl, body in secs:
        if heading and any(
            k in heading for k in ("结论先行", "结论先说", "先说结论", "verdict")
        ):
            headline = ""
            parts = re.split(r"[：:]", heading, maxsplit=1)
            if len(parts) == 2 and parts[1].strip():
                headline = _clean_text(parts[1])
            bullets = [
                _clean_text(line.strip()[2:].strip())
                for line in body
                if line.strip().startswith("- ")
            ]
            if not bullets:
                first = _first_text(body)
                bullets = [first] if first else []
            if not headline and bullets:
                headline = _truncate(bullets[0], 60)
                bullets = bullets[1:]
            return headline, [_truncate(b, 150) for b in bullets[:2]]
    summary = extract_summary(md_text)
    return summary, []


# ---------------- 源文件收集 ----------------

def _date_from_name(name):
    m = re.search(r"(\d{4}-\d{2}-\d{2})", name)
    return m.group(1) if m else None


def _extract_memory_briefing(path, date_str):
    """从记忆文件里抽一期简报：取“19:58 美股科技/AI晚间简报”一节的要点列表。
    抽不出完整内容（少于 3 条要点）时返回 None。"""
    if not path.exists():
        return None
    lines = path.read_text(encoding="utf-8").splitlines()
    start = None
    for idx, line in enumerate(lines):
        if line.startswith("## ") and "晚间简报" in line:
            start = idx
            break
    if start is None:
        return None
    bullets = []
    for line in lines[start + 1 :]:
        s = line.strip()
        if s.startswith("## "):
            break
        if s.startswith("- "):
            bullets.append(s[2:].strip())
    if len(bullets) < 3:
        return None
    d = datetime.date.fromisoformat(date_str)
    date_zh = "%d年%d月%d日" % (d.year, d.month, d.day)
    weekday = "周" + WEEKDAYS[d.weekday()]
    md = "# 美股科技股与 AI 晚间简报 — %s（%s，新加坡时间约19:58）\n\n" % (
        date_zh,
        weekday,
    )
    md += "\n".join("- " + b for b in bullets)
    md += "\n\n本期为当日简报的精简记录。\n"
    return md


def collect_sources(extra_files):
    """返回 [(日期, md正文, 来源说明)]，按日期升序。"""
    found = {}
    for directory in (BRIEFS_DIR, HIDDEN_DIR):
        if not directory.exists():
            continue
        for path in sorted(directory.glob("*.md")):
            date_str = _date_from_name(path.name)
            if date_str and date_str not in found:
                found[date_str] = (
                    path.read_text(encoding="utf-8"),
                    "briefs" if directory == BRIEFS_DIR else "hidden_files",
                )
    mem_md = _extract_memory_briefing(MEMORY_DIR / "2026-12-05.md", "2026-12-05")
    if mem_md and "2026-12-05" not in found:
        found["2026-12-05"] = (mem_md, "memory/2026-12-05.md（精简记录）")
    for extra in extra_files:
        path = Path(extra)
        date_str = _date_from_name(path.name)
        if not date_str:
            print("跳过 %s：文件名里没有 YYYY-MM-DD 日期" % path, file=sys.stderr)
            continue
        found[date_str] = (path.read_text(encoding="utf-8"), str(path))
    return sorted(found.items())


# ---------------- 页面生成 ----------------

def _date_parts(date_str):
    d = datetime.date.fromisoformat(date_str)
    date_zh = "%d年%d月%d日" % (d.year, d.month, d.day)
    weekday = "周" + WEEKDAYS[d.weekday()]
    return d, date_zh, weekday


def _h1_of(md_text, date_str):
    """取 md 的第一个 H1 作页内标题，去掉内部用语“底稿”。"""
    for line in md_text.splitlines():
        m = re.match(r"^#\s+(.*)$", line.strip())
        if m:
            return m.group(1).replace("底稿", "").strip()
    _d, date_zh, _w = _date_parts(date_str)
    return "%s 晚间简报" % date_zh


def _strip_first_h1(md_text):
    lines = md_text.splitlines()
    for idx, line in enumerate(lines):
        if re.match(r"^#\s+", line.strip()):
            return "\n".join(lines[:idx] + lines[idx + 1 :])
    return md_text


def build_page(date_str, md_text):
    _d, date_zh, weekday = _date_parts(date_str)
    h1 = _h1_of(md_text, date_str)
    summary = extract_summary(md_text)
    body = md_to_html(_strip_first_h1(md_text))
    page = PAGE_TEMPLATE.format(
        title_tag="%s 晚间简报 — 美股科技股与 AI 晚间简报" % date_zh,
        date=date_str,
        summary_attr=html.escape(summary, quote=True),
        css=CSS,
        h1=esc(h1),
        date_zh=date_zh,
        weekday=weekday,
        body=body,
    )
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUT_DIR / ("%s.html" % date_str)
    out_path.write_text(page, encoding="utf-8")
    return {
        "date": date_str,
        "date_zh": date_zh,
        "weekday": weekday,
        "summary": summary,
        "md": md_text,
    }


def _read_page_meta(path):
    text = path.read_text(encoding="utf-8")
    date_m = re.search(r'<meta name="briefing-date" content="([^"]+)">', text)
    sum_m = re.search(r'<meta name="briefing-summary" content="([^"]*)">', text)
    if not date_m:
        return None
    date_str = date_m.group(1)
    _d, date_zh, weekday = _date_parts(date_str)
    return {
        "date": date_str,
        "date_zh": date_zh,
        "weekday": weekday,
        "summary": html.unescape(sum_m.group(1)) if sum_m else "",
        "md": None,
    }


def build_index(briefings):
    briefings = sorted(briefings, key=lambda b: b["date"], reverse=True)
    latest = briefings[0]
    if latest.get("md"):
        headline, points = extract_hero(latest["md"])
    else:
        headline, points = latest["summary"], []
    if not headline:
        headline = latest["summary"]
    hero_points = ""
    if points:
        hero_points = "<ul>\n" + "\n".join(
            "<li>" + inline(p) + "</li>" for p in points
        ) + "\n</ul>"
    months = {}
    for b in briefings:
        key = "%s年%s月" % (b["date"][:4], int(b["date"][5:7]))
        months.setdefault(key, []).append(b)
    month_html = []
    for month in sorted(months, reverse=True):
        entries = []
        for b in months[month]:
            entries.append(
                '<a class="entry" href="briefs/%s.html">'
                '<span class="d">%s（%s）</span>'
                '<span class="s">%s</span></a>'
                % (
                    b["date"],
                    b["date_zh"],
                    b["weekday"],
                    esc(b["summary"]) or "晚间简报",
                )
            )
        month_html.append(
            '<section class="month"><h2>%s</h2>\n%s\n</section>' % (month, "\n".join(entries))
        )
    index = INDEX_TEMPLATE.format(
        css=CSS,
        count=len(briefings),
        latest_date=latest["date"],
        latest_date_zh=latest["date_zh"],
        latest_weekday=latest["weekday"],
        hero_headline=esc(headline),
        hero_points=hero_points,
        months="\n".join(month_html),
    )
    (ROOT / "index.html").write_text(index, encoding="utf-8")
    return latest


def main(argv):
    index_only = "--index-only" in argv
    extra_files = [a for a in argv if not a.startswith("--")]
    briefings = []
    if index_only:
        for path in sorted(OUT_DIR.glob("*.html")):
            meta = _read_page_meta(path)
            if meta:
                briefings.append(meta)
        if not briefings:
            print("briefs/ 下没有已生成的简报页，无法生成首页。", file=sys.stderr)
            return 1
        print("只重新生成首页，共 %d 期。" % len(briefings))
    else:
        sources = collect_sources(extra_files)
        for date_str, (md_text, src) in sources:
            briefings.append(build_page(date_str, md_text))
            print("生成 briefs/%s.html（来源：%s）" % (date_str, src))
    latest = build_index(briefings)
    print("生成 index.html，最新一期：%s，目录共 %d 期。" % (latest["date"], len(briefings)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
