#!/usr/bin/env python3
"""统计解说稿转述人物话语词密度，并定位问答扎堆区间（零第三方依赖）。

用法:
  python3 relay_density.py <draft.md> [--window 100] [--dense 3]
"""

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from script_plain import parse_script  # noqa: E402

SPEECH_RE = re.compile(
    r"(?<!也就是)(?<!就是)(?<![小听据再按虽话传解])"
    r"说(?!明|法|服|得通|不通|得过去|不定|不准|白了|通)"
    r"|(?<![疑学顾提])问(?!题|号)"
    r"|告诉|承认|坦白|坚称|声称|宣称|表示|透露|吐露|坦言|交代|自称"
    r"|(?<![名对俗简统堪号])称(?![为呼作得赞职心重])"
    r"|回答|答道|回他|回她|回嘴|回了一句|反驳|辩解|否认|咬定|放话"
    r"|喊|嚷|骂|抱怨|嘀咕|提醒|强调|补了一句|开口|认罪|招供|供认"
)
ATTR_RE = re.compile(r"说法|在[^，。！？]{1,8}?(?:看来|眼里|嘴里)")
KEEP_RE = re.compile(r"[一-鿿A-Za-z0-9]")


def plain_chars(text: str) -> str:
    return "".join(KEEP_RE.findall(re.sub(r"〔[^〕]*〕", "", text)))


def measure(text: str, window: int, dense: int) -> dict:
    p = plain_chars(text)
    if not p:
        return {"chars": 0, "hits": 0, "per_k": 0.0, "ask_per_k": 0.0, "bare_share": 0.0, "attr_per_k": 0.0, "dense_share": 0.0}
    hits = [m.group() for m in SPEECH_RE.finditer(p)]
    blocks = [0] * max(1, len(p) // window)
    for m in SPEECH_RE.finditer(p):
        idx = m.start() // window
        if idx < len(blocks):
            blocks[idx] += 1
    return {
        "chars": len(p),
        "hits": len(hits),
        "per_k": len(hits) * 1000 / len(p),
        "ask_per_k": hits.count("问") * 1000 / len(p),
        "bare_share": sum(h in ("说", "问") for h in hits) / len(hits) if hits else 0.0,
        "attr_per_k": len(ATTR_RE.findall(text)) * 1000 / len(p),
        "dense_share": sum(b >= dense for b in blocks) / len(blocks),
    }


def find_clusters(lines: list[tuple[str, str]], window: int, dense: int) -> list[tuple[int, int, int]]:
    text = ""
    owner: list[int] = []
    for i, (_, t) in enumerate(lines):
        p = plain_chars(t)
        text += p
        owner.extend([i] * len(p))
    pos = [m.start() for m in SPEECH_RE.finditer(text)]
    marked: set[int] = set()
    for a in range(len(pos) - dense + 1):
        if pos[a + dense - 1] - pos[a] < window:
            marked.update(range(a, a + dense))
    groups: list[list[int]] = []
    for a in sorted(marked):
        if groups and pos[a] - pos[groups[-1][-1]] < window:
            groups[-1].append(a)
        else:
            groups.append([a])
    return [(owner[pos[g[0]]], owner[pos[g[-1]]], len(g)) for g in groups]


def mark_line(text: str) -> str:
    return SPEECH_RE.sub(lambda m: f"[{m.group()}]", text)


def main() -> int:
    parser = argparse.ArgumentParser(description="检查解说稿转述词密度与扎堆位置")
    parser.add_argument("script", type=Path, help="draft.md 或 reviewed.md 路径")
    parser.add_argument("--window", type=int, default=100, help="滑窗字数（默认 100）")
    parser.add_argument("--dense", type=int, default=3, help="窗内命中几个转述词算扎堆（默认 3）")
    args = parser.parse_args()

    beats = parse_script(args.script.resolve())
    lines: list[tuple[str, str]] = []
    n = 0
    for b in beats:
        for it in b["items"]:
            if it["kind"] == "narr":
                n += 1
                lines.append((f"{b['id']} n{n:03d}", it["text"]))

    m = measure("\n".join(t for _, t in lines), args.window, args.dense)
    print(
        f"解说 {m['chars']} 字，转述词 {m['hits']} 个，每千字 {m['per_k']:.1f}；"
        f"「问」每千字 {m['ask_per_k']:.1f}；裸用「说」「问」占 {m['bare_share']:.0%}；"
        f"「说法/在某人看来」每千字 {m['attr_per_k']:.1f}"
    )
    print(f"每 {args.window} 字含 {args.dense} 个以上转述词的片段占比: {m['dense_share']:.0%}（仅作定位诊断，不设通过门槛）")

    found = find_clusters(lines, args.window, args.dense)
    print(f"\n扎堆位置 {len(found)} 处:" if found else "\n未发现转述词扎堆位置。")
    for a, z, k in found:
        print(f"\n[{lines[a][0]} – {lines[z][0]}] 共 {k} 个:")
        for tag, txt in lines[a : z + 1]:
            print(f"  {tag}  {mark_line(txt)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
