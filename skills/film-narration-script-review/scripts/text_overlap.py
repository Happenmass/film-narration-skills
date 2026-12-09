#!/usr/bin/env python3
"""检测定稿纯文本与参考样板稿之间的连续 N 字重合片段（零第三方依赖）。

用法:
  python3 text_overlap.py <plain_script.txt> <reference.md> [--min-len 8]
"""

import argparse
import re
import sys
from pathlib import Path

STRIP_RE = re.compile(r"[^\w]|_|[A-Za-z0-9]")


def normalize(text: str) -> str:
    return STRIP_RE.sub("", text)


def main() -> int:
    parser = argparse.ArgumentParser(description="检查解说稿与样板稿的连续文字重合")
    parser.add_argument("script_plain", type=Path, help="纯文本文稿路径（如 script/reviewed.plain.txt）")
    parser.add_argument("reference", type=Path, help="参考样板文本路径")
    parser.add_argument("--min-len", type=int, default=8, help="连续重合最短字数阈值（默认 8）")
    args = parser.parse_args()

    script_p = args.script_plain.resolve()
    ref_p = args.reference.resolve()
    if not script_p.is_file():
        raise SystemExit(f"找不到文稿文件: {script_p}")
    if not ref_p.is_file():
        raise SystemExit(f"找不到样板文件: {ref_p}")
    if args.min_len < 3:
        raise SystemExit("--min-len 不能小于 3")

    n = args.min_len
    ref_norm = normalize(ref_p.read_text(encoding="utf-8"))
    grams = {ref_norm[i : i + n] for i in range(max(0, len(ref_norm) - n + 1))}

    hits = 0
    for idx, line in enumerate(script_p.read_text(encoding="utf-8").splitlines(), start=1):
        t = normalize(line)
        spans: list[str] = []
        i = 0
        while i <= len(t) - n:
            if t[i : i + n] in grams:
                j = i + n
                while j < len(t) and t[i : j + 1] in ref_norm:
                    j += 1
                spans.append(t[i:j])
                i = j
            else:
                i += 1
        if spans:
            hits += 1
            print(f"L{idx:03d}  {'｜'.join(spans)}  ←  {line.strip()[:60]}")

    print(f"重合 {n} 字以上的句子共 {hits} 句（命中需人工逐处复核，剔除专名/常用语与固定开场白）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
