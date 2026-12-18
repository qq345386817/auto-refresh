# Auto Refresh & Clicker Website

[Auto Refresh & Clicker product website](https://auto-rc.luopeike.com/) · [简体中文官网](https://auto-rc.luopeike.com/zh-Hans/)

Static website for Auto Refresh & Clicker. The Apple app runs webpage tasks on iPhone, iPad, and Mac, either in its own browser or through the Safari extension. The homepage shows how to reopen a bookmark and run saved steps. Desktop Chrome has a separate extension.

The homepage opens with a playable order-list example. Visitors can change the filter, refresh once, or start and stop repeated clicks every three seconds. The timer stops when the demo leaves view or the page is hidden. Order labels and products use the existing localized preview data.

The landing pages offer three task guides. Each language has three screenshots of the Safari extension running on a localized demo page. The Hindi, Russian, Dutch, and Turkish sets and the German auto-refresh screenshot were taken in an iPad simulator. The other task screenshots were taken in Safari on Mac. Select an image to open the original at full size. The build checks every screenshot against `images/safari-tasks/provenance.json`. The separate workflow images in `images/web-workflows-v2/` show the Mac app.

Download links have localized accessible names and explicit App Store / Chrome Web Store destinations. Prices are left to the stores.

## Design and content

The shared design system is in `../website-design-system/` and the earlier editable design draft is in `../website-design/`. The system uses the icon’s amber-orange palette, system typography and original icon, with warm charcoal surfaces in dark appearance. `style/foundations.css` is generated from that system; `style/site.css` owns the shared layout and `style/landing.css` defines the homepage composition. No frontend framework or build dependencies are needed.

Localized landing-page copy lives in `scripts/site-copy.json`. Step-by-step help, troubleshooting and page descriptions live in `scripts/help-copy.json`. To regenerate the 56 canonical pages (English at root + 13 localized prefixes), root `favicon.ico`, and 28-URL high-value `sitemap.xml`:

```sh
python3 scripts/build_site.py
python3 scripts/check_seo.py
```

From the parent app project, sync the design-system values and import original release captures when required:

```sh
python3 auto-refresh/scripts/build_site.py --tokens website-design-system/tokens.json --import-captures release/2.0.3/website-safari-ipad
```

Ordinary builds reuse the selected images already present in the website. Old `images/popup-previews/` files remain for compatibility but are no longer used by the landing pages. The generator preserves canonical links, hreflang groups, original privacy-policy body content, and support contact information. Each help page has its own description and title, platform setup directions, three numbered task walkthroughs, troubleshooting and a support handoff. Homepage task links lead directly to the corresponding help sections. The instructions explain returning to the extension after selecting a target, waits after each click, full-page reloads, repeated icon clicks, applying changes and stopping. Do not describe a preview or removed feature in page metadata.

The vertical mode selector supports click, Up, Down, Home and End. Without JavaScript, all three captures and guide links remain available through ordinary page anchors. Pages respect system appearance and reduced motion, and include a keyboard skip link. Keep temporary screenshots, logs, and QA scripts outside this repository. Publishing is a separate step; generating these files does not deploy the site.

## URLs

| Language | Home | Help | Support | Privacy |
| --- | --- | --- | --- | --- |
| English (Default) | https://auto-rc.luopeike.com/ | https://auto-rc.luopeike.com/help | https://auto-rc.luopeike.com/support | https://auto-rc.luopeike.com/privacy-policy |
| 简体中文 | https://auto-rc.luopeike.com/zh-Hans/ | https://auto-rc.luopeike.com/zh-Hans/help | https://auto-rc.luopeike.com/zh-Hans/support | https://auto-rc.luopeike.com/zh-Hans/privacy-policy |
| 繁體中文 | https://auto-rc.luopeike.com/zh-Hant/ | https://auto-rc.luopeike.com/zh-Hant/help | https://auto-rc.luopeike.com/zh-Hant/support | https://auto-rc.luopeike.com/zh-Hant/privacy-policy |
| 日本語 | https://auto-rc.luopeike.com/ja/ | https://auto-rc.luopeike.com/ja/help | https://auto-rc.luopeike.com/ja/support | https://auto-rc.luopeike.com/ja/privacy-policy |
| 한국어 | https://auto-rc.luopeike.com/ko/ | https://auto-rc.luopeike.com/ko/help | https://auto-rc.luopeike.com/ko/support | https://auto-rc.luopeike.com/ko/privacy-policy |
| Deutsch | https://auto-rc.luopeike.com/de-DE/ | https://auto-rc.luopeike.com/de-DE/help | https://auto-rc.luopeike.com/de-DE/support | https://auto-rc.luopeike.com/de-DE/privacy-policy |
| Français | https://auto-rc.luopeike.com/fr-FR/ | https://auto-rc.luopeike.com/fr-FR/help | https://auto-rc.luopeike.com/fr-FR/support | https://auto-rc.luopeike.com/fr-FR/privacy-policy |
| Español | https://auto-rc.luopeike.com/es-ES/ | https://auto-rc.luopeike.com/es-ES/help | https://auto-rc.luopeike.com/es-ES/support | https://auto-rc.luopeike.com/es-ES/privacy-policy |
| Português | https://auto-rc.luopeike.com/pt-PT/ | https://auto-rc.luopeike.com/pt-PT/help | https://auto-rc.luopeike.com/pt-PT/support | https://auto-rc.luopeike.com/pt-PT/privacy-policy |
| العربية | https://auto-rc.luopeike.com/ar-SA/ | https://auto-rc.luopeike.com/ar-SA/help | https://auto-rc.luopeike.com/ar-SA/support | https://auto-rc.luopeike.com/ar-SA/privacy-policy |
| हिन्दी | https://auto-rc.luopeike.com/hi/ | https://auto-rc.luopeike.com/hi/help | https://auto-rc.luopeike.com/hi/support | https://auto-rc.luopeike.com/hi/privacy-policy |
| Русский | https://auto-rc.luopeike.com/ru/ | https://auto-rc.luopeike.com/ru/help | https://auto-rc.luopeike.com/ru/support | https://auto-rc.luopeike.com/ru/privacy-policy |
| Nederlands | https://auto-rc.luopeike.com/nl-NL/ | https://auto-rc.luopeike.com/nl-NL/help | https://auto-rc.luopeike.com/nl-NL/support | https://auto-rc.luopeike.com/nl-NL/privacy-policy |
| Türkçe | https://auto-rc.luopeike.com/tr/ | https://auto-rc.luopeike.com/tr/help | https://auto-rc.luopeike.com/tr/support | https://auto-rc.luopeike.com/tr/privacy-policy |

Sitemap: https://auto-rc.luopeike.com/sitemap.xml

The fourteen language sets are the canonical search pages, with English served directly at the root (`/`, `/help`, `/support`, `/privacy-policy`) and legacy `/en-US/*` URLs redirected via single-hop `301` rules in `_redirects`. `sitemap.xml` lists the 28 high-value landing and help pages across all 14 languages while keeping support and privacy pages reachable through HTML navigation.
`hreflang="x-default"` points to the root English pages. Run
`python3 scripts/check_seo.py` before deploying SEO changes.

Language menus use native HTML disclosure controls with ordinary links to the
equivalent page in all fourteen languages. They work without JavaScript, preserve the
current page when switching languages, and connect all 56 canonical pages through
HTML navigation. The SEO check verifies those links and their current-language
indicators in addition to canonical and hreflang metadata.

The build also generates a root `404.html`. Cloudflare Pages uses it to return
HTTP 404 for missing routes instead of treating this static site as a single-page
app and returning the homepage with HTTP 200. Error-page assets use root-relative
paths so they also load for missing nested URLs.

## IndexNow notifications

This site uses the [IndexNow protocol](https://www.indexnow.org/documentation)
to notify participating search engines about deployed content changes.
`indexnow.json` identifies this host and its ownership file. The matching root
`.txt` file is intentionally public ownership proof, not a Bing account or
Cloudflare credential. Keep its filename and contents consistent.

After a deployment succeeds, preview and then submit only the canonical URLs
whose content was added or updated:

```sh
python3 scripts/submit_indexnow.py --url https://auto-rc.luopeike.com/
python3 scripts/submit_indexnow.py --url https://auto-rc.luopeike.com/ --submit
```

Repeat `--url` for multiple changed pages. The script rejects other hosts,
preview pages, and noncanonical fallback URLs; verifies the live ownership file
before sending; and distinguishes HTTP 200 receipt from HTTP 202 pending key
validation. A successful notification does not guarantee crawling, indexing,
ranking, or immediate disappearance of Bing Webmaster recommendations. Future
deployments need this notification step; the static website does not send one
on each visitor page load. Submit evidence and webmaster screenshots stay local.

## Search Pages

Localized landing pages are available under:

```text
/<locale>/
```

Localized help, support, and privacy pages are available under:

```text
/<locale>/help
/<locale>/support
/<locale>/privacy-policy
```

Examples:

- https://auto-rc.luopeike.com/
- https://auto-rc.luopeike.com/help
- https://auto-rc.luopeike.com/zh-Hans/
- https://auto-rc.luopeike.com/ja/help
- https://auto-rc.luopeike.com/de-DE/support
- https://auto-rc.luopeike.com/fr-FR/privacy-policy

Utility pages used for screenshot previews are excluded from indexing with `robots.txt` and page-level `noindex` tags.
