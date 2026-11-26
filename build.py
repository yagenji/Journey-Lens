#!/usr/bin/env python3
# JOURNEY LENS — static story page generator (/id/index.html)
import json, re, os, shutil, html

import glob
SRC_HTML = "index.html"     # repo root homepage (template source)
OUT      = "."              # repo root (in-place)
DOMAIN   = "https://journey.yagenji.com"

PWA_HEAD = (
'<link rel="apple-touch-icon" href="/icons/icon-180.png">\n'
'<meta name="theme-color" content="#13150F">\n'
'<meta name="apple-mobile-web-app-capable" content="yes">\n'
'<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">\n'
'<meta name="apple-mobile-web-app-title" content="JOURNEY LENS">\n'
'<link rel="manifest" href="/manifest.json">\n'
'<link rel="alternate" type="application/rss+xml" title="JOURNEY LENS" href="/rss.xml">'
)
SW_REG = "<script>if('serviceWorker'in navigator){addEventListener('load',function(){navigator.serviceWorker.register('/sw.js').catch(function(){});});}</script>"


# ---------- index.html 内の画像参照を縮小版へ向ける（冪等・ビルド前に実行） ----------
# カバーのモザイクと About のポートレートは index.html 内で直接 src を組み立てているため、
# ここで /thumbs/ を向くように書き換える。該当が無ければ何もしない。
# 実行時に /thumbs/ が無い場合は index.html 内のフォールバックが /uploads/ に戻すので安全。
def _retarget_index_images():
    try:
        _t = open(SRC_HTML, encoding="utf-8").read()
    except Exception:
        return
    _o = _t
    if "function jlThumbSrc" in _t:
        _t = _t.replace('a.innerHTML=\'<img decoding="async" src="\'+t.img+\'"', 'a.innerHTML=\'<img decoding="async" src="\'+jlThumbSrc(t.img)+\'"')
        _t = _t.replace('if(img&&p.portrait){img.src=p.portrait;', 'if(img&&p.portrait){img.src=jlThumbSrc(p.portrait);')
    _t = _t.replace('<img id="aboutPortrait" src="/uploads/', '<img id="aboutPortrait" src="/thumbs/')
    if _t != _o:
        open(SRC_HTML, "w", encoding="utf-8").write(_t)
        print("index.html: カバー／固定画像を縮小版に切替")
_retarget_index_images()


# ---------- フッターの注記を削除（Q&Aページへ移設済み・冪等） ----------
# index.html から消すと、ここから抽出されるフッターを使う全物語ページにも反映される。
# 単体ページ（privacy / qa）にも同じ記述があるため、存在すればあわせて削除する。
_FOOTER_NOTE = '<span class="meta-note">写真とことばは、旅の記憶にもとづく個人的な記録です。</span><br>'
def _strip_footer_note():
    for _p in (SRC_HTML, 'privacy/index.html', 'qa/index.html'):
        try:
            _t = open(_p, encoding='utf-8').read()
        except Exception:
            continue
        if _FOOTER_NOTE in _t:
            open(_p, 'w', encoding='utf-8').write(_t.replace(_FOOTER_NOTE, ''))
            print('footer: 注記を削除', _p)
_strip_footer_note()

# ---------- フッターに Q&A へのリンクを追加（冪等） ----------
_QA_FROM = '<span class="meta-links"><a class="rss-link" href="/privacy/">プライバシー</a>'
_QA_TO   = '<span class="meta-links"><a class="rss-link" href="/qa/">Q&amp;A</a><a class="rss-link" href="/privacy/">プライバシー</a>'
def _add_qa_link():
    for _p in (SRC_HTML, 'privacy/index.html', 'qa/index.html'):
        try:
            _t = open(_p, encoding='utf-8').read()
        except Exception:
            continue
        if 'href="/qa/"' in _t:
            continue
        if _QA_FROM in _t:
            open(_p, 'w', encoding='utf-8').write(_t.replace(_QA_FROM, _QA_TO))
            print('footer: Q&A リンクを追加', _p)
_add_qa_link()

# ---------- トップページの JOURNEY ATLAS バナー（冪等・毎回最新に保つ） ----------
# Journey View のプロモ帯（.jvpromo）と同じ見た目。
# 背景写真・副題・導線の文言は、この3行を書き換えれば差し替わる。
ATLAS_PROMO_LOCAL  = "/assets/atlas-world.webp"   # LENS 側に置いた画像
ATLAS_PROMO_REMOTE = "https://atlas.yagenji.com/assets/images/top/og-default.jpg"  # 画像を置くまでの予備
# ローカルに画像があればそれを、無ければ ATLAS から直接読む（どちらでも表示は崩れない）
ATLAS_PROMO_IMG = ATLAS_PROMO_LOCAL if os.path.isfile(OUT + ATLAS_PROMO_LOCAL) else ATLAS_PROMO_REMOTE
ATLAS_PROMO_JA  = "世界200の国と地域を、一冊の図鑑に。"
ATLAS_PROMO_CUE = "世界を知る →"
ATLAS_PROMO_SUB = (
    "これから行く場所の下調べに。"
    "国ごとに、基本情報や旅の地図、季節の景色をまとめた姉妹サイトです。"
)
_ATLAS_PROMO = (
    '<!--ATLASPROMO-->\n'
    '<section class="section-pad" id="journey-atlas">\n'
    '  <style>\n'
    '  #journey-atlas .atlas-card{display:grid;grid-template-columns:5fr 7fr;gap:clamp(18px,3vw,38px);'
    'align-items:center;border:1px solid var(--line);padding:clamp(16px,2.4vw,28px);'
    'text-decoration:none;color:var(--ink);transition:border-color .35s}\n'
    '  #journey-atlas .atlas-card:hover{border-color:var(--trail)}\n'
    '  #journey-atlas .atlas-card__art{overflow:hidden;line-height:0}\n'
    '  #journey-atlas .atlas-card__art img{width:100%;height:auto;display:block;'
    'transition:transform 1.1s cubic-bezier(.2,.7,.2,1)}\n'
    '  #journey-atlas .atlas-card:hover .atlas-card__art img{transform:scale(1.03)}\n'
    '  #journey-atlas .atlas-card__body{display:flex;flex-direction:column;align-items:flex-start;gap:12px}\n'
    '  #journey-atlas .atlas-card__body p{font-family:var(--mincho);font-size:.95rem;line-height:1.95;'
    'color:var(--ink-soft);margin:0;max-width:44ch}\n'
    '  @media(max-width:720px){#journey-atlas .atlas-card{grid-template-columns:1fr}}\n'
    '  </style>\n'
    '  <div class="wrap">\n'
    '    <a class="atlas-card" href="https://atlas.yagenji.com/" target="_blank" rel="noopener">\n'
    '      <div class="atlas-card__art">'
    '<img src="' + ATLAS_PROMO_IMG + '" alt="JOURNEY ATLAS" loading="lazy" decoding="async"></div>\n'
    '      <div class="atlas-card__body">\n'
    '        <h2 class="jvpromo-en">Journey Atlas</h2>\n'
    '        <span class="jvpromo-ja">' + ATLAS_PROMO_JA + '</span>\n'
    '        <p>' + ATLAS_PROMO_SUB + '</p>\n'
    '        <span class="jvpromo-cue">' + ATLAS_PROMO_CUE + '</span>\n'
    '      </div>\n'
    '    </a>\n'
    '  </div>\n'
    '</section>\n'
    '<!--/ATLASPROMO-->\n'
)
_ATLAS_ANCHOR = '</section>\n</main>\n\n<main id="country-view" class="hidden"></main>'
_ATLAS_OLD    = '\n<section class="section-pad" id="journey-atlas">\n  <div class="wrap">\n    <div class="sec-head"><div><h2 class="sec-en">Journey Atlas</h2><span class="sec-ja">姉妹サイト</span></div><span class="idx"></span></div>\n    <div class="bio" style="max-width:760px">\n      <p>JOURNEY ATLAS は、世界の国と地域を一冊の図鑑のようにまとめた姉妹サイトです。国ごとに、基本情報、旅の地図、見ておきたい景色、季節ごとの表情などを並べています。</p>\n      <p>JOURNEY LENS が行った場所の記録なら、JOURNEY ATLAS はこれから行く場所の下調べ。気になる国があれば、こちらも覗いてみてください。</p>\n      <p><a class="rss-link" href="https://atlas.yagenji.com/" target="_blank" rel="noopener">JOURNEY ATLAS を見る →</a></p>\n    </div>\n  </div>\n</section>\n</main>\n\n<main id="country-view" class="hidden">'
def _add_atlas_section():
    try:
        _t = open(SRC_HTML, encoding="utf-8").read()
    except Exception:
        return
    _o = _t
    if "<!--ATLASPROMO-->" in _t:
        _t = re.sub(r"<!--ATLASPROMO-->.*?<!--/ATLASPROMO-->\n?", lambda m: _ATLAS_PROMO, _t, count=1, flags=re.S)
    elif _ATLAS_OLD in _t:
        _t = _t.replace(_ATLAS_OLD, _ATLAS_PROMO + '</main>\n\n<main id="country-view" class="hidden">', 1)
    elif _ATLAS_ANCHOR in _t:
        _t = _t.replace(_ATLAS_ANCHOR, "</section>\n" + _ATLAS_PROMO
                        + '</main>\n\n<main id="country-view" class="hidden"></main>', 1)
    if _t != _o:
        open(SRC_HTML, "w", encoding="utf-8").write(_t)
        print("index.html: JOURNEY ATLAS バナーを更新")
_add_atlas_section()


# --- country-view（トップページ内の国ページ領域）が消えていたら復元する ---
def _ensure_country_view():
    try:
        _t = open(SRC_HTML, encoding="utf-8").read()
    except Exception:
        return
    if 'id="country-view"' in _t:
        return
    _cv = '\n<main id="country-view" class="hidden"></main>\n'
    _o = _t
    if "<!--/ATLASPROMO-->\n</main>\n" in _t:
        _t = _t.replace("<!--/ATLASPROMO-->\n</main>\n",
                        "<!--/ATLASPROMO-->\n</main>\n" + _cv, 1)
    elif '<footer class="colophon">' in _t:
        _t = _t.replace('<footer class="colophon">', _cv + '\n<footer class="colophon">', 1)
    if _t != _o:
        open(SRC_HTML, "w", encoding="utf-8").write(_t)
        print("index.html: country-view を復元")
_ensure_country_view()



src = open(SRC_HTML, encoding="utf-8").read()

# --- combine per-story files (content/stories/*.json) via content/top_countries.json ---
# 国の並び順・表示ON/OFF は content/top_countries.json が唯一の管理元。
# content/order.json は newDays（NEW表示日数）の保管のみに使用する。
try:
    _od = json.load(open("content/order.json", encoding="utf-8"))
except Exception:
    _od = {}
_newdays = _od.get("newDays", 30)
try:
    _tc_raw = json.load(open("content/top_countries.json", encoding="utf-8")).get("countries", [])
except Exception:
    _tc_raw = []
_order = [x.get("jp") for x in _tc_raw if isinstance(x, dict) and x.get("jp")]
_show_map = {x["jp"]: bool(x.get("show", True)) for x in _tc_raw if isinstance(x, dict) and x.get("jp")}
# 旧 order.json の countryOrder は、top_countries.json が空のときだけ初期値として引き継ぐ
if not _order:
    _legacy = _od.get("countryOrder", [])
    _order = [(x.get("name") if isinstance(x, dict) else x) for x in _legacy]
_oidx = {k: i for i, k in enumerate(_order)}
def _tail_int(x):
    m = re.search(r"(\d+)$", x or ""); return int(m.group(1)) if m else 0
def _wkey(c):
    o = c.get("order"); eff = float(o) if o not in (None, "") else _tail_int(c.get("id")); return (eff, c.get("id") or "")
def _ckey(c):
    jp = c.get("jp"); return (_oidx.get(jp, len(_order) + 1), jp or "")
LOCS = [json.load(open(f, encoding="utf-8")) for f in glob.glob("content/stories/*.json")]
# 新しい国（top_countries.json に未登録の jp）は末尾へ自動追加
_missing = sorted({c.get("jp") for c in LOCS if c.get("jp")} - set(_order))
if _missing:
    _order = _order + _missing
    _oidx = {k: i for i, k in enumerate(_order)}
LOCS.sort(key=lambda c: (_ckey(c), _wkey(c)))
json.dump({"locations": LOCS, "newDays": _newdays}, open("content.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)

# ---------- extract reusable chunks from the source homepage ----------
def between(s, a, b, inc=True):
    i = s.index(a); j = s.index(b, i) + len(b)
    return s[i:j] if inc else s[i+len(a):j-len(b)]

CSS = between(src, "<style>", "</style>", inc=False)
FAVICON = re.search(r'<link rel="icon"[^>]*>', src).group(0)
PRECONNECT = "".join(re.findall(r'<link rel="preconnect"[^>]*>', src))
FONTS = re.search(r'<link href="https://fonts\.googleapis\.com/css2[^>]*>', src).group(0)
NAV = between(src, '<header class="nav"', "</header>")
COLOPHON = between(src, '<footer class="colophon">', "</footer>")
LIGHTBOX = between(src, '<div class="lightbox"', '<p class="lb-cap" id="lbCap"></p>')

# fix nav links to work from a /id/ subpage back to the homepage sections
NAV = ('<header class="nav"' + NAV.split('<header class="nav"',1)[1]) if '<header class="nav"' in NAV else NAV
NAV = NAV.replace('href="#"', 'href="/"') \
         .replace('href="#featured"', 'href="/#featured"') \
         .replace('href="#atlas"', 'href="/#atlas"') \
         .replace('href="#about"', 'href="/#about"')

# extra CSS for the "More from" section (not present in source homepage)
MORE_CSS = (
".cview-more{max-width:1240px;margin:0 auto;padding:clamp(44px,7vh,84px) clamp(18px,5vw,40px) 0;border-top:1px solid var(--line)}\n"
".cview-more-head{display:flex;align-items:baseline;gap:14px;flex-wrap:wrap;margin-bottom:22px}\n"
".cview-more .more-en{font-family:var(--latin);font-weight:600;font-size:clamp(1.25rem,3vw,1.7rem);letter-spacing:.01em;color:var(--ink);margin:0}\n"
".cview-more .more-ja{font-family:var(--sans);font-size:.78rem;letter-spacing:.2em;color:var(--ink-soft)}\n"
)

# ---------- helpers mirroring the site JS ----------
def esc(s):
    s = "" if s is None else str(s)
    return s.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;").replace('"',"&quot;")

def vsrc(m): return m.get("videoUrl") or m.get("video") or ""
def ytId(u):
    mm = re.search(r'(?:youtube\.com/(?:watch\?v=|shorts/|embed/)|youtu\.be/)([\w-]{11})', u or "")
    return mm.group(1) if mm else ""
def videoThumb(m):
    if m and m.get("image"): return m["image"]
    i = ytId(vsrc(m or {}))
    return "https://img.youtube.com/vi/%s/hqdefault.jpg" % i if i else ""
def firstPhoto(c):
    for m in (c.get("media") or []):
        if m.get("type")=="photo": return m
    return {}
def entryThumb(c):
    if c.get("heroImage"): return c["heroImage"]
    fp = firstPhoto(c).get("image")
    if fp: return fp
    v = next((m for m in (c.get("media") or []) if m.get("type")=="video"), {})
    return videoThumb(v) or ""
def nameHTML(c):
    out = esc(c.get("jp") or c.get("en"))
    if c.get("placeJa"): out += '<span class="nm-place">'+esc(c["placeJa"])+'</span>'
    return out

SIZE = {"sm":"f-2","md":"f-3","lg":"f-4","full":"f-6"}
SHAPE= {"land":"r-land","port":"r-port","sq":"r-sq","wide":"r-wide"}

# ---------- JOURNEY ATLAS（姉妹サイト）への国別リンク ----------
# 日本語の国名 → atlas.yagenji.com のスラッグ。英名からの自動生成だと
# トルコ(turkiye)やキルギス(kyrgyz)のように外れる国があるため、表で持つ。
# 表にない国はリンクを出さない（誤った URL を出さないため）。
ATLAS_BASE = "https://atlas.yagenji.com/countries/%s/"
ATLAS_SLUG = {
    "アイスランド": "iceland",
    "アイルランド": "ireland",
    "アゼルバイジャン": "azerbaijan",
    "アフガニスタン": "afghanistan",
    "アメリカ合衆国": "unitedstates",
    "アラブ首長国連邦": "unitedarabemirates",
    "アルジェリア": "algeria",
    "アルゼンチン": "argentina",
    "アルバニア": "albania",
    "アルメニア": "armenia",
    "アンゴラ": "angola",
    "アンティグア・バーブーダ": "antiguabarbuda",
    "アンドラ": "andorra",
    "イエメン": "yemen",
    "イギリス": "unitedkingdom",
    "イスラエル": "israel",
    "イタリア": "italy",
    "イラク": "iraq",
    "イラン": "iran",
    "イングランド": "unitedkingdom",
    "インド": "india",
    "インドネシア": "indonesia",
    "ウェールズ": "unitedkingdom",
    "ウガンダ": "uganda",
    "ウクライナ": "ukraine",
    "ウズベキスタン": "uzbekistan",
    "ウルグアイ": "uruguay",
    "エクアドル": "ecuador",
    "エジプト": "egypt",
    "エストニア": "estonia",
    "エスワティニ": "eswatini",
    "エチオピア": "ethiopia",
    "エリトリア": "eritrea",
    "エルサルバドル": "elsalvador",
    "オマーン": "oman",
    "オランダ": "netherlands",
    "オーストラリア": "australia",
    "オーストリア": "austria",
    "カザフスタン": "kazakhstan",
    "カタール": "qatar",
    "カナダ": "canada",
    "カメルーン": "cameroon",
    "カンボジア": "cambodia",
    "カーボベルデ": "capeverde",
    "ガイアナ": "guyana",
    "ガボン": "gabon",
    "ガンビア": "gambia",
    "ガーナ": "ghana",
    "キプロス": "cyprus",
    "キューバ": "cuba",
    "キリバス": "kiribati",
    "キルギス": "kyrgyz",
    "ギニア": "guinea",
    "ギニアビサウ": "guineabissau",
    "ギリシャ": "greece",
    "クウェート": "kuwait",
    "クック諸島": "cookislands",
    "クロアチア": "croatia",
    "グアテマラ": "guatemala",
    "グレナダ": "grenada",
    "ケニア": "kenya",
    "コスタリカ": "costarica",
    "コソボ": "kosovo",
    "コモロ": "comoros",
    "コロンビア": "colombia",
    "コンゴ共和国": "congo",
    "コンゴ民主共和国": "drcongo",
    "コートジボワール": "cotedivoire",
    "サウジアラビア": "saudiarabia",
    "サモア": "samoa",
    "サントメ・プリンシペ": "saotomeprincipe",
    "サンマリノ": "sanmarino",
    "ザンビア": "zambia",
    "シエラレオネ": "sierraleone",
    "シリア": "syria",
    "シンガポール": "singapore",
    "ジブチ": "djibouti",
    "ジャマイカ": "jamaica",
    "ジョージア": "georgia",
    "ジンバブエ": "zimbabwe",
    "スイス": "switzerland",
    "スウェーデン": "sweden",
    "スコットランド": "unitedkingdom",
    "スペイン": "spain",
    "スリナム": "suriname",
    "スリランカ": "srilanka",
    "スロバキア": "slovakia",
    "スロベニア": "slovenia",
    "スーダン": "sudan",
    "セネガル": "senegal",
    "セルビア": "serbia",
    "セントクリストファー・ネービス": "stkittsnevis",
    "セントビンセント・グレナディーン": "stvincentgrenadines",
    "セントルシア": "stlucia",
    "セーシェル": "seychelles",
    "ソマリア": "somalia",
    "ソロモン諸島": "solomonislands",
    "タイ": "thailand",
    "タジキスタン": "tajikistan",
    "タンザニア": "tanzania",
    "チェコ": "czechia",
    "チャド": "chad",
    "チュニジア": "tunisia",
    "チリ": "chile",
    "ツバル": "tuvalu",
    "デンマーク": "denmark",
    "トリニダード・トバゴ": "trinidadtobago",
    "トルクメニスタン": "turkmenistan",
    "トルコ": "turkiye",
    "トンガ": "tonga",
    "トーゴ": "togo",
    "ドイツ": "germany",
    "ドミニカ共和国": "dominicanrepublic",
    "ドミニカ国": "dominica",
    "ナイジェリア": "nigeria",
    "ナウル": "nauru",
    "ナミビア": "namibia",
    "ニウエ": "niue",
    "ニカラグア": "nicaragua",
    "ニジェール": "niger",
    "ニュージーランド": "newzealand",
    "ネパール": "nepal",
    "ノルウェー": "norway",
    "ハイチ": "haiti",
    "ハンガリー": "hungary",
    "バチカン市国": "vaticancity",
    "バヌアツ": "vanuatu",
    "バハマ": "bahamas",
    "バルバドス": "barbados",
    "バングラデシュ": "bangladesh",
    "バーレーン": "bahrain",
    "パキスタン": "pakistan",
    "パナマ": "panama",
    "パプアニューギニア": "papuanewguinea",
    "パラオ": "palau",
    "パラグアイ": "paraguay",
    "パレスチナ": "palestine",
    "フィジー": "fiji",
    "フィリピン": "philippines",
    "フィンランド": "finland",
    "フランス": "france",
    "ブラジル": "brazil",
    "ブルガリア": "bulgaria",
    "ブルキナファソ": "burkinafaso",
    "ブルネイ": "brunei",
    "ブルンジ": "burundi",
    "ブータン": "bhutan",
    "ベトナム": "vietnam",
    "ベナン": "benin",
    "ベネズエラ": "venezuela",
    "ベラルーシ": "belarus",
    "ベリーズ": "belize",
    "ベルギー": "belgium",
    "ペルー": "peru",
    "ホンジュラス": "honduras",
    "ボスニア・ヘルツェゴビナ": "bosniaherzegovina",
    "ボツワナ": "botswana",
    "ボリビア": "bolivia",
    "ポルトガル": "portugal",
    "ポーランド": "poland",
    "マダガスカル": "madagascar",
    "マラウイ": "malawi",
    "マリ": "mali",
    "マルタ": "malta",
    "マレーシア": "malaysia",
    "マーシャル諸島": "marshallislands",
    "ミクロネシア連邦": "micronesia",
    "ミャンマー": "myanmarburma",
    "メキシコ": "mexico",
    "モザンビーク": "mozambique",
    "モナコ": "monaco",
    "モルディブ": "maldives",
    "モルドバ": "moldova",
    "モロッコ": "morocco",
    "モンゴル": "mongolia",
    "モンテネグロ": "montenegro",
    "モーリシャス": "mauritius",
    "モーリタニア": "mauritania",
    "ヨルダン": "jordan",
    "ラオス": "laos",
    "ラトビア": "latvia",
    "リトアニア": "lithuania",
    "リヒテンシュタイン": "liechtenstein",
    "リビア": "libya",
    "リベリア": "liberia",
    "ルクセンブルク": "luxembourg",
    "ルワンダ": "rwanda",
    "ルーマニア": "romania",
    "レソト": "lesotho",
    "レバノン": "lebanon",
    "ロシア": "russia",
    "中国": "china",
    "中央アフリカ共和国": "centralafricanrepublic",
    "北アイルランド": "unitedkingdom",
    "北マケドニア": "northmacedonia",
    "北朝鮮": "northkorea",
    "南アフリカ": "southafrica",
    "南スーダン": "southsudan",
    "南極": "antarctica",
    "台湾": "taiwan",
    "日本": "japan",
    "東ティモール": "timorleste",
    "赤道ギニア": "equatorialguinea",
    "韓国": "southkorea"
}
def atlas_url(c):
    slug = ATLAS_SLUG.get((c.get("jp") or "").strip())
    return (ATLAS_BASE % slug) if slug else ""

# --- 一覧表示用の縮小版 ---
# /thumbs/ に同名ファイルがあればそれを表示に使う。無ければ従来どおり原寸。
def thumb_src(u):
    if not u or not u.startswith("/uploads/"): return u
    name = u.split("/")[-1]
    return "/thumbs/" + name if os.path.isfile(os.path.join(OUT, "thumbs", name)) else u

def media_figure(m):
    cls = "plate %s %s" % (SIZE.get(m.get("size"),"f-3"), SHAPE.get(m.get("shape"),"r-land"))
    attrs = ' class="%s" tabindex="0" data-cap="%s"' % (cls, esc(m.get("cap") or ""))
    inner = ""
    if m.get("type")=="video":
        src_u = vsrc(m); thumb = videoThumb(m)
        attrs += ' data-video="%s" data-poster="%s"' % (esc(src_u), esc(thumb))
        # all sources here resolve to embeds (YouTube/Vimeo) -> poster + play button
        inner += '<img class="ph" loading="lazy" decoding="async" src="%s" alt="%s">' % (esc(thumb), esc(m.get("cap") or ""))
        inner += '<div class="play"><span></span></div>'
        inner += '<span class="tag">time-lapse</span>'
        if m.get("duration"): inner += '<span class="dur">%s</span>' % esc(m["duration"])
    else:
        _full = m.get("image") or ""
        _disp = thumb_src(_full)
        if _disp != _full:
            attrs += ' data-full="%s"' % esc(_full)
        inner += '<img class="ph" loading="lazy" decoding="async" src="%s" alt="%s">' % (esc(_disp), esc(m.get("cap") or ""))
    if m.get("cap"): inner += '<figcaption>%s</figcaption>' % esc(m["cap"])
    return "<figure%s>%s</figure>" % (attrs, inner)

def essay_html(c):
    paras = [p for p in re.split(r'\n\n+', c.get("essay") or "") if p!=""]
    parts = []
    if paras: parts.append('<p>'+esc(paras[0])+'</p>')
    if c.get("pullquote"): parts.append('<blockquote class="pullquote">'+esc(c["pullquote"])+'</blockquote>')
    for p in paras[1:]: parts.append('<p>'+esc(p)+'</p>')
    return "".join(parts)

def more_from(c):
    kin = [x for x in LOCS if x.get("continent")==c.get("continent")
           and (x.get("jp") or "")==(c.get("jp") or "") and x["id"]!=c["id"]]
    if not kin: return ""
    cards = ""
    for s in kin:
        place = s.get("placeJa") or s.get("jp") or ""
        cards += ('<a class="jl-card" href="/%s/"><img loading="lazy" decoding="async" src="%s" alt="%s">'
                  '<div class="cap"><p class="jl-place">%s</p><div class="jl-year">%s</div></div></a>'
                  % (esc(s["id"]), esc(thumb_src(entryThumb(s))), esc(place), esc(place), esc(s.get("year") or "")))
    return ('<section class="cview-more"><div class="cview-more-head">'
            '<h2 class="more-en">More from %s</h2>'
            '<span class="more-ja">%sの他の旅</span></div>'
            '<div class="jl-grid">%s</div></section>'
            % (esc(c.get("en")), esc(c.get("jp") or c.get("en")), cards))

def meta_desc(c):
    d = (c.get("standfirst") or "").strip()
    if not d:
        first = re.split(r'\n\n+', c.get("essay") or "")[0].strip()
        d = (first[:110] + "…") if len(first) > 110 else first
    if not d:
        d = "旅をしながら撮りためた、世界の風景・街・人の写真とタイムラプス。"
    return d.replace("\n"," ").strip()

def page(c, prv, nxt):
    hero = entryThumb(c)
    hero_abs = DOMAIN + hero if hero.startswith("/") else hero
    canonical = "%s/%s/" % (DOMAIN, c["id"])
    place = c.get("placeJa") or c.get("jp") or ""
    title_plain = (("%s｜%s" % (c["placeJa"], c.get("jp"))) if c.get("placeJa") else (c.get("jp") or c.get("en")))
    title = title_plain + " — JOURNEY LENS"
    desc = meta_desc(c)
    figures = "".join(media_figure(m) for m in (c.get("media") or []))
    # note と JOURNEY ATLAS のリンクを同じ行に並べる。
    # note が無ければ ATLAS だけが同じ位置に出る。どちらも無ければ何も出さない。
    _btns = []
    if c.get("noteUrl"):
        _btns.append('<a href="%s" target="_blank" rel="noopener">'
                '<svg class="note-mark" viewBox="111 111 270 270" fill="currentColor" aria-hidden="true">'
                '<path d="M139.57,142.06c41.19,0,97.6-2.09,138.1-1.04,54.34,1.39,74.76,25.06,75.45,83.53.69,33.06,0,127.73,0,127.73h-58.79c0-82.83.35-96.5,0-122.6-.69-22.97-7.25-33.92-24.9-36.01-18.69-2.09-71.07-.35-71.07-.35v158.96h-58.79v-210.22Z"/>'
                '</svg><span>noteで読む</span><span class="note-arrow">→</span></a>' % esc(c["noteUrl"]))
    _au = atlas_url(c)
    if _au:
        _btns.append('<a href="%s" target="_blank" rel="noopener">'
                '<svg class="note-mark" viewBox="0 0 64 64" fill="none" aria-hidden="true">'
                '<circle cx="32" cy="32" r="18" stroke="currentColor" stroke-width="4"/>'
                '<path d="M32 13l5.9 13.1L51 32l-13.1 5.9L32 51l-5.9-13.1L13 32l13.1-5.9z" fill="currentColor"/>'
                '</svg><span>JOURNEY ATLAS で見る</span>'
                '<span class="note-arrow">→</span></a>' % esc(_au))
    note = ('<div class="cview-note" style="display:flex;gap:12px;flex-wrap:wrap;align-items:center">'
            + "".join(_btns) + '</div>') if _btns else ""
    prev_a = ('<a class="cf-prev" href="/%s/">← %s</a>' % (esc(prv["id"]), esc(prv.get("jp") or prv.get("en")))) if prv else '<span class="cf-prev"></span>'
    next_a = ('<a class="cf-next" href="/%s/">%s →</a>' % (esc(nxt["id"]), esc(nxt.get("jp") or nxt.get("en")))) if nxt else '<span class="cf-next"></span>'
    foot_nav = '<nav class="cview-foot">%s<a class="cf-home" href="/#atlas">地図へ戻る</a>%s</nav>' % (prev_a, next_a)
    ld = {"@context":"https://schema.org","@graph":[
        {"@type":"Article",
         "headline": title_plain, "description": desc, "image": hero_abs,
         "url": canonical, "inLanguage":"ja",
         "datePublished": c.get("publishedAt",""),
         "author":{"@type":"Person","name":"八源寺 誠"},
         "publisher":{"@type":"Organization","name":"JOURNEY LENS"},
         "isPartOf":{"@type":"WebSite","name":"JOURNEY LENS","url":DOMAIN+"/"}},
        {"@type":"ImageObject",
         "contentUrl": hero_abs,
         "creator":{"@type":"Person","name":"八源寺 誠"},
         "creditText":"JOURNEY LENS / Makoto Yagenji",
         "copyrightNotice":"© JOURNEY LENS",
         "license": DOMAIN+"/#about"}
    ]}
    ld_json = json.dumps(ld, ensure_ascii=False)

    head = f'''<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{canonical}">
<link rel="preload" as="image" href="{esc(hero)}" fetchpriority="high">
<meta property="og:type" content="article">
<meta property="og:site_name" content="JOURNEY LENS">
<meta property="og:title" content="{esc(title_plain)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{esc(hero_abs)}">
<meta property="og:url" content="{canonical}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title_plain)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{esc(hero_abs)}">
{FAVICON}
{PWA_HEAD}
{PRECONNECT}
{FONTS}
<link rel="stylesheet" href="/assets/story.css">
<script type="application/ld+json">{ld_json}</script>
</head>
<body>
{NAV}
<main id="country-view">
<article class="cview">
<header class="cview-hero" style="background-image:url({esc(hero)})">
<a class="cview-back" href="/#atlas">← 地図へ戻る</a>
<div class="cview-hero-inner"><div class="cview-folio">{esc(c.get("en"))}{(" · "+esc(c["year"])) if c.get("year") else ""}</div>
<h1 class="cview-title">{nameHTML(c)}</h1>
{('<p class="cview-standfirst">'+esc(c["standfirst"])+'</p>') if c.get("standfirst") else ""}</div></header>
<div class="cview-essay">{essay_html(c)}</div>{note}
<div class="cview-gallery"><div class="plates">{figures}</div></div>
{more_from(c)}
{foot_nav}
</article>
</main>
{COLOPHON}
{LIGHTBOX}</div>
<script src="/assets/story.js" defer></script>
{SW_REG}
</body>
</html>
'''
    return head

# ---------- write assets ----------
os.makedirs(OUT+"/assets", exist_ok=True)
open(OUT+"/assets/story.css","w",encoding="utf-8").write(CSS if ".cview-more{" in CSS else CSS + "\n" + MORE_CSS)

STORY_JS = r'''(function(){
  function el(t,c){var e=document.createElement(t);if(c)e.className=c;return e;}
  function ytId(u){var m=(u||'').match(/(?:youtube\.com\/(?:watch\?v=|shorts\/|embed\/)|youtu\.be\/)([\w-]{11})/);return m?m[1]:'';}
  function parseVideo(u){if(!u)return null;var m;
    if(m=u.match(/(?:youtube\.com\/(?:watch\?v=|shorts\/|embed\/)|youtu\.be\/)([\w-]{11})/))return{kind:'embed',embed:'https://www.youtube.com/embed/'+m[1]+'?autoplay=1&rel=0'};
    if(m=u.match(/vimeo\.com\/(?:video\/)?(\d+)/))return{kind:'embed',embed:'https://player.vimeo.com/video/'+m[1]+'?autoplay=1'};
    return{kind:'file',src:u};}
  var lb=document.getElementById('lightbox');
  var lbFigs=[],lbIdx=-1;
  function lbShow(fig){var slot=document.getElementById('lbSlot');slot.innerHTML='';
    if(fig.dataset.video){var info=parseVideo(fig.dataset.video);
      if(info&&info.kind==='embed'){var f=el('iframe');f.src=info.embed;f.allow='autoplay; fullscreen; encrypted-media';f.allowFullscreen=true;slot.appendChild(f);}
      else{var v=el('video');v.controls=true;v.loop=true;v.autoplay=true;v.playsInline=true;v.setAttribute('playsinline','');if(fig.dataset.poster)v.poster=fig.dataset.poster;var s=el('source');s.src=info?info.src:fig.dataset.video;v.appendChild(s);slot.appendChild(v);}
    }else{var im=fig.querySelector('img');var i=el('img');i.src=fig.dataset.full||im.src;i.alt=im.alt;slot.appendChild(i);}
    var cap=document.getElementById('lbCap');if(cap)cap.textContent=fig.dataset.cap||'';}
  function openLb(fig){lbFigs=[].slice.call((fig.closest('.plates')||document).querySelectorAll('.plate'));lbIdx=lbFigs.indexOf(fig);lbShow(fig);if(lb)lb.classList.add('open');}
  function lbNav(d){if(lbFigs.length<2)return;lbIdx=(lbIdx+d+lbFigs.length)%lbFigs.length;lbShow(lbFigs[lbIdx]);}
  function closeLb(){if(lb){lb.classList.remove('open');}var s=document.getElementById('lbSlot');if(s)s.innerHTML='';}
  document.querySelectorAll('.plate').forEach(function(f){
    f.addEventListener('click',function(){openLb(f);});
    f.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();openLb(f);}});
  });
  var lc=document.getElementById('lbClose');if(lc)lc.addEventListener('click',closeLb);
  if(lb)lb.addEventListener('click',function(e){if(e.target===lb)closeLb();});
  addEventListener('keydown',function(e){if(!lb||!lb.classList.contains('open'))return;if(e.key==='Escape')closeLb();else if(e.key==='ArrowLeft')lbNav(-1);else if(e.key==='ArrowRight')lbNav(1);});
  var lbTX=null;if(lb){lb.addEventListener('touchstart',function(e){lbTX=e.changedTouches[0].clientX;},{passive:true});lb.addEventListener('touchend',function(e){if(lbTX==null)return;var dx=e.changedTouches[0].clientX-lbTX;lbTX=null;if(Math.abs(dx)>40)lbNav(dx<0?1:-1);},{passive:true});}
  function fade(img){if(img.dataset.ph)return;img.dataset.ph='1';
    if(img.complete&&img.naturalWidth)img.classList.add('on');
    else{img.addEventListener('load',function(){img.classList.add('on');},{once:true});
         img.addEventListener('error',function(){img.classList.add('on');},{once:true});}}
  document.querySelectorAll('img.ph').forEach(fade);
  setTimeout(function(){document.querySelectorAll('img.ph:not(.on)').forEach(function(i){i.classList.add('on');});},2500);
  var nav=document.getElementById('nav');
  if(nav){var onScroll=function(){nav.classList.toggle('solid',scrollY>innerHeight*0.6);};
    addEventListener('scroll',onScroll,{passive:true});onScroll();}
  var tgl=document.getElementById('navToggle'),links=document.getElementById('navLinks');
  if(tgl&&links)tgl.addEventListener('click',function(){var o=links.classList.toggle('open');
    tgl.setAttribute('aria-expanded',o);tgl.textContent=o?'閉じる ×':'メニュー ＋';});
})();'''
open(OUT+"/assets/story.js","w",encoding="utf-8").write(STORY_JS)


# ---------- 一覧表示用の縮小版 (/thumbs/) を生成 ----------
# /uploads/ の原寸から、表示枠に合わせた縮小版を作る。
# 拡大表示(ライトボックス)は figure の data-full が指す原寸を読むので影響しない。
# Pillow が無い環境では黙ってスキップし、従来どおり原寸を表示する（ビルドは止めない）。
THUMB_TARGET  = {"sm": 900, "md": 1280}   # 表示枠(px) × 2（Retina対応）
THUMB_CARD    = 900                       # 一覧カードの表示枠(最大419px) × 2
THUMB_QUALITY = 82
def build_thumbs():
    try:
        from PIL import Image, ImageOps
    except Exception as e:
        print("thumbs: Pillow なし — スキップ（原寸で表示されます）:", e)
        return
    tdir = os.path.join(OUT, "thumbs")
    os.makedirs(tdir, exist_ok=True)
    mpath = os.path.join(tdir, "manifest.json")
    try:
        man = json.load(open(mpath, encoding="utf-8"))
    except Exception:
        man = {}
    made = kept = small = err = 0
    seen = set()
    targets = []
    for c in LOCS:
        for m in (c.get("media") or []):
            if m.get("type") != "photo": continue
            u = m.get("image") or ""
            if not u.startswith("/uploads/"): continue
            t = THUMB_TARGET.get(m.get("size"))
            if not t: continue
            targets.append((u, t))
        # 一覧カード用（トップページ／More from）。表示枠は最大419px。
        cu = entryThumb(c)
        if cu.startswith("/uploads/"):
            targets.append((cu, THUMB_CARD))
    # index.html に直接書かれている画像（About のポートレートなど）も対象にする
    try:
        _ix = open(SRC_HTML, encoding="utf-8").read()
        for _n in set(re.findall(r'<img[^>]+src="/thumbs/([^"]+)"', _ix)):
            targets.append(("/uploads/" + _n, THUMB_CARD))
    except Exception:
        pass
    # 同じ写真が記事本文と一覧カードの両方で使われる場合は、大きいほうに合わせる
    best = {}
    for u, t in targets:
        nm = u.split("/")[-1]
        if best.get(nm, (None, 0))[1] < t: best[nm] = (u, t)
    for u, t in best.values():
        if True:
            name = u.split("/")[-1]
            src  = os.path.join(OUT, "uploads", name)
            dst  = os.path.join(tdir, name)
            if not os.path.isfile(src): continue
            seen.add(name)
            key = "%d:%d" % (os.path.getsize(src), t)
            if man.get(name) == key and os.path.isfile(dst):
                kept += 1; continue
            try:
                im = ImageOps.exif_transpose(Image.open(src))
                w, h = im.size
                if w <= t:
                    small += 1
                    man.pop(name, None)
                    continue
                im = im.convert("RGB").resize((t, max(1, round(h * t / w))), Image.LANCZOS)
                im.save(dst, "JPEG", quality=THUMB_QUALITY, optimize=True, progressive=True)
                man[name] = key
                made += 1
            except Exception as e:
                print("thumbs: スキップ", name, e); err += 1
    for name in [k for k in man if k not in seen]:
        man.pop(name, None)
    json.dump(man, open(mpath, "w", encoding="utf-8"), ensure_ascii=False, indent=0, sort_keys=True)
    print("thumbs: 生成 %d / 据置 %d / 原寸のまま %d / エラー %d" % (made, kept, small, err))
build_thumbs()

# ---------- write story pages ----------
# country-level nav: LOCS is already sorted by the CMS country order, so walk distinct
# countries in sequence, land on each country's first story, no wrap at the ends.
_cseq, _cfirst = [], {}
for _c in LOCS:
    _j = _c.get("jp") or ""
    if _j not in _cfirst:
        _cfirst[_j] = _c; _cseq.append(_j)
_cpos = {j: i for i, j in enumerate(_cseq)}
for c in LOCS:
    _pi = _cpos.get(c.get("jp") or "", -1)
    prv = _cfirst[_cseq[_pi-1]] if _pi > 0 else None
    nxt = _cfirst[_cseq[_pi+1]] if (0 <= _pi < len(_cseq)-1) else None
    d = OUT + "/" + c["id"]
    os.makedirs(d, exist_ok=True)
    open(d+"/index.html","w",encoding="utf-8").write(page(c, prv, nxt))

# ---------- sitemap.xml (homepage + all story pages) ----------
urls = ['<url><loc>%s/</loc><changefreq>weekly</changefreq><priority>1.0</priority></url>' % DOMAIN]
for c in LOCS:
    lm = c.get("publishedAt","")
    lmt = ("<lastmod>%s</lastmod>" % lm) if lm else ""
    urls.append('<url><loc>%s/%s/</loc>%s<changefreq>monthly</changefreq><priority>0.8</priority></url>' % (DOMAIN, c["id"], lmt))
sitemap = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
           + "\n".join(urls) + "\n</urlset>\n")
open(OUT+"/sitemap.xml","w",encoding="utf-8").write(sitemap)

# ---------- (manifest / sw / offline / icons are committed static files; not touched) ----------
import datetime as _dt

# ---------- RSS feed (newest first) ----------
_MON = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
_DOW = ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"]
def rfc822(s):
    try: d = _dt.date.fromisoformat(s)
    except Exception: return ""
    return "%s, %02d %s %04d 00:00:00 +0900" % (_DOW[d.weekday()], d.day, _MON[d.month-1], d.year)
def xesc(s):
    return ("" if s is None else str(s)).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")

feed_items = [(i, c) for i, c in enumerate(LOCS) if c.get("publishedAt")]
# publishedAt desc, tie-break by array index desc (later added = newer), matches site "recently added"
feed_items.sort(key=lambda t: (t[1]["publishedAt"], t[0]), reverse=True)
rows = []
for i, c in feed_items:
    place = c.get("placeJa") or ""
    title = (c.get("jp") or c.get("en") or "") + (("｜" + place) if place else "")
    link = "%s/%s/" % (DOMAIN, c["id"])
    desc = (c.get("standfirst") or "").strip()
    rows.append(
        "<item>\n"
        "<title>%s</title>\n"
        "<link>%s</link>\n"
        "<guid isPermaLink=\"true\">%s</guid>\n"
        "<pubDate>%s</pubDate>\n"
        "<description>%s</description>\n"
        "</item>" % (xesc(title), link, link, rfc822(c["publishedAt"]), xesc(desc))
    )
now822 = _dt.datetime.now().strftime("%a, %d %b %Y %H:%M:%S +0900")
rss = ('<?xml version="1.0" encoding="UTF-8"?>\n'
       '<?xml-stylesheet type="text/xsl" href="/rss.xsl"?>\n'
       '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n'
       '<channel>\n'
       '<title>JOURNEY LENS</title>\n'
       '<link>%s/</link>\n'
       '<atom:link href="%s/rss.xml" rel="self" type="application/rss+xml"/>\n'
       '<description>旅の風景・街・人の写真とタイムラプス。</description>\n'
       '<language>ja</language>\n'
       '<lastBuildDate>%s</lastBuildDate>\n'
       '%s\n'
       '</channel>\n</rss>\n' % (DOMAIN, DOMAIN, now822, "\n".join(rows)))
open(OUT + "/rss.xml", "w", encoding="utf-8").write(rss)

print("PWA + RSS written (", len(rows), "feed items )")
# ---------- remove stale story dirs (deleted stories only) ----------
_valid = set(c["id"] for c in LOCS)
_protected = {"assets","icons","content",".github","uploads","thumbs","node_modules",".git","_generator"}
for _name in os.listdir(OUT):
    _p = os.path.join(OUT, _name)
    if (not os.path.isdir(_p)) or _name in _protected: continue
    _idx = os.path.join(_p, "index.html")
    if _name not in _valid and os.path.isfile(_idx):
        try:
            if '<article class="cview">' in open(_idx, encoding="utf-8").read():
                shutil.rmtree(_p)
        except Exception:
            pass

print("generated", len(LOCS), "story pages")
print("dirs:", ", ".join(sorted(os.listdir(OUT))[:6]), "...")


# ---------- T2: bake static story cards into index.html (#jlList) for SEO / no-JS ----------
def _jl_thumb(c):
    # 一覧カードのサムネはSPA(jlThumb)/ヒーロー(entryThumb)と統一：heroImage→先頭写真→動画サムネ
    return entryThumb(c)
def _jl_card(c):
    place=esc(c.get("placeJa") or c.get("jp") or "")
    return ('<a class="jl-card" href="/'+esc(c["id"])+'/"><img loading="lazy" decoding="async" src="'
            +esc(thumb_src(_jl_thumb(c)))+'" alt="'+place+'"><div class="cap"><p class="jl-place">'+place
            +'</p><div class="jl-year">'+esc(c.get("year") or "")+'</div></div></a>')
_jl_cards="".join(_jl_card(c) for c in LOCS)
_idx=open("index.html",encoding="utf-8").read()
_idx=re.sub(r"<!--JLSTATIC-->.*?<!--/JLSTATIC-->",
            lambda m:"<!--JLSTATIC-->"+_jl_cards+"<!--/JLSTATIC-->", _idx, flags=re.S)
open("index.html","w",encoding="utf-8").write(_idx)
print("baked", len(LOCS), "static story cards into index.html")

# ---------- T3: Atlas/REGION の大陸順を content/settings.json から反映 ----------
_VALID_CONT = {"asia","europe","africa","namerica","samerica","oceania","antarctica"}
_DEFAULT_CONT = ["asia","europe","africa","namerica","samerica","oceania","antarctica"]
def _cont_val(x):
    # CMSの保存形式ゆれに対応: "antarctica" でも {"continent":"antarctica"} でも受ける
    if isinstance(x, str): return x
    if isinstance(x, dict): return x.get("continent") or next(iter(x.values()), None)
    return None
try:
    _st = json.load(open("content/settings.json", encoding="utf-8"))
    _co = [_cont_val(x) for x in (_st.get("continentOrder") or [])]
    _co = [x for x in _co if x in _VALID_CONT]
    _seen = set(); _co = [x for x in _co if not (x in _seen or _seen.add(x))]
    _co = _co + [x for x in _DEFAULT_CONT if x not in _co]
except Exception:
    _co = _DEFAULT_CONT
_arr = "[" + ",".join("'%s'" % x for x in _co) + "]"
_idx = open("index.html", encoding="utf-8").read()
_idx = re.sub(r"const JL_CONT_ORDER=\[[^\]]*\];", "const JL_CONT_ORDER=%s;" % _arr, _idx, count=1)
open("index.html", "w", encoding="utf-8").write(_idx)
print("applied continentOrder:", _co)

# ---------- T4: 「国の並び順・トップに出す国」を content/top_countries.json で維持し index.html へ反映 ----------
# 並び順は CMS でドラッグした順（= _order）をそのまま保持。既存のON/OFFは保持し、新しい国は show=True で自動追加。
_existing_jp = {c.get("jp") for c in LOCS if c.get("jp")}
_all_countries = [jp for jp in _order if jp in _existing_jp]
_tc_new = [{"jp": jp, "show": _show_map.get(jp, True)} for jp in _all_countries]
json.dump({"countries": _tc_new}, open("content/top_countries.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
_hidden = [x["jp"] for x in _tc_new if not x["show"]]
_harr = "[" + ",".join(json.dumps(x, ensure_ascii=False) for x in _hidden) + "]"
_idxh = open("index.html", encoding="utf-8").read()
_idxh = re.sub(r"((?:const|let)\s+JL_HIDDEN=)\[[^\]]*\];", lambda m: m.group(1)+_harr+";", _idxh, count=1)
open("index.html", "w", encoding="utf-8").write(_idxh)
print("applied hidden countries:", _hidden)

# ---------- visited-countries map: color assets/world-base.svg by content/visited.json ----------
try:
    _vis = json.load(open("content/visited.json", encoding="utf-8")).get("countries", [])
    _vset = set(str(c).lower() for c in _vis if c)
    _base = open("assets/world-base.svg", encoding="utf-8").read()
    _GOLD = "#D3A24A"
    def _vcol(m):
        code = m.group(1)
        return '<g class="%s country"%s>' % (code, (' fill="%s"' % _GOLD) if code in _vset else "")
    _vmap = re.sub(r'<g class="([a-z]{2}) country">', _vcol, _base)
    open("visited-map.svg", "w", encoding="utf-8").write(_vmap)
    print("visited map:", len(_vset), "countries")
except Exception as _e:
    print("visited map skipped:", _e)
