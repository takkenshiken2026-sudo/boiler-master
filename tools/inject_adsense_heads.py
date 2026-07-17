#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""全公開 HTML の <head> に AdSense タグを注入する（レガシー平置き記事含む）。"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.html_footer import inject_adsense_head  # noqa: E402
from tools.site_config import adsense_client_id  # noqa: E402

SKIP_DIR_NAMES = {".git", "public_site", "node_modules", "reports", "data", "docs", "tools"}


def iter_html_files(root: Path) -> list[Path]:
    out: list[Path] = []
    for path in root.rglob("*.html"):
        if any(part in SKIP_DIR_NAMES for part in path.parts):
            continue
        out.append(path)
    return sorted(out)


def main() -> int:
    if not adsense_client_id():
        print("adsenseClientId 未設定のためスキップ")
        return 0
    updated = 0
    for path in iter_html_files(ROOT):
        old = path.read_text(encoding="utf-8")
        new = inject_adsense_head(old)
        if new != old:
            path.write_text(new, encoding="utf-8")
            updated += 1
    print(f"Updated AdSense head on {updated} HTML file(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
