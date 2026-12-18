#!/usr/bin/env python3
"""Check that the sitemap, root English canonicals, redirects, and hreflang links agree."""

from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.parse import urljoin, urlparse
from xml.etree import ElementTree
from build_site import LANGUAGES, SITEMAP_PAGES, page_path


ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "https://auto-rc.luopeike.com"
LOCALES = tuple(code for code, _ in LANGUAGES)
PAGES = ("index", "help", "support", "privacy-policy")


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.canonical = []
        self.alternates = {}
        self.og_urls = []
        self.anchor_hrefs = []
        self.language_links = []
        self.in_language_switch = False
        self.robots = ''

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "link" and attrs.get("rel") == "canonical":
            self.canonical.append(attrs.get("href"))
        if tag == "link" and attrs.get("rel") == "alternate":
            self.alternates[attrs.get("hreflang")] = attrs.get("href")
        if tag == "meta" and attrs.get("property") == "og:url":
            self.og_urls.append(attrs.get("content"))
        if tag == "meta" and attrs.get("name") == "robots":
            self.robots = attrs.get("content", "")
        if tag == "details" and attrs.get("class") == "language-switch":
            self.in_language_switch = True
        if tag == "a" and attrs.get("href"):
            self.anchor_hrefs.append(attrs["href"])
            if self.in_language_switch:
                self.language_links.append(attrs)

    def handle_endtag(self, tag):
        if tag == "details":
            self.in_language_switch = False


def page_file(url):
    parsed = urlparse(url)
    assert parsed.scheme == "https" and parsed.netloc == urlparse(ORIGIN).netloc
    path = parsed.path.lstrip("/")
    if parsed.path.endswith("/"):
        return ROOT / path / "index.html"
    return ROOT / f"{path}.html"


def links(url):
    parser = Links()
    parser.feed(page_file(url).read_text(encoding="utf-8"))
    return parser


def check_language_links(document, url, variants, locale):
    expected = {code: target for code, target in variants.items() if code != 'x-default'}
    actual = {link.get('hreflang'): urljoin(url, link['href']) for link in document.language_links}
    assert len(document.language_links) == len(expected) and actual == expected, f'Noncrawlable language menu: {url}'
    selected = [link for link in document.language_links if link.get('aria-current') == 'page']
    assert len(selected) == 1 and selected[0]['hreflang'] == locale, f'Wrong current language: {url}'


def check_internal_page_links(document, url, expected):
    for href in document.anchor_hrefs:
        if href.startswith(("mailto:", "#")):
            continue
        target = urljoin(url, href).split("#")[0]
        if urlparse(target).netloc != urlparse(ORIGIN).netloc:
            continue
        assert not target.endswith(".html"), f"Non-clean .html internal link on {url}: {href}"
        assert not urlparse(target).path.startswith("/en-US"), f"Legacy /en-US link on {url}: {href} -> {target}"
        if "/images/" not in urlparse(target).path:
            assert target in expected, f"Unexpected internal page link on {url}: {href} -> {target}"


def main():
    assert (ROOT / "favicon.ico").exists(), "Missing root favicon.ico"
    assert not (ROOT / "en-US").exists(), "Static en-US/ directory shadows _redirects on Cloudflare Pages"

    sitemap = ElementTree.parse(ROOT / "sitemap.xml").getroot()
    url_nodes = sitemap.findall(".//{*}url")
    urls = [node.findtext("{*}loc") for node in url_nodes]
    lastmods = [node.findtext("{*}lastmod") for node in url_nodes]
    all_canonical = {ORIGIN + page_path(locale, page) for locale in LOCALES for page in PAGES}
    expected_sitemap = {ORIGIN + page_path(locale, page) for locale in LOCALES for page in SITEMAP_PAGES}
    assert len(urls) == len(expected_sitemap) and set(urls) == expected_sitemap, (
        "Sitemap URLs differ from high-value canonical pages (index + help)"
    )
    assert all(m is None or re.fullmatch(r"\d{4}-\d{2}-\d{2}", m) for m in lastmods), "Invalid sitemap lastmod format"

    for page in PAGES:
        variants = {locale: ORIGIN + page_path(locale, page) for locale in LOCALES}
        variants["x-default"] = variants["en-US"]
        for locale in LOCALES:
            url = variants[locale]
            document = links(url)
            assert 'noindex' not in document.robots.lower(), f'Canonical page blocks indexing: {url}'
            assert document.canonical == [url], f"Wrong canonical: {url}"
            assert document.og_urls == [url], f"Wrong og:url: {url}"
            assert document.alternates == variants, f"Wrong hreflang group: {url}"
            check_language_links(document, url, variants, locale)
            check_internal_page_links(document, url, all_canonical)

    for legacy in ("help_win.html", "how_to_use.html"):
        assert not (ROOT / legacy).exists(), f"Legacy file {legacy} shadows _redirects on Cloudflare Pages"
    redirects_text = (ROOT / "_redirects").read_text(encoding="utf-8")
    for line in redirects_text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        source, target, status = line.split()
        assert not target.endswith(".html"), f"Redirect target must not end with .html: {line}"
    required_redirects = (
        "/en-US / 301",
        "/en-US/ / 301",
        "/en-US/index / 301",
        "/en-US/index.html / 301",
        "/en-US/help /help 301",
        "/en-US/help.html /help 301",
        "/en-US/support /support 301",
        "/en-US/support.html /support 301",
        "/en-US/privacy-policy /privacy-policy 301",
        "/en-US/privacy-policy.html /privacy-policy 301",
        "/help_win /help 301",
        "/help_win.html /help 301",
        "/how_to_use /help 301",
        "/how_to_use.html /help 301",
    )
    for rule in required_redirects:
        assert rule in redirects_text, f"Missing 301 redirect: {rule}"

    reachable = {ORIGIN + '/'}
    pending = list(reachable)
    while pending:
        url = pending.pop()
        for href in links(url).anchor_hrefs:
            target = urljoin(url, href).split('#')[0]
            if target in all_canonical and target not in reachable:
                reachable.add(target)
                pending.append(target)
    assert reachable == all_canonical, 'Canonical pages are disconnected from HTML navigation'

    not_found = Links()
    not_found.feed((ROOT / '404.html').read_text(encoding='utf-8'))
    assert 'noindex' in not_found.robots and not not_found.canonical, '404 must not advertise a canonical content page'
    assert {ORIGIN + page_path(locale, 'index') for locale in LOCALES} <= {
        urljoin(ORIGIN, href) for href in not_found.anchor_hrefs
    }, '404 must offer working language homepage links'

    print(f"Checked {len(urls)} sitemap URLs, {len(all_canonical)} canonical pages, root favicon.ico, 301 redirects, and 404 page")


if __name__ == "__main__":
    main()
