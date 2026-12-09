# film-narration-skills

> 一套可复用的多 Agent 剧情与悬疑影视解说生产闭环 Skill 包。默认安装到标准 `.agents/skills/` 目录，支持按需启用与软链到 **Codex / Antigravity / Claude Code / Cursor / Windsurf / Cline / Copilot / CutFlow**，并自带**总负责人 Skill（`film-narration-lead`）**用于初始化工作区、调整各环节规则、管理版本快照以及一键初始化飞书制作台与知识库。

---

## 一、全链路架构

```mermaid
flowchart TD
  Lead["film-narration-lead (总负责人)<br/>整理工作环境 · 定制 Skill 与快照 · 初始化飞书文档/制作台 · 复盘迭代"]
  Overview["film-narration-overview (流程与讲法底座)<br/>五步交接契约 · 第三人「当真事讲」规范 · 样板防抄袭边界"]

  Lead --> Overview
  Lead --> Pick

  Pick["1. film-narration-pick<br/>选题评估与干净片源体检"] --> Write["2. film-narration-script-writing<br/>构思/拍表/标记稿 + 自检脚本"]
  Write --> Review["3. film-narration-script-review<br/>六路并行盲审/核查 + 重合脚本"]
  Review --> Edit["4. film-narration-edit-render<br/>10 步剪辑渲染 + A/B/C 子任务书"]
  Edit --> Pub["5. film-narration-publish<br/>预发布回读截图 + 人工确认放行"]
  Pub --> Daily["6. film-narration-daily-review<br/>同龄对比口径 + 留存掉点反查台词"]
  Daily --> Lead
```

### 包含的 8 个 Skill

| Skill 名称 | 阶段 | 核心能力 | 随包零依赖脚本 |
| --- | --- | --- | --- |
| `film-narration-lead` | 总负责人 | 环境初始化与审计、单一权威规则定制 + 快照 Diff、飞书制作台/知识库初始化、复盘归因实验 | `workspace_bootstrap.py`、`skill_snapshot.py`、`feishu_bootstrap.py` |
| `film-narration-overview` | 流程底座 | `work/<集>/handoff/01..06` 交接规范、第三人「当真事讲」、主观表达三要素、防抄袭边界 | — |
| `film-narration-pick` | 1. 选题 | 去重与 Top-3 评估、剧集元数据校对、干净原片 `ffprobe`/字幕体检、参考转写整理 | — |
| `film-narration-script-writing` | 2. 写稿 | 全案梳理、讲述构思、拍表、`{v:}/{say:}/{pause:}/[原声]` 标记稿、转述扎堆与多音字自检 | `script_plain.py`、`relay_density.py` |
| `film-narration-script-review` | 3. 审稿 | 六路并行子 Agent（事实 / 两路冷观众盲审 / 三级知识核对 / 叙述声音 / 因果）+ 逐条合并 | `text_overlap.py` |
| `film-narration-edit-render` | 4. 剪辑 | 10 步制片规范、A/B/C 分段任务书、原声对齐、局部遮罩、`-12 LUFS` 三段混音、主 Agent 成片实测 | — |
| `film-narration-publish` | 5. 发布 | 账号校验、独立任务空间、预发布表单回读截图 + `confirmed_by_user` 放行护栏、多平台发布 | — |
| `film-narration-daily-review` | 6. 复盘 | 状态巡检、跨平台独立分母、同龄自然播放（12h/24h/72h/7d）对比、留存掉点反查具体台词 | — |

---

## 二、快速安装（两种 `npx` 方式）

### 方式 1：使用本包交互式初始化向导（推荐）

默认安装到项目根目录 `.agents/skills/`，不会强行生成 `.claude/`；你可以交互式或通过参数按需选择启用的编码工具和外部集成：

```bash
# 在你的影视解说项目根目录运行交互式向导
npx film-narration-skills init

# 仅安装到标准 .agents/skills/（适合 Codex / Antigravity / OpenCode / Gemini CLI）
npx film-narration-skills init -y

# 同时为 Claude Code 和 Cursor 创建相对软链，并启用飞书与本地配音/转写配置
npx film-narration-skills init --agents codex,claude-code,cursor --integrations feishu,tts-asr -y

# 全局安装到 ~/.agents/skills/
npx film-narration-skills init --global -y

# 体检已安装的 Skill、软链、未填配置占位符与本机依赖
npx film-narration-skills doctor
```

常用参数：
- `--agents <csv>`：`codex`、`antigravity`、`opencode`、`gemini-cli`、`amp`（原生读取 `.agents/skills/`），以及 `claude-code`、`cursor`、`windsurf`、`cline`、`github-copilot`（按需建立相对软链）。
- `--integrations <csv>`：`feishu`、`tts-asr`、`downloader`、`browser-publish` 或 `none`。未启用 `feishu` 时，全流程自动采用本地 `work/tracker.json` + `handoff/` 纯文件闭环。
- `--skills <csv|all>`：按需安装部分环节 Skill。

### 方式 2：通过 `skills.sh` 生态 CLI 安装

本仓库根目录使用标准 `skills/` 目录布局，可直接通过 Vercel `skills` CLI 安装：

```bash
# 全局安装全套 8 个影视解说 Skill 到 ~/.agents/skills/
npx skills add Happenmass/film-narration-skills -g

# 或仅在当前项目目录安装
npx skills add Happenmass/film-narration-skills
```

---

## 三、安装后如何用「总负责人」起步

初始化完成后，在你的 AI 编程工具中直接唤起 **`film-narration-lead`**：

1. **整理与搭建工作环境**：向导对话式补全 `.agents/narration-profile.md`（频道名、口播开场白/收尾、常驻主角简称、目标时长与语速、遮罩尺度、发布账号），并自动执行 `workspace_bootstrap.py init` 建齐目录。
2. **按频道定制各环节 Skill**：总负责人会自动先对目标 Skill 拍下 SHA-256 快照（`skill_snapshot.py take`），修改单一权威规则后再比对差异（`diff`）并归档变更记录。
3. **初始化飞书制作台与知识库**（如启用了 `feishu`）：
   ```bash
   python3 .agents/skills/film-narration-lead/scripts/feishu_bootstrap.py init-bitable \
     --project . --name "你的频道制作台" --chat-id <oc_xxx> --with-review-tables

   python3 .agents/skills/film-narration-lead/scripts/feishu_bootstrap.py init-docs \
     --project . --wiki-space <space_id>
   ```
   支持 `--dry-run` 预览完整表结构与 API 请求，也支持不装 `lark-cli` 时按 `references/feishu-setup.md` 通过飞书 MCP 完成初始化。

---

## 四、开箱体验示例项目与检查脚本

仓库内置完整可运行的示例项目 [examples/mystery-unit-drama](examples/mystery-unit-drama/)（虚构频道「午夜卷宗」）：

```bash
# 1. 导出盲审纯文本、统计预算时长，并检查 liǎo / 地 / 跳戏元语言
python3 skills/film-narration-script-writing/scripts/script_plain.py \
  examples/mystery-unit-drama/work/case_s01e01/script/draft.md --cps 6.05

# 2. 扫描转述词千字密度与问答扎堆段落
python3 skills/film-narration-script-writing/scripts/relay_density.py \
  examples/mystery-unit-drama/work/case_s01e01/script/draft.md

# 3. 检测文稿与参考样板之间的连续文字重合
python3 skills/film-narration-script-review/scripts/text_overlap.py \
  examples/mystery-unit-drama/work/case_s01e01/script/draft.plain.txt \
  examples/mystery-unit-drama/work/case_s01e01/highlike/benchmark_01.md
```

---

## 五、自检测试与公开发布到 npm / GitHub

```bash
# 运行脱敏零泄漏扫描、CLI 多工具软链实测、Python 工具链与 npm pack 校验
npm test

# 干跑查看将发布进 npm 的文件列表
npm pack --dry-run

# 公开发布到 npm（若包名需加组织/个人前缀，先修改 package.json 的 name）
npm publish --access public
```

---

## License

[MIT](LICENSE)
