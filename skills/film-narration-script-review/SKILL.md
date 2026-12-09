---
name: film-narration-script-review
description: 影视解说审稿环节：并行派发六路独立审稿（事实/两路盲审/知识/叙述声音/因果），运行文本重合检测并由主 Agent 逐条合并成定稿，同时保护口语质感与主观表达。
---

# 审稿（film-narration-script-review）

审稿前先读：
1. `film-narration-overview/SKILL.md` 及 `film-narration-overview/references/style-guide.md`、`film-narration-overview/references/sample-learning.md`；
2. `.agents/narration-profile.md`（频道名称、`tts_alias`、`recurring_leads`、目标时长与有效语速）；
3. `film-narration-script-writing/SKILL.md`（标记格式）与本 Skill 的 [references/lessons-review.md](references/lessons-review.md)。

审稿核心原则：**检验讲述构思在全文是否成立，修正事实错误、理解障碍和知识误导，并保护初稿的讲述连续性。每处修改必须对应具体问题；成立的作者理解、感受、口语、转折与铺垫默认保留；讲述者的判断、感受和结尾升华是每集必备内容，可以改写，终稿必须保留。**

## 六路并行分工（只跑一轮，主 Agent 合并一次）

| 路数 | 执行方式 | 任务提示词 | 输出文件 |
|---|---|---|---|
| 1. 事实核对 | 独立子 Agent | `references/review-tasks.md`「事实核对」 | `review/fact.md` |
| 2–3. 理解盲审（×2） | 两路独立子 Agent | `references/blind-review-prompt.md` | `review/blind_1.md`、`review/blind_2.md` |
| 4. 知识核对 | 独立子 Agent | `references/review-tasks.md`「知识核对」 | `review/knowledge.md` |
| 5. 叙述声音审稿 | 独立子 Agent | `references/review-tasks.md`「叙述声音审稿」 | `review/voice.md` |
| 6. 因果与信息安排 | 独立子 Agent | `references/causal-order-prompt.md` | `review/causal.md` |
| 原创与样板对照 | 主 Agent | 本文件第 4 步 | 写入 `handoff/03_review_report.md` |

## 步骤

1. **准备**：状态改为 `审核中`，复制 `script/draft.md` 为 `script/reviewed.md`。运行脚本导出盲审纯文本与转述词诊断：
   ```bash
   python3 .agents/skills/film-narration-script-writing/scripts/script_plain.py work/<集>/script/draft.md
   python3 .agents/skills/film-narration-script-writing/scripts/relay_density.py work/<集>/script/draft.md
   ```
2. **并行提交六路审阅**：若当前工具支持并行子 Agent，一次性启动上述六路独立任务；两路盲审与因果审阅**只传提示词与 `script/draft.plain.txt`**，严禁泄露剧名、字幕或核心答案。
3. **逐条合并修改 `script/reviewed.md`（主 Agent）**：
   - 通读六路报告与 `handoff/02_script_draft.md` 的构思，将盲审复述出的认识变化与原定构思比对；
   - **局部问题局部改**：禁止借局部问题整篇重写；冲突意见无具体障碍依据时保留原句；
   - **保护主观表达与口语**：不把口语改成书面语，不按字面逻辑删语气词；缺少判断/感受/升华时在构思选定位置补足（若构思本身缺失则结构退回写稿）；
   - **「当真事讲」与主角命名**：删除「剧里/编剧/剧里没有交代」等跳戏句；按 `.agents/narration-profile.md` 的 `recurring_leads` 删除常驻主角名字前的多余头衔（盲审建议补头衔时如实记录不采纳理由）；
   - **核对标记**：确认频道名称、`{say:}`、原声文字与时间码完整无误。
4. **样板与原创重合复核（主 Agent）**：对 `script/reviewed.md` 导出的纯文本与每份参考样板运行重合检查：
   ```bash
   python3 .agents/skills/film-narration-script-review/scripts/text_overlap.py work/<集>/script/reviewed.plain.txt work/<集>/highlike/<样本>.md
   ```
   逐处核对命中片段，并另查同一事件的段落是否存在逐句换词仿写、借用比喻是否贴合情境并写明出处。
5. **改动对照与终稿预算核验**：
   - 运行 `script_plain.py work/<集>/script/reviewed.md`，执行 `diff work/<集>/script/draft.plain.txt work/<集>/script/reviewed.plain.txt`；
   - 逐条整理「原句 → 终稿 → 来源与理由」对照表，恢复缺乏具体问题依据的口语/感受改动；
   - 确认总时长落在 `.agents/narration-profile.md` 工作区间内，确认跳戏元语言命中为 `0`。

## 交接

- 输出 `handoff/03_review_report.md`（结论、规则版本、构思与盲审对照、终稿时长预算、改动对照表、未采纳意见理由、原创重合复核、需剪辑重点检查的原声与时间转换）；
- 输出 `handoff/04_final_script.md`（案名、描述性字数与预算时长、可读全文）；
- 更新 `work/tracker.json`（或飞书制作台及知识库文档）状态为 `待制作`，交接给剪辑环节（如结构缺陷严重，写 `handoff/03_structure_revision.md` 退回写稿）。
