# 「午夜卷宗」影视解说工作区规范（AGENTS.md）

> 本文件为示例项目根目录规范。通用流程与八个 Skill 位于 `.agents/skills/`，频道参数位于 `.agents/narration-profile.md`，工具集成状态位于 `.agents/integrations.json`。

## 入口与协作约定

- 调整环境、修改规则、快照对比与初始化飞书制作台，请调用 `film-narration-lead`。
- 制作与讲法底座见 `.agents/skills/film-narration-overview/SKILL.md`。
- 本示例未绑定外部飞书与浏览器账号，默认走本地 `work/tracker.json` 与 `work/<集>/handoff/` 文件交接闭环。
