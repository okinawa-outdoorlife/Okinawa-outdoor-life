"""Shared, dependency-free presentation for existing and future articles."""
from html import escape, unescape
from html.parser import HTMLParser
from pathlib import Path
import re

MARKER = '<!-- ISLAND_ARTICLE_V1 -->'
ARTICLES = {
    'camp-okinawa-top10.html': ('沖縄おすすめキャンプ場10選', 'camp'),
    'okinawa-free-campgrounds.html': ('沖縄の無料キャンプ場まとめ', 'camp'),
    'solo-camp-guide.html': ('ソロキャンプ初心者ガイド', 'camp'),
    'camp-beginner-gear.html': ('キャンプ初心者の道具選び', 'camp'),
    'camera-beginner-guide.html': ('初心者向けカメラの選び方', 'camera'),
    'okinawa-photo-spots-top10.html': ('沖縄の絶景撮影スポット10選', 'camera'),
    'tent-ranking-top10.html': ('おすすめテントランキング', 'ranking'),
    'camp-chair-ranking.html': ('キャンプチェアランキング', 'ranking'),
    'led-lantern-ranking.html': ('LEDランタンランキング', 'ranking'),
}
CATEGORIES = {'camp': ('キャンプ', 'CAMP & NATURE'), 'camera': ('カメラ・撮影', 'PHOTO & ISLAND'), 'ranking': ('道具を選ぶ', 'OUTDOOR GEAR'), 'daily-articles': ('島の読みもの', 'ISLAND JOURNAL')}

def plain(value):
    return unescape(re.sub(r'<[^>]+>', '', value)).strip()

class Blocks(HTMLParser):
    """Find safe top-level boundaries without rewriting article text."""
    def __init__(self, text):
        super().__init__()
        self.offsets = [0]
        for line in text.splitlines(True):
            self.offsets.append(self.offsets[-1] + len(line))
        self.depth = 0
        self.starts = []
        self.feed(text)
    def handle_starttag(self, tag, attrs):
        if self.depth == 0 and tag in ('h2', 'section', 'div'):
            line, col = self.getpos()
            self.starts.append(self.offsets[line - 1] + col)
        if tag not in ('img', 'br', 'hr', 'input', 'meta', 'link', 'source', 'wbr', 'area', 'base', 'embed', 'param', 'track', 'col'):
            self.depth += 1
    def handle_endtag(self, tag):
        self.depth = max(0, self.depth - 1)
    def handle_startendtag(self, tag, attrs):
        pass

def render_article(source, path):
    if MARKER in source:
        return source
    path = Path(path)
    prefix = '../' if path.parent.name == 'daily' else ''
    category = ARTICLES.get(path.name, ('', 'daily-articles'))[1]
    label, eyebrow = CATEGORIES[category]
    heading = re.search(r'<h1\b[^>]*>(.*?)</h1>', source, re.S | re.I)
    if not heading:
        raise ValueError(f'Missing article title: {path}')
    title = plain(heading.group(1))
    head = re.search(r'<head\b[^>]*>(.*?)</head>', source, re.S | re.I).group(1)
    head = re.sub(r'<style\b[^>]*>.*?</style>', '', head, flags=re.S | re.I)
    body = re.search(r'<body\b[^>]*>(.*?)</body>', source, re.S | re.I).group(1)
    body = re.sub(r'<header\b[^>]*>.*?</header>|<footer\b[^>]*>.*?</footer>', '', body, flags=re.S | re.I)
    body = re.sub(r'<h1\b[^>]*>.*?</h1>', '', body, flags=re.S | re.I)
    body = re.sub(r'</?article\b[^>]*>', '', body, flags=re.I)
    body = re.sub(r'<a\b[^>]*class=["\']back["\'][^>]*>.*?</a>', '', body, flags=re.S | re.I)
    ids = set(re.findall(r'\bid=["\']([^"\']+)', body))
    toc = []
    def heading_id(match):
        attrs, text = match.groups()
        existing = re.search(r'\bid=["\']([^"\']+)', attrs)
        anchor = existing.group(1) if existing else f'read-{len(toc)+1}'
        while not existing and anchor in ids:
            anchor += '-section'
        ids.add(anchor)
        toc.append((anchor, plain(text)))
        return f'<h2{attrs}' + ('' if existing else f' id="{anchor}"') + f'>{text}</h2>'
    body = re.sub(r'<h2\b([^>]*)>(.*?)</h2>', heading_id, body, flags=re.S | re.I)
    photo = 'okinawa-sea.jpg' if category in ('camera', 'daily-articles') else 'okinawa-garden.jpg'
    other = 'okinawa-garden.jpg' if photo == 'okinawa-sea.jpg' else 'okinawa-sea.jpg'
    places = {'okinawa-sea.jpg': '沖縄県うるま市の海', 'okinawa-garden.jpg': '沖縄市・東南植物楽園の緑'}
    figure = f'<figure class="story-photo"><img src="{prefix}images/{other}" alt="{places[other]}" width="1600" height="1067" loading="lazy" decoding="async"><figcaption>{places[other]}。沖縄の風景写真です。紹介する各施設・商品の写真ではありません。</figcaption></figure>'
    boundaries = Blocks(body).starts
    if len(boundaries) > 2:
        pos = boundaries[len(boundaries)//2]
        body = body[:pos] + figure + body[pos:]
    else:
        body += figure
    same = [name for name, (_, cat) in ARTICLES.items() if cat == category and name != path.name]
    others = ['camp-okinawa-top10.html', 'okinawa-photo-spots-top10.html', 'camp-beginner-gear.html']
    selected = list(dict.fromkeys(same + [x for x in others if x != path.name]))[:3]
    cards = ''.join(f'<a class="next-card" href="{prefix}{name}"><span>{CATEGORIES[ARTICLES[name][1]][0]}</span><strong>{ARTICLES[name][0]}</strong><b aria-hidden="true">↗</b></a>' for name in selected)
    toc_links = ''.join(f'<li><a href="#{escape(anchor, quote=True)}">{escape(text)}</a></li>' for anchor, text in toc)
    date = f'<time datetime="{path.stem}">{path.stem} の記事</time>' if re.fullmatch(r'\d{4}-\d{2}-\d{2}', path.stem) else '<span>沖縄のアウトドアガイド</span>'
    return f'''<!DOCTYPE html><html lang="ja"><head>{head}
<link rel="stylesheet" href="{prefix}css/article.css"></head>
<body class="island-article">{MARKER}
<a class="skip" href="#article-content">本文へスキップ</a>
<header class="article-brand"><a href="{prefix}index.html" aria-label="Okinawa Outdoor Base ホーム"><svg viewBox="0 0 64 64" width="44" height="44" aria-hidden="true"><rect width="64" height="64" rx="18" fill="#183f36"/><circle cx="45" cy="18" r="7" fill="#ecc483"/><path d="M10 43l17-26 18 26H10" fill="none" stroke="#fff7e8" stroke-width="3"/><path d="M27 22v21m-15 7q9-6 19 0t21 0" fill="none" stroke="#82bba5" stroke-width="3"/></svg><span>OKINAWA<small>OUTDOOR BASE</small></span></a><a class="home-link" href="{prefix}index.html">ホームへ ↗</a></header>
<nav class="breadcrumbs" aria-label="パンくず"><a href="{prefix}index.html">ホーム</a><span aria-hidden="true">/</span><a href="{prefix}index.html#{category}">{label}</a></nav>
<div class="article-hero"><img src="{prefix}images/{photo}" alt="" width="1600" height="1067" fetchpriority="high"><div class="hero-shade"></div><div class="article-title"><p class="eyebrow">{eyebrow}</p><h1>{escape(title)}</h1><p class="article-meta">{date}</p></div></div>
<p class="hero-note">背景：{places[photo]}（記事のイメージ写真）</p>
<main id="article-content" class="reading-layout">
<aside class="contents"><details><summary>この記事の目次 <span>開く / 閉じる</span></summary><nav aria-label="記事の目次"><ol>{toc_links}</ol></nav></details><p>気になるところから、<br>島の時間を楽しもう。</p></aside>
<article class="article-body">{body}</article>
</main>
<section class="related" aria-labelledby="related-heading"><p class="eyebrow">KEEP EXPLORING</p><h2 id="related-heading">次の楽しみを見つける</h2><div class="related-grid">{cards}</div><a class="all-stories" href="{prefix}index.html#{category}">{label}の記事へ戻る →</a></section>
<footer class="article-footer"><strong>OKINAWA OUTDOOR BASE</strong><p>島の自然を、もっと身近に。</p><p class="photo-credits">写真：<a href="https://unsplash.com/photos/aerial-photography-of-sea-beside-green-trees-during-daytime-Fim4XEASDZc">Ryo Yoshitake（うるま市の海）</a> / <a href="https://unsplash.com/photos/landscape-photography-of-road-UghHZmnJw58">Jacob Plumb（東南植物楽園）</a> · <a href="https://unsplash.com/license">Unsplash License</a></p><a href="{prefix}index.html">ホームへ戻る</a></footer>
</body></html>'''

if __name__ == '__main__':
    root = Path(__file__).resolve().parents[1]
    files = [root / name for name in ARTICLES]
    files += sorted(p for p in (root / 'daily').glob('*.html') if re.fullmatch(r'\d{4}-\d{2}-\d{2}', p.stem))
    count = 0
    for file in files:
        source = file.read_text(encoding='utf-8')
        result = render_article(source, file)
        if source != result:
            file.write_text(result, encoding='utf-8')
            count += 1
    print(f'Styled {count} articles')
