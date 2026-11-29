#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""tools/ichimon_fixes/*.py の手書き修正を data/ichimon_questions.csv に反映する。

各モジュールは FIX = {"2704b-01": [(記述文, "○"|"×", 解説, 誤りやすい点), ...5件], ...} を持つ。
- question: 前置きを含めて単独で判断できる記述文（○＝記述が正しい / ×＝記述が誤り）
- explanation / explanation_correct: 判定の根拠（×は正しい内容を明示）
- explanation_opposite: 逆の記号を選びやすい理由（取り違えやすい語句・数値）
反映後、past_questions_marubatsu_all_explanations.csv も同じ内容に同期する。
"""

from __future__ import annotations

import csv
import importlib.util
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIX_DIR = ROOT / "tools" / "ichimon_fixes"
ICHIMON = ROOT / "data" / "ichimon_questions.csv"
MARUBATSU = ROOT / "data" / "past_questions_marubatsu_all_explanations.csv"
NOTE = "2026-11 全面見直し（原典照合・記述文と解説を再作成）"

# 旧データの破損・誤称を再投入しないための禁止語
BANNED = [
    "第2種ボイラー技士",
    "という記述は正しい",
    "という記述は誤っている",
    "に関する記述、",
    "同じ設問で○になる内容",
    "語句、数値、対象、因果関係",
    "王蒸気",
    "交換掛脂",
    "？",
]


def load_fixes() -> dict[str, list[tuple[str, str, str, str]]]:
    fixes: dict[str, list] = {}
    for path in sorted(FIX_DIR.glob("*.py")):
        spec = importlib.util.spec_from_file_location(path.stem, path)
        mod = importlib.util.module_from_spec(spec)
        assert spec.loader
        spec.loader.exec_module(mod)
        for gid, items in mod.FIX.items():
            if gid in fixes:
                raise SystemExit(f"{path.name}: {gid} が重複定義")
            fixes[gid] = items
    return fixes


def check(gid: str, items: list) -> list[str]:
    errs: list[str] = []
    if len(items) != 5:
        errs.append(f"{gid}: 5件ではない（{len(items)}件）")
    for n, it in enumerate(items, 1):
        if len(it) != 4:
            errs.append(f"{gid}-{n}: 要素数が4ではない")
            continue
        q, a, exp, opp = it
        if a not in ("○", "×"):
            errs.append(f"{gid}-{n}: answer={a!r}")
        if not q.endswith("。"):
            errs.append(f"{gid}-{n}: 記述文が「。」で終わらない")
        if len(exp) < 30:
            errs.append(f"{gid}-{n}: 解説が短すぎる（{len(exp)}字）")
        if len(opp) < 15:
            errs.append(f"{gid}-{n}: 誤りやすい点が短すぎる")
        for b in BANNED:
            if b in q or b in exp or b in opp:
                errs.append(f"{gid}-{n}: 禁止語「{b}」")
        if a == "○" and re.search(r"誤りです|誤った記述|×\s*が正答", exp):
            errs.append(f"{gid}-{n}: ○なのに解説が誤り扱い")
        if a == "×" and re.search(r"正しい内容です|正当である|○\s*が正答", exp):
            errs.append(f"{gid}-{n}: ×なのに解説が正しい扱い")
    qs = [it[0] for it in items if len(it) == 4]
    if len(set(qs)) != len(qs):
        errs.append(f"{gid}: 同一記述文が重複")
    return errs


def main() -> int:
    fixes = load_fixes()
    errs: list[str] = []
    for gid, items in fixes.items():
        errs += check(gid, items)
    with ICHIMON.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames or []
        rows = list(reader)
    ids = {r["id"] for r in rows}
    for gid in fixes:
        for n in range(1, 6):
            if f"{gid}-{n}" not in ids:
                errs.append(f"{gid}-{n}: CSV に存在しない id")
    if errs:
        print("\n".join(errs), file=sys.stderr)
        print(f"NG: {len(errs)} 件", file=sys.stderr)
        return 1

    applied = 0
    for r in rows:
        gid, n = r["id"].rsplit("-", 1)
        if gid not in fixes:
            continue
        q, a, exp, opp = fixes[gid][int(n) - 1]
        r["question"] = q
        r["answer"] = a
        r["explanation"] = exp
        r["explanation_summary"] = ""
        r["explanation_correct"] = exp
        r["explanation_opposite"] = opp
        r["explanation_point"] = ""
        r["note"] = NOTE
        applied += 1
    with ICHIMON.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    # 旧 SPA 用 CSV も同期（id 順は ichimon と同一）
    with MARUBATSU.open(encoding="utf-8-sig", newline="") as f:
        mreader = csv.DictReader(f)
        mfields = mreader.fieldnames or []
        mrows = list(mreader)
    src = {r["id"]: r for r in rows}
    for m in mrows:
        r = src.get(m["id"])
        if not r:
            continue
        for k in ("question", "answer", "explanation", "category", "tags", "source", "note"):
            m[k] = r[k]
    with MARUBATSU.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=mfields, lineterminator="\r\n")
        w.writeheader()
        w.writerows(mrows)

    print(f"applied {applied} rows from {len(fixes)} groups")
    # 丁寧版の解説（tools/ichimon_expl）があれば続けて反映する
    return _apply_expl()


def _apply_expl() -> int:
    import importlib.util
    spec = importlib.util.spec_from_file_location("apply_ichimon_expl", ROOT / "tools" / "apply_ichimon_expl.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.main()


if __name__ == "__main__":
    raise SystemExit(main())
