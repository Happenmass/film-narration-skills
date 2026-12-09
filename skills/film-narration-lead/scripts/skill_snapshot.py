#!/usr/bin/env python3
"""Skill 版本快照、完整性校验与差异比对工具（零第三方依赖）。

用法:
  python3 skill_snapshot.py take <project_dir> <skill_name> [--label <tag>] [--source <dir>] [--before <snap_dir>]
  python3 skill_snapshot.py verify <snapshot_dir>
  python3 skill_snapshot.py diff <snapshot_a> <snapshot_b_or_live_dir>
"""

import argparse
import difflib
import hashlib
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

IGNORE_NAMES = {".DS_Store", "__pycache__"}
IGNORE_SUFFIXES = {".pyc"}


def iter_files(root: Path) -> list[Path]:
    files = []
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        if any(part in IGNORE_NAMES for part in p.parts):
            continue
        if p.suffix in IGNORE_SUFFIXES:
            continue
        files.append(p)
    return files


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def resolve_pkg_root(path: Path) -> Path:
    pkg = path / "package"
    return pkg if pkg.is_dir() and (path / "manifest.json").is_file() else path


def cmd_take(args: argparse.Namespace) -> dict:
    project_dir = args.project_dir.resolve()
    if not project_dir.is_dir():
        raise SystemExit(f"项目目录不存在: {project_dir}")

    if args.source:
        src_dir = Path(args.source).resolve()
    else:
        src_dir = project_dir / ".agents" / "skills" / args.skill_name
        if not src_dir.is_dir():
            src_dir = project_dir / ".claude" / "skills" / args.skill_name
    if not src_dir.is_dir():
        raise SystemExit(f"找不到要快照的 Skill 目录: {src_dir}")

    files = iter_files(src_dir)
    if not files:
        raise SystemExit(f"Skill 目录为空: {src_dir}")

    file_records = {}
    tree_hasher = hashlib.sha256()
    for f in files:
        rel = f.relative_to(src_dir).as_posix()
        digest = sha256_file(f)
        size = f.stat().st_size
        file_records[rel] = {"sha256": digest, "bytes": size}
        tree_hasher.update(f"{rel}:{digest}\n".encode("utf-8"))

    tree_digest = tree_hasher.hexdigest()
    day = datetime.now().strftime("%Y%m%d")
    label_part = f"-{args.label}" if args.label else ""
    snap_dir = project_dir / "work" / "_daily" / day / "rules" / "snapshots" / f"{args.skill_name}{label_part}-{tree_digest[:8]}"
    pkg_dir = snap_dir / "package"

    if pkg_dir.exists():
        shutil.rmtree(pkg_dir)
    pkg_dir.mkdir(parents=True, exist_ok=True)

    for rel in file_records:
        dest = pkg_dir / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src_dir / rel, dest)

    manifest = {
        "skill": args.skill_name,
        "label": args.label or "",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "source_dir": str(src_dir),
        "before_snapshot": str(Path(args.before).resolve()) if args.before else None,
        "tree_sha256": tree_digest,
        "files": file_records,
    }
    (snap_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    out = {"ok": True, "snapshot_dir": str(snap_dir), "tree_sha256": tree_digest, "file_count": len(file_records)}
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return out


def cmd_verify(args: argparse.Namespace) -> int:
    snap_dir = args.snapshot_dir.resolve()
    manifest_path = snap_dir / "manifest.json"
    pkg_dir = snap_dir / "package"
    if not manifest_path.is_file() or not pkg_dir.is_dir():
        raise SystemExit(f"无效快照目录（缺少 manifest.json 或 package/）: {snap_dir}")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected = manifest["files"]
    actual_files = {f.relative_to(pkg_dir).as_posix(): f for f in iter_files(pkg_dir)}

    missing = sorted(set(expected) - set(actual_files))
    extra = sorted(set(actual_files) - set(expected))
    changed = []
    for rel, path in sorted(actual_files.items()):
        if rel in expected and sha256_file(path) != expected[rel]["sha256"]:
            changed.append(rel)

    ok = not missing and not extra and not changed
    print(json.dumps({"ok": ok, "missing": missing, "extra": extra, "changed": changed}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


def cmd_diff(args: argparse.Namespace) -> int:
    a_root = resolve_pkg_root(args.path_a.resolve())
    b_root = resolve_pkg_root(args.path_b.resolve())
    if not a_root.is_dir() or not b_root.is_dir():
        raise SystemExit("比对目录不存在")

    a_files = {f.relative_to(a_root).as_posix(): f for f in iter_files(a_root)}
    b_files = {f.relative_to(b_root).as_posix(): f for f in iter_files(b_root)}

    all_rels = sorted(set(a_files) | set(b_files))
    diff_count = 0
    for rel in all_rels:
        if rel not in a_files:
            print(f"[ADD] {rel}")
            diff_count += 1
        elif rel not in b_files:
            print(f"[DEL] {rel}")
            diff_count += 1
        else:
            if sha256_file(a_files[rel]) == sha256_file(b_files[rel]):
                continue
            diff_count += 1
            print(f"[MOD] {rel}")
            try:
                lines_a = a_files[rel].read_text(encoding="utf-8").splitlines(keepends=True)
                lines_b = b_files[rel].read_text(encoding="utf-8").splitlines(keepends=True)
                for line in difflib.unified_diff(lines_a, lines_b, fromfile=f"a/{rel}", tofile=f"b/{rel}"):
                    sys.stdout.write(line)
            except UnicodeDecodeError:
                print("  (二进制文件已变更)")

    if diff_count == 0:
        print("无差异。")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Skill 快照与差异比对")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_take = sub.add_parser("take", help="保存 Skill 快照")
    p_take.add_argument("project_dir", type=Path)
    p_take.add_argument("skill_name", type=str)
    p_take.add_argument("--label", default="", help="快照标签（如 before / after / candidate）")
    p_take.add_argument("--source", default="", help="可选：候选 Skill 目录路径")
    p_take.add_argument("--before", default="", help="可选：关联的修改前快照路径")

    p_verify = sub.add_parser("verify", help="校验快照 SHA-256 完整性")
    p_verify.add_argument("snapshot_dir", type=Path)

    p_diff = sub.add_parser("diff", help="比对两个快照或目录差异")
    p_diff.add_argument("path_a", type=Path)
    p_diff.add_argument("path_b", type=Path)

    args = parser.parse_args()
    if args.cmd == "take":
        cmd_take(args)
        return 0
    if args.cmd == "verify":
        return cmd_verify(args)
    return cmd_diff(args)


if __name__ == "__main__":
    sys.exit(main())
