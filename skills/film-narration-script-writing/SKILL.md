---
name: film-narration-script-writing
description: 影视解说写稿环节：掌握全案后形成讲述构思、排定 HOOK/INTRO/A1..An/END 拍表、输出带标记口播稿（{v:}/{say:}/{pause:}/[原声]），并运行随包脚本排查问答扎堆、跳戏词与 TTS 多音字。
---

# 写稿（film-narration-script-writing）

写稿前先读：
1. `film-narration-overview/SKILL.md` 及 `film-narration-overview/references/style-guide.md`、`film-narration-overview/references/sample-learning.md`；
2. `.agents/narration-profile.md`（频道名称、`tts_alias`、`intro_greeting`、`outro_signoff`、`recurring_leads`、目标时长与有效语速）；
3. 本集 `handoff/01_episode_brief.md`、`pick/en.srt`、`pick/synopsis.md`、`highlike/` 参考稿，以及 [references/lessons-writing.md](references/lessons-writing.md)。

## 步骤

1. **更新状态与读历史建议**：将 `work/tracker.json`（或飞书制作台）本集状态设为 `写稿中`，读取最近复盘建议中本集采用项。
2. **掌握全案**：通读全集字幕并核验关键画面，在 `handoff/02_script_draft.md` 中整理完整人物关系、怀疑依据、关键机关、因果链、尚存争议点及新增过程细节清单。
3. **形成讲述构思并对照样板**：按 `style-guide.md` 写出：
   - 最值得讲的核心；
   - 作者对关键人物/事件的理解与情节依据；
   - **讲述者感受与结尾升华**的原句草拟与落点位置；
   - **开头候选与最终选择**（画面时间、开口方式、选择理由）；
   - 观众认识变化路径与结尾回应。
   再对照 `highlike/` 与 `sample-learning.md` 说明借鉴的叙事动作，**用本集事实与自己的话组织，绝不复制原句或换词仿写**。
4. **排拍表**：使用 `HOOK → INTRO → A1…An → END`（需要回放较早场景解释时使用独立回放拍 `FEEL1`、`FEEL2`…，并标明返回主线位置）。`INTRO` 拍只写开场白与紧接的第一步调查动作，不念剧名季集号。
5. **撰写标记版 `work/<集>/script/draft.md`**：
   - 将故事「当真事讲」，杜绝跳戏元语言；
   - 常驻主角按 `.agents/narration-profile.md` 的 `recurring_leads` 直呼简称，新配角首次出现补足身份；
   - 在预期变化处、真相揭晓后与结尾写进讲述者判断、第一人称感受和升华；
   - 需要 `{say:}` 的频道别名或多音字提前标好。
6. **运行随包自检脚本（必跑）**：
   - 导出纯文本、核对字数/预算时长、排查 `liǎo` / `地` / 跳戏元语言：
     ```bash
     python3 .agents/skills/film-narration-script-writing/scripts/script_plain.py work/<集>/script/draft.md --cps 6.05
     ```
   - 排查转述词扎堆（100 字内 ≥3 个转述词的位置）：
     ```bash
     python3 .agents/skills/film-narration-script-writing/scripts/relay_density.py work/<集>/script/draft.md
     ```
   - 连续朗读全稿：核查主观表达三要素（判断/感受/升华）均在正文中且有情节支撑，按 `style-guide.md` 第六节做时长取舍（取舍不得删除感受和升华）。
7. **生成交接文档 `handoff/02_script_draft.md`**：包含规则版本、构思与开头候选、时长预算明细（旁白字数、有效语速、独立原声秒数、预计总时长）、拍表、新增细节清单、样板借鉴点及去掉花括号的可读全文。更新状态为 `待审核`，将初稿交由审稿环节。

## 标记格式规范

```markdown
# 文案初稿 — 《{{剧名}}》SxxEyy「{{案名}}」

## HOOK | 原片 12:10–12:45
- 深夜的冷藏库里，管理员推开门看见一具冻得发硬的遗体。 {v: tense}
- [原声 761.2-764.8] 快叫法医过来，别碰门把手！

## INTRO | 原片 01:20–01:45
- {{intro_greeting}}法医很快把证物装袋送回了实验室。 {say: {{若需要读音替换写在这里}}} {v: plain}

## A1 | 原片 02:10–04:30
- 现场门锁完好无损，死者的随身包也还背在肩上。 {v: plain}

## END | 原片 40:10–41:20
- {{outro_signoff}} {v: calm}
```

- `[原声 a-b]` 中的 `a-b` 为字幕时间轴秒数；
- 写稿阶段不填 `{k}`，镜头数量与切点由剪辑环节确定；
- `{v: tense|plain|calm}` 标表达基调；`{pause: 秒}` 与句内 `〔秒〕` 仅在确有节奏停顿需求时添加，不机械堆砌。
