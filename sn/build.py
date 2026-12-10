#!/usr/bin/env python3
"""Builds the static website into dist/ from products.json. Netlify runs this on every deploy."""
import re
import json, os, shutil, html, datetime
os.chdir(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open('config.json', encoding='utf-8')); CFG['site'] = os.environ.get('SITE_URL') or CFG['site']
CFG['owner_email'] = os.environ.get('OWNER_EMAIL') or CFG['owner_email']
if not CFG['site'] or 'example' in CFG['site'] or 'sharpalign.com' in CFG['site']: CFG['site'] = 'https://sharpalign.shop'  # safety: your real domain
if CFG['owner_email'].startswith('you@') or CFG['owner_email'].endswith('@sharpalign.com'): print('WARNING: owner_email is still the placeholder. Set OWNER_EMAIL in Netlify or owner_email in config.json.')
SITE = CFG['site'].rstrip('/')
E = lambda s: html.escape(str(s), quote=True)
INR = lambda n: '₹{:,}'.format(int(n))
load = lambda f, d: json.load(open(f, encoding='utf-8')) if os.path.isfile(f) else d
CAMP = load('campaign.json', {'enabled': False})
BUNDLE = load('bundle.json', {'enabled': False, 'tiers': [], 'max_items': 10})
BUNDLE['tiers'] = sorted(BUNDLE.get('tiers', []), key=lambda t: t['items'])
BUNDLE['enabled'] = bool(BUNDLE.get('multi_discount'))  # percent-off tiers stay OFF unless bundle.json says "multi_discount": true
import re as _re
ADMIN_PATH = str(load('admin.json', {'path': 'admin'}).get('path', 'admin')).strip('/ ')
if not _re.fullmatch(r'[a-z0-9-]{4,40}', ADMIN_PATH): raise SystemExit('admin.json: "path" must be 4-40 lowercase letters, numbers or dashes')
FAV = '<link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="icon" href="/favicon.ico" sizes="48x48"><link rel="apple-touch-icon" href="/apple-touch-icon.png">'
VERIFY = '<meta name="google-site-verification" content="4OWIA6uXwCPAwnlCH-6DOGCC58_7IFrwTYMBWW9ciGA">'
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
_ms = lambda x: int(datetime.datetime.fromisoformat(x).timestamp() * 1000)
_dd = lambda ms: datetime.datetime.fromtimestamp(ms / 1000, tz=IST).strftime('%d %b %Y').lstrip('0')
CP = {'enabled': False}
if CAMP.get('enabled'):
    _t0 = _ms(CAMP['start']); _D = 86400000; _ph = {}
    for _c, _f in CAMP['phases'].items():
        _ph[_c] = dict({'open': _t0 + int(_f['open_day']) * _D, 'end': _t0 + (int(_f['open_day']) + int(_f['days'])) * _D}, **{k: _f[k] for k in ('launch_price', 'discount_pct', 'reward_price', 'reward_pct', 'reward_days', 'waitlist_required') if k in _f})
    _pk = CAMP.get('perks', {})
    CP = {'enabled': True, 'start': _t0, 'unlock_referrals': CAMP['unlock_referrals'], 'phases': _ph, 'perks': _pk, 'min_pay_pct': CAMP.get('min_pay_pct', 30), 'rank_end': _t0 + int(_pk.get('ranking_days', 45)) * _D, 'prizes': CAMP.get('prizes', [])}
CATS = {
 'kids': dict(name='Kid Sharpalign', short='Kids', title='Kids Story Books & ABC Rhymes (PDF) | Kid Sharpalign', meta='Kids story books, ABC rhymes and picture books as instant PDF downloads. Pay with UPI or card and read today.', h1='Story time starts here!', intro='Bedtime stories, ABC rhymes and picture books for little ones. Download the PDF and read together tonight.', emo='', sub='Story books and ABC rhymes', ic='🦊'),
 'cooking': dict(name='Cooking Sharpalign', short='Cooking', title='Easy Cookbooks & Recipe PDFs | Cooking Sharpalign', meta='Easy Indian dinners, tiffin ideas and eggless baking cookbooks as instant PDF downloads.', h1='Today’s menu: easy recipes to download', intro='Quick dinners, tiffin ideas and baking, with shopping lists you can print.', emo='🍳 🥘 🧁 🥗', sub='Easy recipes and meal planners', ic='🍛'),
 'journals': dict(name='Journal Sharpalign', short='Journals', title='Guided Journals & Planners (PDF) | Journal Sharpalign', meta='Manifestation, gratitude and daily planner journals as printable PDF downloads.', h1='Write it down. Make it happen.', intro='Guided journals for gratitude, manifestation and daily reset. Print them or type right in the PDF.', emo='✨ 🌿 ☕ 📓', sub='Gratitude and manifestation', ic='✨'),
 'novels': dict(name='Sharpalign Novels', short='Novels', title='Novels to Read as PDF | Sharpalign Novels', meta='Read our novels as instant PDF downloads on any phone, tablet or computer.', h1='Stories for your next quiet evening', intro='Download a novel as a PDF and read it on any device.', emo='', sub='Novels to read anywhere', ic='📖'),
 'websites': dict(name='Sharpalign Websites', short='Websites', title='Website Templates (HTML, CSS, JavaScript) | Sharpalign Websites', meta='Ready-made website templates as instant ZIP downloads. See the preview pictures, pay once and start editing.', h1='Launch your website faster', intro='Ready-made website templates you can edit and upload to any hosting. See the preview pictures, pay once and download the ZIP.', emo='', sub='Ready-made website templates', ic='🌐'),
 'trading': dict(name='Trading Sharpalign', short='Trading', title='Trading Guides & Strategy PDFs for Beginners | Trading Sharpalign', meta='Trading guides as instant PDF downloads: chart reading, risk management and trading journals. Educational content for learners.', h1='Learn to read the market', intro='Clear, practical trading guides on charts, risk and discipline. Download the PDF and study at your own pace.', emo='', sub='Chart reading and risk management', ic='📈'),
}
products = load('products.json', []); _rv = load('reviews.json', [])
reviews = [r for r in _rv if r.get('real') is True]  # only reviews you mark "real": true are shown to visitors and Google
if len(reviews) != len(_rv): print('NOTE: %d review(s) in reviews.json were skipped because they are not marked "real": true. Only show real customer reviews.' % (len(_rv) - len(reviews)))
EX = {}
try:  # pull products, covers, PDFs list and approved reviews saved in the admin page
    import urllib.request
    if os.environ.get('EXPORT_KEY'):
        base = (os.environ.get('URL') or SITE).rstrip('/')
        EX = json.load(urllib.request.urlopen(urllib.request.Request(base + '/api/export', headers={'x-export-key': os.environ['EXPORT_KEY'], 'User-Agent': 'sharpalign-build'}), timeout=25))
        print('Loaded admin data: %d products, %d reviews' % (len(EX.get('products', [])), len(EX.get('reviews', []))))
except Exception as e:
    print('Admin data not loaded, using files only:', e)
rem = set(EX.get('removed', []))
products = [p for p in products if p['slug'] not in rem]
adm = {p['slug']: p for p in EX.get('products', [])}
products = [adm.pop(p['slug'], p) for p in products] + list(adm.values())
reviews = reviews + EX.get('reviews', [])
pdfs = set(EX.get('pdfs', [])); covs = EX.get('covers', {})
shutil.rmtree('dist', ignore_errors=True); os.makedirs('dist'); shutil.copytree('static', 'dist/assets')
if os.path.isdir('covers'): shutil.copytree('covers', 'dist/covers', ignore=shutil.ignore_patterns('README*'))
os.makedirs('dist/covers', exist_ok=True)
import base64
for sl, data in covs.items(): open('dist/covers/%s.jpg' % sl, 'wb').write(base64.b64decode(data))
for p in products:
    p['pdf'] = os.path.isfile('private-pdfs/%s.pdf' % p['slug']) or os.path.isfile('private-pdfs/%s.zip' % p['slug']) or p['slug'] in pdfs
    p['img'] = next(('%s.%s' % (p['slug'], x) for x in ('jpg', 'jpeg', 'png', 'webp') if os.path.isfile('dist/covers/%s.%s' % (p['slug'], x))), '')
    p['gallery'] = (EX.get('gallery') or {}).get(p['slug'], [])
    p['sample'] = p['slug'] in set(EX.get('samples', [])) or any(os.path.isfile('private-pdfs/%s-sample.%s' % (p['slug'], e)) for e in ('pdf', 'zip'))
    _gd = 'gallery/%s' % p['slug']
    p['gfiles'] = sorted(f for f in os.listdir(_gd) if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))) if os.path.isdir(_gd) else []
    for _f in p['gfiles']:
        os.makedirs('dist/inside/%s' % p['slug'], exist_ok=True); shutil.copy(os.path.join(_gd, _f), 'dist/inside/%s/%s' % (p['slug'], _f))
    if len(str(p.get('desc', '')).split()) < 150: print('SEO NOTE: "%s" has a short description (%d words). Aim for 200+ unique words.' % (p['slug'], len(str(p.get('desc', '')).split())))
def write(path, s):
    path = os.path.join('dist', path.lstrip('/')); os.makedirs(os.path.dirname(path), exist_ok=True); open(path, 'w', encoding='utf-8').write(s)
# data for the serverless functions
os.makedirs('netlify/functions', exist_ok=True)
open('netlify/functions/_config.mjs', 'w', encoding='utf-8').write('export default ' + json.dumps({'campaign': CP, 'bundle': BUNDLE, 'admin_path': ADMIN_PATH, **{k: CFG[k] for k in ('owner_email', 'from_name', 'ref_commission_pct', 'friend_discount_pct', 'credit_max_pct', 'hold_days', 'link_days', 'max_downloads')}}) + ';\n')
open('netlify/functions/_products.mjs', 'w', encoding='utf-8').write('export default ' + json.dumps({p['slug']: {'title': p['title'], 'price': int(p['price']), 'pdf': p['pdf'], 'cat': p['cat'], 'prices': p.get('prices', {}), 'short': p.get('short', ''), 'emoji': p.get('emoji', '📘'), 'color': p.get('color', '#3b82f6'), 'added': p.get('added', ''), 'img': p['img'], 'sample': bool(p['sample'])} for p in products}, ensure_ascii=False) + ';\n')

stars = lambda n: '★' * int(round(n)) + '☆' * (5 - int(round(n)))
reviews = [r for r in reviews if r.get('slug') and r.get('rating') and r.get('text')]  # ignore malformed or sample rows
rv = lambda s: [r for r in reviews if r['slug'] == s]
avg = lambda r: sum(x['rating'] for x in r) / len(r) if r else 0
href = lambda p: '/%s/%s/' % (p['cat'], p['slug'])
ldjs = lambda j: '<script type="application/ld+json">' + json.dumps(j, ensure_ascii=False).replace('<', '\\u003c') + '</script>'
FONTS = 'https://fonts.googleapis.com/css2?family=Baloo+2:wght@500;800&amp;family=Caveat:wght@600;700&amp;family=Caveat+Brush&amp;family=Cormorant+Garamond:wght@500;700&amp;family=Nunito:wght@400;700&amp;family=Space+Grotesk:wght@500;700&amp;display=swap'
CAMPJS = ('<script>window.SA_CAMP=%s</script>' % json.dumps(dict(CP, names={k: c['short'] for k, c in CATS.items()}, rankEndText=_dd(CP['rank_end'])))) if CP['enabled'] else ''
CAMPJS += '<script>window.SA_BUNDLE=%s</script>' % json.dumps(BUNDLE)
def head(title, desc, theme, path='', ld=(), img='', noindex=False):
    u = SITE + '/' + path.lstrip('/')
    img = img or SITE + '/og-default.jpg'
    nav = ''.join('<a href="/%s/">%s</a>' % (k, E(c['short'])) for k, c in CATS.items()) + '<a href="/guides/">Guides</a>'
    return ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
      + VERIFY + FAV + '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>' +
      '<title>%s</title><meta name="description" content="%s"><link rel="canonical" href="%s">%s'
      '<meta property="og:title" content="%s"><meta property="og:description" content="%s"><meta property="og:type" content="website"><meta property="og:url" content="%s"><meta property="og:site_name" content="Sharpalign">%s'
      '<link rel="stylesheet" href="%s"><link rel="stylesheet" href="/assets/style.css"><script src="/assets/site.js" defer></script>%s%s</head>'
      '<body class="t-%s"><div class="top"><a class="logo" href="/">Sharpalign</a><nav aria-label="Main">%s</nav></div>') % (
      E(title), E(desc), E(u), '<meta name="robots" content="noindex">' if noindex else '<meta name="robots" content="index,follow,max-image-preview:large"><meta name="theme-color" content="#14213d">', E(title), E(desc), E(u),
      '<meta property="og:image" content="%s"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="%s"><meta property="og:locale" content="en_IN">' % (E(img or SITE + '/og-default.jpg'), E(img or SITE + '/og-default.jpg')), FONTS, CAMPJS, ''.join(ldjs(j) for j in ld), theme, nav)
SOCIAL = ' '.join('<a href="%s" rel="me noopener" target="_blank">%s</a>' % (E(u), {'x': 'X'}.get(n, n.title().replace('_', ' '))) for n, u in (CFG.get('social') or {}).items() if u) 
SOCIAL = (SOCIAL + '<br>') if SOCIAL else ''
FOOT = '<footer class="foot"><div class="w"><nav><a href="/guides/">Guides</a> <a href="/page/contact/">Contact</a> <a href="/page/refund/">Refund policy</a> <a href="/page/privacy/">Privacy</a> <a href="/page/terms/">Terms</a> <a href="/page/license/">Licence</a> <a href="/page/referral/">Referral terms</a> <a href="/refer/">Refer &amp; earn</a> <span data-rank><a href="/leaderboard/">Rewards</a> <a href="/page/rewards/">Rewards terms</a></span></nav><p>%s© %d Sharpalign. Instant digital downloads. Payments by Razorpay.</p></div></footer></body></html>' % (SOCIAL, datetime.date.today().year)
def kd(cat):
    return dict(one='website template', pl='website templates', view='View template', sample='Free sample download') if cat == 'websites' else dict(one='PDF', pl='PDFs', view='View PDF', sample='Free sample PDF')
def disc(k): return '<p class="disc"><b>Educational only.</b> These guides teach trading concepts. They are not investment advice or stock tips, and they do not promise profits. Trading carries a risk of loss. Please speak to a SEBI-registered adviser before investing.</p>' if k == 'trading' else ''
def deco(k):
    if k == 'websites': return '<div class="browser" aria-hidden="true"><div class="bar2"><i></i><i></i><i></i><span>yourwebsite.com</span></div><div class="bbody"><b class="hd"></b><b></b><b></b><b class="half"></b></div></div>'
    if k == 'trading': return '<div class="candles" aria-hidden="true">' + ''.join('<i style="height:%dpx;background:%s"></i>' % (h, '#22c55e' if g else '#ef4444') for h, g in [(60,1),(95,0),(75,1),(125,1),(100,0),(150,1),(130,0),(175,1)]) + '</div>'
    if k == 'kids': return '<div class="sun"></div><div class="cloud" style="left:6%;top:50px"></div><div class="cloud" style="left:48%;top:20px;transform:scale(.75)"></div><div class="rainbow"></div>'
    return ''
def cvparts(p):
    if p['img']: return ' img', '<img src="/covers/%s" alt="%s" loading="lazy" width="600" height="800">' % (E(p['img']), E(p.get('alt') or 'Cover of ' + p['title']))
    return '', '%s<small>%s</small>' % (E(p['emoji']), E(p['title']))
def card(p):
    r = rv(p['slug']); cls, inner = cvparts(p)
    s = '<article class="card" data-slug="%s"><a class="cv%s" href="%s" style="background:%s"%s tabindex="-1">%s</a>' % (E(p['slug']), cls, href(p), E(p['color']), '' if p['img'] else ' aria-hidden="true"', inner)
    s += '<h3><a href="%s">%s</a></h3><p>%s</p>' % (href(p), E(p['title']), E(p['short']))
    if r: s += '<div class="rate"><span class="stars" aria-label="%.1f out of 5">%s</span> (%d)</div>' % (avg(r), stars(avg(r)), len(r))
    return s + '<div class="row"><span class="pr" data-cat="%s" data-price="%d">%s</span><a class="buy" href="%s">%s</a></div></article>' % (p['cat'], int(p['price']), INR(p['price']), href(p), kd(p['cat'])['view'] if p['pdf'] else 'Coming soon')

def _ph_text(c, f):
    t = []
    if f.get('launch_price'): t.append('every book %s' % INR(f['launch_price']))
    if f.get('discount_pct'): t.append('%d%% off%s' % (f['discount_pct'], ' for people on the waitlist' if f.get('waitlist_required') else ''))
    if f.get('reward_price') or f.get('reward_pct'): t.append('refer %d friends and get all books for %s for %d days' % (CP['unlock_referrals'], INR(f['reward_price']) if f.get('reward_price') else '%d%% off' % f['reward_pct'], f.get('reward_days', 7)))
    return ', '.join(t)
SCHED = ''
if CP['enabled']:
    _rows = ''.join('<div class="ph" data-cat="%s"><b>%s</b><span>Opens %s%s</span><em class="st"></em></div>' % (c, E(CATS[c]['name']), _dd(f['open']), (' · ' + _ph_text(c, f)) if f['end'] > f['open'] else '') for c, f in sorted(CP['phases'].items(), key=lambda kv: kv[1]['open']) if c in CATS)
    SCHED = '<section class="panel" id="schedule"><h2>Launch schedule</h2><div class="phs">%s</div><p class="note">Every launch offer runs once and will not return. <span data-rank><a href="/leaderboard/">See rewards for top referrers</a></span></p></section>' % _rows

# ---- guides (articles from the guides/ folder) and short text for each section ----
def md(text):
    out = []; para = []; lst = []
    def inline(t):
        t = re.sub(r"(?<=\w)'(?=\w)", '\u2019', t); t = re.sub(r'"([^"]+)"', '\u201c\\1\u201d', t)
        t = E(t); t = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', t)
        return re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)', lambda m: '<a href="%s">%s</a>' % (m.group(2), m.group(1)), t)
    def fp():
        if para: out.append('<p>%s</p>' % inline(' '.join(para))); del para[:]
    def fl():
        if lst: out.append('<ul>%s</ul>' % ''.join('<li>%s</li>' % inline(x) for x in lst)); del lst[:]
    for line in text.split('\n'):
        t = line.strip()
        if not t: fp(); fl(); continue
        if t.startswith('## '): fp(); fl(); out.append('<h2>%s</h2>' % inline(t[3:])); continue
        if t.startswith('### '): fp(); fl(); out.append('<h3>%s</h3>' % inline(t[4:])); continue
        if t.startswith('- '): fp(); lst.append(t[2:]); continue
        para.append(t)
    fp(); fl(); return ''.join(out)
GUIDES = []
if os.path.isdir('guides'):
    for _fn in sorted(os.listdir('guides')):
        if not _fn.endswith('.md'): continue
        _raw = open(os.path.join('guides', _fn), encoding='utf-8').read(); _h, _, _b = _raw.partition('\n\n')
        _m = dict(l.split(': ', 1) for l in _h.split('\n') if ': ' in l)
        GUIDES.append(dict(slug=_fn[:-3], title=_m.get('title', _fn[:-3]), desc=_m.get('description', ''), cat=_m.get('category', 'home'), date=_m.get('date', '2026-01-01'), product=_m.get('product', ''), html=md(_b)))
today_s = datetime.date.today().isoformat()
def _words(h): return len(re.sub(r'<[^>]+>', ' ', h).split())
for _g in GUIDES: _g['words'] = _words(_g['html'])
_gs = {g['slug']: g for g in GUIDES}
def _addg(g, body_html):
    _gs[g['slug']] = dict(slug=g['slug'], cat=g.get('cat', 'home'), title=g['title'], desc=g.get('desc') or g['title'], date=g.get('date') or today_s, product=g.get('product', ''), html=body_html, words=_words(body_html))
for _g in load('guides.json', []):  # optional: guides kept in guides.json
    _b = _g.get('body', ''); _addg(_g, md('\n\n'.join(_b) if isinstance(_b, list) else _b))
for _g in EX.get('guides', []):  # guides written in the admin page (live after the next publish)
    _addg(_g, md('\n\n'.join(l.strip() for l in str(_g.get('body', '')).split('\n') if l.strip())))
GUIDES = sorted(_gs.values(), key=lambda x: x.get('date') or '2000-01-01', reverse=True)
for _g in GUIDES:
    _g['index'] = _g['words'] >= 250  # short articles are kept out of Google until they are long enough
    if not _g['index']: print('SEO NOTE: guide "%s" has only %d words, so it is hidden from Google. Expand it to 250+ words (600+ is better).' % (_g['slug'], _g['words']))
ABOUT = {
 'kids': 'Kid Sharpalign sells illustrated picture books and story PDFs for children aged 3 to 8, including bilingual English and Hindi editions. Our Little Champions Stories series follows curious, brave children who learn that practice, patience and teamwork take them far. Every book is a PDF that opens on any phone, tablet or computer, so you can read it at bedtime tonight or print it at home for your family or classroom. Each book page shows the age range, the number of pages, what is inside, pictures from inside the book and questions parents often ask. After payment you download the PDF straight away and we email you the same link. Looking for ideas to use alongside the books? Read our guides below.',
 'cooking': 'Cooking Sharpalign publishes recipe books and baking planners as PDFs. Each book explains the recipes step by step, with preparation time, resting or baking time and how much a recipe makes, so beginners can follow along and busy cooks can plan ahead. You can read a PDF on your phone in the kitchen or print the pages you use most. Every book page lists the number of pages, what is inside, preview pages, a free sample where we offer one, and answers to common questions. After payment the download opens right away and the same link is emailed to you. Browse the books above, or read our baking guides below.',
 'journals': 'Journal Sharpalign offers guided journals and planners as printable PDFs. You can type into them on a tablet or print the pages and write by hand. Short daily prompts for gratitude, manifestation and planning make it easy to build a habit in a few minutes a day. Each journal page shows the number of pages, what is inside and preview pictures, so you can see the layout before you buy. After payment you download the PDF at once, and you can print as many copies as you need for your own use.',
 'novels': 'Sharpalign Novels offers stories to read as PDF on a phone, tablet or computer. Each novel page shows the number of pages, a short description of the story, preview pictures and a free sample where we offer one, so you can read the opening before you buy. After payment the download opens straight away and the same link is emailed to you.',
 'trading': 'Trading Sharpalign publishes educational trading guides: chart reading, risk management and trading discipline for learners. These guides teach concepts and habits. They are not investment advice, they do not give buy or sell tips and they do not promise profits. Trading carries a risk of loss, so please speak to a SEBI-registered adviser before you invest money. Each guide page shows what is inside and preview pages, and the download opens right after payment.',
 'websites': 'Sharpalign Websites sells ready-made website templates as ZIP downloads. They are plain HTML, CSS and JavaScript, so you edit the text, colours and photos in simple files and upload the folder to any hosting such as Netlify, cPanel or GitHub Pages. Each template page has preview pictures, a clear list of what is inside the ZIP, answers to common questions and a licence that explains how you may use it. Pay once, download the files straight away and start editing. Read our checklist below before you choose a template.',
}
def about_html(k):
    if k not in ABOUT: return ''
    gl = [g for g in GUIDES if g['cat'] == k]
    return '<section class="panel"><h2>About %s</h2><p>%s</p>%s</section>' % (E(CATS[k]['name']), E(ABOUT[k]), ('<h3>Guides</h3><ul>%s</ul>' % ''.join('<li><a href="/guides/%s/">%s</a></li>' % (g['slug'], E(g['title'])) for g in gl)) if gl else '')
# ---- home ----
_same = [u for u in (CFG.get('social') or {}).values() if u]
ld = [dict({'@context': 'https://schema.org', '@type': 'Organization', 'name': 'Sharpalign', 'url': SITE, 'logo': SITE + '/apple-touch-icon.png', 'contactPoint': {'@type': 'ContactPoint', 'email': CFG['owner_email'], 'contactType': 'customer support', 'areaServed': 'IN', 'availableLanguage': ['English']}}, **({'sameAs': _same} if _same else {})), {'@context': 'https://schema.org', '@type': 'WebSite', 'name': 'Sharpalign', 'url': SITE}]
tiles = ''.join('<a class="tile %s" href="/%s/"><b>%s</b><span>%s</span><i>%s</i></a>' % (k, k, E(c['name']), E(c['sub']), c['ic']) for k, c in CATS.items())
new = ''.join(card(p) for p in list(reversed(products))[:6])
HFAQ = [('What do I get after paying?', 'You get a download link on the next page and by email within minutes. Nothing is shipped: PDFs open on any phone, tablet or computer, and website templates arrive as a ZIP file.'),
        ('Which payment methods can I use?', 'UPI, debit and credit cards, net banking and wallets through Razorpay. Visitors outside India can pay by card.'),
        ('Can I print the PDFs?', 'Yes. You can print every PDF for your own use, for example recipe pages, journal sheets or story books for your child.'),
        ('Can I try before I buy?', 'Many products have a free sample PDF and a Look inside gallery on the product page. Website templates have preview pictures and a clear list of what is inside the ZIP.'),
        ('What if the file does not open or I was charged twice?', 'Email us within 7 days with the email you used to buy. We will fix it or refund you. See the refund policy for details.')]
ld.append({'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in HFAQ]})
_show = [p for p in reversed(products) if p['pdf']][:3] or list(reversed(products))[:3]
showcase = ''.join('<a class="sc s%d" href="%s" aria-label="%s"><span class="cv%s" style="background:%s">%s</span></a>' % (i, href(p), E(p['title']), cvparts(p)[0], E(p['color']), cvparts(p)[1]) for i, p in enumerate(_show))
chips = ''.join('<li>%s</li>' % t for t in ('Instant download', 'UPI, cards & net banking', 'Read on phone or print', 'Free samples available'))
why = ''.join('<div><b>%s</b><span>%s</span></div>' % x for x in (('Ready in minutes', 'Pay once, download straight away. No app, no account, no waiting for delivery.'), ('Made for real use', 'Printable recipes with shopping lists, calm bedtime stories, guided journals and clean website templates.'), ('See before you buy', 'Free sample PDFs and inside-page pictures on product pages, and demo links where a template has one.'), ('Fair and simple', 'Clear refund help within 7 days if a file is damaged or a payment goes wrong.')))
_gh = ''.join('<a class="gc" href="/guides/%s/"><b>%s</b><span>%s</span></a>' % (E(g['slug']), E(g['title']), E(g['desc'])) for g in GUIDES[:3])
write('index.html', head('Sharpalign: PDF Story Books, Cookbooks, Journals, Novels, Trading Guides & Website Templates', 'Instant PDF downloads: kids story books and ABC rhymes, easy cookbooks, guided journals, novels, trading guides and website templates. Pay with UPI or card.', 'home', '', ld)
  + '<header class="hero hero2"><div class="w hgrid"><div><h1>Books, journals and website templates you can download in minutes</h1><p>Kids stories, easy Indian recipes, guided journals, novels, trading guides and ready-made websites. Pay with UPI or card and your file opens right away.</p><div class="hbtn"><a class="cta" href="#shop">Browse all products</a><a class="cta ghost" href="/refer/">Refer friends and earn</a></div><ul class="chips">%s</ul></div><div class="showcase" aria-hidden="false">%s</div></div></header>' % (chips, showcase)
  + '<main class="w"><div class="tiles">%s</div>%s<h2 class="tag" id="shop">New this month</h2><div class="grid">%s</div><h2 class="tag">Why readers choose Sharpalign</h2><div class="steps four">%s</div><h2 class="tag">How it works</h2><div class="steps"><div><b>Pick a product</b><span>Choose a book, journal or template. Check the free sample or the preview pictures first.</span></div><div><b>Pay securely</b><span>UPI, cards and net banking with Razorpay.</span></div><div><b>Download</b><span>Your link opens right after payment and is also sent by email.</span></div></div>%s<h2 class="tag">Common questions</h2><div class="panel faqh">%s</div><section class="band"><h2>Not sure where to start?</h2><p>Read a free guide, or grab a sample from any product page.</p><a class="cta" href="/guides/">Read free guides</a>%s</section></main>' % (tiles, SCHED, new, why, ('<h2 class="tag">Free guides</h2><div class="gcards">%s</div>' % _gh) if _gh else '', ''.join('<details><summary>%s</summary><p>%s</p></details>' % (E(q), E(a)) for q, a in HFAQ), ('<p class="follow">Follow @sharp_align: ' + SOCIAL.replace('<br>', '') + '</p>') if SOCIAL else '') + FOOT)

# ---- categories ----
for k, c in CATS.items():
    items = [p for p in products if p['cat'] == k]
    write('%s/index.html' % k, head(c['title'], c['meta'], k, k + '/', [{'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': c['title'], 'description': c['meta'], 'url': '%s/%s/' % (SITE, k)}])
      + '<header class="hero">%s<div class="w"><h1>%s</h1><p>%s</p><a class="cta" href="#shop">%s</a>%s</div></header><main class="w" id="shop"><div id="soon"></div><h2 class="tag">%s</h2>%s<div class="grid">%s</div>%s</main>' % (
        deco(k), E(c['h1']), E(c['intro']), 'See the ' + kd(k)['pl'], '<div class="emo" aria-hidden="true">%s</div>' % c['emo'] if c['emo'] else '', E(c['name']), disc(k), ''.join(card(p) for p in items), ('' if items else '<p class="panel">New PDFs are coming soon.</p>') + about_html(k)) + FOOT)

# ---- guides (SEO articles) ----
import urllib.parse as _up
def share_html(p, path):
    u = _up.quote(SITE + path, safe=''); t = _up.quote('%s | Sharpalign' % p['title'], safe='')
    return '<div class="share"><b>Share</b><a href="https://wa.me/?text=%s%%20%s" target="_blank" rel="noopener nofollow">WhatsApp</a><a href="https://t.me/share/url?url=%s&amp;text=%s" target="_blank" rel="noopener nofollow">Telegram</a><a href="https://www.facebook.com/sharer/sharer.php?u=%s" target="_blank" rel="noopener nofollow">Facebook</a><a href="https://twitter.com/intent/tweet?url=%s&amp;text=%s" target="_blank" rel="noopener nofollow">X</a></div>' % (t, u, u, t, u, u, t)
def guide_link(cat):
    g = [x for x in GUIDES if x['cat'] == cat]
    return '<section class="panel"><h2>Free guide</h2><p>Read: <a href="/guides/%s/">%s</a></p></section>' % (E(g[0]['slug']), E(g[0]['title'])) if g else ''
# ---- product pages ----
def desc_html(text):
    lines = [l.strip() for l in str(text or '').split('\n') if l.strip()]; out = []; buf = []
    def flush():
        if buf: out.append('<ul class="cols">%s</ul>' % ''.join('<li>%s</li>' % E(x) for x in buf)); del buf[:]
    for l in lines:
        if len(l) <= 48 and not l.endswith(('.', '!', '?')): buf.append(l)
        else: flush(); out.append('<p>%s</p>' % E(l))
    flush()
    long_ = len(lines) > 8 or len(str(text or '')) > 700
    return '<div class="desc%s" id="desc">%s</div>%s' % (' clamp' if long_ else '', ''.join(out), '<button class="more" data-more="desc" type="button">Read more</button>' if long_ else '')
def default_faq(cat='x'):
    if cat == 'websites':
        return [('What do I get after paying?', 'A ZIP file with the website files (HTML, CSS and JavaScript), ready to edit and upload. The download opens right after payment and we email you the same link.'),
                ('Do I need to know coding?', 'Changing the text, colours and pictures only needs a simple text editor. The files are plain HTML, CSS and JavaScript.'),
                ('Can I see it before buying?', 'Yes. Use the Live demo button and the Look inside pictures on this page.'),
                ('Can I use it for my clients?', 'Yes, for your own websites and your clients\' websites. You may not resell or share the template files themselves. See the licence page.'),
                ('Is hosting or a domain included?', 'No. You need your own hosting and domain. Any normal web hosting can serve these files.'),
                ('Can I get a refund?', 'Digital files cannot be returned once downloaded. If the file is damaged, or you were charged but did not receive it, email us within 7 days and we will fix it or refund you.')]
    return [('Is this a physical book?', 'No. It is a digital PDF that you download right after payment. Nothing is shipped.'),
            ('How do I get the PDF after paying?', 'After payment you come back to our site and your download opens right away. We also email you the same link, and you can always download the latest version from My Library on your private page.'),
            ('Which devices can I use?', 'Any phone, tablet or computer that can open a PDF. You can also print it for your own use.'),
            ('Which payment methods work?', 'UPI, cards, net banking and wallets through Razorpay.'),
            ('Can I get a refund?', 'Digital files cannot be returned once downloaded. If the file is damaged, or you were charged but did not receive it, email us within 7 days and we will fix it or refund you.')]
def gallery_urls(p):
    return ['/inside/%s/%s' % (p['slug'], f) for f in p.get('gfiles', [])] + ['/api/img?slug=%s&n=%d' % (p['slug'], n) for n in (p.get('gallery') or [])]
def gallery_html(p):
    urls = gallery_urls(p)
    imgs = ''.join('<img src="%s" alt="%s" loading="lazy">' % (E(u), E('%s: inside page %d' % (p['title'], i + 1))) for i, u in enumerate(urls))
    return '<section class="panel" id="inside"%s><h2>Look inside</h2><div class="gal" id="gal">%s</div></section>' % ('' if urls else ' hidden', imgs)
def faq_html(items):
    return '<section class="panel" id="faq"><h2>Questions</h2>%s</section>' % ''.join('<details><summary>%s</summary><p>%s</p></details>' % (E(q), E(a)) for q, a in items)
RVFORM = '<h3>Write a review</h3><form id="rvf" data-slug="%s"><label for="rvr">Your rating</label><select id="rvr"><option value="5">★★★★★ 5 – Loved it</option><option value="4">★★★★☆ 4</option><option value="3">★★★☆☆ 3</option><option value="2">★★☆☆☆ 2</option><option value="1">★☆☆☆☆ 1</option></select><label for="rvn">Your name</label><input id="rvn" maxlength="40" autocomplete="name"><label for="rvt">Your review</label><textarea id="rvt" rows="4" maxlength="600" required></textarea><input id="rvw" tabindex="-1" autocomplete="off" aria-hidden="true" style="position:absolute;left:-9999px"><button class="cta" type="submit">Submit review</button><p id="rvm" class="note" role="status">Reviews are checked before they appear. Readers who bought this PDF here get a “Verified buyer” label.</p></form>'
for p in products:
    c = CATS[p['cat']]; r = rv(p['slug']); a = avg(r); path = href(p)
    img = '%s/covers/%s' % (SITE, p['img']) if p['img'] else ''
    pj = {'@context': 'https://schema.org', '@type': 'Product', 'name': p['title'], 'description': p['short'], 'brand': {'@type': 'Brand', 'name': c['name']},
          'offers': {'@type': 'Offer', 'price': p['price'], 'priceCurrency': 'INR', 'availability': 'https://schema.org/InStock' if p['pdf'] else 'https://schema.org/OutOfStock', 'url': SITE + path}}
    _av = 'https://schema.org/InStock' if p['pdf'] else 'https://schema.org/OutOfStock'
    pj['offers'] = [{'@type': 'Offer', 'price': p['price'], 'priceCurrency': 'INR', 'availability': _av, 'url': SITE + path, 'itemCondition': 'https://schema.org/NewCondition'}] + [{'@type': 'Offer', 'price': v, 'priceCurrency': cur, 'availability': _av, 'url': SITE + path} for cur, v in (p.get('prices') or {}).items() if v]
    ALT = p.get('alt') or 'Cover of ' + p['title']
    if img: pj['image'] = {'@type': 'ImageObject', 'url': img, 'caption': ALT, 'description': ALT, 'name': p['title']}
    FAQS = [(x['q'], x['a']) for x in (p.get('faq') or []) if x.get('q') and x.get('a')] + default_faq(p['cat'])
    fq = {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in FAQS]}
    FAQH = gallery_html(p) + faq_html(FAQS) + guide_link(p['cat'])
    if gallery_urls(p):
        _il = [pj['image']] if 'image' in pj else []
        pj['image'] = _il + [{'@type': 'ImageObject', 'url': (SITE + u) if u.startswith('/') else u, 'caption': '%s: inside page %d' % (p['title'], i + 1), 'name': p['title']} for i, u in enumerate(gallery_urls(p))]
    if r:
        pj['aggregateRating'] = {'@type': 'AggregateRating', 'ratingValue': round(a, 1), 'reviewCount': len(r)}
        pj['review'] = [{'@type': 'Review', 'author': {'@type': 'Person', 'name': x['name']}, 'reviewRating': {'@type': 'Rating', 'ratingValue': x['rating']}, 'reviewBody': x['text']} for x in r]
    bc = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': 1, 'name': 'Home', 'item': SITE + '/'}, {'@type': 'ListItem', 'position': 2, 'name': c['short'], 'item': '%s/%s/' % (SITE, p['cat'])}, {'@type': 'ListItem', 'position': 3, 'name': p['title']}]}
    cls, inner = cvparts(p)
    rate = '<p class="rate"><span class="stars" aria-label="%.1f out of 5">%s</span> %.1f (%d review%s) · <a href="#reviews">Write a review</a></p>' % (a, stars(a), a, len(r), 's' if len(r) > 1 else '') if r else '<p class="rate note">No reviews yet. <a href="#reviews">Be the first to review</a></p>'
    if p['cat'] == 'websites':
        ABOUT_H = 'About this template'
        ABOUT_LI = ('<li>%d pages included</li>' % int(p.get('pages', 0)) if int(p.get('pages', 0) or 0) else '') + '<li>ZIP file with HTML, CSS and JavaScript</li><li>Edit it and upload it to any hosting</li><li>Use it for your own or your clients\' websites (<a href="/page/license/">licence</a>)</li><li>Download link sent by email after payment</li>'
    else:
        ABOUT_H = 'About this PDF'
        ABOUT_LI = '<li>%d pages, PDF format</li><li>Opens on phone, tablet and computer</li><li>Link sent by email after payment</li>' % int(p.get('pages', 0) or 0)
    buy = ('<div id="buybox" hidden><label for="buyer">Your email (we send the download link here)</label><input id="buyer" type="email" autocomplete="email" placeholder="you@example.com"><button class="cta" data-buy="%s">Buy now · %s</button><p id="msg" class="note" role="status"></p><p class="note">Secure payment by Razorpay: UPI, cards, net banking and wallets. After paying you return to our site and your download opens right away.</p><script src="https://checkout.razorpay.com/v1/checkout.js"></script></div>' % (E(p['slug']), INR(p['price'])))
    buy = '<p><a id="sample" class="cta ghost" href="/api/sample?slug=%s" target="_blank" rel="noopener"%s>&#128196; %s</a></p>' % (E(p['slug']), '' if p['sample'] else ' hidden', kd(p['cat'])['sample']) + ('<p><a class="cta ghost" href="%s" target="_blank" rel="noopener nofollow">&#128269; Live demo</a></p>' % E(p['demo']) if p.get('demo') else '') + buy + '<noscript><p class="note">Please turn on JavaScript to buy this item.</p></noscript><div id="bundle" hidden></div>'
    buy += share_html(p, path)
    revs = ''.join('<div class="rev"><span class="stars">%s</span> <b>%s</b>%s<p>%s</p></div>' % (stars(x['rating']), E(x['name']), ' <small>Verified buyer</small>' if x.get('verified') else '', E(x['text'])) for x in r) or '<p>No reviews yet.</p>'
    revs = '<div id="revlist" data-slug="%s">%s</div>' % (E(p['slug']), revs)
    rel = [x for x in products if x['cat'] == p['cat'] and x['slug'] != p['slug']][:3]
    write(path + 'index.html', head('%s (%s) | %s' % (p['title'], 'Website template' if p['cat'] == 'websites' else 'PDF', c['name']), p['short'], p['cat'], path, [pj, bc, fq], img, noindex=not p['pdf'])
      + '<main class="w"><p class="crumbs"><a href="/">Home</a> / <a href="/%s/">%s</a> / %s</p><div class="prod"><div class="cv big%s" style="background:%s"%s>%s</div><div class="panel"><h1>%s</h1>%s<p class="pr big" id="price">%s</p><div id="offers"></div><div id="soon"></div><p>%s</p>%s</div></div>' % (
        p['cat'], E(c['short']), E(p['title']), cls, E(p['color']), '' if p['img'] else ' role="img" aria-label="%s"' % E(p.get('alt') or 'Cover of ' + p['title']), inner, E(p['title']), rate, INR(p['price']), E(p['short']), buy)
      + '<section class="panel"><h2>%s</h2>%s<ul>%s</ul></section>%s%s<section class="panel" id="reviews"><h2>Reviews</h2>%s%s</section>' % (ABOUT_H, desc_html(p['desc']), ABOUT_LI, disc(p['cat']), FAQH, revs, RVFORM % E(p['slug']))
      + ('<h2 class="tag">More from %s</h2><div class="grid">%s</div>' % (E(c['name']), ''.join(card(x) for x in rel)) if rel else '') + '</main>' + FOOT)

# ---- policy pages ----
m = CFG['owner_email']
PG = {'contact': ('Contact us', 'Email us at %s. We reply within 2 working days. Please include the email you used to buy.' % m),
 'refund': ('Refund and cancellation policy', 'Our PDFs and website templates are digital products delivered instantly, so we cannot cancel or refund an order after the file is downloaded. If the file is damaged, if you were charged but did not receive your link, or if you were charged twice, email %s within 7 days and we will fix it or refund you. Approved refunds go back to the original payment method.' % m),
 'privacy': ('Privacy policy', 'We collect your email address to send your PDF link and to help with support. Payments are handled by Razorpay, and we never see or store your card or UPI details. We keep a small note in your browser to remember referral links and store credit. We do not sell your data. To have your data removed, email %s.' % m),
 'terms': ('Terms of use', 'Website templates are covered by the licence page. By buying a PDF you receive a personal licence to read and print it for your own use. You may not copy, resell or share the file. Download links expire after a limited time or number of downloads. All prices are in Indian rupees. Trading guides are for education only. They are not investment advice and do not promise profits; trading involves risk of loss.'),
 'license': ('Website template licence', 'When you buy a website template you may use it for your own websites and for websites you build for your clients, on as many domains as you need. You may edit it freely. You may not resell, share, upload or give away the template files, or sell them as a template or theme of your own. Any demo content, text and pictures shown on the live demo are only examples unless the page says they are included. We cannot promise that a template suits every purpose or every browser. All prices are in Indian rupees or the currency shown at checkout.'),
 'referral': ('Referral program terms', 'When a friend buys a PDF for the first time through your share link, they get %d%% off and you earn %d%% of the amount they pay as store credit. Credit becomes usable %d days after the purchase, can cover up to %d%% of the price of a PDF, has no cash value and cannot be transferred or sold. Buying through your own link, or with a second email of your own, is not allowed and may cancel the credit. If an order is refunded, the credit earned from it is removed. We may change or end the programme at any time.' % (CFG['friend_discount_pct'], CFG['ref_commission_pct'], CFG['hold_days'], CFG['credit_max_pct']))}
if CP['enabled']:
    _lines = ' '.join('%s: opens %s, offer runs until %s (%s).' % (CATS[c]['name'], _dd(f['open']), _dd(f['end'] - 1000), _ph_text(c, f)) for c, f in sorted(CP['phases'].items(), key=lambda kv: kv[1]['open']) if c in CATS and f['end'] > f['open'])
    PG['launch-offer'] = ('Launch offer terms', 'Each launch offer runs once, on the dates below, and will not be repeated or extended. ' + _lines + ' A section is not on sale before its opening date, except for VIP members who get early access. Waitlist-only offers go only to people whose email joined the waitlist before that section opened. A referral counts only when the friend is a first-time buyer, pays successfully, is not you, and the order is not refunded. The referral reward can be unlocked once per person. Buying through your own link, fake orders or other misuse cancel offers and rewards, and we may end an offer early if there is misuse.')
    _pk = CP['perks']
    PG['rewards'] = ('Rewards and VIP terms', ('Founding customers: the first %d people to complete a paid order after the launch starts become Founding Customers. Top referrers: until %s we count the first-time customers who paid through your link (refunded orders are removed). After the ranking closes and the refund period ends, the top %d referrers with at least %d referrals become VIP, and the top %d get extra benefits. Founding and VIP members get: %d%% off any product (the best single offer applies, it is never stacked on top of other discounts, and a minimum price of %d%% of the regular price still applies), early access of %d hours to new launches, and free updates to every PDF they bought through My Library. The top %d referrers also get free access to new launches. All perks last as long as Sharpalign runs the programme, are personal, cannot be sold or transferred, and may be changed or ended with notice if abused or if the programme closes. Prizes for top ranks are shown on the Rewards page. A prize only goes ahead when the number of members shown for it is reached, and we may replace a prize with one of similar value. Winners must give a delivery address in India, and any taxes on prizes are the winner\'s responsibility. Fake or self-made referrals disqualify you. Our decision on rankings is final.') % (_pk['founders'], _dd(CP['rank_end']), _pk['top_vip'], _pk['min_referrals'], _pk['top_free'], _pk['discount_pct'], CAMP.get('min_pay_pct', 30), _pk['early_hours'], _pk['top_free']))
for k, (t, body) in PG.items():
    write('page/%s/index.html' % k, head(t + ' | Sharpalign', t, 'home', 'page/%s/' % k) + '<main class="w"><div class="panel"><h1>%s</h1><p>%s</p></div></main>' % (E(t), E(body)) + FOOT)

_offer = ''
if CP['enabled']:
    _offer = '<div class="offer"><b>🎉 Launch schedule</b><br>' + '<br>'.join('%s opens %s: %s' % (CATS[c]['name'], _dd(f['open']), _ph_text(c, f) or 'regular prices') for c, f in sorted(CP['phases'].items(), key=lambda kv: kv[1]['open']) if c in CATS and f['end'] > f['open']) + '<br><a href="/page/launch-offer/">Offer terms</a> · <a href="/leaderboard/">Rewards and leaderboard</a></div>'
write('refer/index.html', head('Refer friends and earn | Sharpalign', 'Share Sharpalign with friends. They get a discount and you earn store credit, launch rewards and VIP perks.', 'home', 'refer/')
  + '<main class="w"><div class="panel"><h1>Refer friends and earn</h1>' + _offer + '<p>Friends get %d%% off their first purchase. You earn %d%% of what they pay as store credit. <span data-rank>The more friends buy through your link, the higher you climb the <a href="/leaderboard/">leaderboard</a>.</span></p><ol><li>Enter your email below. You do not need to buy anything first.</li><li>We email you your personal link (check spam too).</li><li>Share it on WhatsApp, Telegram or Instagram and watch your progress on your private page.</li></ol><form id="jf"><label for="je">Your email</label><input id="je" type="email" required autocomplete="email" placeholder="you@example.com"><input id="jw" tabindex="-1" autocomplete="off" aria-hidden="true" style="position:absolute;left:-9999px"><button class="cta" type="submit">Get my link</button><p id="jm" class="note" role="status"></p></form></div></main>' % (CFG['friend_discount_pct'], CFG['ref_commission_pct']) + FOOT)
if CP['enabled']:
    write('leaderboard/index.html', head('Rewards and leaderboard | Sharpalign', 'Top referrers and founding customers get VIP perks and prizes at Sharpalign.', 'home', 'leaderboard/', noindex=True)
      + '<main class="w"><div class="panel"><h1>Rewards and leaderboard</h1><p>Ranking closes on <b>%s</b> (in <b class="sa-t" data-to="%d"></b>). Final ranks are confirmed after the refund period. <a href="/page/rewards/">Rewards terms</a></p><div class="offer"><b>VIP perks</b> for the first %d customers and the top %d referrers: %d%% off any product, early access to new launches, and free updates to every PDF you bought. The top %d also get free access to new launches.</div><p id="lbm" class="note"></p></div><div class="panel"><h2>Prizes</h2><div id="pz"></div></div><div class="panel"><h2>Top referrers</h2><div id="lb">Loading…</div><p class="note">Names are hidden for privacy. <a href="/refer/">Join and get your link</a>, then open your private page to see your rank.</p></div></main><script src="/assets/lb.js" defer></script>' % (_dd(CP['rank_end']), CP['rank_end'], CP['perks']['founders'], CP['perks']['top_vip'], CP['perks']['discount_pct'], CP['perks']['top_free']) + FOOT)
# ---- guide pages ----
write('guides/index.html', head('Free Guides: Recipes, Kids Reading, Journaling and More | Sharpalign', 'Free, practical guides on Indian cooking, kids reading, journaling, trading basics and website templates from Sharpalign.', 'home', 'guides/', [{'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': 'Sharpalign guides', 'url': SITE + '/guides/'}])
  + '<main class="w"><div class="panel"><h1>Free guides</h1><p>Short, practical reads from the Sharpalign team.</p></div><div class="gcards">%s</div></main>' % ''.join('<a class="gc" href="/guides/%s/"><b>%s</b><span>%s</span></a>' % (E(g['slug']), E(g['title']), E(g['desc'])) for g in GUIDES) + FOOT)
for g in GUIDES:
    _path = 'guides/%s/' % g['slug']; _cat = g['cat'] if g['cat'] in CATS else 'home'
    _ld = [{'@context': 'https://schema.org', '@type': 'Article', 'headline': g['title'], 'description': g['desc'], 'datePublished': g['date'], 'dateModified': g['date'], 'author': {'@type': 'Organization', 'name': 'Sharpalign'}, 'publisher': {'@type': 'Organization', 'name': 'Sharpalign', 'logo': {'@type': 'ImageObject', 'url': SITE + '/apple-touch-icon.png'}}, 'mainEntityOfPage': SITE + '/' + _path, 'image': SITE + '/og-default.jpg'},
           {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': 1, 'name': 'Home', 'item': SITE + '/'}, {'@type': 'ListItem', 'position': 2, 'name': 'Guides', 'item': SITE + '/guides/'}, {'@type': 'ListItem', 'position': 3, 'name': g['title']}]}]
    _rel = [p for p in products if p['cat'] == g['cat'] and p['pdf']][:3] or [p for p in products if p['cat'] == g['cat']][:3]
    write(_path + 'index.html', head(g['title'] + ' | Sharpalign', g['desc'], _cat, _path, _ld, noindex=not g['index'])
      + '<main class="w"><p class="crumbs"><a href="/">Home</a> / <a href="/guides/">Guides</a> / %s</p><article class="panel article"><h1>%s</h1><p class="lead">%s</p>%s%s</article>%s</main>' % (
        E(g['title']), E(g['title']), E(g['desc']), g['html'], disc(g['cat']) if g['cat'] in CATS else '',
        ('<h2 class="tag">Related in %s</h2><div class="grid">%s</div>' % (E(CATS[g['cat']]['name']), ''.join(card(p) for p in _rel))) if _rel and g['cat'] in CATS else '') + FOOT)
# ---- return pages, 404, sitemap, robots ----
def app(title, js, path): return head(title, title, 'home', path, noindex=True) + '<main class="w" id="app"><div class="panel"><p>Loading…</p></div></main><script src="/assets/%s" defer></script>' % js + FOOT
write('thank-you/index.html', app('Your PDF is ready', 'thanks.js', 'thank-you/'))
write('credit/index.html', app('My referral credit', 'credit.js', 'credit/'))
write('cart/index.html', head('Your bundle | Sharpalign', 'Your bundle', 'home', 'cart/', noindex=True) + '<main class="w" id="app"><div class="panel"><p>Loading…</p></div></main><script src="https://checkout.razorpay.com/v1/checkout.js"></script><script src="/assets/cart.js" defer></script>' + FOOT)
write('404.html', head('Page not found', 'Page not found', 'home', noindex=True) + '<main class="w"><div class="panel"><h1>Page not found</h1><p><a href="/">Back to the shop</a></p></div></main>' + FOOT)
today = datetime.date.today().isoformat()
urls = [('', today), ('refer/', today)] + [(k + '/', today) for k in CATS] + [('guides/', today)] + [('guides/%s/' % g['slug'], g['date']) for g in GUIDES if g['index']] + [(href(p).lstrip('/'), p.get('added', today)) for p in products if p['pdf']]
write('robots.txt', 'User-agent: *\nDisallow: /thank-you/\nDisallow: /credit/\nDisallow: /api/\nDisallow: /cart/\nSitemap: %s/sitemap.xml\n' % SITE)
os.makedirs('dist/' + ADMIN_PATH, exist_ok=True); shutil.move('dist/assets/admin.html', 'dist/%s/index.html' % ADMIN_PATH)
for _f in ('favicon.svg', 'favicon.ico', 'apple-touch-icon.png', 'og-default.jpg'): shutil.copy('static/' + _f, 'dist/' + _f)
open('netlify/functions/_shell.mjs', 'w', encoding='utf-8').write('export default ' + json.dumps({'site': SITE, 'fonts': FONTS, 'campjs': CAMPJS, 'nav': ''.join('<a href="/%s/">%s</a>' % (k, E(c['short'])) for k, c in CATS.items()) + '<a href="/guides/">Guides</a>', 'gl': {k: {'slug': [g for g in GUIDES if g['cat'] == k and g['index']][0]['slug'], 'title': [g for g in GUIDES if g['cat'] == k and g['index']][0]['title']} for k in CATS if [g for g in GUIDES if g['cat'] == k and g['index']]}, 'guides': [{'path': 'guides/', 'date': today}] + [{'path': 'guides/%s/' % g['slug'], 'date': g['date']} for g in GUIDES if g['index']], 'foot': FOOT, 'fav': FAV, 'verify': VERIFY, 'cats': {k: {'name': c['name'], 'short': c['short']} for k, c in CATS.items()}, 'disc': disc('trading'), 'leaderboard': False, 'faqd': {'default': default_faq(), 'websites': default_faq('websites')}}, ensure_ascii=False) + ';\n')
print('Built %d products, %d pages' % (len(products), 1 + len(CATS) + len(products) + len(PG) + 3))
