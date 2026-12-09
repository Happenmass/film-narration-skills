#!/usr/bin/env python3
"""影视解说工作区初始化与审计工具（零第三方依赖）。

用法:
  python3 workspace_bootstrap.py init <project_dir>
  python3 workspace_bootstrap.py audit <project_dir> [--strict]
"""

import argparse
import json
import os
import re
import shutil
import sys
from pathlib import Path

REQUIRED_DIRS = [
    "source",
    "source/subs",
    "reference",
    "out",
    "work",
    "work/_daily",
    "work/_research",
    "work/_voice",
]

ALLOWED_WORK_TOP = {"_daily", "_research", "_voice", "tracker.json"}
SYMLINK_AGENT_ROOTS = [".claude/skills", ".cursor/skills", ".windsurf/skills", ".cline/skills", ".github/skills"]

DEFAULT_PATHS_TOML = """# 外部工具与模型路径配置（仅填写本机或团队环境的实际路径）

ffmpeg = "ffmpeg"
ffprobe = "ffprobe"
lark_cli = "lark-cli"
tts_cmd = ""
asr_cmd = ""
sam_python = ""
voice_ref_wav = ""
font_dir = ""
"""


def cmd_init(project_dir: Path) -> dict:
    created = []
    for rel in REQUIRED_DIRS:
        p = project_dir / rel
        if not p.exists():
            p.mkdir(parents=True, exist_ok=True)
            created.append(rel)

    tracker = project_dir / "work" / "tracker.json"
    if not tracker.exists():
        tracker.write_text(json.dumps({"episodes": []}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        created.append("work/tracker.json")

    paths_toml = project_dir / "paths.toml"
    if not paths_toml.exists():
        paths_toml.write_text(DEFAULT_PATHS_TOML, encoding="utf-8")
        created.append("paths.toml")

    result = {"ok": True, "project": str(project_dir), "created": created}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return result


def cmd_audit(project_dir: Path, strict: bool) -> int:
    issues: list[str] = []
    warnings: list[str] = []

    for rel in REQUIRED_DIRS:
        if not (project_dir / rel).is_dir():
            warnings.append(f"缺少目录: {rel}（可运行 workspace_bootstrap.py init 补齐）")

    work_dir = project_dir / "work"
    if work_dir.is_dir():
        for item in sorted(work_dir.iterdir()):
            if item.name.startswith("."):
                continue
            if item.name in ALLOWED_WORK_TOP:
                continue
            if item.is_dir() and re.fullmatch(r"[a-z0-9]+_s\d{2}e\d{2}", item.name):
                continue
            warnings.append(f"work/ 顶层存在非标准条目: {item.name}（规范仅允许 <缩写>_sXXeYY、_daily、_research、_voice、tracker.json）")

    profile = project_dir / ".agents" / "narration-profile.md"
    if profile.is_file():
        placeholders = sorted(set(re.findall(r"\{\{[a-zA-Z0-9_]+\}\}", profile.read_text(encoding="utf-8"))))
        if placeholders:
            warnings.append(f".agents/narration-profile.md 存在未填占位符: {', '.join(placeholders)}")
    else:
        warnings.append("缺少 .agents/narration-profile.md")

    for rel in SYMLINK_AGENT_ROOTS:
        root = project_dir / rel
        if not root.exists():
            continue
        for entry in sorted(root.iterdir()):
            if entry.is_symlink() and not entry.exists():
                issues.append(f"失效软链: {entry.relative_to(project_dir)} -> {os.readlink(entry)}")

    claude_md = project_dir / "CLAUDE.md"
    if claude_md.is_symlink() and not claude_md.exists():
        issues.append(f"失效软链: CLAUDE.md -> {os.readlink(claude_md)}")

    integ_path = project_dir / ".agents" / "integrations.json"
    feishu_enabled = False
    if integ_path.is_file():
        integ = json.loads(integ_path.read_text(encoding="utf-8"))
        feishu_enabled = bool(integ.get("feishu", {}).get("enabled"))

    binaries = {
        "python3": shutil.which("python3") is not None,
        "ffmpeg": shutil.which("ffmpeg") is not None,
        "ffprobe": shutil.which("ffprobe") is not None,
    }
    if feishu_enabled:
        binaries["lark-cli"] = shutil.which("lark-cli") is not None
        if not binaries["lark-cli"]:
            warnings.append("feishu.enabled=true 但本机未找到 lark-cli（若改用飞书 MCP 可忽略）")

    report = {
        "project": str(project_dir),
        "issues": issues,
        "warnings": warnings,
        "binaries": binaries,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if issues:
        return 1
    if strict and any("占位符" in w or "缺少目录" in w for w in warnings):
        return 1
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="工作区初始化与结构审计")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="创建标准工作区目录与 tracker.json")
    p_init.add_argument("project_dir", type=Path, help="项目根目录")

    p_audit = sub.add_parser("audit", help="审计目录结构、占位符与工具软链")
    p_audit.add_argument("project_dir", type=Path, help="项目根目录")
    p_audit.add_argument("--strict", action="store_true", help="有未填占位符或缺少标准目录时返回非零退出码")

    args = parser.parse_args()
    project_dir = args.project_dir.resolve()
    if not project_dir.is_dir():
        raise SystemExit(f"目录不存在: {project_dir}")

    if args.cmd == "init":
        cmd_init(project_dir)
        return 0
    return cmd_audit(project_dir, args.strict)


if __name__ == "__main__":
    sys.exit(main())
