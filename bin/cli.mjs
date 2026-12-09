#!/usr/bin/env node

import { execFileSync } from "node:child_process";
import {
  cpSync,
  existsSync,
  lstatSync,
  mkdirSync,
  readdirSync,
  readFileSync,
  readlinkSync,
  rmSync,
  statSync,
  symlinkSync,
  writeFileSync,
} from "node:fs";
import { homedir } from "node:os";
import { dirname, join, relative, resolve } from "node:path";
import { createInterface } from "node:readline/promises";
import { fileURLToPath } from "node:url";
import { parseArgs } from "node:util";

const __dirname = dirname(fileURLToPath(import.meta.url));
const PKG_ROOT = resolve(__dirname, "..");
const PKG_JSON = JSON.parse(readFileSync(join(PKG_ROOT, "package.json"), "utf8"));
const SKILLS_SRC = join(PKG_ROOT, "skills");
const TEMPLATES_SRC = join(PKG_ROOT, "templates");

const SKILL_CATALOG = [
  {
    name: "film-narration-lead",
    stage: "0. 总负责人",
    summary: "工作环境初始化、规则/Skill 定制与快照管理、飞书制作台与知识库初始化、复盘归因实验",
  },
  {
    name: "film-narration-overview",
    stage: "0. 流程与讲法底座",
    summary: "五步制作总览、work/<ep>/handoff 交接契约、第三人「当真事讲」规范与样板防抄袭边界",
  },
  {
    name: "film-narration-pick",
    stage: "1. 选题与片源",
    summary: "选题去重与 Top-3 评估、剧集元数据与字幕准备、干净片源入库体检与对标转写",
  },
  {
    name: "film-narration-script-writing",
    stage: "2. 写稿",
    summary: "全案梳理、讲述构思、HOOK/INTRO/A1..An/END 拍表、标记口播稿与纯文本/转述自检脚本",
  },
  {
    name: "film-narration-script-review",
    stage: "3. 审稿",
    summary: "六路独立子 Agent 并行盲审/核查、样板重合检测脚本、逐句合并保护口语与主观表达",
  },
  {
    name: "film-narration-edit-render",
    stage: "4. 剪辑与渲染",
    summary: "10 步制片规范、A/B/C 三段子任务书、原声对齐、局部遮罩、-12 LUFS 混音与成片实测",
  },
  {
    name: "film-narration-publish",
    stage: "5. 发布",
    summary: "预发布填表回读截图、人工确认放行口令护栏、多平台标题/封面/合集与定时发布",
  },
  {
    name: "film-narration-daily-review",
    stage: "6. 每日复盘",
    summary: "发布状态巡检、同龄自然播放中位数对比口径、留存掉点反查具体台词与画面",
  },
];

const NATIVE_AGENTS = new Set(["codex", "antigravity", "opencode", "gemini-cli", "amp"]);
const SYMLINK_AGENT_DIRS = {
  "claude-code": ".claude/skills",
  cursor: ".cursor/skills",
  windsurf: ".windsurf/skills",
  cline: ".cline/skills",
  "github-copilot": ".github/skills",
};
const ALL_AGENTS = [...NATIVE_AGENTS, ...Object.keys(SYMLINK_AGENT_DIRS)];
const ALL_INTEGRATIONS = ["feishu", "tts-asr", "downloader", "browser-publish"];

function printHelp() {
  console.log(`film-narration-skills v${PKG_JSON.version}
通用剧情/悬疑影视解说多 Agent Skill 包（默认安装到 .agents/skills/，可选链接各编码工具）

用法:
  npx film-narration-skills init [options]
  npx film-narration-skills list
  npx film-narration-skills doctor [options]

命令:
  init     安装 Skill 包并可选生成项目配置（默认命令）
  list     列出全部 8 个 Skill 与自带脚本
  doctor   校验已安装的 SKILL.md、软链、配置占位符与本机依赖

常用选项 (init / doctor):
  --target <dir>          目标项目根目录（默认当前目录）
  -g, --global            安装到用户主目录 ~/.agents/skills/
  --skills <csv|all>      指定要安装的 Skill（逗号分隔，默认 all）
  --agents <csv>          启用的 Agent 工具（可选: ${ALL_AGENTS.join(", ")}）
                          原生读取 .agents/skills 的工具不额外建目录；
                          选 claude-code/cursor 等时会创建指向 .agents/skills 的相对软链
  --integrations <csv>    启用的外部工作流集成（可选: ${ALL_INTEGRATIONS.join(", ")}, none）
  --no-project-config     仅安装 Skill，不生成 AGENTS.md / narration-profile.md / integrations.json
  --force                 覆盖已存在的同名 Skill、软链或配置模板
  -y, --yes               跳过交互询问，按默认值或命令行参数直接执行
  -h, --help              显示本帮助
`);
}

function parseCsvFlag(raw, validList, flagName, allowSpecial = []) {
  if (raw === undefined) return null;
  const items = String(raw)
    .split(",")
    .map((s) => s.trim().toLowerCase())
    .filter(Boolean);
  if (items.length === 0) return [];
  for (const item of items) {
    if (!validList.includes(item) && !allowSpecial.includes(item)) {
      throw new Error(`${flagName} 包含未知选项 "${item}"。可选值: ${[...validList, ...allowSpecial].join(", ")}`);
    }
  }
  return [...new Set(items)];
}

function parseFrontmatter(markdown) {
  const normalized = markdown.replace(/^\uFEFF/, "");
  const m = normalized.match(/^---\r?\n([\s\S]*?)\r?\n---(?:\r?\n|$)/);
  if (!m) return null;
  const data = {};
  for (const line of m[1].split(/\r?\n/)) {
    const kv = line.match(/^([a-zA-Z0-9_-]+)\s*:\s*(.*)$/);
    if (!kv) continue;
    let val = kv[2].trim();
    if ((val.startsWith('"') && val.endsWith('"')) || (val.startsWith("'") && val.endsWith("'"))) {
      val = val.slice(1, -1);
    }
    data[kv[1]] = val;
  }
  return data;
}

function ensureSymlink(targetPath, linkPath, force) {
  mkdirSync(dirname(linkPath), { recursive: true });
  const relTarget = relative(dirname(linkPath), targetPath);
  let exists = false;
  try {
    lstatSync(linkPath);
    exists = true;
  } catch {
    exists = false;
  }
  if (exists) {
    if (!force) {
      return { action: "kept", linkPath, target: relTarget };
    }
    rmSync(linkPath, { recursive: true, force: true });
  }
  symlinkSync(relTarget, linkPath);
  return { action: "linked", linkPath, target: relTarget };
}

function writeIfAllowed(destPath, content, force) {
  if (existsSync(destPath) && !force) {
    return "kept";
  }
  mkdirSync(dirname(destPath), { recursive: true });
  writeFileSync(destPath, content, "utf8");
  return "written";
}

async function promptInteractive(defaults) {
  const rl = createInterface({ input: process.stdin, output: process.stdout });
  try {
    console.log("\n=== film-narration-skills 初始化向导 ===");
    console.log("Skill 实体默认安装在 .agents/skills/。\n");
    console.log("1) 选择需要额外建立目录软链的编码工具（原生支持 .agents/skills 的 Codex / Antigravity / OpenCode / Gemini CLI 无需勾选）：");
    const linkable = Object.keys(SYMLINK_AGENT_DIRS);
    linkable.forEach((name, idx) => {
      console.log(`   [${idx + 1}] ${name} (${SYMLINK_AGENT_DIRS[name]})`);
    });
    const ansAgents = await rl.question("输入编号（逗号分隔，直接回车仅装 .agents/skills）: ");
    const selectedAgents = ["codex", "antigravity"];
    if (ansAgents.trim()) {
      for (const part of ansAgents.split(",")) {
        const idx = Number.parseInt(part.trim(), 10) - 1;
        if (Number.isInteger(idx) && idx >= 0 && idx < linkable.length) {
          selectedAgents.push(linkable[idx]);
        }
      }
    }

    console.log("\n2) 选择要启用的外部工作流集成（不选则默认纯本地文件交接）：");
    ALL_INTEGRATIONS.forEach((name, idx) => {
      console.log(`   [${idx + 1}] ${name}`);
    });
    const ansInteg = await rl.question("输入编号（逗号分隔，直接回车为 none）: ");
    const selectedIntegrations = [];
    if (ansInteg.trim()) {
      for (const part of ansInteg.split(",")) {
        const idx = Number.parseInt(part.trim(), 10) - 1;
        if (Number.isInteger(idx) && idx >= 0 && idx < ALL_INTEGRATIONS.length) {
          selectedIntegrations.push(ALL_INTEGRATIONS[idx]);
        }
      }
    }

    return {
      agents: [...new Set(selectedAgents)],
      integrations: selectedIntegrations,
    };
  } finally {
    rl.close();
  }
}

function cmdList() {
  console.log(`film-narration-skills v${PKG_JSON.version} — 共 ${SKILL_CATALOG.length} 个 Skill：\n`);
  for (const s of SKILL_CATALOG) {
    const skillDir = join(SKILLS_SRC, s.name);
    const scriptsDir = join(skillDir, "scripts");
    const scripts = existsSync(scriptsDir)
      ? readdirSync(scriptsDir).filter((f) => !f.startsWith(".") && f !== "__pycache__")
      : [];
    console.log(`- ${s.name}  [${s.stage}]`);
    console.log(`  ${s.summary}`);
    if (scripts.length > 0) {
      console.log(`  随包脚本: ${scripts.join(", ")}`);
    }
  }
}

async function cmdInit(values) {
  const isGlobal = Boolean(values.global);
  const baseDir = isGlobal ? homedir() : resolve(values.target || process.cwd());
  const force = Boolean(values.force);
  const noProjectConfig = Boolean(values["no-project-config"]) || isGlobal;

  const validSkillNames = SKILL_CATALOG.map((s) => s.name);
  let selectedSkills = validSkillNames;
  if (values.skills && values.skills !== "all") {
    selectedSkills = parseCsvFlag(values.skills, validSkillNames, "--skills");
  }

  let selectedAgents = parseCsvFlag(values.agents, ALL_AGENTS, "--agents");
  let selectedIntegrations = parseCsvFlag(values.integrations, ALL_INTEGRATIONS, "--integrations", ["none"]);
  if (selectedIntegrations?.includes("none")) {
    selectedIntegrations = [];
  }

  const canPrompt = process.stdin.isTTY && !values.yes && selectedAgents === null && selectedIntegrations === null;
  if (canPrompt) {
    const picked = await promptInteractive();
    selectedAgents = picked.agents;
    selectedIntegrations = picked.integrations;
  } else {
    selectedAgents = selectedAgents ?? ["codex", "antigravity"];
    selectedIntegrations = selectedIntegrations ?? [];
  }

  const agentsSkillsDir = join(baseDir, ".agents", "skills");
  mkdirSync(agentsSkillsDir, { recursive: true });

  const installed = [];
  const skipped = [];
  for (const name of selectedSkills) {
    const src = join(SKILLS_SRC, name);
    const dest = join(agentsSkillsDir, name);
    if (existsSync(dest) && !force) {
      skipped.push(name);
      continue;
    }
    if (existsSync(dest)) {
      rmSync(dest, { recursive: true, force: true });
    }
    cpSync(src, dest, { recursive: true });
    installed.push(name);
  }

  const linkedClients = [];
  for (const agent of selectedAgents) {
    const clientRel = SYMLINK_AGENT_DIRS[agent];
    if (!clientRel) continue;
    for (const name of selectedSkills) {
      const targetSkill = join(agentsSkillsDir, name);
      const linkPath = join(baseDir, clientRel, name);
      linkedClients.push(ensureSymlink(targetSkill, linkPath, force));
    }
  }

  const configResults = {};
  if (!noProjectConfig) {
    const agentsMdSrc = readFileSync(join(TEMPLATES_SRC, "AGENTS.example.md"), "utf8");
    const profileSrc = readFileSync(join(TEMPLATES_SRC, "narration-profile.example.md"), "utf8");
    const integTemplate = JSON.parse(readFileSync(join(TEMPLATES_SRC, "integrations.example.json"), "utf8"));

    for (const key of ALL_INTEGRATIONS) {
      const jsonKey = key.replace(/-/g, "_");
      if (integTemplate[jsonKey]) {
        integTemplate[jsonKey].enabled = selectedIntegrations.includes(key);
      }
    }

    const agentsMdPath = join(baseDir, "AGENTS.md");
    configResults.agentsMd = writeIfAllowed(agentsMdPath, agentsMdSrc, force);
    configResults.profile = writeIfAllowed(join(baseDir, ".agents", "narration-profile.md"), profileSrc, force);
    configResults.integrations = writeIfAllowed(
      join(baseDir, ".agents", "integrations.json"),
      JSON.stringify(integTemplate, null, 2) + "\n",
      force,
    );

    if (selectedAgents.includes("claude-code") && existsSync(agentsMdPath)) {
      configResults.claudeMd = ensureSymlink(agentsMdPath, join(baseDir, "CLAUDE.md"), force);
    }

    const manifest = {
      package: PKG_JSON.name,
      version: PKG_JSON.version,
      installedAt: new Date().toISOString(),
      skills: selectedSkills,
      agents: selectedAgents,
      integrations: selectedIntegrations,
    };
    writeFileSync(join(baseDir, ".agents", "skills-manifest.json"), JSON.stringify(manifest, null, 2) + "\n", "utf8");
  }

  console.log(`\n安装完成（目录: ${baseDir}）`);
  console.log(`- 主 Skill 目录: ${agentsSkillsDir}`);
  console.log(`- 新装 Skill (${installed.length}): ${installed.join(", ") || "无"}`);
  if (skipped.length > 0) {
    console.log(`- 保留已存在 Skill (${skipped.length}): ${skipped.join(", ")}（加 --force 可覆盖）`);
  }
  const activeSymlinkAgents = selectedAgents.filter((a) => Boolean(SYMLINK_AGENT_DIRS[a]));
  if (activeSymlinkAgents.length > 0) {
    console.log(`- 已创建工具软链: ${activeSymlinkAgents.join(", ")}`);
  }
  if (!noProjectConfig) {
    console.log(
      `- 项目配置: AGENTS.md (${configResults.agentsMd}), .agents/narration-profile.md (${configResults.profile}), .agents/integrations.json (${configResults.integrations})`,
    );
    if (configResults.agentsMd === "kept") {
      console.log(
        "  提示: 检测到已有 AGENTS.md 未覆盖；请在其中追加引用 `.agents/narration-profile.md` 与 `.agents/skills/film-narration-overview/SKILL.md`。",
      );
    }
    console.log("\n下一步建议: 在你的 Agent 中运行 `film-narration-lead` 完成环境整理、频道参数填充或飞书制作台初始化。");
  }
}

function whichCmd(cmd) {
  try {
    execFileSync("which", [cmd], { stdio: "ignore" });
    return true;
  } catch {
    return false;
  }
}

function cmdDoctor(values) {
  const isGlobal = Boolean(values.global);
  const baseDir = isGlobal ? homedir() : resolve(values.target || process.cwd());
  const agentsSkillsDir = join(baseDir, ".agents", "skills");

  let errors = 0;
  let warnings = 0;

  if (!existsSync(agentsSkillsDir)) {
    console.error(`[FAIL] 未找到 Skill 目录: ${agentsSkillsDir}`);
    process.exit(1);
  }

  const dirs = readdirSync(agentsSkillsDir).filter((d) => !d.startsWith("."));
  console.log(`检查 ${agentsSkillsDir} (共 ${dirs.length} 个 Skill)...`);
  for (const name of dirs) {
    const skillMd = join(agentsSkillsDir, name, "SKILL.md");
    if (!existsSync(skillMd)) {
      console.error(`[FAIL] 缺少 SKILL.md: ${name}`);
      errors += 1;
      continue;
    }
    const fm = parseFrontmatter(readFileSync(skillMd, "utf8"));
    if (!fm || fm.name !== name || !fm.description) {
      console.error(`[FAIL] ${name}/SKILL.md frontmatter 无效（name 必须等于目录名且 description 非空）`);
      errors += 1;
    } else {
      console.log(`  [OK] ${name}`);
    }
  }

  for (const [agent, relDir] of Object.entries(SYMLINK_AGENT_DIRS)) {
    const clientDir = join(baseDir, relDir);
    if (!existsSync(clientDir)) continue;
    for (const entry of readdirSync(clientDir)) {
      const full = join(clientDir, entry);
      const lst = lstatSync(full);
      if (lst.isSymbolicLink()) {
        try {
          statSync(full);
          console.log(`  [OK] ${agent} symlink: ${entry} -> ${readlinkSync(full)}`);
        } catch {
          console.error(`[FAIL] ${agent} 失效软链: ${full}`);
          errors += 1;
        }
      }
    }
  }

  const profilePath = join(baseDir, ".agents", "narration-profile.md");
  if (existsSync(profilePath)) {
    const txt = readFileSync(profilePath, "utf8");
    const placeholders = [...new Set(txt.match(/\{\{[a-zA-Z0-9_]+\}\}/g) || [])];
    if (placeholders.length > 0) {
      console.log(`  [WARN] .agents/narration-profile.md 尚有 ${placeholders.length} 个待填占位符: ${placeholders.join(", ")}`);
      warnings += 1;
    } else {
      console.log("  [OK] .agents/narration-profile.md 已完整配置");
    }
  }

  const integPath = join(baseDir, ".agents", "integrations.json");
  let feishuEnabled = false;
  if (existsSync(integPath)) {
    const integ = JSON.parse(readFileSync(integPath, "utf8"));
    feishuEnabled = Boolean(integ?.feishu?.enabled);
  }

  console.log("\n本机环境检查:");
  for (const bin of ["python3", "ffmpeg", "ffprobe"]) {
    const ok = whichCmd(bin);
    console.log(`  [${ok ? "OK" : "WARN"}] ${bin}`);
    if (!ok) warnings += 1;
  }
  if (feishuEnabled) {
    const okLark = whichCmd("lark-cli");
    console.log(`  [${okLark ? "OK" : "WARN"}] lark-cli (feishu.enabled=true)`);
    if (!okLark) warnings += 1;
  }

  console.log(`\nDoctor 结果: ${errors} 错误, ${warnings} 警告`);
  if (errors > 0) process.exit(1);
}

async function main() {
  const { values, positionals } = parseArgs({
    allowPositionals: true,
    options: {
      target: { type: "string" },
      global: { type: "boolean", short: "g" },
      skills: { type: "string" },
      agents: { type: "string" },
      integrations: { type: "string" },
      "no-project-config": { type: "boolean" },
      force: { type: "boolean" },
      yes: { type: "boolean", short: "y" },
      help: { type: "boolean", short: "h" },
    },
  });

  if (values.help) {
    printHelp();
    return;
  }

  const sub = positionals[0] || "init";
  if (sub === "list") {
    cmdList();
  } else if (sub === "init" || sub === "install") {
    await cmdInit(values);
  } else if (sub === "doctor") {
    cmdDoctor(values);
  } else {
    throw new Error(`未知命令 "${sub}"，请运行 --help 查看用法。`);
  }
}

main().catch((err) => {
  console.error(`错误: ${err.message}`);
  process.exit(1);
});
