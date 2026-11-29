#!/usr/bin/env python3
"""一問一答の解説（正解の理由）を、tools/ichimon_expl/*.py の丁寧版で置き換える。

各ファイルは EXPL = {"<id>": "解説文", ...} の形式。
同じ記述文が別の回にもある場合は、先に書いた解説をその記述文にも使う
（記述文が同じなら答えも同じことを検証済み）。
apply_ichimon_fixes.py の後に実行する。
"""
from __future__ import annotations

import csv
import importlib.util
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT / "tools" / "ichimon_expl"
ICHIMON = ROOT / "data" / "ichimon_questions.csv"
MARUBATSU = ROOT / "data" / "past_questions_marubatsu_all_explanations.csv"

BANNED = ["第2種ボイラー技士", "日本ボイラー協会", "jbba", "？", "に関する記述、"]


def load() -> dict[str, str]:
    out: dict[str, str] = {}
    for path in sorted(SRC_DIR.glob("*.py")):
        spec = importlib.util.spec_from_file_location(path.stem, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for k, v in mod.EXPL.items():
            if k in out:
                raise SystemExit(f"重複: {k} ({path.name})")
            out[k] = v
    return out


def check(rid: str, answer: str, text: str) -> list[str]:
    errs = []
    body = text.replace("\n", "")
    if not (90 <= len(body) <= 260):
        errs.append(f"{rid}: 長さ {len(body)}字")
    if "覚え方：" not in text:
        errs.append(f"{rid}: 覚え方なし")
    if not text.endswith("。"):
        errs.append(f"{rid}: 句点なし")
    for b in BANNED:
        if b in text:
            errs.append(f"{rid}: 禁止語 {b}")
    first = re.split(r"(?<=。)", body)[0]
    if answer == "○" and re.search(r"誤りです|誤っています", first):
        errs.append(f"{rid}: ○なのに冒頭が誤り扱い")
    if answer == "×" and re.search(r"正しい内容です|正当である", body):
        errs.append(f"{rid}: ×なのに正しい扱い")
    return errs


def main() -> int:
    expl = load()
    with ICHIMON.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames or []
        rows = list(reader)
    by_id = {r["id"]: r for r in rows}
    errs: list[str] = []
    for rid, text in expl.items():
        if rid not in by_id:
            errs.append(f"{rid}: 該当IDなし")
            continue
        errs += check(rid, by_id[rid]["answer"], text)
    if errs:
        print("\n".join(errs), file=sys.stderr)
        print(f"NG: {len(errs)} 件", file=sys.stderr)
        return 1

    by_stmt = {by_id[rid]["question"]: text for rid, text in expl.items()}
    applied = 0
    for r in rows:
        text = expl.get(r["id"]) or by_stmt.get(r["question"])
        if not text:
            continue
        r["explanation"] = text
        r["explanation_correct"] = text
        applied += 1
    with ICHIMON.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    with MARUBATSU.open(encoding="utf-8-sig", newline="") as f:
        mreader = csv.DictReader(f)
        mfields = mreader.fieldnames or []
        mrows = list(mreader)
    src = {r["id"]: r for r in rows}
    for m in mrows:
        r = src.get(m["id"])
        if r:
            m["explanation"] = r["explanation"]
    with MARUBATSU.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=mfields, lineterminator="\r\n")
        w.writeheader()
        w.writerows(mrows)

    left = sum(1 for r in rows if "覚え方：" not in r["explanation"])
    print(f"applied {applied} rows (written {len(expl)}), remaining {left}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
