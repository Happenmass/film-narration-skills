---
name: film-narration-overview
description: 剧情与悬疑影视解说制作流程总览：定义五步流水线（选题→写稿→审稿→剪辑→发布）、单集目录与 handoff/01..06 交接契约、第三人「当真事讲」讲法规范及样板防抄袭边界。
---

# 影视解说制作流程总览（film-narration-overview）

本 Skill 是整套影视解说产线的共同底座。开展任何制作环节前，先读取当前项目的：
1. 根目录 `AGENTS.md`（工作区纪律与目录职责）；
2. `.agents/narration-profile.md`（频道名称、开场白/结尾话术、常驻主角简称、目标时长与发布账号）；
3. `.agents/integrations.json`（是否启用飞书制作台、外部 TTS/ASR 或浏览器发布）。

环境搭建、规则修改与飞书初始化由总负责人 Skill [film-narration-lead](../film-narration-lead/SKILL.md) 负责。

## 生产与复盘闭环

```mermaid
flowchart LR
  Lead["总负责人<br/>film-narration-lead"] -->|初始化环境与定制规则| A
  A["1. 选题<br/>film-narration-pick"] -->|顺位 1 交接| B["2. 写稿<br/>film-narration-script-writing"]
  B --> C["3. 审稿<br/>film-narration-script-review"]
  C -->|审稿通过| D["4. 剪辑渲染<br/>film-narration-edit-render"]
  D -->|用户确认发布| E["5. 发布<br/>film-narration-publish"]
  E --> F["6. 每日复盘<br/>film-narration-daily-review"]
  F -->|复盘证据交接| Lead
```

| 环节 | Skill | 核心输入 | 交出的主要产物 |
|---|---|---|---|
| 总负责人 | `film-narration-lead` | 频道目标、每日复盘报告 | `AGENTS.md`、`.agents/` 配置、Skill 快照、飞书制作台/知识库、迭代结论 |
| 选题 | `film-narration-pick` | 剧集池、剧集元数据、字幕 | `work/tracker.json` 备选行、`pick/`、`highlike/`、`handoff/01_episode_brief.md` |
| 写稿 | `film-narration-script-writing` | `01_episode_brief.md`、原片与字幕、样板 | `script/draft.md`、`handoff/02_script_draft.md` |
| 审稿 | `film-narration-script-review` | `script/draft.md`、`02_script_draft.md`、字幕 | `review/` 六路报告、`script/reviewed.md`、`handoff/03_review_report.md`、`handoff/04_final_script.md` |
| 剪辑 | `film-narration-edit-render` | `script/reviewed.md`、原片、检测索引 | 成片与预览视频、双比例封面、`handoff/05_production_report.md` |
| 发布 | `film-narration-publish` | 成片、封面、用户明确确认原话 | 各平台作品 ID 与状态、`handoff/06_publish_record.md` |
| 复盘 | `film-narration-daily-review` | 各平台数据、已发布成片与交接档案 | `work/_daily/<YYYYMMDD>/fupan/summary.json` 与 `review.md` |

## 交接机制：本地主契约 + 可选外部看板

无论是在单机单会话中按阶段推进，还是通过多 Agent / 子 Agent 分工协作，**交接的唯一事实载体是单集目录 `work/<集>/handoff/` 与状态台账**：

1. **本地交接文档（必选）**：`work/<集>/handoff/01..06` 保存每一环节完整、可复核的依据，下一环节只从交接文档与约定的单集文件读取输入。
2. **本地状态台账（默认）**：当 `.agents/integrations.json` 中 `feishu.enabled` 为 `false` 时，使用 `work/tracker.json` 维护每集的流转状态：`备选 → 写稿中 → 待审核 → 审核中 → 待制作 → 制作中 → 待发布确认 → 已定时 / 已发布`（不做标「不做」）。
3. **可选飞书协同（当 `feishu.enabled = true`）**：状态同步到飞书多维表格「制作台」，面向人工审阅的 `01`、`03`、`04`、`05` 与每日复盘转存飞书知识库/云文档，群消息仅发 1–2 句人话与链接。

需要把独立检查或分段任务交给子 Agent 时（如六路审稿、剪辑视觉复核与 A/B/C 分段），在任务书中明确写清单集目录、只读输入路径、判定规则与交接输出路径；盲审任务严禁泄露剧名、字幕与核心谜底。

## `work/` 顶层目录约定

| 目录 | 放什么 |
|---|---|
| `work/<集>/` | 一集一个，建议命名 `<剧名缩写>_sXXeYY`（例 `case_s01e01`）。同集出多版时，最新版放顶层，旧版移入 `<集>/versions/v<版本号>/` |
| `work/_daily/<YYYYMMDD>/` | 当天例行产出：选题扫描（`pick/`）、每日复盘（`fupan/`）、规则变更与 Skill 快照（`rules/`） |
| `work/_research/<主题>_<MMDD>/` | 专题调研（对标拆解、选剧评估、响度/声线实验），每份带 `REPORT.md` |
| `work/_voice/` | 配音基准参考音与按文本分类的参考音频库 |
| `work/tracker.json` | 本地剧集状态追踪文件 |

`work/` 顶层只允许上述目录与 `tracker.json`，不堆积零散临时文件。

## 单集目录 `work/<集>/` 职责表

| 路径 | 写入方 | 内容 |
|---|---|---|
| `handoff/01_episode_brief.md` | 选题 | 剧集信息、选题依据、剧情梗概、开头候选画面、原声线索、科普点 |
| `handoff/02_script_draft.md` | 写稿 | 完整素材梳理、讲述构思、开头选择、主观表达与升华依据、时长预算、拍表、可读初稿；只交审稿 |
| `handoff/03_review_report.md` | 审稿 | 六路结论、盲审与构思对比、终稿时长预算、改动对照表、原创重合复核 |
| `handoff/04_final_script.md` | 审稿 | 供查阅的定稿可读全文 |
| `handoff/05_production_report.md` | 剪辑 | 片源参数、成片实测与原声衔接核验、微调记录、遮罩清单、人工特效建议、预览路径 |
| `handoff/06_publish_record.md` | 发布 | 各平台标题、话题、封面、合集、发布时间、作品 ID、审核结论与用户确认原话 |
| `pick/` | 选题 | 字幕文件 `en.srt`（及可选 `zh.srt`）、官方剧情梗概 `synopsis.md` 与主要人物译名表 |
| `highlike/` | 选题 | 同集或同类高互动二创清单 `index.md` 与转写稿 |
| `script/draft.md` | 写稿 | 标记版初稿 |
| `script/reviewed.md` | 审稿 | 标记版定稿（剪辑开工时复制为 `script.md`） |
| `review/` | 审稿 | `fact.md`、`blind_1.md`、`blind_2.md`、`knowledge.md`、`voice.md`、`causal.md` |
| `wk/` | 剪辑 | 视觉复核 `review.json`、分段交接 `stage_*.md`、QA 中间数据 |

## 规则单一权威索引

| 规则类别 | 唯一权威位置 |
|---|---|
| 工作区边界、目录职责、通用工程与发布安全纪律 | 项目根目录 `AGENTS.md` |
| 频道名称、口播问候/收尾、常驻主角简称、时长语速、账号 ID | `.agents/narration-profile.md` |
| 叙事讲法：第三人「当真事讲」、主观表达、冷开场、主线、取材边界与预算 | `references/style-guide.md` |
| 样板选择、可学习动作与防抄袭红线 | `references/sample-learning.md` |
| 选题、写稿、审稿、剪辑渲染、发布、每日复盘、总负责人 | 各自对应的 `SKILL.md` 及 `references/` |
