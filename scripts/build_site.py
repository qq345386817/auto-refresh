#!/usr/bin/env python3
"""Build plain-HTML localized pages; optionally import original Safari captures."""
import argparse
from datetime import date
import hashlib
import json
import re
import shutil
import struct
import subprocess
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COPY = json.loads((ROOT / 'scripts/site-copy.json').read_text())
HELP = json.loads((ROOT / 'scripts/help-copy.json').read_text())
DEMO = json.loads((ROOT / 'preview_demo/repeat-copy.json').read_text())
SCENES = ('02-auto-refresh', '01-refresh-click', '04-repeat-click')
GUIDE_IDS = ('auto-refresh', 'refresh-click', 'repeat-click')
APP_STORE = 'https://apps.apple.com/app/id6502815806'
ASC_PROVIDER_TOKEN = '117873208'
CHROME_STORE = 'https://chromewebstore.google.com/detail/auto-refresh-clicker/npnkajomnfmgoakdnjcafbnmcgfkgghc'
ORIGIN = 'https://auto-rc.luopeike.com'
SOFTWARE_VERSION = '2.0.9'
SUPPORT_EMAIL = 'cameoshell09@gmail.com'
PAGES = ('index', 'help', 'support', 'privacy-policy')
SITEMAP_PAGES = ('index', 'help')
ARROW = '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M5 12h14m-6-6 6 6-6 6"></path></svg>'
LANGUAGES = (
    ('en-US', 'English'), ('zh-Hans', '简体中文'), ('zh-Hant', '繁體中文'),
    ('ja', '日本語'), ('ko', '한국어'), ('de-DE', 'Deutsch'),
    ('fr-FR', 'Français'), ('es-ES', 'Español'), ('pt-PT', 'Português'),
    ('ar-SA', 'العربية'), ('hi', 'हिन्दी'), ('ru', 'Русский'),
    ('nl-NL', 'Nederlands'), ('tr', 'Türkçe'),
)


def e(text):
    return escape(text, quote=True)


def sync_tokens(path):
    tokens = json.loads(path.read_text())
    lines = ['/* Generated from the Auto Refresh & Clicker design system. */']
    for theme in tokens['color']['themes']:
        declarations = []
        for token in tokens['color']['tokens']:
            value = token['value']
            if isinstance(value, dict):
                value = value.get(theme['id'], value.get('light'))
            declarations.append(f"  --{token['name']}: {value};")
        rule = ':root {\n' + '\n'.join(declarations) + '\n}'
        lines.append(rule if theme['id'] == 'light' else '@media (prefers-color-scheme: dark) {\n' + rule + '\n}')
    declarations = [f"  --font-sans: {tokens['type']['families']['sans']};"]
    for family in ('spacing', 'radius'):
        declarations += [f"  --{t['name']}: {t['value']};" for t in tokens[family]['tokens']]
    lines.append(':root {\n' + '\n'.join(declarations) + '\n}')
    (ROOT / 'style/foundations.css').write_text('\n'.join(lines) + '\n')


def import_captures(directory):
    directory = directory.resolve()
    destination = ROOT / 'images/safari-tasks'
    destination.mkdir(exist_ok=True)
    manifest = destination / 'provenance.json'
    previous = json.loads(manifest.read_text()) if manifest.exists() else {}
    assets = {(asset['locale'], asset['scene']): asset for asset in previous.get('assets', [])}
    for locale in COPY:
        for scene in SCENES:
            source = directory / f'{locale}-{scene}.png'
            if not source.exists():
                continue
            proof = json.loads((directory / f'{locale}-{scene}.json').read_text())
            assert proof['family'] in ('mac', 'ipad'), 'Expected a Safari task capture'
            assert proof['capture_surface'] == 'Safari', 'Safari extension window required'
            assert proof['version'] and proof['build'], 'Record the source version and build'
            assert proof.get('visual_reviewed') and proof.get('language_reviewed'), 'Review the original capture before publishing it'
            assert proof['locale'] == locale and proof['scene'] == scene
            current = assets.get((locale, scene))
            if current and int(current['build']) > int(proof['build']):
                continue
            contents = source.read_bytes()
            assert hashlib.sha256(contents).hexdigest() == proof['sha256'], 'Capture checksum mismatch'
            name = f'{locale}-{scene}-v{proof["version"]}-b{proof["build"]}.png'
            shutil.copyfile(source, destination / name)
            width, height = struct.unpack('>II', contents[16:24])
            assets[(locale, scene)] = {
                'file': 'images/safari-tasks/' + name, 'locale': locale, 'scene': scene, 'family': proof['family'],
                'source': str(source.relative_to(ROOT.parent)), 'version': proof['version'], 'build': proof['build'],
                'sha256': proof['sha256'], 'width': width, 'height': height
            }
            if proof['family'] == 'ipad':
                assets[(locale, scene)]['device'] = proof['simulator']
                assets[(locale, scene)]['runtime'] = proof['runtime']
    for asset in assets.values():
        asset.setdefault('family', 'mac')
        if 'app_version' in previous:
            asset.setdefault('version', previous['app_version'])
    manifest.write_text(json.dumps({
        'builds': sorted({asset['build'] for asset in assets.values()}),
        'surface': 'Safari', 'example': 'Local demonstration page',
        'transformation': 'None; byte-for-byte copy', 'assets': list(assets.values())
    }, ensure_ascii=False, indent=2) + '\n')


def app_store_url(campaign):
    return f'https://apps.apple.com/app/apple-store/id6502815806?pt={ASC_PROVIDER_TOKEN}&ct={campaign}&mt=8'


def stores(c, campaign='website_hero'):
    return f'''<div class="actions store-actions"><a class="button button-primary" href="{app_store_url(campaign)}" aria-label="{e(c['store'])}"><span>App Store</span>{ARROW}</a><a class="button button-secondary" href="{CHROME_STORE}" aria-label="{e(c['chrome'])}"><span>Chrome Web Store</span>{ARROW}</a></div>'''


def setup(c, guide=True, link_prefix=''):
    rows = ''.join(f'<li><span class="step-number" aria-hidden="true">0{i+1}</span><h3>{e(title)}</h3><p>{e(body)}</p></li>' for i, (title, body) in enumerate(c['steps']))
    link = f'<a class="text-link" href="{link_prefix}help">{e(c["guide"])}{ARROW}</a>' if guide else ''
    return f'<section class="section setup-section" id="setup" aria-labelledby="setup-title"><div class="section-heading"><h2 id="setup-title">{e(c["setup"])}</h2><p>{e(c["setupIntro"])}</p></div><ol class="setup-grid">{rows}</ol>{link}</section>'


def faq(c, opened=False):
    items = ''.join(f'<details{" open" if opened else ""}><summary>{e(q)}</summary><div><p>{e(a)}</p></div></details>' for q, a in c['faq'])
    return f'<section class="section faq-section" id="faq" aria-labelledby="faq-title"><h2 id="faq-title">{e(c["faqTitle"])}</h2><div class="faq-list">{items}</div></section>'


def use_cases_section(c):
    cases = c.get('useCases')
    if not cases:
        return ''
    cards = ''.join(f'<article><h3>{e(title)}</h3><p>{e(body)}</p></article>' for title, body in cases)
    intro = f'<p>{e(c["useCasesIntro"])}</p>' if c.get('useCasesIntro') else ''
    return (f'<section class="section use-cases-section" id="use-cases" aria-labelledby="use-cases-title">'
            f'<div class="section-heading"><h2 id="use-cases-title">{e(c["useCasesTitle"])}</h2>{intro}</div>'
            f'<div class="support-list">{cards}</div></section>')


def workflow_image(c, locale, scene, alt, prefix):
    file = f"{prefix}images/web-workflows-v2/{locale}-{scene}.jpg"
    width, height = (1440, 900) if scene == 'overview' else (1100, 750)
    return (f'<a href="{file}" class="workflow-image" target="_blank" rel="noopener">'
            f'<img src="{file}" width="{width}" height="{height}" alt="{e(alt)}" loading="lazy" decoding="async">'
            f'<span>{e(c["openImage"])}</span></a>')


def workflow_section(c, locale, prefix, link_prefix=''):
    steps = ' · '.join(c['workflowActions'])
    return (f'<section class="section workflow-feature" id="workflows"><div><h2>{e(c["workflowTitle"])}</h2>'
            f'<p>{e(c["workflowBody"])}</p><a class="text-link" href="{link_prefix}help#workflows">{e(c["guide"])}{ARROW}</a></div>'
            f'{workflow_image(c, locale, "overview", c["workflowTitle"] + " — " + steps, prefix)}</section>')


def help_page(c, h, locale, prefix, link_prefix=''):
    sections = [('workflows', h['workflowQuestion']), ('enable', h['enable'])] + list(zip(GUIDE_IDS, c['tabs']))
    if h.get('examples'):
        sections.append(('examples', h['examplesTitle']))
    sections += [('troubleshooting', h['troubleshooting']), ('contact', h['contactTitle'])]
    contents = ''.join(f'<a href="#{anchor}">{e(label)}</a>' for anchor, label in sections)
    platforms = ''.join(f'<article><h3>{e(title)}</h3><p>{e(body)}</p></article>' for title, body in c['platforms'])
    tutorials = []
    for i, guide in enumerate(h['guides']):
        steps = ''.join(f'<li>{e(step)}</li>' for step in guide['steps'])
        tutorials.append(f'<section class="section tutorial" id="{GUIDE_IDS[i]}" aria-labelledby="{GUIDE_IDS[i]}-title"><h2 id="{GUIDE_IDS[i]}-title">{e(c["tabs"][i])}</h2><p class="tutorial-intro">{e(guide["intro"])}</p><ol class="tutorial-steps">{steps}</ol><aside class="platform-note"><p>{e(guide["note"])}</p></aside></section>')
    examples_html = ''
    if h.get('examples'):
        example_cards = ''.join(f'<article><h3>{e(title)}</h3><p>{e(body)}</p></article>' for title, body in h['examples'])
        examples_intro = f'<p class="tutorial-intro">{e(h["examplesIntro"])}</p>' if h.get('examplesIntro') else ''
        examples_html = (f'<section class="section" id="examples" aria-labelledby="examples-title">'
                         f'<h2 id="examples-title">{e(h["examplesTitle"])}</h2>{examples_intro}'
                         f'<div class="support-list">{example_cards}</div></section>')
    issues = ''.join(f'<details><summary>{e(q)}</summary><div><p>{e(a)}</p></div></details>' for q, a in h['issues'])
    return (f'<main id="main-content" class="content-page help-page"><p class="eyebrow">Auto Refresh &amp; Clicker</p>'
            f'<h1>{e(h["title"])}</h1><p class="lead small">{e(h["intro"])}</p>'
            f'<nav class="help-contents" aria-label="{e(h["toc"])}"><h2>{e(h["toc"])}</h2>{contents}</nav>'
            f'<section class="section tutorial" id="workflows"><h2>{e(h["workflowQuestion"])}</h2>'
            f'<ol class="tutorial-steps">{"".join(f"<li>{e(step)}</li>" for step in h["workflowSteps"])}</ol>'
            f'{workflow_image(c, locale, "load", h["workflowQuestion"] + " — " + c["workflowActions"][1] + " · Mac", prefix)}'
            f'<h3>{e(h["wildcardQuestion"])}</h3><p>{e(h["wildcards"])} <bdi><code>{e(c["wildcardExample"])}</code></bdi></p>'
            f'<aside class="platform-note"><h3>iPhone · iPad</h3><p>{e(h["mobileForeground"])}</p>'
            f'<h3>Mac</h3><p>{e(h["foreground"])}</p></aside></section>'
            f'<section class="section" id="enable" aria-labelledby="enable-title"><h2 id="enable-title">{e(h["enable"])}</h2><div class="platform-guides">{platforms}</div></section>'
            + ''.join(tutorials)
            + examples_html
            + f'<section class="section" id="troubleshooting" aria-labelledby="troubleshooting-title"><h2 id="troubleshooting-title">{e(h["troubleshooting"])}</h2><div class="faq-list">{issues}</div></section>'
            f'<section class="section help-contact" id="contact" aria-labelledby="contact-title"><h2 id="contact-title">{e(h["contactTitle"])}</h2><p>{e(h["contactBody"])}</p>{stores(c, "website_help")}<a class="text-link" href="{link_prefix}support">{e(h["contactLink"])}{ARROW}</a></section></main>')


def order_demo(c, locale):
    d = DEMO[locale]
    initial = ''.join(
        f'<li><bdi>#{order_id}</bdi><strong>{e(product)}</strong><span>{e(d["pending"])}</span></li>'
        for order_id, product in zip((1048, 1046, 1045), d['products'][:3])
    )
    products = e(json.dumps(d['products'], ensure_ascii=False))
    return f'''<section class="demo-stage" aria-label="{e(d['demo'])}" data-demo data-products="{products}" data-pending="{e(d['pending'])}" data-shipped="{e(d['shipped'])}">
      <div class="mini-browser">
        <div class="window-line"><i aria-hidden="true"></i><span>{e(d['demo'])}</span></div>
        <div class="orders"><h2>{e(d['title'])}</h2>
          <div class="order-tools"><select aria-label="{e(d['status'])}" disabled><option value="pending">{e(d['pending'])}</option><option value="all">{e(d['all'])}</option></select>
          <button type="button" class="refresh-orders" aria-label="{e(d['refresh'])}" disabled>↻</button></div>
          <ul class="order-list" aria-live="polite">{initial}</ul></div>
      </div>
      <div class="demo-player" data-pending-init><div><strong>{e(c['tabs'][2])}</strong><span><bdi>00:03</bdi></span></div>
        <button type="button" data-play aria-pressed="false" disabled data-start="{e(c['demo']['start'])}" data-stop="{e(c['demo']['stop'])}"><i aria-hidden="true"></i><span>{e(c['demo']['start'])}</span></button></div>
    </section>'''


def showcase(c, h, locale, prefix, assets, link_prefix=''):
    choices, panels = [], []
    for i, scene in enumerate(SCENES):
        label = e(c['tabs'][i])
        asset = assets[(locale, scene)]
        file = prefix + asset['file']
        ipad = asset.get('family') == 'ipad'
        caption = c['ipadCaption'] if ipad else c['caption']
        frame = ' class="ipad-capture"' if ipad else ''
        figure = f'''<figure{frame}><a href="{file}" target="_blank" rel="noopener" aria-label="{e(c['openImage'])}"><img src="{file}" alt="{e(c['tabs'][i] + ' — ' + c['captureAlt'])}" width="{asset['width']}" height="{asset['height']}" loading="lazy" decoding="async"></a>
          <figcaption>{e(caption)}</figcaption></figure>'''
        choices.append(f'<a id="task-tab-{i}" href="#task-panel-{i}">{label}</a>')
        panels.append(f'''<article id="task-panel-{i}" class="mode-panel">{figure}
          <h3>{label}</h3><p>{e(c['modes'][i])}</p><a class="text-link" href="{link_prefix}help#{GUIDE_IDS[i]}">{e(h['links'][i])}{ARROW}</a></article>''')
    return f'''<section id="tasks" class="showcase" data-viewer aria-labelledby="tasks-title">
        <div class="showcase-menu"><h2 id="tasks-title">{e(c['tasks'])}</h2>
        <div class="mode-list" aria-label="{e(c['previewLabel'])}">{''.join(choices)}</div></div>
        <div class="showcase-media">{''.join(panels)}</div></section>'''


def footer(c, links, home_href='./'):
    return f'<footer class="site-footer"><a class="footer-brand" href="{home_href}">Auto Refresh &amp; Clicker</a><nav aria-label="{e(c["footerNav"])}">{links}</nav></footer>'


def page_path(locale, page):
    if locale == 'en-US':
        return '/' if page == 'index' else f'/{page}'
    return f'/{locale}/' if page == 'index' else f'/{locale}/{page}'


def page_file_rel(locale, page):
    return f'{page}.html' if locale == 'en-US' else f'{locale}/{page}.html'


def page_lastmod(locale, page):
    rel = page_file_rel(locale, page)
    try:
        dirty = subprocess.run(['git', '-C', str(ROOT), 'status', '--porcelain', '--', rel],
                               check=True, capture_output=True, text=True).stdout.strip()
        if dirty:
            return date.fromtimestamp((ROOT / rel).stat().st_mtime).isoformat()
        committed = subprocess.run(['git', '-C', str(ROOT), 'log', '-1', '--format=%cs', '--', rel],
                                   check=True, capture_output=True, text=True).stdout.strip()
        if committed:
            return committed
    except (OSError, subprocess.SubprocessError):
        pass
    return None


def build_sitemap():
    urls = []
    for locale, _ in LANGUAGES:
        for page in SITEMAP_PAGES:
            modified = page_lastmod(locale, page)
            lastmod = f'<lastmod>{modified}</lastmod>' if modified else ''
            urls.append(f'  <url><loc>{ORIGIN}{page_path(locale, page)}</loc>{lastmod}</url>')
    (ROOT / 'sitemap.xml').write_text('\n'.join([
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">', *urls, '</urlset>', '',
    ]))


def language_switch(locale, page, label):
    current = dict(LANGUAGES)[locale]
    items = []
    for code, name in LANGUAGES:
        current_attribute = ' aria-current="page"' if code == locale else ''
        items.append(f'<a href="{page_path(code, page)}" hreflang="{code}" lang="{code}" dir="auto"{current_attribute}>{e(name)}</a>')
    links = ''.join(items)
    chevron = '<svg viewBox="0 0 16 16" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="m4 6 4 4 4-4"/></svg>'
    return (f'<details class="language-switch"><summary aria-label="{e(label + ": " + current)}">'
            f'<span lang="{locale}" dir="auto">{e(current)}</span>{chevron}</summary>'
            f'<nav class="language-options" aria-label="{e(label)}">{links}</nav></details>')


def theme_colors():
    return ('<meta name="theme-color" media="(prefers-color-scheme: light)" content="#ffffff">\n  '
            '<meta name="theme-color" media="(prefers-color-scheme: dark)" content="#161316">')


def script_tag(prefix):
    version = hashlib.sha256((ROOT / 'script/site.js').read_bytes()).hexdigest()[:12]
    return f'<script src="{prefix}script/site.js?v={version}" defer></script>'


def page_header(c, locale, page, prefix, link_prefix, home_href, labels):
    links = ''.join(
        f'<a href="{link_prefix}{target}"' + (' aria-current="page"' if target == page else '') +
        f'>{e(labels[target])}</a>'
        for target in ('help', 'support', 'privacy-policy')
    )
    header = (f'<header class="topbar"><a class="brand" href="{home_href}">'
              f'<img src="{prefix}images/app-icon.png" alt="" width="36" height="36"><span>Auto Refresh &amp; Clicker</span></a>'
              f'<nav class="nav" aria-label="{e(c["primaryNav"])}">{links}</nav>'
              f'{language_switch(locale, page, labels["languages"])}</header>')
    return header, links


def build_not_found():
    c = COPY['en-US']
    header, links = page_header(c, 'en-US', 'index', '/', '/', '/', c['nav'])
    styles = ''.join(
        f'<link rel="stylesheet" href="/style/{name}?v={hashlib.sha256((ROOT / "style" / name).read_bytes()).hexdigest()[:12]}">'
        for name in ('foundations.css', 'site.css')
    )
    document = f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Page not found — Auto Refresh &amp; Clicker</title><meta name="robots" content="noindex, follow">
{theme_colors()}{styles}<link rel="icon" href="/favicon.ico" sizes="any"></head>
<body><a class="skip-link" href="#main-content">{e(c['skip'])}</a><div class="page"><div class="container narrow">{header}
<main id="main-content" class="content-page"><h1>Page not found</h1>
<p>Check the address or return to the homepage.</p><p><a href="/">Auto Refresh &amp; Clicker</a></p>
</main>{footer(c, links, '/')}</div></div>{script_tag('/')}</body></html>
'''
    (ROOT / '404.html').write_text(document)


def support_page(c, h, document, link_prefix):
    section = re.search(r'<section class="section support-list">(.*?)</section>', document, flags=re.S)[1]
    purchase = re.findall(r'<article>.*?</article>', section, flags=re.S)[1]
    workflow_steps = ''.join(f'<li>{e(step)}</li>' for step in h['workflowSteps'])
    return (f'<main id="main-content" class="content-page"><h1>{e(c["supportTitle"])}</h1>'
            f'<p class="lead small">{e(h["supportDescription"])}</p>{stores(c, "website_support")}'
            f'<p><a class="text-link" href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a></p>'
            f'<section class="section support-list">'
            f'<article><h2>{e(c["workflowTitle"])}</h2><ol>{workflow_steps}</ol>'
            f'<a class="text-link" href="{link_prefix}help#workflows">{e(c["guide"])}{ARROW}</a></article>{purchase}'
            f'<article><h2>{e(h["wildcardQuestion"])}</h2><p>{e(h["wildcards"])} <bdi><code>{e(c["wildcardExample"])}</code></bdi></p></article>'
            f'<article><h2>{e(h["contactTitle"])}</h2><p>{e(h["contactBody"])}</p>'
            f'<a class="text-link" href="{link_prefix}help#troubleshooting">{e(h["troubleshooting"])}{ARROW}</a></article>'
            f'</section></main>')


def privacy_page(c, document):
    main = re.search(r'<main\b[\s\S]*?</main>', document)[0]
    paragraphs = re.findall(r'<p(?: [^>]*)?>.*?</p>', main, flags=re.S)
    assert len(paragraphs) >= 6, 'Expected the existing localized policy paragraphs'
    paragraphs[3] = f'<p>{e(c["privacyHistory"])}</p>'
    headings = c['privacySections']
    contact = f'<p><a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a></p>'
    sections = (paragraphs[2], paragraphs[3], ''.join(paragraphs[4:-1]), contact)
    return (f'<main id="main-content" class="content-page privacy-page"><h1>{e(c["privacyPolicyTitle"])}</h1>'
            f'{paragraphs[0]}{paragraphs[1]}' +
            ''.join(f'<section><h2>{e(title)}</h2>{paragraph}</section>' for title, paragraph in zip(headings, sections)) +
            '</main>')


def build_page(path, locale, page, assets):
    document = path.read_text()
    canonical = ORIGIN + page_path(locale, page)
    document = re.sub(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{canonical}">', document)
    document = re.sub(r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{canonical}">', document)
    variants = [(code, ORIGIN + page_path(code, page)) for code, _ in LANGUAGES]
    variants.append(('x-default', ORIGIN + page_path('en-US', page)))
    tags = [f'<link rel="alternate" hreflang="{code}" href="{url}">' for code, url in variants]
    document = re.sub(r'<link rel="alternate" hreflang="[^"]+" href="[^"]+">(?:\n  <link rel="alternate" hreflang="[^"]+" href="[^"]+">)*',
                      lambda _: '\n  '.join(tags), document)
    c = COPY[locale]
    h = HELP[locale]
    is_root = path.parent == ROOT
    prefix = '' if is_root else '../'
    link_prefix = '/' if is_root else ''
    home_href = '/' if is_root else './'
    header, links = page_header(c, locale, page, prefix, link_prefix, home_href, c['nav'])
    privacy_label = c['nav']['privacy-policy']
    if page == 'index':
        headline = e(c['demo']['heading']).replace('，', '，<wbr>') if locale in ('zh-Hans', 'zh-Hant') else e(c['demo']['heading'])
        main = f'''<main id="main-content" class="landing"><section class="opening" aria-labelledby="hero-title"><div class="opening-copy"><h1 id="hero-title">{headline}</h1><p class="lead">{e(c['intro'])}</p></div><div class="opening-actions">{stores(c, 'website_hero')}<p class="hero-note">{e(c['ctaText'])}</p><a class="text-link" href="#workflows">{e(c['jump'])}{ARROW}</a></div>{order_demo(c, locale)}</section>
          {workflow_section(c, locale, prefix, link_prefix)}{showcase(c, h, locale, prefix, assets, link_prefix)}{setup(c, link_prefix=link_prefix)}{use_cases_section(c)}<section class="section privacy-section"><h2>{e(c['privacyTitle'])}</h2><div><p>{e(c['privacyText'])}</p><a class="text-link" href="{link_prefix}privacy-policy">{e(privacy_label)}{ARROW}</a></div></section>{faq(c)}<section class="section closing"><div><h2>{e(c['cta'])}</h2></div><div>{stores(c, 'website_closing')}<p class="capture-caption">{e(c['priceNote'])}</p></div></section></main>'''
    elif page == 'help':
        main = help_page(c, h, locale, prefix, link_prefix)
    elif page == 'support':
        main = support_page(c, h, document, link_prefix)
    else:
        main = privacy_page(c, document)
    body = (f'<body><a class="skip-link" href="#main-content">{e(c["skip"])}</a>'
            f'<div class="page"><div class="container{" narrow" if page != "index" else ""}">{header}{main}'
            f'{footer(c, links, home_href)}</div></div>{script_tag(prefix)}</body>')
    document = re.sub(r'<body>[\s\S]*?</body>', lambda _: body, document)
    document = re.sub(r'^[ \t]*<meta name="theme-color"[^>]*>\n?', '', document, flags=re.M)
    document = document.replace('<meta charset="UTF-8">', f'<meta charset="UTF-8">\n  {theme_colors()}')
    if 'foundations.css' not in document:
        document = document.replace(f'<link rel="stylesheet" href="{prefix}style/site.css">', f'<link rel="stylesheet" href="{prefix}style/foundations.css">\n  <link rel="stylesheet" href="{prefix}style/site.css">')
    if page == 'index' and 'landing.css' not in document:
        document = document.replace('</head>', f'<link rel="stylesheet" href="{prefix}style/landing.css">\n</head>')
    for stylesheet in ('foundations.css', 'site.css', 'landing.css'):
        digest = hashlib.sha256((ROOT / 'style' / stylesheet).read_bytes()).hexdigest()[:12]
        document = re.sub(r'(href="(?:\.\./)?style/' + re.escape(stylesheet) + r')(?:\?[^\"]*)?"',
                          lambda match: match[1] + '?v=' + digest + '"', document)
    descriptions = {'index': c['intro'], 'help': h['description'],
                    'support': h['supportDescription'], 'privacy-policy': h['privacyDescription']}
    for attribute in ('name="description"', 'property="og:description"'):
        document = re.sub(f'<meta {attribute} content="[^"]*">', lambda _: f'<meta {attribute} content="{e(descriptions[page])}">', document)
    page_title = {'index': c['pageTitle'], 'help': h['title'],
                  'support': c['supportTitle'], 'privacy-policy': c['privacyPolicyTitle']}[page]
    title = e(page_title + ' · Auto Refresh & Clicker')
    document = re.sub(r'<title>[\s\S]*?</title>', lambda _: f'<title>{title}</title>', document)
    document = re.sub(r'<meta property="og:title" content="[^"]*">', lambda _: f'<meta property="og:title" content="{title}">', document)
    document = re.sub(r'^[ \t]*<link rel="icon" href="/favicon\.ico"[^>]*>\n?', '', document, flags=re.M)
    document = document.replace(
        f'<link rel="icon" type="image/png" sizes="32x32" href="{prefix}favicon/favicon-32x32.png">',
        f'<link rel="icon" href="/favicon.ico" sizes="any">\n  <link rel="icon" type="image/png" sizes="32x32" href="{prefix}favicon/favicon-32x32.png">',
    )
    if page == 'index':
        url = ORIGIN + page_path(locale, page)
        image = f'https://auto-rc.luopeike.com/images/web-workflows-v2/{locale}-overview.jpg'
        app_schema = {'@type': 'SoftwareApplication',
                      '@id': 'https://auto-rc.luopeike.com/#app', 'name': 'Auto Refresh & Clicker',
                      'applicationCategory': 'UtilitiesApplication', 'operatingSystem': ['iOS', 'iPadOS', 'macOS'],
                      'softwareVersion': SOFTWARE_VERSION, 'url': url, 'downloadUrl': APP_STORE,
                      'description': c['intro'], 'screenshot': image, 'inLanguage': locale,
                      'featureList': [c['workflowTitle'], *c['tabs']]}
        faq_schema = {'@type': 'FAQPage',
                      'inLanguage': locale,
                      'mainEntity': [
                          {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}}
                          for q, a in c['faq']
                      ]}
        schema = {'@context': 'https://schema.org', '@graph': [app_schema, faq_schema]}
        document = re.sub(r'<meta property="og:image" content="[^"]*">', f'<meta property="og:image" content="{image}">', document)
        document = re.sub(r'<script type="application/ld\+json">.*?</script>\s*', '', document, flags=re.S)
        markup = json.dumps(schema, ensure_ascii=False).replace('<', '\\u003c')
        document = document.replace('</head>', f'<script type="application/ld+json">{markup}</script>\n</head>')
    if path.read_text() != document:
        path.write_text(document)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tokens', type=Path)
    parser.add_argument('--import-captures', type=Path)
    args = parser.parse_args()
    if args.tokens:
        sync_tokens(args.tokens)
    if args.import_captures:
        import_captures(args.import_captures)
    manifest = json.loads((ROOT / 'images/safari-tasks/provenance.json').read_text())
    assets = {(asset['locale'], asset['scene']): asset for asset in manifest['assets']}
    assert set(COPY) == set(HELP) == set(DEMO) == set(dict(LANGUAGES))
    for locale in COPY:
        for scene in SCENES:
            asset = assets.get((locale, scene))
            if not asset:
                raise ValueError(f'Missing localized Safari screenshot: {locale}/{scene}')
            path = ROOT / asset['file']
            if hashlib.sha256(path.read_bytes()).hexdigest() != asset['sha256']:
                raise ValueError(f'Screenshot checksum mismatch: {path}')
    shutil.copyfile(ROOT / 'favicon/favicon.ico', ROOT / 'favicon.ico')
    for locale in COPY:
        for page in PAGES:
            build_page(ROOT / page_file_rel(locale, page), locale, page, assets)
    build_not_found()
    build_sitemap()
    print(f'Built {len(COPY) * len(PAGES)} canonical pages ({len(COPY) * len(SITEMAP_PAGES)} in sitemap), root favicon.ico, and a 404 page.')


if __name__ == '__main__':
    main()
