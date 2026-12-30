#!/usr/bin/env python3
"""Build focused static pages from retained editorial sections, without editing research data."""
from html import escape
from html.parser import HTMLParser
import json
import hashlib
from pathlib import Path
import re
import runpy
from datetime import date
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
THEMES = {"prediction": "prediction.html", "intervention": "intervention.html", "twin": "digital-twins.html", "interface": "mixed-reality.html"}
THEME_LABELS = {"prediction": "Health modeling & disease prediction", "intervention": "Intervention & counterfactual reasoning", "twin": "Personal digital twins & simulation", "interface": "Smart wearables & mixed reality"}
NAV = [("./", "Home"), ("columns.html", "Research columns"), ("guide.html", "Research guide"), ("evidence.html", "Evidence"), ("library.html", "Library"), ("sources.html", "Text sources")]
DESCRIPTIONS = {
    "index.html": "Explore wearable AI research on health prediction, causal intervention, personal digital twins and smart-glasses interfaces, with papers and evidence boundaries.",
    "columns.html": "Compare four wearable AI research themes: disease prediction, intervention and counterfactual reasoning, personal digital twins, and mixed-reality interfaces.",
    "guide.html": "Understand wearable AI research methods, sensing modalities, evidence types and the route from health-state prediction to intervention and personal simulation.",
    "story.html": "Follow an illustrated guide from wearable body signals and learned representations to study evidence, health decisions and research resources.",
    "models.html": "Explore wearable AI sensor and model families, including ECG, PPG, EEG, EMG, motion sensing and physiological foundation models.",
    "history.html": "Trace wearable AI research through publication years, datasets, model families and study milestones, with explicit limits on chronological interpretation.",
    "evidence.html": "Compare wearable AI study designs, claim types and evidence depth. Distinguish predictive results, causal effects, clinical outcomes and deployment claims.",
    "library.html": "Search 396 accepted wearable AI papers and resources by signal, year and research type, with links to all 45 watchlist candidates and the static source directory.",
    "compare.html": "Compare wearable AI datasets, models, research families and evidence. Inspect watchlist status, provenance and limitations without treating counts as rankings.",
    "prediction.html": "Read wearable AI papers on health modeling and disease prediction, from activity recognition and digital biomarkers to physiological foundation models.",
    "intervention.html": "Explore wearable AI intervention studies, adaptive policies and counterfactual reasoning, with causal assumptions, clinical trial evidence and limitations.",
    "digital-twins.html": "Study personal digital twins and physiological simulation, including diabetes models, individual adaptation and the limits of predictive and causal twin claims.",
    "mixed-reality.html": "Track smart glasses, egocentric sensing, neural interfaces and mixed-reality interaction as potential entry points to personal digital twins.",
    "research-map.html": "Compare wearable AI research across four chronological themes, inspect source-linked technology changes and browse all 441 accepted and watchlist resources.",
}


def validate_editorial(editorial, payload):
    """Validate presentation-only briefs against actual repository IDs."""
    edited = date.fromisoformat(editorial['edited_on'])
    assert re.fullmatch(r'[0-9a-f]{40}', editorial['repository_commit']), 'Missing source revision'
    assert editorial['scope'].strip(), 'Missing scope'
    assert set(editorial['columns']) == set(THEMES), 'Exactly four columns required'
    known = {r['id'] for r in payload['records']} | {'signal-' + s['id'] for s in payload['radar']['signals']}
    for brief in editorial['columns'].values():
        for field in ('description', 'headline', 'summary', 'status', 'use', 'takeaway'):
            assert brief[field].strip(), f'Missing {field}'
        assert len(set(brief['ids'])) >= 2, 'A trend needs more than one supporting work'
        assert set(brief['ids']) <= known, 'Unknown trend source'
        assert len(brief['evolution']) >= 2, 'Research history needs comparisons'
        prior_end = 0
        source_years = {r['id']: r['year'] for r in payload['records']}
        source_years.update({'signal-' + s['id']: int(s['event_date'][:4]) for s in payload['radar']['signals']})
        for stage in brief['evolution']:
            assert prior_end < stage['start'] <= stage['end'] <= edited.year, 'Overlapping or invalid research periods'
            prior_end = stage['end']
            for field in ('headline', 'change', 'meaning', 'limit'):
                assert stage[field].strip(), f'Missing history {field}'
            assert stage['ids'] and set(stage['ids']) <= known, 'Unknown history source'
            assert all(stage['start'] <= source_years[id] <= stage['end'] for id in stage['ids']), 'History source outside stated period'
        assert len(brief['dimensions']) == 6
        assert {d['kind'] for d in brief['dimensions']} == {'Methods','Data','Hardware','Functions','Performance','New directions'}
        for dimension in brief['dimensions']:
            assert dimension['text'].strip()
            assert dimension['answer'].strip(), 'Missing direct answer'
            assert dimension['basis'] in {'synthesis','study','review','no_update','proposal','dataset','prototype','product'}, 'Missing evidence scope'
            assert dimension['ids'] or dimension['basis'] == 'no_update', 'A factual answer needs a source'
            assert set(dimension['ids']) <= known, 'Unknown comparison source'
        assert len(brief['stories']) == 3
        assert len({s['id'] for s in brief['stories']}) == 3, 'Duplicate featured work'
        for story in brief['stories']:
            assert story['id'] in known, 'Unknown featured work'
            for field in ('name','date','headline','change','result','before','benefit','condition','locator'):
                assert story[field].strip(), f'Missing study {field}'
            source = urlsplit(story['source'])
            assert source.scheme == 'https' and source.netloc and not source.username and not source.password, 'Invalid source link'
            assert date.fromisoformat(story['checked_on']) <= edited, 'Source check after editorial date'
    return editorial


class Fragments(HTMLParser):
    """Find exact source spans without normalizing SVG, text or attributes."""
    def __init__(self, text):
        super().__init__(convert_charrefs=False)
        self.text = text
        self.lines = [0]
        self.lines.extend(m.end() for m in re.finditer("\n", text))
        self.stack, self.parts = [], {}
        self.feed(text)

    def source_offset(self):
        line, col = self.getpos()
        return self.lines[line - 1] + col

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag not in {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}:
            self.stack.append((tag, self.source_offset(), attrs.get("id"), attrs.get("class", "")))

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_endtag(self, tag):
        if not self.stack or self.stack[-1][0] != tag:
            raise ValueError(f"Unbalanced source HTML: {tag} at {self.getpos()}")
        _, start, key, classes = self.stack.pop()
        source = self.text[start:self.text.index(">", self.source_offset()) + 1]
        if key:
            self.parts[key] = source
        for cls in classes.split():
            self.parts.setdefault("." + cls, source)


def header():
    links = "".join(f'<a href="{url}">{label}</a>' for url, label in NAV)
    return f'''<header class="site-header">
<div class="brand-cluster"><a class="brand" href="./"><img class="ti-logo" src="assets/images/timeinfra-sphere.svg" width="32" height="32" alt=""><span>Awesome Wearable AI</span></a><a class="ecosystem-pill" href="https://timeinfra.tech/" target="_blank" rel="noreferrer" title="Part of the TimeInfra ecosystem">TimeInfra ↗</a></div>
<nav id="primary-navigation" aria-label="Primary navigation">{links}<a class="nav-github" href="https://github.com/ZipengWu365/awesome-wearable-ai" target="_blank" rel="noreferrer">GitHub ↗</a></nav>
<button class="menu-button" type="button" aria-expanded="false" aria-controls="primary-navigation" aria-label="Open navigation">Menu</button></header>'''


def banner(title, text, parent="Home", parent_url="./"):
    return f'<div class="page-intro"><nav aria-label="Breadcrumb"><a href="{parent_url}">{parent}</a><span aria-hidden="true"> / </span><span>{title}</span></nav><h1>{title}</h1><p>{text}</p></div>'


def version_assets(html):
    for name in ('styles.css', 'navigation.css', 'explorer3d.css', 'navigation.js', 'app.js', 'explorer3d-data.js', 'hero3d.js', 'explorer3d.js', 'atlas3d.js'):
        path = ROOT / name
        if path.exists():
            digest = hashlib.sha256(path.read_bytes()).hexdigest()[:12]
            html = html.replace(f'"{name}"', f'"{name}?v={digest}"')
    return html


def theme_cards(payload, editorial):
    cards = []
    for r in payload["routes"]:
        brief = editorial['columns'][r['id']]
        cards.append(f'<a class="directory-card" href="{THEMES[r["id"]]}" style="--theme:{r["color"]}"><span>COLUMN {r["number"]}</span><h3>{escape(THEME_LABELS[r["id"]])}</h3><p>{escape(brief["description"])}</p><b>Explore this topic</b></a>')
    return '<div class="page-directory">' + "".join(cards) + '</div>'


def publication_digest(payload, editorial, include_3d_jump=False):
    signals = {s['id']:s for s in payload['radar']['signals']}
    rows = []
    for route in payload['routes']:
        brief = editorial['columns'][route['id']]
        links = []
        for id in brief['latest_ids']:
            signal = signals[id.removeprefix('signal-')]
            links.append(f'<a href="{THEMES[route["id"]]}#{escape(id, quote=True)}">{escape(signal["short_name"])}</a>')
        jump = f'<a class="home-3d-jump" href="#explore-3d" data-load-case="{route["id"]}">Inspect in 3D ↑</a>' if include_3d_jump else f'<a class="home-3d-jump" href="./#explore-3d">Explore in 3D ↗</a>'
        rows.append(f'<article class="home-publication" style="--theme:{route["color"]}"><h3>{escape(THEME_LABELS[route["id"]])}</h3><p>{escape(brief["latest_summary"])}</p><div>{"".join(links)}</div><a class="home-paper-index" href="{THEMES[route["id"]]}#column-new-papers">All new reading in this column</a>{jump}</article>')
    return '<section class="home-publications" aria-labelledby="home-publications-title"><p class="eyebrow">READING UPDATE · 28 DECEMBER 2026</p><h2 id="home-publications-title">New journal and conference papers</h2><p>22 added papers from Nature Portfolio, Science Advances, PNAS Nexus and the 2026 NeurIPS, ICML and ICLR conferences, plus a conference update for GlucoFM. Publication dates, website addition dates and manuscript revisions are shown with each paper.</p><div class="home-publication-grid">'+''.join(rows)+'</div></section>'


def build():
    seo = runpy.run_path(str(ROOT / 'seo.py'))
    explorer = runpy.run_path(str(ROOT / 'explorer3d.py'))
    page_head = seo['page_head']
    source = (ROOT / "templates/editorial.html").read_text()
    fragments = Fragments(source).parts
    research = (ROOT / "research-map.html").read_text()
    data_match = re.search(r'<script id="research-data" type="application/json">(.*?)</script>', research, re.S)
    payload = json.loads(data_match.group(1))
    editorial = validate_editorial(json.loads((ROOT / 'editorial-briefs.json').read_text()), payload)
    data_3d = explorer['build_3d_payload'](payload, editorial)
    (ROOT / 'explorer3d-data.js').write_bytes(explorer['serialize_3d_data_js'](data_3d).encode('utf-8'))
    head = source[source.index("<head>"):source.index("</head>") + len("</head>")]
    head = head.replace('content="#f6f8f2"', 'content="#fbfbfe"')
    footer = fragments[".site-footer"].replace(
        '<span class="brand-mark" aria-hidden="true"><i></i><i></i><i></i></span>',
        '<img class="ti-logo" src="assets/images/timeinfra-sphere.svg" width="26" height="26" alt="">',
    )
    shelf = fragments["detail-shelf"] + '<div class="shelf-backdrop" hidden></div>'
    cards = theme_cards(payload, editorial)
    digest_home = publication_digest(payload, editorial, include_3d_jump=True)
    digest = publication_digest(payload, editorial, include_3d_jump=False)
    resource_panels = [("lifecycle", "Lifecycle matrix", ".matrix-card"), ("families", "Research families", ".family-browser-card"), ("datasets", "Datasets", ".dataset-table-card"), ("evidence", "Evidence crosswalk", ".evidence-crosswalk-card"), ("watchlist", "Watchlist", ".watchlist-card"), ("downloads", "Downloads", ".resource-hub-card")]
    resource_tabs = '<nav class="page-shortcuts resource-tabs" aria-label="Comparison pages">' + ''.join(f'<a href="compare.html?panel={key}">{label}</a>' for key,label,_ in resource_panels) + '</nav>'
    comparisons = '<section class="comparison-section"><div class="comparison-grid">' + ''.join(fragments[cls].replace('<article ', f'<article data-comparison-panel="{key}" ' + ('' if key=='lifecycle' else 'hidden '), 1) for key,_,cls in resource_panels) + '</div></section>'
    landing = '<section class="home-directory" aria-labelledby="home-columns"><p class="eyebrow">CHOOSE A RESEARCH COLUMN</p><h2 id="home-columns">Four areas of wearable AI research</h2><p>Start with a research tree, then read the trends and complete literature for that area.</p>' + cards + '</section>'
    guide_links = '<nav class="page-shortcuts" aria-label="Research guide pages"><a href="guide.html">Lifecycle &amp; taxonomy</a><a href="story.html">Animated explanation</a><a href="models.html">Sensor &amp; model families</a><a href="history.html">Research through time</a></nav>'
    scene_links = '<nav class="page-shortcuts story-chapters" aria-label="Jump to a story chapter">' + ''.join(f'<a href="#{key}">{label}</a>' for key,label in [('signals','01 Signals'),('representations','02 Learned features'),('lifecycle-story','03 Lifecycle'),('resource-types-story','04 Resource types'),('evidence','05 Evidence'),('review-depth-story','06 Review depth')]) + '</nav>'
    pages = {
        "index.html": ("Wearable AI research evolution", explorer['hero_3d_html'](payload, editorial) + explorer['frontier_brief_html'](data_3d) + explorer['explorer_3d_html'](data_3d) + landing + digest_home + explorer['start_here_html'](payload) + explorer['pyramid_architecture_html'](payload)),
        "columns.html": ("Four research columns", banner("Four research columns", "Choose a topic for the November and December 2026 paper additions, research summaries and complete timeline.") + '<section class="directory-section">' + cards + '</section>'+digest),
        "guide.html": ("Research guide", banner("How wearable-AI research fits together", "Understand the lifecycle and technical roles before comparing individual studies.") + guide_links + fragments["reading-terms"] + fragments["taxonomy"]),
        "story.html": ("Animated research guide", banner("From body signals to decisions", "An optional visual explanation. Scroll through six scenes, or use the chapter links to go directly to a concept.", "Research guide", "guide.html") + guide_links + scene_links + fragments["story"]),
        "models.html": ("Sensor & model families", banner("Sensor & model families", "Browse the model landscape by signal and research family.", "Research guide", "guide.html") + guide_links + fragments["model-landscape"]),
        "history.html": ("Research through time", banner("Research through time", "A visual overview of the repository. Explore the 3D chronological strata below or open any research column for the full paper-by-paper timeline.", "Research guide", "guide.html") + guide_links + explorer['history_3d_html'](data_3d) + fragments["research-map"]),
        "evidence.html": ("Evidence & study claims", banner("What does the evidence support?", "Compare study designs, claim types and the depth of the repository’s review.") + fragments["evidence-map"]),
        "library.html": ("Research library", banner("Search the research library", "Search the original 396 accepted records in the map or list. The research columns also include the November journal and conference additions and all 45 watchlist candidates.") + '<nav class="page-shortcuts" aria-label="Resource views"><a href="library.html">Interactive library</a><a href="compare.html">Comparison tables &amp; watchlist</a><a href="columns.html">New papers and research themes</a><a href="sources.html#intelligence">All source updates</a></nav>' + fragments["explore"]),
        "compare.html": ("Compare research resources", banner("Compare datasets, models and evidence", "Choose one focused table. The other views remain available from the navigation below.", "Library", "library.html") + resource_tabs + comparisons),
    }
    owners = {}
    for filename, (_, content) in pages.items():
        for key in re.findall(r'\bid="([^"]+)"', content):
            owners.setdefault(key, filename)
    owners.update({"intelligence": "columns.html", "trend-prediction": "prediction.html", "trend-intervention": "intervention.html", "trend-twin": "digital-twins.html", "trend-interface": "mixed-reality.html", "comparison-lab": "compare.html", "community": "columns.html"})

    def links(text, current):
        def anchor(m):
            key = m.group(1)
            if key == "top": return 'href="./"'
            target = owners.get(key)
            if not target or target == current: return m.group(0)
            fragment = "" if key in {"intelligence", "comparison-lab", "community"} or key.startswith("trend-") else "#" + key
            if target == "index.html":
                target = "./"
            return f'href="{target}{fragment}"'
        text = re.sub(r'href="#([^\"]+)"', anchor, text)
        for theme, target in THEMES.items():
            text = text.replace('research-map.html?theme=' + theme, target)
            text = text.replace('research-map.html#assessment-' + theme, target)
        return text.replace('href="research-map.html"', 'href="columns.html"')

    for filename, (title, content) in pages.items():
        rendered_head = page_head(head, filename, title + ' · Awesome Wearable AI', DESCRIPTIONS[filename], 'CollectionPage' if filename in ('columns.html', 'library.html', 'compare.html') else 'WebPage')
        rendered_head = rendered_head.replace('</head>', '<link rel="icon" href="assets/images/timeinfra-favicon.svg" type="image/svg+xml">\n<link rel="stylesheet" href="navigation.css">\n<link rel="stylesheet" href="explorer3d.css">\n</head>')
        intro_class = 'page-home' if filename == 'index.html' else 'page-interior'
        progress = '<div class="story-progress" aria-hidden="true"><span></span></div>' if filename == 'story.html' else ''
        old = '<script>window.ATLAS_ANCHOR_PAGES=' + json.dumps(owners) + ';</script>' if filename == 'index.html' else ''
        extra_scripts = ''
        if filename == 'index.html':
            extra_scripts = '<script src="explorer3d-data.js"></script><script src="hero3d.js"></script><script src="explorer3d.js"></script>'
        elif filename == 'history.html':
            extra_scripts = '<script src="explorer3d-data.js"></script><script src="atlas3d.js"></script>'
        rendered = '<!doctype html>\n<html lang="en">\n' + rendered_head + f'\n<body class="{intro_class}" data-scene="0"><a class="skip-link" href="#page-content">Skip to page content</a>' + header() + progress + '<main id="page-content">' + links(content, filename) + '</main>' + links(footer, filename) + shelf + old + '<script src="navigation.js"></script><script src="app.js"></script>' + extra_scripts + '</body></html>\n'
        (ROOT / filename).write_bytes(version_assets(rendered).replace('\r\n', '\n').encode('utf-8'))

    # Dedicated routes, not one long page or a hash-based tab pretending to be a page.
    for theme, filename in THEMES.items():
        column = research.replace('<body>', f'<body data-column-page="{theme}">')
        column = re.sub(r'<header class="columns-header">.*?</header>', header(), column, count=1, flags=re.S)
        column = column.replace('<style>/* Full-page', '<link rel="icon" href="assets/images/timeinfra-favicon.svg" type="image/svg+xml"><link rel="stylesheet" href="styles.css"><link rel="stylesheet" href="navigation.css"><link rel="stylesheet" href="explorer3d.css"><style>/* Full-page')
        column = column.replace('</body>', '<script src="navigation.js"></script></body>')
        title = THEME_LABELS[theme]
        column = re.sub(r'<div class="columns-intro">.*?</div>', '<div class="columns-intro"><p class="columns-kicker"><a href="columns.html">RESEARCH COLUMNS</a> / ' + escape(title.upper()) + '</p></div>', column, count=1, flags=re.S)
        column_head = re.search(r'<head>.*?</head>', column, re.S).group(0)
        column = column.replace(column_head, page_head(column_head, filename, title + ' · Awesome Wearable AI', DESCRIPTIONS[filename], 'CollectionPage'), 1)
        (ROOT / filename).write_bytes(version_assets(column).replace('\r\n', '\n').encode('utf-8'))
    discovery = {filename: {'title': title, 'description': DESCRIPTIONS[filename]} for filename, (title, _) in pages.items()}
    discovery.update({filename: {'title': THEME_LABELS[theme], 'description': DESCRIPTIONS[filename]} for theme, filename in THEMES.items()})
    discovery['research-map.html'] = {'title': 'Wearable AI research intelligence', 'description': DESCRIPTIONS['research-map.html']}
    seo['write_discovery_pages'](payload, discovery)
    print(f"Built {len(pages) + len(THEMES)} focused pages; all original research data unchanged")


if __name__ == '__main__':
    build()
