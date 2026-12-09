# 影视解说项目工作区规范（AGENTS.md）

> 本文件是当前工作区所有 Agent 会话的共同入口规则。频道人设、参数与账号信息维护在 `.agents/narration-profile.md`，外部工具开关维护在 `.agents/integrations.json`，制作流程与讲法规范维护在 `.agents/skills/`。

## 一、Skill 入口与单一权威原则

- **总负责人与环境整理**：`film-narration-lead`（整理工作区目录、定制修改各环节 Skill 与版本快照、初始化飞书制作台与知识库、统筹复盘实验与进度查询）。
- **流程总览与讲法底座**：`film-narration-overview`（五步流水线、`work/<集>/handoff/` 交接约定、讲法规范 `references/style-guide.md`、样板学习边界 `references/sample-learning.md`）。
- **五个制作环节**：`film-narration-pick`（选题与干净片源）→ `film-narration-script-writing`（写稿）→ `film-narration-script-review`（六路审稿）→ `film-narration-edit-render`（剪辑渲染）→ `film-narration-publish`（多平台发布）。
- **每日复盘**：`film-narration-daily-review`（账号与作品数据同步、状态巡检、同龄中位数对比与留存掉点诊断）。
- 每条规则只写在一个权威文件中，其余位置只保留引用入口；修改任何规则前须先由 `film-narration-lead` 保存受影响 Skill 的快照。

## 二、目录职责与产物隔离

- `source/`：干净无硬字幕原片（`<ep>.mkv` / `<ep>.h264.mp4`）与独立字幕 `source/subs/`。
- `reference/`：对标样板成片、转写稿、BGM 曲库。
- `out/<片名>/`：分镜切点、说话人日志、关键帧联系表等只读检测产物。
- `work/<集号>/`：单集制作目录（`handoff/`、`pick/`、`highlike/`、`script/`、`review/`、`wk/`、成片与 QA 报告）；单集产物只写入本集目录，不覆盖已交付版本，修订加版本号后缀（`v1`、`v1_1`、`v2`）。
- `work/_daily/<YYYYMMDD>/`：每日例行选题记录（`pick/`）、复盘报告（`fupan/`）与规则变更/快照（`rules/`）。
- `work/_research/`、`work/_voice/`：专题调研报告与配音基准参考库。
- `work/tracker.json`：本地制作台剧集状态追踪账本（未启用飞书多维表时为主状态源）。

## 三、通用工程与合规纪律

- **禁止读写系统 `/tmp` 目录**：中间产物全部放在对应 `work/<集号>/wk/` 或本目录指定工作目录内。
- **直接报错（Fast-Fail）**：工具调用、脚本校验或账户核验失败时立即停止并如实报告原因，不吞错、不伪造结果、不降级使用未授权数据。
- **片源合规**：只使用拥有合法授权或合规来源的本地干净原片与字幕，不使用第三方盗版抓取脚本，不破解 DRM。
- **发布安全边界**：预发布（上传、填表、封面、回读截图）与正式公开完全隔离；任何点击「发布 / 发表 / 定时」的公开动作前，必须取得用户在当次会话中明确给出的确认原话。
- **语音合成与外部路径**：外部二进制与模型路径统一写在根目录 `paths.toml`，不在脚本或 Skill 文档中写死本机绝对路径；如对接视频生成或数字人服务，严格隔离 TTS 通道，禁止未经授权调用视频平台的隐式配音。
