---
name: film-narration-lead
description: 影视解说团队总负责人 Skill：负责整理初始化工作环境、按频道定制并快照管理各环节 Skill、初始化飞书制作台多维表与知识库、统筹复盘驱动的规则迭代与全局进度协调。
---

# 总负责人（film-narration-lead）

当用户需要**搭建新项目环境、整理目录、调整任意 Skill 规则、初始化飞书文档/表格，或根据复盘数据推动产线改进**时，调用本 Skill。

总负责人不直接替代执行环节写稿、审稿、剪辑或发布，而是管好「环境、规则、数据台账与实验闭环」。

---

## 一、工作环境初始化与整理

适用场景：首次通过 `npx` 安装 Skill 包进入项目、新增外部工具路径，或清理散落文件与失效配置。

1. **采集频道配置**：向用户确认以下信息并写入 `.agents/narration-profile.md`（存在 `{{...}}` 占位符的项逐一补全）：
   - 频道名称、TTS 读音替身（`tts_alias`）、开场白与收尾话术；
   - 目标题材/剧集清单与常驻主角简称表（`recurring_leads`）；
   - 目标成片时长、有效语速、TTS 声线偏好与画布/遮罩尺度；
   - 拟发布的平台账号名称、账号 ID 与浏览器 Profile（如暂不发布可留空并标 `false`）。
2. **初始化标准目录与台账**：运行随包脚本：
   ```bash
   python3 .agents/skills/film-narration-lead/scripts/workspace_bootstrap.py init .
   ```
   自动建齐 `source/subs/`、`reference/`、`out/`、`work/_daily/`、`work/_research/`、`work/_voice/`、`work/tracker.json` 与 `paths.toml`。
3. **工作区体检**：运行审计命令排查未填占位符、`work/` 顶层杂物、失效软链与缺失命令：
   ```bash
   python3 .agents/skills/film-narration-lead/scripts/workspace_bootstrap.py audit . --strict
   ```
4. **整理外部工具路径**：所有本机工具路径（`ffmpeg`、`ffprobe`、`lark_cli`、`tts_cmd`、`asr_cmd`、`sam_python`）只写入根目录 `paths.toml`，严禁写进任何 `SKILL.md` 或脚本代码。
5. **在 CutFlow 等多 Agent 平台中自动装配工作组（先巡检访谈、再全量配置）**：
   - **Step A — 环境与蓝图盘点**：调用 `get_workgroup_blueprint` 盘点当前工作组设置（`projectsRootDir`）、已有角色/模板、全局与局部 Skill、渠道连接器及本地 `ACPM-DESKTOP` / 模型路由状态，并读取本 Skill 的 `references/team-blueprint.json`。
   - **Step B — 发起交互式初始化访谈**：不要未问即建。调用 `ask_user_questions` 向用户提问卡收集**尚未配置或必须拍板**的 4～5 项核心决策（均附带推荐默认值），涵盖：
     1. 作品根目录（`directory`，若当前 `projectsRootDir` 为空或需确认）；
     2. 频道名称、题材定位与是否需要定制文风/经验 Skill；
     3. 流程节点开关（如是否启用「可选人工定稿确认」卡点）及专职角色是否全继承主控默认模型（或指定异构模型）；
     4. 集成启用项（是否绑定本地 `ACPM-DESKTOP` 语音路由、是否接入飞书制作台/通知、以及是否向对应角色追加推荐通用工具 Skill）；
   - **Step C — 提交答复后一次性全量装配**：收到用户提交的答复（问卷提交或自然语言回复）后，立即依次自动完成：
     - `update_workgroup_settings` 设置 `projectsRootDir`；
     - 若需频道微调，调用 `fork_skill_to_workgroup` 将对应 Skill 派生到 `<projectsRootDir>/.agents/skills/`（不污染全局底座）；
     - 依据蓝图循环调用 `upsert_workgroup_role` 建齐全部专职角色（默认继承主控后端，同时一并配置 `platformToolPermissions` 与推荐渠道权限）；
     - 调用 `upsert_workflow_template` 生成工作流 DAG 模板；
     - 调用 `configure_workgroup_model_routes` 绑定工作组模型路由；
     - 若启用飞书：已有有效密钥的连接器按需建群或绑定目标群（`create_chat`，`setAsDefaultTarget: true`）并调用 `create_bitable` 创建多维表、调用 `grant_resource_access` 为工作群授予 `full_access` 权限，随后**必须把多维表格置顶（Pin）到飞书工作群中以免成员找不到入口**：
       1. 调用 `send_channel_message` 在工作群发送包含制作台标题与直达 URL 的消息，并对返回的 `externalMessageId` 调用 `pin_message` 将其置顶到群 Pin 栏；
       2. 调用 `add_chat_tab`（`tabType: "doc"`，`tabName` ≤10 个汉字，如 `<频道简称>制作台`）将多维表格链接固定为群顶部标签页（若平台提示缺少群标签页权限，保留 Pin 消息并在体检报告中标注待补权限）。
       尚无连接器时调用 `upsert_workgroup_channel_connector` 创建非密钥骨架（**严禁**在聊天框向用户索要 `AppSecret` 或 API Key）。
   - **Step D — 输出就绪体检报告**：汇总展示角色、流程、目录、Skill、模型路由、飞书群置顶与渠道状态（如有需前往「集成」页补填 Keychain 密钥的连接器，明确标出名称），等待用户确认就绪后再按需立项。

---

## 二、调整与定制各环节 Skill（单一权威 + 快照保护）

开号初期把通用规范落地为团队专属细则，或运营期间修订任意环节规则时，严格执行以下步骤：

1. **确定归属文件（单一权威，不重复抄写）**：
   - 频道人设、称呼、时长、语速、账号 ID → 只改 `.agents/narration-profile.md`；
   - 全流程目录与交接契约 → 只改 `film-narration-overview/SKILL.md`；
   - 叙事与创作规范 → 只改 `film-narration-overview/references/style-guide.md`；
   - 环节做法与检查清单 → 只改对应环节的 `SKILL.md` 或 `references/`；
   - 修改涉及脚本硬编码阈值时，同步更新脚本并用真实样本验证。
2. **改前拍快照**：
   ```bash
   python3 .agents/skills/film-narration-lead/scripts/skill_snapshot.py take . <skill-name> --label before
   ```
3. **执行编辑与一致检查**：使用文件编辑工具精准修改，搜索全文确保示例、模板与自查表没有旧规则残留。
4. **改后拍快照并比对差异**：
   ```bash
   python3 .agents/skills/film-narration-lead/scripts/skill_snapshot.py take . <skill-name> --label after --before <before_snapshot_dir>
   python3 .agents/skills/film-narration-lead/scripts/skill_snapshot.py diff <before_snapshot_dir> <after_snapshot_dir>
   ```
5. **落盘变更记录**：将修改依据、前后快照路径、改动摘要与生效范围写入 `work/_daily/<YYYYMMDD>/rules/<HHMM>_<主题>.md`（在制集按开工版本继续，新任务生效；若启用飞书，同步调用 `publish-doc` 归档至「规则变更」）。

---

## 三、初始化飞书制作台与知识库（当启用 `feishu` 时）

> 若当前运行在 CutFlow 等已配置飞书渠道连接器的工作组中且拥有 `cutflow.channels` 工具，**优先直接调用平台工具** `create_chat`、`create_bitable`、`grant_resource_access`、`send_channel_message`、`pin_message`、`add_chat_tab`、`create_doc`、`query_table` 与 `update_table`（密钥由平台 Keychain 托管，沙箱不接触明文）；仅在独立 CLI 工作区环境下运行下方随包脚本。

当 `.agents/integrations.json` 中 `feishu.enabled` 为 `true` 时，可通过随包脚本 `scripts/feishu_bootstrap.py`（依赖已授权的本机 `lark-cli`）或等效飞书 MCP 工具（字段定义见 [references/feishu-setup.md](references/feishu-setup.md)）完成一键初始化：

1. **创建并群置顶「制作台」多维表格**：
   - 主表「剧集」（25 个标准字段 + 10 个流转状态），传入 `--chat-id` 时自动授予协作群 `full_access` 权限，并**默认将该多维表格置顶（Pin）到工作群**（发送链接消息并 Pin 到群 Pin 栏 + 尝试固定为群顶部标签页，如无需置顶可加 `--no-pin`）；
   - 如需同时初始化每日复盘数据表（8 张表），加传 `--with-review-tables`：
   ```bash
   python3 .agents/skills/film-narration-lead/scripts/feishu_bootstrap.py init-bitable \
     --project . --name "<频道名>制作台" --chat-id <oc_xxx> --profile <lark_profile> --with-review-tables
   ```
2. **初始化知识库或云文档分类目录**（自动幂等创建 `剧集`、`复盘`、`规则变更`、`专题` 四个分类）：
   ```bash
   # 方式 A：接入已有飞书知识库空间（推荐）
   python3 .agents/skills/film-narration-lead/scripts/feishu_bootstrap.py init-docs \
     --project . --wiki-space <space_id> --profile <lark_profile>

   # 方式 B：在云空间创建共享根文件夹
   python3 .agents/skills/film-narration-lead/scripts/feishu_bootstrap.py init-docs \
     --project . --root-folder-name "<频道名>文档库" --chat-id <oc_xxx> --profile <lark_profile>
   ```
   上述命令会自动将生成的 `app_token`、`table_id`、`review_tables`、`wiki` / `folders` 回写到 `.agents/integrations.json`。
3. **发布或归档文档**：
   ```bash
   python3 .agents/skills/film-narration-lead/scripts/feishu_bootstrap.py publish-doc \
     --project . --file work/<集>/handoff/04_final_script.md --category 剧集 --episode "<剧名 SxxEyy>" --title "定稿文案"
   ```
   > 调试或核验请求结构时可加 `--dry-run`，仅输出完整的飞书 API payload 而不发网络请求。

---

## 四、复盘驱动改进与全局协调

1. **接收复盘证据**：读取 `film-narration-daily-review` 产出的 `summary.json` 与 `review.md`，核对同龄自然播放、留存掉点与平台审核状态。
2. **单变量定位与候选验证**：
   - 沿着 `01 → 06` 交接回溯问题最早出现的环节，区分「规则执行遗漏」「验收漏查」还是「规则本身缺陷」；
   - 一次候选改进只改一个可验证的原因，在 `work/_daily/<YYYYMMDD>/rules/improvement/<实验编号>/` 下保存候选包副本；
   - 用同一批真实输入分别运行现行版与候选版，交给独立盲审子 Agent 对比（盲审输入须匿名标记 `A/B`，禁止拿计划文字代替实际输出）。
3. **试用跟踪与四态决策**：
   - 离线对比通过后登记 `trial.md`（记录建议编号、适用步骤、主指标「24h/72h 同龄自然播放中位数」与需保护的质量底线）；
   - 根据跨集数据做出明确结论：**采用**（替换现行 Skill 并留快照）/ **继续观察** / **维持现行** / **恢复**（按改前快照逐文件恢复）。
4. **全局进度与阻塞排查**：读取 `work/tracker.json`（或飞书制作台）汇总在制各集所处环节、阻塞原因及需要人工决策的待办，输出每集一行的精简看板报告。
