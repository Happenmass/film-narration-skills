# 频道配置档案（Narration Profile）

> 由 `film-narration-lead` 引导填写或日常维护。各制作环节 Skill 在运行时读取本文件，不将频道专有名称、话术、时长或账号 ID 写死在通用 Skill 正文中。

## 1. 频道身份与口播设定

- **频道名称（`channel_name`）**：`{{channel_name}}`
- **TTS 读音替身（`tts_alias`）**：`{{tts_alias}}`（若频道名含多音字或易误读字，写明 `{say: ...}` 替换读法；无则留空）
- **开场白话术（`intro_greeting`）**：`{{intro_greeting}}`（例如：`大家好，我是{{channel_name}}。`，紧接调查推进句，中间不断拍）
- **结尾话术（`outro_signoff`）**：`{{outro_signoff}}`（例如：`我是{{channel_name}}，咱们下期见。`）
- **单集案名/标题格式（`case_title_pattern`）**：`××××案`（突出核心异常或人物困境）

## 2. 剧集池与常驻角色命名

- **目标题材 / 在做剧集（`active_series`）**：`{{active_series}}`（例：悬疑刑侦 / 法医单元剧；集号统一以 TMDB / TVmaze 播出顺序为准）
- **常驻主角简称表（`recurring_leads`）**：
  - `{{lead_1}}`
  - `{{lead_2}}`
  > 规则：表内常驻主角在正文里直呼简称，不在名字前重复冠以职业或头衔；首次出场的新配角仍须补足身份与关系。
- **选题排除红线（`content_exclusions`）**：`{{content_exclusions}}`（默认：排除涉及未成年人受害、性暴力动机及已制作过的集数）

## 3. 节奏、时长与配音参数

- **目标成片时长（`target_duration_seconds`）**：`660` 秒（工作区间 `10:30–11:30`）
- **基准有效语速（`effective_cps`）**：`6.05` 字/秒（`min_tempo: 0.90`，`max_tempo: 1.35`）
- **TTS 声线与引擎（`voice_profile`）**：`{{voice_profile}}`（例：自然有对话感的叙述男声/女声，避免播音腔或有声书腔；参考音频路径写入 `paths.toml`）
- **混音与响度标准（`loudness_target`）**：`-12 LUFS`（±0.3 LU）、真峰值 `≤ -1 dBTP`（播放原片原声时 BGM 自动淡出静音）
- **输出画布尺寸（`canvas_size`）**：`1920x1200`（`1920x1080` 画面区 + 底部 `120px` 字幕黑条）

## 4. 画面合规与包装规范

- **敏感画面遮罩策略（`mosaic_policy`）**：仅对明显鲜红血腥创面、内脏组织及未成年人遗体进行局部轮廓模糊（高斯模糊 `sigma=12` @ 1920 宽）；干枯骸骨、X 光片、无鲜红血肉的远景镜头可按平台规范评估保留；极度高危画面使用整框模糊并记录在制作报告。
- **常驻画面提示语（`persistent_notice`）**：右侧常驻竖排 `影视作品 无不良引导 请勿模仿`；前 10 秒包含已模糊敏感画面时，左上角加 `※ 剧中部分画面已做模糊处理`。
- **封面与字体风格（`brand_style`）**：`{{brand_style}}`（支持 `4:3` 横版与 `3:4` 竖版双封面）

## 5. 发布平台与账号核验清单

> 发布与复盘环节执行任何浏览器或平台操作前，必须先核对页面显示的账号名称与账号 ID 完全匹配下表；不符立即停止。

| 平台 | 账号昵称 | 账号 ID | 浏览器 Profile | 默认发布时段 | 合集名称 | 是否启用 |
| --- | --- | --- | --- | --- | --- | --- |
| 抖音 | `{{douyin_account_name}}` | `{{douyin_account_id}}` | `{{browser_profile}}` | `18:00–20:00` | `{{douyin_collection}}` | `false` |
| 微信视频号 | `{{channels_account_name}}` | `{{channels_account_id}}` | `{{browser_profile}}` | `18:00–20:00` | `{{channels_collection}}` | `false` |
| 小红书 | `{{xhs_account_name}}` | `{{xhs_account_id}}` | `{{browser_profile}}` | `18:00–20:00` | — | `false` |
