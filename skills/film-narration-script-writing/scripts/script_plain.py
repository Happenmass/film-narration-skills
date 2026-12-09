#!/usr/bin/env python3
"""导出无标记纯文本用于盲审，并检查时长预算、TTS 多音字与跳戏元语言（零第三方依赖）。

用法:
  python3 script_plain.py <draft.md|work_ep_dir> [<out.txt>] [--cps 6.05]
"""

import argparse
import json
import re
import sys
from pathlib import Path

CUT_RE = re.compile(r"〔([\d.]+)〕")
PUNCT_IN = "，、；：？！。"
CHAR_KEEP_RE = re.compile(r"[一-鿿A-Za-z0-9]")

DI_WORDS = (
    "地上", "地下", "地面", "地板", "地方", "地点", "地址", "地图", "地区", "地球",
    "地毯", "地铁", "地位", "地狱", "地步", "地产", "地盘", "地震", "墓地", "土地",
    "当地", "各地", "场地", "工地", "空地", "草地", "陆地", "基地", "外地", "本地",
    "天地", "遍地", "落地", "水泥地", "荒地", "地窖", "地基", "背地里", "顶着地",
)

META_DRAMA_RE = re.compile(r"剧里|剧中|这部剧|这一集|原剧|原片|编剧|镜头里|画面里|没有交代")
LIAO_RE = re.compile(r"不了(?!起)|得了(?=什么|吗|的)|了解|了结|了不起|一目了然")


def strip_cuts(text: str) -> tuple[str, dict[int, float]]:
    cuts: dict[int, float] = {}
    out: list[str] = []
    pos = 0
    for m in CUT_RE.finditer(text):
        out.append(text[pos : m.start()])
        pre = "".join(out).rstrip()
        if not pre or pre[-1] not in PUNCT_IN:
            raise ValueError(f"〔秒〕记号必须紧跟在句内标点后面: {text}")
        cuts[sum(ch in PUNCT_IN for ch in pre) - 1] = float(m.group(1))
        pos = m.end()
    out.append(text[pos:])
    return "".join(out), cuts


def parse_script(path: Path) -> list[dict]:
    if not path.is_file():
        raise SystemExit(f"找不到文稿文件: {path}")
    beats: list[dict] = []
    cur: dict | None = None
    for raw_ln in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^##\s+(\S+)\s*(?:\|.*)?$", raw_ln)
        if m:
            cur = {"id": m.group(1), "items": []}
            beats.append(cur)
            continue
        if raw_ln.startswith("- ") and cur is not None:
            s = raw_ln[2:].strip()
            m_orig = re.match(r"^\[原声\s+([\d.]+)-([\d.]+)\]\s*(.*)$", s)
            if m_orig:
                t0, t1 = float(m_orig.group(1)), float(m_orig.group(2))
                if t1 <= t0:
                    raise ValueError(f"原声结束时间必须大于开始时间: {raw_ln}")
                cur["items"].append({"kind": "orig", "src": [t0, t1], "text": m_orig.group(3)})
                continue
            sub, k, style, say, pause = None, None, None, None, None
            while True:
                m_tag = re.search(r"\s*\{(sub|k|v|say|pause):\s*([^}]*)\}\s*$", s)
                if not m_tag:
                    break
                tag, val = m_tag.group(1), m_tag.group(2).strip()
                if tag == "k":
                    k = int(val)
                elif tag == "v":
                    style = val
                elif tag == "pause":
                    pause = float(val)
                elif tag == "say":
                    say = val
                else:
                    sub = [x.strip() for x in val.split("|") if x.strip()]
                s = s[: m_tag.start()]
            clean_text, cuts = strip_cuts(s.strip())
            cur["items"].append(
                {
                    "kind": "narr",
                    "text": clean_text,
                    "sub": sub,
                    "k": k,
                    "style": style,
                    "say": strip_cuts(say)[0] if say else say,
                    "pause": pause,
                    "cuts": cuts,
                }
            )
    return beats


def main() -> int:
    parser = argparse.ArgumentParser(description="导出无标记纯文本并检查 TTS 与跳戏词")
    parser.add_argument("target", type=Path, help="draft.md 路径或单集目录 work/<ep>")
    parser.add_argument("out", nargs="?", type=Path, default=None, help="可选输出纯文本路径")
    parser.add_argument("--cps", type=float, default=6.05, help="有效语速（字/秒），默认 6.05")
    args = parser.parse_args()

    arg = args.target.resolve()
    script_path = arg if arg.suffix == ".md" else arg / "script.md"
    work_dir = arg.parent.parent if arg.parent.name == "script" else (arg.parent if arg.suffix == ".md" else arg)
    out_path = (
        args.out.resolve()
        if args.out
        else (script_path.with_suffix(".plain.txt") if arg.suffix == ".md" else work_dir / "wk" / "script_plain.txt")
    )

    beats = parse_script(script_path)
    lines = [
        ("【剧中人物原声台词】" + it["text"]) if it["kind"] == "orig" else it["text"]
        for b in beats
        for it in b["items"]
    ]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    narr = [it for b in beats for it in b["items"] if it["kind"] == "narr"]
    orig = [it for b in beats for it in b["items"] if it["kind"] == "orig"]
    chars = sum(len(CHAR_KEEP_RE.findall(it["text"])) for it in narr)
    orig_sec = sum(it["src"][1] - it["src"][0] for it in orig)
    manual_pause_sec = sum((it["pause"] or 0.0) + sum(it["cuts"].values()) for it in narr)
    narr_sec = chars / args.cps if args.cps > 0 else 0.0
    total_sec = narr_sec + orig_sec + manual_pause_sec

    print(f"{len(lines)} 行（解说 {len(narr)} 句 {chars} 字，原声 {len(orig)} 段 {orig_sec:.1f}s）→ {out_path}")
    print(f"预计时长（语速 {args.cps:.2f} 字/s）: 旁白 {narr_sec:.1f}s + 原声 {orig_sec:.1f}s + 手动停顿 {manual_pause_sec:.1f}s = {total_sec:.1f}s ({int(total_sec // 60)}:{int(total_sec % 60):02d})")

    rc_path = work_dir / "roughcut.json"
    if rc_path.is_file():
        by_beat: dict[str, list] = {}
        for clip in json.loads(rc_path.read_text(encoding="utf-8")).get("clips", []):
            by_beat.setdefault(clip["b"], []).append(clip)
        bad = [
            b["id"]
            for b in beats
            if sum(it["k"] or 0 for it in b["items"] if it["kind"] == "narr")
            != sum(1 for c in by_beat.get(b["id"], []) if c.get("kind") != "orig")
            or sum(1 for it in b["items"] if it["kind"] == "orig")
            != sum(1 for c in by_beat.get(b["id"], []) if c.get("kind") == "orig")
        ]
        print("k / 原声段与 roughcut.json 不一致的拍:", bad or "无")

    liao_hits = [(i + 1, it["text"]) for i, it in enumerate(narr) if LIAO_RE.search(it["text"])]
    if liao_hits:
        print("\n含 liǎo 读音风险的句子（建议换说法绕开）:")
        for n, txt in liao_hits:
            print(f"  n{n:03d} {txt}")

    di_hits = []
    for i, it in enumerate(narr):
        txt = it["text"]
        for m in re.finditer("地", txt):
            matched = any(
                txt.find(w, max(0, m.start() - len(w) + 1)) in range(m.start() - len(w) + 1, m.start() + 1)
                for w in DI_WORDS
            )
            if not matched:
                di_hits.append((i + 1, txt[max(0, m.start() - 6) : m.start() + 3], txt))
                break
    if di_hits:
        print("\n含非常用词表「地」（结构助词请改写）:")
        for n, ctx, txt in di_hits:
            print(f"  n{n:03d} …{ctx}… | {txt}")

    meta_hits = [(i + 1, META_DRAMA_RE.findall(it["text"]), it["text"]) for i, it in enumerate(narr) if META_DRAMA_RE.search(it["text"])]
    if meta_hits:
        print("\n[警告] 命中跳戏元语言（「当真事讲」要求 0 句）:")
        for n, words, txt in meta_hits:
            print(f"  n{n:03d} {words} | {txt}")
    else:
        print("跳戏元语言检查: 0 句命中（通过）")

    return 0


if __name__ == "__main__":
    sys.exit(main())
