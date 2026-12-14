#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Local SEO/technical checks for the static site (run BEFORE deploy).

Usage: python3 tools/test-seo.py
Exit code 0 = all checks passed.
"""
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = 'https://ксения-журавлева.рф'

FAIL = 0
WARN = 0


def check(ok: bool, msg: str, warn: bool = False):
    global FAIL, WARN
    mark = 'WARN ' if warn else 'FAIL '
    if ok:
        print(f'  ok   {msg}')
    elif warn:
        WARN += 1
        print(f'  {mark}{msg}')
    else:
        FAIL += 1
        print(f'  {mark}{msg}')


def read(p: str) -> str:
    return (ROOT / p).read_text(encoding='utf-8')


def html_of(p: str) -> str:
    return read(p)


INDEXABLE = [
    'index.html',
    'individualnaya-konsultaciya-psihologa/index.html',
    'semeynyy-psiholog-online/index.html',
    'esli-partner-ne-hochet-idti-k-psihologu/index.html',
    'emotsionalnaya-zavisimost-i-sozavisimost/index.html',
    'blog/index.html',
    'blog/kak-ponyat-chto-nuzhen-psiholog.html',
    'blog/granicy-v-otnosheniyah.html',
    'blog/trevoga-kak-ee-ponimat.html',
    'ksusha-sertifikat.html',
    'ksusha-dnevnik-chuvstv.html',
]

print('== 0. Admin removed ==')
check(not (ROOT / 'admin').exists(), 'admin/ directory removed')
check(not (ROOT / 'blog/admin.html').exists(), 'blog/admin.html removed')
admin_refs = []
for p in ['index.html'] + INDEXABLE + ['blog/post.html', '404.html']:
    src = html_of(p)
    for ref in re.findall(r'["\']([^"\']*admin[^"\']*)["\']', src, re.I):
        admin_refs.append(f'{p}: {ref}')
check(not admin_refs, f'no links to admin pages ({admin_refs[:3]})')

print('== 1. HTML basics ==')
for p in INDEXABLE + ['blog/post.html', '404.html']:
    src = html_of(p)
    check(src.count('<html') == 1 and src.count('</html>') == 1, f'{p}: single html open/close')
    check('<title>' in src and '</title>' in src, f'{p}: title present')
    check(src.count('<body') == 1 and src.count('</body>') == 1, f'{p}: single body')
    if '<script type="application/ld+json">' in src:
        for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', src, re.S):
            try:
                json.loads(b)
                check(True, f'{p}: JSON-LD valid')
            except Exception as e:
                check(False, f'{p}: JSON-LD invalid: {e}')

print('== 2. Canonical ==')
for p in INDEXABLE:
    src = html_of(p)
    m = re.search(r'<link rel="canonical" href="([^"]+)"', src)
    check(bool(m), f'{p}: canonical present')
    if m:
        href = m.group(1)
        check(href.startswith(SITE + '/'), f'{p}: canonical is absolute HTTPS ({href})')
# post.html (legacy redirect) must be noindex and NOT in sitemap
src = html_of('blog/post.html')
check('noindex' in re.search(r'<meta name="robots" content="([^"]*)"', src).group(1),
      'blog/post.html: meta robots noindex')
m = re.search(r'<link rel="canonical" href="([^"]+)"', src)
check(m and m.group(1) == SITE + '/blog/', 'blog/post.html: canonical -> /blog/')

print('== 3. Sitemap ==')
ns = {'s': 'http://www.sitemaps.org/schemas/sitemap/0.9'}
tree = ET.parse(str(ROOT / 'sitemap.xml'))
urls = [u.findtext('s:loc', namespaces=ns) for u in tree.getroot()]
check(len(urls) == 11, f'sitemap: 11 URLs (got {len(urls)})')
for u in urls:
    check(u.startswith(SITE + '/'), f'sitemap: absolute HTTPS {u}')
    path = u[len(SITE):].lstrip('/') or 'index.html'
    if path.endswith('/'):
        path += 'index.html'
    check((ROOT / path).is_file(), f'sitemap: file exists for {u}')

print('== 4. robots.txt ==')
rb = read('robots.txt')
check('Sitemap: ' + SITE + '/sitemap.xml' in rb, 'robots: Sitemap directive')
check('admin' not in rb.lower(), 'robots: no admin directives (pages removed)')
check('Sitemap: ' + SITE + '/sitemap.xml' in rb, 'robots: Sitemap directive present')
check('Disallow: /blog/post.html' not in rb, 'robots: post.html NOT blocked (must see noindex)')

print('== 5. Article URLs ==')
for slug in ['kak-ponyat-chto-nuzhen-psiholog', 'granicy-v-otnosheniyah', 'trevoga-kak-ee-ponimat']:
    p = f'blog/{slug}.html'
    src = html_of(p)
    check((ROOT / p).is_file(), f'{p}: exists')
    check(f'<title>' in src and 'Ксения Журавлёва</title>' in src, f'{p}: title')
    check(re.search(r'<meta name="description" content="[^"]+"', src) is not None, f'{p}: description')
    check('<h1>' in src, f'{p}: H1')
    check(f'rel="canonical" href="{SITE}/{p}"' in src, f'{p}: canonical to itself')
    check('property="og:type" content="article"' in src, f'{p}: OG article')

print('== 6. Duplicates ==')
canons = []
titles = []
for p in INDEXABLE:
    src = html_of(p)
    canons.append(re.search(r'<link rel="canonical" href="([^"]+)"', src).group(1))
    titles.append(re.search(r'<title>([^<]*)</title>', src).group(1))
check(len(set(canons)) == len(canons), f'canonicals unique: {len(set(canons))}/{len(canons)}')
check(len(set(titles)) == len(titles), f'titles unique: {len(set(titles))}/{len(titles)}')
# http/https duplicates cannot exist in static files; canonical handles server-level dupes

print('== 7. Schema.org ==')
for page in ['index.html', 'individualnaya-konsultaciya-psihologa/index.html', 'semeynyy-psiholog-online/index.html']:
    src = html_of(page)
    blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', src, re.S)
    check(len(blocks) == 1, f'{page}: exactly 1 JSON-LD block')
    if blocks:
        d = json.loads(blocks[0])
        types = [n.get('@type') for n in d.get('@graph', [])]
        check('FAQPage' in types, f'{page}: JSON-LD has FAQPage (types {types})')
        faq = next(n for n in d['@graph'] if n.get('@type') == 'FAQPage')
        visible = re.findall(r'class="faq-q"[^>]*>([^<]+)</button>', src)
        check([q['name'] for q in faq['mainEntity']] == visible,
              f'{page}: FAQ JSON-LD matches visible ({len(visible)} items)')
        for svc in [n for n in d['@graph'] if n.get('@type') == 'Service']:
            offers = svc.get('offers')
            if isinstance(offers, list):
                prices = [o['price'] for o in offers]
            else:
                prices = [offers['price']]
            check(all(p in ('2000', '3000', '7000', '11000') for p in prices),
                  f'{page}: service prices {prices}')

print('== 8. Links ==')
all_src = {}
for p in ['index.html'] + INDEXABLE + ['blog/post.html', '404.html']:
    all_src[p] = html_of(p)
missing = []
for p, src in all_src.items():
    base = ROOT / Path(p).parent
    for href in re.findall(r'href="([^"]+)"', src):
        if href.startswith(('http', 'mailto:', '#', 'tel:', '/')):
            continue  # '/' are root-absolute, valid on the deployed site
        target = href.split('#')[0]
        if not target:
            continue
        if target.endswith('/'):
            target += 'index.html'
        if not (base / target).is_file():
            missing.append(f'{p} -> {href}')
check(not missing, f'internal links exist (missing: {missing[:5]})')

print('== 9. Images ==')
SMALL_ICONS = ('width:20px', 'width:24px', 'height:52px', 'height="72"', 'width="24"')
for p, src in all_src.items():
    if p in ('blog/post.html', '404.html'):
        continue
    for m in re.finditer(r'<img([^>]*)>', src):
        attrs = m.group(1)
        s = re.search(r'src="([^"]+)"', attrs)
        if not s:
            check(False, f'{p}: img without src')
            continue
        f = (ROOT / Path(p).parent / s.group(1))
        check(f.is_file(), f'{p}: image exists {s.group(1)}')
        if 'alt=' not in attrs:
            check(False, f'{p}: missing alt for {s.group(1)}')
        is_small_icon = any(t in attrs for t in SMALL_ICONS)
        if 'loading="lazy"' not in attrs and 'fetchpriority="high"' not in attrs and not is_small_icon:
            check(False, f'{p}: no lazy/fetchpriority on {s.group(1)}')
        if ('width=' not in attrs or 'height=' not in attrs) and not is_small_icon:
            check(False, f'{p}: no width/height on {s.group(1)}')

print('== 10. Existing functionality ==')
src = html_of('index.html')
for token, label in [
    ('id="compassGrid"', 'compass (interactive)'),
    ('function copyPhone', 'copyPhone'),
    ('function toggleFaq', 'FAQ toggle'),
    ('function downloadDiary', 'diary download'),
    ('function toggleVoice', 'voice greeting'),
    ('class="testimonial"', 'testimonials'),
    ('href="https://max.ru/u/f9LHodD0cOJnYUckjnjMIWRd4BRZjpHC8x4KgVX70Wb7jH5Mb-KHRMtN0Is"', 'MAX booking links'),
]:
    check(token in src, f'index: {label}')
check('document.querySelectorAll(\'#navMenu a\')' in src, 'index: burger menu script')

print(f'\nRESULT: {FAIL} failures, {WARN} warnings')
sys.exit(1 if FAIL else 0)
