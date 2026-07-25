#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""お問い合わせ・運営者情報ページ（contact/index.html）を生成する。

サイト全ページのフッター「お問い合わせ」は site-config の contactUrl（/contact）を
指すが、実体ページが無いと 404 になる（AdSense 審査・回遊性で不利）。本スクリプトは
共通ヘッダー/フッター・パンくず・canonical を使って /contact を生成する。AdSense
タグは inject_adsense_heads.py が後段で全 HTML に注入する。
"""

from __future__ import annotations

import html
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.html_footer import (  # noqa: E402
    ROBOTS_INDEX_FOLLOW,
    shell_body_class,
    site_page_footer,
    site_page_header,
    site_page_wrap_close,
    site_page_wrap_open,
)
from tools.seo_editorial_chrome import seo_brand_asset_tags  # noqa: E402
from tools.site_config import (  # noqa: E402
    brand_name,
    contact_form_url,
    exam_name,
    public_url,
)

REL_PATH = Path("contact/index.html")

HEAD_FONTS = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">\n'
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
    '<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+JP:'
    'wght@400;500;600;700&display=swap" rel="stylesheet">'
)


def _css_href(name: str) -> str:
    return f"../{name}"


def build_html() -> str:
    brand = brand_name()
    exam = exam_name()
    form = contact_form_url()
    form_esc = html.escape(form)
    title = f"お問い合わせ・運営者情報｜{brand}（{exam}）"
    desc = (
        f"{brand}（{exam}対策サイト）の運営者情報とお問い合わせ方法。"
        "掲載内容の誤り報告・ご意見はフォームから受け付けています。"
    )
    canonical = public_url(REL_PATH.as_posix())

    header = site_page_header(
        REL_PATH,
        current="contact",
        breadcrumb_items=[("トップ", "index.html"), ("お問い合わせ", None)],
    )
    footer = site_page_footer(REL_PATH, current="contact")

    body = f"""<main class="site-page-main">
  <nav class="site-page-header-crumb" aria-label="パンくず">
    <a href="../index.html">トップ</a> ／ <span>お問い合わせ・運営者情報</span>
  </nav>
  <h1>お問い合わせ・運営者情報</h1>

  <section class="site-page-section" aria-labelledby="sec-operator">
    <h2 id="sec-operator">運営者について</h2>
    <p>「{html.escape(brand)}」は、{html.escape(exam)}の学習を支援する個人運営の無料Webサイトです。過去問演習・一問一答・用語解説・学習ガイドを、登録不要でブラウザ上から利用できます。営利団体・試験実施団体とは無関係の、学習者向けの情報整理を目的としたサイトです。</p>
    <p>公式URLは <strong>boiler-master.jp</strong> です。掲載内容は学習の補助を目的に編集しており、制度・法令・数値の正確な最新情報は公式情報での確認をお願いしています。</p>
  </section>

  <section class="site-page-section" aria-labelledby="sec-howto">
    <h2 id="sec-howto">お問い合わせ方法</h2>
    <p>ご質問・ご意見・掲載内容の誤りのご報告は、下記のお問い合わせフォームから受け付けています。個別のご返信をお約束するものではありませんが、内容は今後の改善に活用します。</p>
    <p><a class="site-btn" href="{form_esc}" target="_blank" rel="noopener noreferrer">お問い合わせフォームを開く</a></p>
    <p>誤りのご報告では、対象ページのURL・該当箇所・正しいと思われる内容を添えていただけると、確認と修正がスムーズになります。</p>
  </section>

  <section class="site-page-section" aria-labelledby="sec-scope">
    <h2 id="sec-scope">受け付ける内容・ご注意</h2>
    <p>掲載記事・解説・用語に関するご意見や誤りの指摘、リンク切れや表示不具合のご連絡などに対応します。試験の申込方法・日程・合否など制度そのものに関するお問い合わせには回答できかねますので、試験実施団体の公式窓口をご利用ください。</p>
    <p>個人情報の取り扱いは<a href="../privacy.html">プライバシー・利用条件</a>に、サイトの目的や収録内容は<a href="../about.html">このサイトについて</a>に記載しています。</p>
  </section>
</main>"""

    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
{seo_brand_asset_tags(REL_PATH)}
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
{ROBOTS_INDEX_FOLLOW}
<link rel="canonical" href="{html.escape(canonical)}">
<meta property="og:type" content="website">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{html.escape(canonical)}">
<meta name="twitter:card" content="summary_large_image">
{HEAD_FONTS}
<link rel="stylesheet" href="{_css_href('site-pages.css')}">
<link rel="stylesheet" href="{_css_href('site-theme.css')}">
</head>
<body class="{shell_body_class('site-static-page')}">
{site_page_wrap_open()}
{header}
{body}
{footer}
{site_page_wrap_close()}
</body>
</html>
"""


def main() -> int:
    out = ROOT / REL_PATH
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build_html(), encoding="utf-8")
    print(f"Wrote {REL_PATH.as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
