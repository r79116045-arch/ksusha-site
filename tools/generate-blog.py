#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate static HTML pages for blog posts from blog/posts.json.

Usage:
    python3 tools/generate-blog.py

For each post in posts.json creates blog/<id>.html with:
- unique permanent URL
- individual <title>, <meta description>, canonical, Open Graph
- static H1 + full HTML content rendered server-side (no JS fetch)
- preserved visual style of blog/post.html

Run after editing posts.json, then commit generated pages.
"""
import html
import json
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POSTS_JSON = ROOT / 'blog' / 'posts.json'
SITE = 'https://ксения-журавлева.рф'
MAX_URL = 'https://max.ru/u/f9LHodD0cOJnYUckjnjMIWRd4BRZjpHC8x4KgVX70Wb7jH5Mb-KHRMtN0Is'
TG = 'https://t.me/zhuravleva_mind'
EMAIL = 'zhuravleva_mind@mail.ru'

MONTHS = ['января', 'февраля', 'марта', 'апреля', 'мая', 'июня',
          'июля', 'августа', 'сентября', 'октября', 'ноября', 'декабря']


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def date_ru(iso: str) -> str:
    d = datetime.strptime(iso, '%Y-%m-%d')
    return f'{d.day} {MONTHS[d.month - 1]} {d.year}'


def inline_md(s: str) -> str:
    """Bold/italic/links inline, then escape (order: escape first, then markup)."""
    s = esc(s)
    s = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', s)
    s = re.sub(r'(?<!\*)\*([^*\n]+?)\*(?!\*)', r'<em>\1</em>', s)
    return s


def md_to_html(md: str, title: str = '') -> str:
    """Minimal Markdown -> HTML, compatible with the existing post.html renderer
    but producing well-formed blocks (paragraphs, ul, ol, blockquote, h1-h3).
    A leading '# Title' equal to the article title is dropped (H1 already
    rendered in the hero); any other '# ' is downgraded to h2 to avoid
    duplicate H1 on the page."""
    out = []
    i = 0
    lines = md.splitlines()

    def flush_par(buf):
        if buf:
            out.append('<p>' + ' '.join(buf) + '</p>')
            buf.clear()

    para = []
    while i < len(lines):
        line = lines[i].rstrip()
        m = re.match(r'^(#{1,3})\s+(.*)$', line)
        if m:
            flush_par(para)
            lvl = len(m.group(1))
            text = m.group(2)
            if lvl == 1 and title and text.strip().lower() == title.strip().lower():
                i += 1
                continue
            if lvl == 1:
                lvl = 2
            out.append(f'<h{lvl}>{inline_md(text)}</h{lvl}>')
        elif re.match(r'^[-*]\s+', line):
            flush_par(para)
            items = []
            while i < len(lines) and re.match(r'^[-*]\s+', lines[i].rstrip()):
                items.append('<li>' + inline_md(re.sub(r'^[-*]\s+', '', lines[i].rstrip())) + '</li>')
                i += 1
            out.append('<ul>' + ''.join(items) + '</ul>')
            continue
        elif re.match(r'^\d+\.\s+', line):
            flush_par(para)
            items = []
            while i < len(lines) and re.match(r'^\d+\.\s+', lines[i].rstrip()):
                items.append('<li>' + inline_md(re.sub(r'^\d+\.\s+', '', lines[i].rstrip())) + '</li>')
                i += 1
            out.append('<ol>' + ''.join(items) + '</ol>')
            continue
        elif line.startswith('>'):
            flush_par(para)
            quote = []
            while i < len(lines) and lines[i].rstrip().startswith('>'):
                quote.append(inline_md(lines[i].rstrip().lstrip('> ')))
                i += 1
            out.append('<blockquote>' + '<br>'.join(quote) + '</blockquote>')
            continue
        elif line.strip() == '':
            flush_par(para)
        else:
            para.append(inline_md(line))
        i += 1
    flush_par(para)
    return '\n'.join(out)


TEMPLATE = """<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title} — Ксения Журавлёва</title>
<meta name="description" content="{excerpt}">
<meta name="robots" content="index, follow">
<link rel="canonical" href="{url}">
<meta property="og:type" content="article">
<meta property="og:title" content="{og_title}">
<meta property="og:description" content="{excerpt}">
<meta property="og:url" content="{url}">
<meta property="og:locale" content="ru_RU">
<meta name="twitter:card" content="summary">
<link rel="icon" type="image/png" href="../ksusha-logo.png">
<link href="../fonts/fonts-local.css" rel="stylesheet">
<style>
  *,*::before,*::after{{box-sizing:border-box;margin:0;padding:0}}
  html{{scroll-behavior:smooth}}
  body{{font-family:'Inter',-apple-system,sans-serif;font-weight:400;font-size:17px;line-height:1.7;color:#3D3929;background:#FDFAF5;-webkit-font-smoothing:antialiased}}
  h1,h2,h3,.serif{{font-family:'Playfair Display',Georgia,serif;font-weight:600;line-height:1.25}}

  nav{{position:fixed;top:0;left:0;right:0;z-index:100;background:rgba(253,250,245,0.92);backdrop-filter:blur(12px);border-bottom:1px solid rgba(160,147,125,0.15);padding:0 24px}}
  .nav-inner{{max-width:1120px;margin:0 auto;display:flex;align-items:center;height:64px}}
  .nav-logo{{font-family:'Playfair Display',serif;font-size:22px;font-weight:600;color:#3D3929;text-decoration:none;display:flex;align-items:center;gap:8px;flex-shrink:0}}
  .nav-logo img{{width:auto;height:52px;object-fit:contain}}
  .nav-right{{display:flex;align-items:center;gap:20px;margin-left:auto}}
  .nav-links{{display:flex;gap:20px;list-style:none;align-items:center}}
  .nav-links a{{text-decoration:none;color:#5C5540;font-size:14px;font-weight:450;transition:color 0.2s}}
  .nav-links a:hover{{color:#8B6F5C}}
  .burger{{display:none;flex-direction:column;gap:5px;cursor:pointer;z-index:101;background:none;border:none;padding:8px}}
  .burger span{{display:block;width:24px;height:2px;background:#3D3929;border-radius:2px;transition:all 0.3s}}
  .burger.active span:nth-child(1){{transform:rotate(45deg) translate(5px,5px)}}
  .burger.active span:nth-child(2){{opacity:0}}
  .burger.active span:nth-child(3){{transform:rotate(-45deg) translate(5px,-5px)}}

  .btn{{display:inline-flex;align-items:center;justify-content:center;padding:12px 28px;border-radius:999px;font-family:'Inter',sans-serif;font-size:15px;font-weight:500;text-decoration:none;cursor:pointer;transition:all 0.25s;border:none;white-space:nowrap}}
  .btn-primary{{background:#8B6F5C;color:#fff;box-shadow:0 2px 12px rgba(139,111,92,0.25)}}
  .btn-primary:hover{{background:#7A5F4D;transform:translateY(-1px);box-shadow:0 4px 20px rgba(139,111,92,0.35)}}

  .article-hero{{padding:120px 24px 40px;background:linear-gradient(135deg,#FDFAF5 0%,#E8D5C4 50%,#C4D7C120 100%);text-align:center}}
  .article-hero .back{{font-size:14px;color:#8B6F5C;text-decoration:none;margin-bottom:16px;display:inline-block}}
  .article-hero .back:hover{{text-decoration:underline}}
  .article-hero h1{{font-size:clamp(28px,4.5vw,44px);color:#3D3929;max-width:800px;margin:0 auto 16px}}
  .article-hero .meta{{font-size:14px;color:#A0937D;display:flex;gap:16px;justify-content:center;flex-wrap:wrap}}
  .article-hero .meta .tag{{background:rgba(196,215,193,0.4);color:#3D5A3E;padding:3px 10px;border-radius:999px;font-size:12px;font-weight:500}}

  .article-body{{max-width:720px;margin:0 auto;padding:48px 24px 64px}}
  .article-body p{{margin-bottom:20px;color:#3D3929}}
  .article-body h2{{font-size:26px;color:#3D3929;margin:40px 0 16px}}
  .article-body h3{{font-size:20px;color:#3D3929;margin:28px 0 12px}}
  .article-body ul,.article-body ol{{margin:0 0 20px 24px}}
  .article-body li{{margin-bottom:8px}}
  .article-body blockquote{{border-left:4px solid #C4D7C1;padding-left:20px;margin:24px 0;font-style:italic;color:#5C5540}}
  .article-body img{{max-width:100%;border-radius:16px;margin:24px 0}}
  .article-body .highlight{{background:#FDF3EC;padding:20px 24px;border-radius:16px;margin:24px 0}}
  .article-body .highlight p:last-child{{margin-bottom:0}}

  .article-nav{{max-width:720px;margin:0 auto;padding:0 24px 48px;display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap}}
  .article-nav a{{font-size:14px;color:#8B6F5C;text-decoration:none;border:1.5px solid rgba(139,111,92,0.3);border-radius:999px;padding:10px 20px;transition:all 0.2s}}
  .article-nav a:hover{{background:rgba(139,111,92,0.06);border-color:#8B6F5C}}

  .article-footer{{max-width:720px;margin:0 auto;padding:0 24px 64px;text-align:center}}
  .article-footer .cta-box{{background:#fff;border:1px solid rgba(160,147,125,0.15);border-radius:20px;padding:32px 24px;box-shadow:0 2px 12px rgba(139,111,92,0.04)}}
  .article-footer .cta-box h3{{font-size:22px;margin-bottom:8px}}
  .article-footer .cta-box p{{font-size:15px;color:#5C5540;margin-bottom:20px}}

  footer{{background:#3D3929;color:#C4BDB0;padding:56px 24px 32px;font-size:14px}}
  footer .container{{max-width:960px;margin:0 auto}}
  .footer-grid{{display:grid;grid-template-columns:2fr 1fr 1fr;gap:48px;margin-bottom:40px}}
  .footer-brand h3{{font-family:'Playfair Display',serif;font-size:22px;color:#FDFAF5;margin-bottom:8px}}
  footer a{{color:#C4BDB0;text-decoration:none;transition:color 0.2s}}
  footer a:hover{{color:#FDFAF5}}
  .footer-links{{list-style:none;display:flex;flex-direction:column;gap:8px}}
  .footer-links h4{{color:#FDFAF5;margin-bottom:8px;font-size:13px;text-transform:uppercase;letter-spacing:0.05em}}
  .footer-bottom{{border-top:1px solid rgba(255,255,255,0.08);padding-top:20px;display:flex;justify-content:space-between;flex-wrap:wrap;gap:12px;font-size:13px}}

  @media(max-width:640px){{
    .article-hero{{padding:100px 20px 32px}}
    .article-hero h1{{font-size:24px}}
    .article-body{{padding:32px 20px 48px}}
    .article-body h2{{font-size:22px}}
    .nav-links{{display:none;position:fixed;top:64px;left:0;right:0;background:rgba(253,250,245,0.96);backdrop-filter:blur(12px);flex-direction:column;padding:24px;gap:16px;border-bottom:1px solid rgba(160,147,125,0.15);align-items:stretch}}
    .nav-links.open{{display:flex}}
    .nav-links a{{font-size:16px;padding:8px 0}}
    .burger{{display:flex}}
    .footer-grid{{grid-template-columns:1fr;gap:24px}}
  }}
</style>
</head>
<body>

<nav>
  <div class="nav-inner">
    <a href="../index.html" class="nav-logo"><img src="../ksusha-logo.webp" alt="" width="52" height="72">Ксения Журавлёва</a>
    <div class="nav-right">
    <button class="burger" id="burger" onclick="document.getElementById('navMenu').classList.toggle('open');this.classList.toggle('active')" aria-label="Меню"><span></span><span></span><span></span></button>
    <ul class="nav-links" id="navMenu">
      <li><a href="../index.html">Главная</a></li>
      <li><a href="index.html">Блог</a></li>
      <li><a href="../index.html#about">Обо мне</a></li>
      <li><a href="{max_url}" class="btn btn-primary" style="padding:10px 24px;font-size:14px;font-weight:600;color:#fff">Записаться</a></li>
    </ul>
    </div>
  </div>
</nav>

<header class="article-hero">
  <a href="index.html" class="back">← Назад к блогу</a>
  <h1>{title}</h1>
  <div class="meta">
    <span>{date}</span>
    {tags}
  </div>
</header>

<article class="article-body">
{body}
</article>

<div class="article-nav">
  <a href="index.html">← Все статьи</a>
  {next_link}
</div>

<div class="article-footer">
  <div class="cta-box">
    <h3>Хотите обсудить эту тему лично?</h3>
    <p>Первая консультация — 2 000 ₽ с предоплатой 50%. Просто познакомимся и поймём, ваше это или нет.</p>
    <a href="{max_url}" class="btn btn-primary">Записаться</a>
  </div>
</div>

<footer>
  <div class="container">
    <div class="footer-grid">
      <div class="footer-brand"><h3>Ксения Журавлёва</h3><p>Психолог (индивидуальные и семейные консультации). Помогаю людям и парам находить общий язык — с собой и друг с другом.</p></div>
      <div><ul class="footer-links"><h4>Страницы</h4><li><a href="../index.html">Главная</a></li><li><a href="index.html">Блог</a></li><li><a href="../index.html#about">Обо мне</a></li></ul></div>
      <div><ul class="footer-links"><h4>Связь</h4><li><a href="{tg}">Telegram</a></li><li><a href="{max_url}" target="_blank">MAX</a></li><li><a href="mailto:{email}">{email}</a></li></ul></div>
    </div>
    <div class="footer-bottom"><span>© Ксения Журавлёва, 2026</span><span>Все права защищены</span></div>
  </div>
</footer>

<script>
document.querySelectorAll('#navMenu a').forEach(a=>a.addEventListener('click',()=>{{document.getElementById('navMenu').classList.remove('open');document.getElementById('burger').classList.remove('active')}}));
</script>
</body>
</html>
"""


def main() -> int:
    data = json.loads(POSTS_JSON.read_text(encoding='utf-8'))
    posts = data.get('posts', data)
    if not posts:
        print('No posts in posts.json', file=sys.stderr)
        return 1

    out_dir = ROOT / 'blog'
    out_dir.mkdir(exist_ok=True)
    generated = []
    for idx, p in enumerate(posts):
        post_id = p['id']
        url = f'{SITE}/blog/{post_id}.html'
        body = md_to_html(p.get('body') or p.get('excerpt', ''), title=p['title'])
        tags = ''.join(
            f'<span class="tag">{esc(t)}</span>' for t in (p.get('tags') or []))
        prev_post = posts[idx - 1] if idx > 0 else None
        if prev_post:
            next_link = (f'<a href="{esc(prev_post["id"])}.html">Следующая: '
                         f'{esc(prev_post["title"])} →</a>')
        else:
            next_link = '<a href="index.html">Все статьи →</a>'
        page = TEMPLATE.format(
            title=esc(p['title']),
            og_title=esc(p['title']),
            excerpt=esc(p.get('excerpt', '')),
            url=url,
            date=date_ru(p['date']),
            tags=tags,
            body=body,
            next_link=next_link,
            max_url=MAX_URL,
            tg=TG,
            email=EMAIL,
        )
        (out_dir / f'{post_id}.html').write_text(page, encoding='utf-8')
        generated.append(f'{post_id}.html')
        print(f'generated: blog/{post_id}.html ({len(page)} bytes)')

    print(f'OK: {len(generated)} pages')
    return 0


if __name__ == '__main__':
    sys.exit(main())
