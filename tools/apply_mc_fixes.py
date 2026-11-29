#!/usr/bin/env python3
"""択一問題（実践・オリジナル・過去問表示）の解説を tools/mc_fixes/*.py から反映する。

各 fix ファイルは次の形式:
    MC = {
        1: {"e": "正答の解説（省略時は現行を維持）",
            "c": {1: "肢1の解説", 2: "...", ...},    # 正答以外の4肢（実践問題の肢番号）
            "ch": {4: "差し替える選択肢の文"},      # 任意。内容が誤っている選択肢の訂正
            "st": "差し替える問題文"},               # 任意。問題文の訂正
    }
過去問表示（past_questions.csv）は note の ORG560-番号で実践問題と対応し、
選択肢の並びが異なるため、選択肢の文で照合して肢番号を付け直す。
"""
from __future__ import annotations

import csv
import importlib.util
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIX_DIR = ROOT / "tools" / "mc_fixes"
PRACTICE = ROOT / "data" / "practice_questions.csv"
ORIGINAL = ROOT / "data" / "original_questions.csv"
PAST = ROOT / "data" / "past_questions.csv"

BANNED = [
    "論点とずれています",
    "法令上妥当な場合があります",
    "選び直してください",
    "日本ボイラー協会",
    "jbba",
    "第2種ボイラー技士",
    "？",
]


def load_fixes() -> dict[int, dict]:
    merged: dict[int, dict] = {}
    for path in sorted(FIX_DIR.glob("*.py")):
        spec = importlib.util.spec_from_file_location(path.stem, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for k, v in mod.MC.items():
            if k in merged:
                raise SystemExit(f"重複: {k} ({path.name})")
            merged[int(k)] = v
    # 丁寧版の正解解説（結論・理由＋「覚え方：」）で "e" を上書きする
    expl_dir = ROOT / "tools" / "mc_expl"
    for path in sorted(expl_dir.glob("*.py")) if expl_dir.is_dir() else []:
        spec = importlib.util.spec_from_file_location(path.stem, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for k, v in mod.E.items():
            if int(k) not in merged:
                raise SystemExit(f"選択肢解説のない問題: {k} ({path.name})")
            merged[int(k)] = {**merged[int(k)], "e": v}
    return merged


def read(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        text = f.read()
    crlf = "\r\n" in text
    bom = path.read_bytes().startswith(b"\xef\xbb\xbf")
    rows = list(csv.DictReader(text.splitlines(keepends=True)))
    fields = list(rows[0].keys())
    return rows, fields, crlf, bom


def write(path: Path, rows, fields, crlf, bom):
    enc = "utf-8-sig" if bom else "utf-8"
    with path.open("w", encoding=enc, newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\r\n" if crlf else "\n")
        w.writeheader()
        w.writerows(rows)


def check(qno: int, row: dict, fix: dict, errors: list[str]):
    correct = int(row["correct"])
    c = fix.get("c", {})
    want = {i for i in range(1, 6) if i != correct}
    if set(c) != want:
        errors.append(f"{qno}: 肢番号が不一致 {sorted(c)} != {sorted(want)}")
    texts = list(c.values()) + ([fix["e"]] if fix.get("e") else [])
    for t in texts:
        if not t.endswith("。"):
            errors.append(f"{qno}: 句点なし {t[:30]}")
        if len(t) < 18:
            errors.append(f"{qno}: 短すぎる {t}")
        for b in BANNED:
            if b in t:
                errors.append(f"{qno}: 禁止語 {b}")
    if len(set(c.values())) != len(c):
        errors.append(f"{qno}: 肢解説が重複")


def main() -> int:
    fixes = load_fixes()
    prows, pfields, pcrlf, pbom = read(PRACTICE)
    orows, ofields, ocrlf, obom = read(ORIGINAL)
    arows, afields, acrlf, abom = read(PAST)
    by_no = {int(r["question_no"]): r for r in prows}
    errors: list[str] = []
    for qno, fix in fixes.items():
        if qno not in by_no:
            errors.append(f"{qno}: 実践問題に存在しない")
            continue
        check(qno, by_no[qno], fix, errors)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        print(f"NG: {len(errors)} 件", file=sys.stderr)
        return 1

    # 選択肢文の訂正（実践・オリジナル・過去問表示の全てに反映）
    orig_by_no = {int(r["question_no"]): r for r in orows}
    renamed: dict[int, dict[str, str]] = {}
    for qno, fix in fixes.items():
        for i, new in fix.get("ch", {}).items():
            old = by_no[qno][f"choice_{i}"]
            renamed.setdefault(qno, {})[old] = new
            by_no[qno][f"choice_{i}"] = new
            o = orig_by_no.get(qno)
            if o is not None and o[f"choice_{i}"] == old:
                o[f"choice_{i}"] = new
    for qno, fix in fixes.items():
        if fix.get("st"):
            old_stem = by_no[qno]["stem"]
            by_no[qno]["stem"] = fix["st"]
            o = orig_by_no.get(qno)
            if o is not None and o["stem"] == old_stem:
                o["stem"] = fix["st"]
            for r in arows:
                m = re.search(r"ORG560-(\d+)", r.get("note", ""))
                if m and int(m.group(1)) == qno and r["stem"] == old_stem:
                    r["stem"] = fix["st"]
    for r in arows:
        m = re.search(r"ORG560-(\d+)", r.get("note", ""))
        if m and int(m.group(1)) in renamed:
            for i in range(1, 6):
                t = r[f"choice_{i}"]
                if t in renamed[int(m.group(1))]:
                    r[f"choice_{i}"] = renamed[int(m.group(1))][t]

    # 実践問題 → 選択肢文ごとの解説
    text_notes: dict[int, dict[str, str]] = {}
    for qno, fix in fixes.items():
        r = by_no[qno]
        if fix.get("e"):
            r["explanation"] = fix["e"]
            r["explanation_summary"] = fix["e"]
            r["explanation_correct"] = fix["e"]
        r["explanation_choices"] = ";".join(f"{i}:{fix['c'][i]}" for i in sorted(fix["c"]))
        text_notes[qno] = {r[f"choice_{i}"]: fix["c"][i] for i in fix["c"]}

    for r in orows:
        qno = int(r["question_no"])
        if qno in fixes and fixes[qno].get("e"):
            r["explanation"] = fixes[qno]["e"]

    past_done = 0
    for r in arows:
        m = re.search(r"ORG560-(\d+)", r.get("note", ""))
        if not m:
            continue
        qno = int(m.group(1))
        if qno not in fixes:
            continue
        src = by_no[qno]
        notes = text_notes[qno]
        parts = []
        for i in range(1, 6):
            t = r[f"choice_{i}"]
            if str(i) == r["correct"]:
                if t != src[f"choice_{src['correct']}"]:
                    print(f"past {r['exam_wareki']} 問{r['question_no']}: 正答の文が実践問題と不一致", file=sys.stderr)
                    return 1
                continue
            if t not in notes:
                print(f"past {r['exam_wareki']} 問{r['question_no']}: 肢「{t}」が実践問題に見当たらない", file=sys.stderr)
                return 1
            parts.append(f"{i}:{notes[t]}")
        if fixes[qno].get("e"):
            r["explanation"] = fixes[qno]["e"]
            r["explanation_summary"] = fixes[qno]["e"]
            r["explanation_correct"] = fixes[qno]["e"]
        r["explanation_choices"] = ";".join(parts)
        past_done += 1

    write(PRACTICE, prows, pfields, pcrlf, pbom)
    write(ORIGINAL, orows, ofields, ocrlf, obom)
    write(PAST, arows, afields, acrlf, abom)
    print(f"applied practice={len(fixes)} past={past_done}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
