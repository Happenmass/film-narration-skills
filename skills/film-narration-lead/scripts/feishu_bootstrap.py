#!/usr/bin/env python3
"""飞书制作台多维表格、知识库/云文件夹与云文档初始化工具（零第三方依赖，封装 lark-cli）。

用法:
  python3 feishu_bootstrap.py init-bitable --project <dir> --name "<频道名>制作台" [--chat-id <oc_xxx>] [--with-review-tables] [--dry-run]
  python3 feishu_bootstrap.py init-docs    --project <dir> [--wiki-space <space_id> | --root-folder-name "<频道名>文档库"] [--dry-run]
  python3 feishu_bootstrap.py publish-doc  --project <dir> --file <md_path> --category <剧集|复盘|规则变更|专题> --title <标题> [--episode "<剧名 SxxEyy>"] [--dry-run]
  python3 feishu_bootstrap.py status       --project <dir>
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

T, N, SEL, DATE, URL, CHECK, MTIME = 1, 2, 3, 5, 15, 7, 1002
PCT, INT, DEC = "0.00%", "0", "0.0"

EPISODE_STATUSES = [
    "备选",
    "写稿中",
    "待审核",
    "审核中",
    "待制作",
    "制作中",
    "待发布确认",
    "已定时",
    "已发布",
    "不做",
]

EPISODE_FIELDS = [
    ("集", T, None),
    ("状态", SEL, None),
    ("推荐顺位", N, INT),
    ("剧名", T, None),
    ("季", N, INT),
    ("集号", N, INT),
    ("英文标题", T, None),
    ("案名", T, None),
    ("选题日期", DATE, None),
    ("选题理由", T, None),
    ("选题说明", URL, None),
    ("高赞视频", T, None),
    ("工作目录", T, None),
    ("初稿", T, None),
    ("审核报告", URL, None),
    ("定稿", T, None),
    ("定稿文档", URL, None),
    ("片源", T, None),
    ("成片", T, None),
    ("制作报告", URL, None),
    ("平台作品ID", T, None),
    ("发布时间", DATE, None),
    ("平台状态", T, None),
    ("更新时间", MTIME, None),
    ("发布标题", T, None),
]

REVIEW_TABLES = {
    "账号每日": [
        ("日期", T, None), ("日期标签", T, None), ("播放", N, INT), ("净增粉丝", N, INT), ("粉丝总数", N, INT),
        ("取关", N, INT), ("主页访问", N, INT), ("点赞", N, INT), ("评论", N, INT), ("分享", N, INT),
        ("发布作品", N, INT), ("前7日均播放", N, INT), ("播放较前7日均", N, PCT), ("前7日均净增粉丝", N, DEC),
        ("净增粉丝较前7日均", N, DEC), ("万次播放净增粉", N, DEC), ("最新一天", CHECK, None), ("近7天", CHECK, None), ("近30天", CHECK, None),
    ],
    "作品": [
        ("作品标签", T, None), ("作品", T, None), ("剧名", T, None), ("集", T, None), ("配音", T, None),
        ("作品ID", T, None), ("发布时间", DATE, None), ("发布天数", N, DEC), ("时长分钟", N, DEC), ("状态", T, None),
        ("播放", N, INT), ("自然播放", N, INT), ("点赞", N, INT), ("评论", N, INT), ("分享", N, INT), ("收藏", N, INT),
        ("涨粉", N, INT), ("互动率", N, PCT), ("涨粉率", N, PCT), ("万次播放涨粉", N, DEC),
        ("2秒跳出率", N, PCT), ("开头留存", N, PCT), ("第一分钟流失", N, PCT), ("完播率", N, PCT), ("平均播放秒数", N, DEC),
        ("12小时播放", N, INT), ("24小时播放", N, INT), ("72小时播放", N, INT), ("7天播放", N, INT),
        ("近3条", CHECK, None), ("近8条", CHECK, None), ("更新时间", DATE, None),
    ],
    "作品每日": [
        ("日期", T, None), ("作品标签", T, None), ("作品", T, None), ("作品ID", T, None),
        ("发布后天数", N, INT), ("发布后", T, None), ("播放", N, INT), ("近3条", CHECK, None),
    ],
    "留存曲线": [
        ("作品标签", T, None), ("作品", T, None), ("作品ID", T, None), ("秒", N, INT), ("对齐秒", N, INT),
        ("本条留存", N, PCT), ("同类作者", N, PCT), ("本段走掉", N, PCT), ("同类本段走掉", N, PCT),
        ("最新一条", CHECK, None), ("近3条", CHECK, None),
    ],
    "流量来源": [
        ("来源", T, None), ("作品标签", T, None), ("作品ID", T, None), ("占比", N, PCT),
        ("播放", N, INT), ("长尾来源", CHECK, None), ("近8条", CHECK, None),
    ],
    "复盘": [
        ("日期", T, None), ("一句话", T, None), ("数据变化", T, None), ("发现", T, None),
        ("预警", T, None), ("昨天动作的结果", T, None), ("今天可以做", T, None), ("复盘文档", URL, None),
    ],
    "第二平台账号每日": [
        ("日期", T, None), ("日期标签", T, None), ("播放", N, INT), ("推荐播放", N, INT), ("点赞", N, INT),
        ("评论", N, INT), ("转发", N, INT), ("收藏", N, INT), ("新增关注", N, INT), ("净增关注", N, INT),
        ("关注总数", N, INT), ("发表作品", N, INT), ("最新一天", CHECK, None), ("近7天", CHECK, None), ("近30天", CHECK, None),
    ],
    "第二平台作品": [
        ("作品标签", T, None), ("作品", T, None), ("剧名", T, None), ("集", T, None), ("配音", T, None),
        ("作品ID", T, None), ("主平台作品ID", T, None), ("短标题", T, None), ("发表时间", DATE, None),
        ("是否补发", CHECK, None), ("发表天数", N, DEC), ("状态", T, None), ("播放", N, INT),
        ("完播率", N, PCT), ("平均播放秒数", N, DEC), ("24小时播放", N, INT), ("72小时播放", N, INT), ("7天播放", N, INT),
        ("更新时间", DATE, None),
    ],
}

DOC_CATEGORIES = ("剧集", "复盘", "规则变更", "专题")


def make_field(name: str, typ: int, fmt: str | None) -> dict:
    f: dict = {"field_name": name, "type": typ}
    if typ == SEL:
        f["property"] = {"options": [{"name": s} for s in EPISODE_STATUSES]}
    elif fmt:
        f["property"] = {"formatter": fmt}
    elif typ in (DATE, MTIME):
        f["property"] = {"date_formatter": "yyyy/MM/dd HH:mm"}
    return f


def load_integrations(project_dir: Path) -> tuple[Path, dict]:
    p = project_dir / ".agents" / "integrations.json"
    if not p.is_file():
        raise SystemExit(f"找不到 .agents/integrations.json: {p}")
    return p, json.loads(p.read_text(encoding="utf-8"))


def save_integrations(p: Path, data: dict) -> None:
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def run_lark(profile: str, *args: str, identity: str = "bot", cwd: Path | None = None) -> dict:
    cli_bin = shutil.which("lark-cli")
    if not cli_bin:
        raise SystemExit("本机未找到 lark-cli，请先安装并登录飞书 CLI（或加 --dry-run 预览参数）")
    cmd = [cli_bin, *args, "--profile", profile, "--as", identity]
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd, check=False)
    if not r.stdout.strip():
        raise SystemExit(f"lark-cli 无输出 (rc={r.returncode}): {r.stderr[-800:]}")
    out = json.loads(r.stdout)
    if not out.get("ok"):
        raise SystemExit(f"lark-cli 调用失败: {json.dumps(out.get('error'), ensure_ascii=False)}")
    return out.get("data") or {}


def lark_api(profile: str, method: str, path: str, params: dict | None = None, data: dict | None = None) -> dict:
    args = ["api", method, path]
    if params:
        args += ["--params", json.dumps(params, ensure_ascii=False)]
    if data is not None:
        args += ["--data", json.dumps(data, ensure_ascii=False)]
    return run_lark(profile, *args)


def cmd_init_bitable(args: argparse.Namespace) -> dict:
    project_dir = args.project.resolve()
    integ_path, integ = load_integrations(project_dir)
    feishu = integ.setdefault("feishu", {})
    profile = args.profile or feishu.get("cli_profile") or "lead"
    chat_id = args.chat_id or feishu.get("chat_id") or ""

    main_table_payload = {
        "table": {
            "name": "剧集",
            "default_view_name": "全部",
            "fields": [make_field(n, t, fmt) for n, t, fmt in EPISODE_FIELDS],
        }
    }
    review_payloads = {
        tname: {
            "table": {
                "name": tname,
                "default_view_name": "全部",
                "fields": [make_field(n, t, fmt) for n, t, fmt in cols],
            }
        }
        for tname, cols in REVIEW_TABLES.items()
    } if args.with_review_tables else {}

    pin_to_chat = bool(chat_id and not args.no_pin)
    if args.dry_run:
        preview = {
            "dry_run": True,
            "profile": profile,
            "bitable_name": args.name,
            "chat_id": chat_id,
            "pin_to_chat": pin_to_chat,
            "pin_actions": (
                [
                    "POST /open-apis/im/v1/messages",
                    "POST /open-apis/im/v1/pins",
                    f"POST /open-apis/im/v1/chats/{chat_id}/chat_tabs",
                ]
                if pin_to_chat
                else []
            ),
            "main_table_field_count": len(EPISODE_FIELDS),
            "review_tables": list(review_payloads.keys()),
            "main_table_payload": main_table_payload,
        }
        print(json.dumps(preview, ensure_ascii=False, indent=2))
        return preview

    app = lark_api(profile, "POST", "/open-apis/bitable/v1/apps", data={"name": args.name, "time_zone": "Asia/Shanghai"})["app"]
    app_token = app["app_token"]
    table_id = lark_api(profile, "POST", f"/open-apis/bitable/v1/apps/{app_token}/tables", data=main_table_payload)["table_id"]
    if app.get("default_table_id"):
        lark_api(profile, "DELETE", f"/open-apis/bitable/v1/apps/{app_token}/tables/{app['default_table_id']}")
    if chat_id:
        lark_api(
            profile,
            "POST",
            f"/open-apis/drive/v1/permissions/{app_token}/members",
            params={"type": "bitable", "need_notification": "false"},
            data={"member_type": "openchat", "member_id": chat_id, "perm": "full_access"},
        )

    created_review_tables = {}
    for tname, payload in review_payloads.items():
        created_review_tables[tname] = lark_api(profile, "POST", f"/open-apis/bitable/v1/apps/{app_token}/tables", data=payload)["table_id"]

    url = f"{app['url']}?table={table_id}"
    warnings: list[str] = []
    pinned_message_id = ""
    chat_tab_id = ""
    if pin_to_chat:
        msg_data = lark_api(
            profile,
            "POST",
            "/open-apis/im/v1/messages",
            params={"receive_id_type": "chat_id"},
            data={
                "receive_id": chat_id,
                "msg_type": "text",
                "content": json.dumps({"text": f"📌 {args.name} 已初始化：{url}"}, ensure_ascii=False),
            },
        )
        pinned_message_id = msg_data.get("message_id", "")
        if pinned_message_id:
            lark_api(
                profile,
                "POST",
                "/open-apis/im/v1/pins",
                data={"message_id": pinned_message_id},
            )
        try:
            tab_data = lark_api(
                profile,
                "POST",
                f"/open-apis/im/v1/chats/{chat_id}/chat_tabs",
                data={
                    "chat_tabs": [
                        {
                            "tab_name": args.name[:10],
                            "tab_type": "doc",
                            "tab_content": {"doc": url},
                        }
                    ]
                },
            )
            tabs = tab_data.get("chat_tabs") or []
            if tabs and isinstance(tabs[0], dict):
                chat_tab_id = tabs[0].get("tab_id", "")
        except SystemExit as exc:
            warnings.append(f"群顶部标签页置顶跳过（保留 Pin 消息）：{exc}")

    feishu["enabled"] = True
    feishu["cli_profile"] = profile
    if chat_id:
        feishu["chat_id"] = chat_id
    feishu["app_token"] = app_token
    feishu["table_id"] = table_id
    feishu["url"] = url
    if pinned_message_id:
        feishu["pinned_message_id"] = pinned_message_id
    if chat_tab_id:
        feishu["chat_tab_id"] = chat_tab_id
    if created_review_tables:
        feishu["review_tables"] = created_review_tables
    save_integrations(integ_path, integ)

    out = {
        "ok": True,
        "app_token": app_token,
        "table_id": table_id,
        "url": url,
        "pinned_message_id": pinned_message_id or None,
        "chat_tab_id": chat_tab_id or None,
        "review_tables": created_review_tables,
        "warnings": warnings,
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return out


def cmd_init_docs(args: argparse.Namespace) -> dict:
    project_dir = args.project.resolve()
    integ_path, integ = load_integrations(project_dir)
    feishu = integ.setdefault("feishu", {})
    profile = args.profile or feishu.get("cli_profile") or "lead"
    chat_id = args.chat_id or feishu.get("chat_id") or ""
    space_id = args.wiki_space or feishu.get("wiki", {}).get("space_id") or ""

    if not space_id and not args.root_folder_name:
        raise SystemExit("请指定 --wiki-space <space_id>（知识库模式）或 --root-folder-name <文件夹名>（云空间文件夹模式）")

    if args.dry_run:
        preview = {
            "dry_run": True,
            "mode": "wiki" if space_id else "drive_folder",
            "profile": profile,
            "space_id": space_id or None,
            "root_folder_name": args.root_folder_name or None,
            "categories": list(DOC_CATEGORIES),
            "chat_id": chat_id,
        }
        print(json.dumps(preview, ensure_ascii=False, indent=2))
        return preview

    if space_id:
        existing = run_lark(profile, "wiki", "+node-list", "--space-id", space_id, "--page-all", identity="user")
        title_to_token = {n["title"]: n["node_token"] for n in existing.get("nodes", [])}
        nodes = {}
        for cat in DOC_CATEGORIES:
            nodes[cat] = title_to_token.get(cat) or run_lark(
                profile, "wiki", "+node-create", "--space-id", space_id, "--title", cat, identity="user"
            )["node_token"]
        feishu["wiki"] = {"space_id": space_id, "nodes": nodes}
        save_integrations(integ_path, integ)
        out = {"ok": True, "mode": "wiki", "space_id": space_id, "nodes": nodes}
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return out

    root_tok = run_lark(profile, "drive", "+create-folder", "--name", args.root_folder_name, "--folder-token", "")["folder_token"]
    if chat_id:
        lark_api(
            profile,
            "POST",
            f"/open-apis/drive/v1/permissions/{root_tok}/members",
            params={"type": "folder", "need_notification": "false"},
            data={"member_type": "openchat", "member_id": chat_id, "perm": "edit"},
        )
    folders = {"root": root_tok}
    for cat in DOC_CATEGORIES:
        folders[cat] = run_lark(profile, "drive", "+create-folder", "--name", cat, "--folder-token", root_tok)["folder_token"]
    feishu["folders"] = folders
    save_integrations(integ_path, integ)
    out = {"ok": True, "mode": "drive_folder", "folders": folders}
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return out


def cmd_publish_doc(args: argparse.Namespace) -> dict:
    project_dir = args.project.resolve()
    _, integ = load_integrations(project_dir)
    feishu = integ.get("feishu", {})
    profile = args.profile or feishu.get("cli_profile") or "lead"
    md_path = args.file.resolve()
    if not md_path.is_file():
        raise SystemExit(f"待发布 Markdown 不存在: {md_path}")

    category = args.category
    if category == "剧集":
        if not args.episode:
            raise SystemExit("发布「剧集」文档时必须传 --episode（如 \"剧名 S01E01\"）")
        full_title = f"{args.episode} {args.title}"
    else:
        full_title = f"{category} {datetime.now():%m-%d} {args.title}"

    wiki = feishu.get("wiki", {})
    folders = feishu.get("folders", {})
    space_id = wiki.get("space_id") or ""
    parent_token = (wiki.get("nodes", {}).get(category) if space_id else folders.get(category)) or ""

    if args.dry_run:
        preview = {
            "dry_run": True,
            "profile": profile,
            "mode": "wiki" if space_id else "drive_folder",
            "category": category,
            "episode": args.episode or None,
            "full_title": full_title,
            "parent_token": parent_token or "<uninitialized>",
            "source_file": str(md_path),
        }
        print(json.dumps(preview, ensure_ascii=False, indent=2))
        return preview

    if not parent_token:
        raise SystemExit(f"integrations.json 中缺少 {category} 的目标节点/文件夹 token，请先运行 init-docs")

    if space_id and category == "剧集":
        children = run_lark(profile, "wiki", "+node-list", "--space-id", space_id, "--parent-node-token", parent_token, "--page-all")
        ep_map = {n["title"]: n["node_token"] for n in children.get("nodes", [])}
        ep_key = next((k for k in ep_map if k == args.episode or k.startswith(args.episode + " ")), None)
        parent_token = ep_map[ep_key] if ep_key else run_lark(
            profile, "wiki", "+node-create", "--space-id", space_id, "--parent-node-token", parent_token, "--title", args.episode
        )["node_token"]

    doc = run_lark(
        profile,
        "docs",
        "+create",
        "--doc-format",
        "markdown",
        "--title",
        full_title,
        "--content",
        f"@{md_path.name}",
        "--parent-token",
        parent_token,
        cwd=md_path.parent,
    )
    url = doc["document"]["url"]
    out = {"ok": True, "title": full_title, "url": url}
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return out


def cmd_status(args: argparse.Namespace) -> dict:
    _, integ = load_integrations(args.project.resolve())
    feishu = integ.get("feishu", {})
    out = {
        "enabled": bool(feishu.get("enabled")),
        "cli_profile": feishu.get("cli_profile", ""),
        "app_token": feishu.get("app_token", ""),
        "table_id": feishu.get("table_id", ""),
        "url": feishu.get("url", ""),
        "review_table_count": len(feishu.get("review_tables") or {}),
        "wiki_space": feishu.get("wiki", {}).get("space_id", ""),
        "folders_root": feishu.get("folders", {}).get("root", ""),
        "lark_cli_installed": shutil.which("lark-cli") is not None,
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description="飞书制作台与知识库初始化工具")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_bitable = sub.add_parser("init-bitable", help="创建多维表格「制作台」")
    p_bitable.add_argument("--project", type=Path, required=True)
    p_bitable.add_argument("--name", default="影视解说制作台")
    p_bitable.add_argument("--chat-id", default="")
    p_bitable.add_argument("--profile", default="")
    p_bitable.add_argument("--with-review-tables", action="store_true")
    p_bitable.add_argument("--no-pin", action="store_true", help="创建后不在协作群置顶多维表格")
    p_bitable.add_argument("--dry-run", action="store_true")

    p_docs = sub.add_parser("init-docs", help="初始化知识库或共享文件夹分类")
    p_docs.add_argument("--project", type=Path, required=True)
    p_docs.add_argument("--wiki-space", default="")
    p_docs.add_argument("--root-folder-name", default="")
    p_docs.add_argument("--chat-id", default="")
    p_docs.add_argument("--profile", default="")
    p_docs.add_argument("--dry-run", action="store_true")

    p_pub = sub.add_parser("publish-doc", help="将本地 Markdown 发布为飞书云文档")
    p_pub.add_argument("--project", type=Path, required=True)
    p_pub.add_argument("--file", type=Path, required=True)
    p_pub.add_argument("--category", choices=DOC_CATEGORIES, required=True)
    p_pub.add_argument("--title", required=True)
    p_pub.add_argument("--episode", default="")
    p_pub.add_argument("--profile", default="")
    p_pub.add_argument("--dry-run", action="store_true")

    p_st = sub.add_parser("status", help="查看当前飞书集成状态")
    p_st.add_argument("--project", type=Path, required=True)

    args = parser.parse_args()
    if args.cmd == "init-bitable":
        cmd_init_bitable(args)
    elif args.cmd == "init-docs":
        cmd_init_docs(args)
    elif args.cmd == "publish-doc":
        cmd_publish_doc(args)
    else:
        cmd_status(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
