#!/usr/bin/env node

import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import {
  existsSync,
  lstatSync,
  mkdirSync,
  readdirSync,
  readFileSync,
  readlinkSync,
  rmSync,
  statSync,
} from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = resolve(__dirname, "..");
const TEST_WORK = join(REPO_ROOT, ".test-work");

// Encoded forbidden strings so the test file itself never carries literal private data
const FORBIDDEN_B64 = [
  "5LiJ5pu0",                 // 3-char channel name
  "c2FuZ2VuZw==",             // channel slug
  "NTQ2NzQxMjE4NjY=",         // account id 1
  "c3BodHpWQ1ZmbG41bDcx",     // account id 2
  "OTQ1ODUwOTYwMjg=",         // account id 3
  "5YiY5Lqm6I+y",             // greeting name 1
  "5b2t5LqO5pmP",             // greeting name 2
  "6ICB5byg5o6i5qGI",         // creator 1
  "5ZKW5ZWh5o6i5qGI",         // creator 2
  "5bqG5p+0",                 // creator 3
  "5ZCb6Zeu5b+n",             // uploader 1
  "QmV0dHnpm68=",             // uploader 2
  "Z3VoYXBwZW4=",             // username
  "b2JzaWRpYW5fbWVtb3J5",     // memory dir
  "U3lzdGVtRGF0YQ==",         // external disk
  "cGFubHVhbl9uZXh0",         // voice ref dir
  "YXBpYmF5",                 // torrent site 1
  "ZXh0LnRv",                 // torrent site 2
  "UHJvZmlsZSA1",             // browser profile
  "5bCP6aqo",                 // lead nickname 1
  "6ICB5biD",                 // lead nickname 2
];

const FORBIDDEN = FORBIDDEN_B64.map((b) => Buffer.from(b, "base64").toString("utf8"));

const EXPECTED_SKILLS = [
  "film-narration-lead",
  "film-narration-overview",
  "film-narration-pick",
  "film-narration-script-writing",
  "film-narration-script-review",
  "film-narration-edit-render",
  "film-narration-publish",
  "film-narration-daily-review",
];

function walkFiles(dir) {
  const out = [];
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    if (entry.name === "node_modules" || entry.name === ".git" || entry.name === ".test-work" || entry.name === "__pycache__") {
      continue;
    }
    const full = join(dir, entry.name);
    if (entry.isDirectory()) {
      out.push(...walkFiles(full));
    } else if (entry.isFile()) {
      out.push(full);
    }
  }
  return out;
}

function runNode(args, cwd = REPO_ROOT) {
  return execFileSync("node", args, { cwd, encoding: "utf8" });
}

function runPy(args, cwd = REPO_ROOT) {
  return execFileSync("python3", args, { cwd, encoding: "utf8" });
}

function cleanTemp() {
  rmSync(TEST_WORK, { recursive: true, force: true });
  for (const f of walkFiles(REPO_ROOT)) {
    // skip; __pycache__ handled separately
  }
  // Remove any __pycache__ inside skills/
  const stack = [join(REPO_ROOT, "skills")];
  while (stack.length > 0) {
    const cur = stack.pop();
    if (!existsSync(cur)) continue;
    for (const entry of readdirSync(cur, { withFileTypes: true })) {
      const full = join(cur, entry.name);
      if (entry.isDirectory()) {
        if (entry.name === "__pycache__") {
          rmSync(full, { recursive: true, force: true });
        } else {
          stack.push(full);
        }
      }
    }
  }
}

function testDesensitization() {
  const roots = ["bin", "skills", "templates", "examples"].map((r) => join(REPO_ROOT, r));
  const files = [
    ...roots.flatMap((r) => walkFiles(r)),
    join(REPO_ROOT, "README.md"),
    join(REPO_ROOT, "LICENSE"),
    join(REPO_ROOT, "package.json"),
  ];
  const leaks = [];
  for (const f of files) {
    const text = readFileSync(f, "utf8");
    for (const word of FORBIDDEN) {
      if (text.includes(word)) {
        leaks.push(`${f.replace(REPO_ROOT + "/", "")} -> matched forbidden token`);
      }
    }
  }
  assert.equal(leaks.length, 0, `Desensitization leaks found:\n${leaks.join("\n")}`);
  console.log(`[PASS] Desensitization scan (${files.length} files, 0 leaks)`);
}

function testSkillStructure() {
  const skillsDir = join(REPO_ROOT, "skills");
  const actual = readdirSync(skillsDir).filter((d) => !d.startsWith(".")).sort();
  assert.deepEqual(actual, [...EXPECTED_SKILLS].sort());

  for (const name of EXPECTED_SKILLS) {
    const skillDir = join(skillsDir, name);
    const mdPath = join(skillDir, "SKILL.md");
    assert.ok(existsSync(mdPath), `Missing ${mdPath}`);
    const content = readFileSync(mdPath, "utf8");
    const fm = content.match(/^---\r?\n([\s\S]*?)\r?\n---/);
    assert.ok(fm, `Missing frontmatter in ${name}/SKILL.md`);
    const nameMatch = fm[1].match(/^name:\s*(.+)$/m);
    const descMatch = fm[1].match(/^description:\s*(.+)$/m);
    assert.equal(nameMatch?.[1]?.trim(), name, `Frontmatter name mismatch in ${name}`);
    assert.ok(descMatch && descMatch[1].trim().length >= 15, `Description too short in ${name}`);

    // Verify cross-skill & local references/scripts/templates mentioned in SKILL.md exist
    const crossRefs = content.match(/\bfilm-narration-[a-z-]+\/(?:references|scripts|templates)\/[A-Za-z0-9_.\-/]+/g) || [];
    for (const ref of crossRefs) {
      const cleanRef = ref.replace(/[)`"'>.,;]+$/, "");
      assert.ok(existsSync(join(skillsDir, cleanRef)), `Missing cross-skill referenced path ${cleanRef} in ${name}`);
    }

    const relRefs = content.match(/(?<![A-Za-z0-9_./-])(?:references|scripts|templates)\/[A-Za-z0-9_.\-/]+/g) || [];
    for (const ref of relRefs) {
      const cleanRef = ref.replace(/[)`"'>.,;]+$/, "");
      assert.ok(existsSync(join(skillDir, cleanRef)), `Missing referenced path ${name}/${cleanRef}`);
    }
  }
  console.log(`[PASS] Skill frontmatter & reference links (${EXPECTED_SKILLS.length} skills)`);
}

function testCliE2E() {
  const listOut = runNode([join(REPO_ROOT, "bin/cli.mjs"), "list"]);
  for (const name of EXPECTED_SKILLS) {
    assert.ok(listOut.includes(name), `list output missing ${name}`);
  }

  // 1) Default install: pure .agents/skills, no .claude or CLAUDE.md
  const projDefault = join(TEST_WORK, "proj-default");
  mkdirSync(projDefault, { recursive: true });
  runNode([join(REPO_ROOT, "bin/cli.mjs"), "init", "--target", projDefault, "-y"]);
  for (const name of EXPECTED_SKILLS) {
    assert.ok(existsSync(join(projDefault, ".agents/skills", name, "SKILL.md")));
  }
  assert.ok(existsSync(join(projDefault, "AGENTS.md")));
  assert.ok(existsSync(join(projDefault, ".agents/narration-profile.md")));
  assert.ok(existsSync(join(projDefault, ".agents/integrations.json")));
  assert.ok(!existsSync(join(projDefault, ".claude")), "Default install must not create .claude");
  assert.ok(!existsSync(join(projDefault, "CLAUDE.md")), "Default install must not create CLAUDE.md");

  // 2) Multi-tool install: codex,claude-code,cursor + feishu,tts-asr
  const projMulti = join(TEST_WORK, "proj-multi");
  mkdirSync(projMulti, { recursive: true });
  runNode([
    join(REPO_ROOT, "bin/cli.mjs"),
    "init",
    "--target",
    projMulti,
    "--agents",
    "codex,claude-code,cursor",
    "--integrations",
    "feishu,tts-asr",
    "-y",
  ]);
  for (const name of EXPECTED_SKILLS) {
    for (const clientDir of [".claude/skills", ".cursor/skills"]) {
      const linkPath = join(projMulti, clientDir, name);
      assert.ok(lstatSync(linkPath).isSymbolicLink(), `Expected symlink at ${linkPath}`);
      const target = readlinkSync(linkPath);
      assert.ok(target.startsWith("../.."), `Expected relative symlink, got ${target}`);
      assert.ok(statSync(linkPath).isDirectory(), `Broken symlink at ${linkPath}`);
    }
  }
  const claudeMd = join(projMulti, "CLAUDE.md");
  assert.ok(lstatSync(claudeMd).isSymbolicLink(), "Expected CLAUDE.md symlink");
  assert.equal(readlinkSync(claudeMd), "AGENTS.md");

  const integ = JSON.parse(readFileSync(join(projMulti, ".agents/integrations.json"), "utf8"));
  assert.equal(integ.feishu.enabled, true);
  assert.equal(integ.tts_asr.enabled, true);
  assert.equal(integ.downloader.enabled, false);

  const doctorOut = runNode([join(REPO_ROOT, "bin/cli.mjs"), "doctor", "--target", projMulti]);
  assert.ok(doctorOut.includes("0 错误"), `Unexpected doctor output:\n${doctorOut}`);

  console.log("[PASS] CLI init (default .agents + optional symlinks/integrations), list, doctor");
  return projMulti;
}

function testPythonScripts(projMulti) {
  const leadScripts = join(REPO_ROOT, "skills/film-narration-lead/scripts");
  const writeScripts = join(REPO_ROOT, "skills/film-narration-script-writing/scripts");
  const reviewScripts = join(REPO_ROOT, "skills/film-narration-script-review/scripts");
  const exampleDir = join(REPO_ROOT, "examples/mystery-unit-drama");

  // workspace_bootstrap init + audit
  const initRes = JSON.parse(runPy([join(leadScripts, "workspace_bootstrap.py"), "init", projMulti]));
  assert.equal(initRes.ok, true);
  assert.ok(existsSync(join(projMulti, "work/tracker.json")));

  const auditMulti = JSON.parse(runPy([join(leadScripts, "workspace_bootstrap.py"), "audit", projMulti]));
  assert.equal(auditMulti.issues.length, 0);
  assert.ok(!auditMulti.warnings.some((w) => w.includes("缺少目录")), `Missing dirs after init: ${JSON.stringify(auditMulti.warnings)}`);

  const auditRes = JSON.parse(runPy([join(leadScripts, "workspace_bootstrap.py"), "audit", exampleDir]));
  assert.equal(auditRes.issues.length, 0);
  assert.ok(
    !auditRes.warnings.some((w) => w.includes("占位符") || w.includes("非标准")),
    `Example project should have 0 placeholder/layout warnings: ${JSON.stringify(auditRes.warnings)}`,
  );

  // skill_snapshot take + verify + diff
  const snapA = JSON.parse(
    runPy([join(leadScripts, "skill_snapshot.py"), "take", projMulti, "film-narration-script-writing", "--label", "before"]),
  );
  assert.equal(snapA.ok, true);
  const verifyRes = JSON.parse(runPy([join(leadScripts, "skill_snapshot.py"), "verify", snapA.snapshot_dir]));
  assert.equal(verifyRes.ok, true);

  const liveSkillMd = join(projMulti, ".agents/skills/film-narration-script-writing/SKILL.md");
  const origMd = readFileSync(liveSkillMd, "utf8");
  execFileSync("node", ["-e", `require("fs").appendFileSync(${JSON.stringify(liveSkillMd)}, "\\n<!-- test diff -->\\n")`]);
  const snapB = JSON.parse(
    runPy([
      join(leadScripts, "skill_snapshot.py"),
      "take",
      projMulti,
      "film-narration-script-writing",
      "--label",
      "after",
      "--before",
      snapA.snapshot_dir,
    ]),
  );
  const diffOut = runPy([join(leadScripts, "skill_snapshot.py"), "diff", snapA.snapshot_dir, snapB.snapshot_dir]);
  assert.ok(diffOut.includes("[MOD] SKILL.md") && diffOut.includes("+<!-- test diff -->"));
  // restore
  execFileSync("node", ["-e", `require("fs").writeFileSync(${JSON.stringify(liveSkillMd)}, ${JSON.stringify(origMd)})`]);

  // feishu_bootstrap --dry-run
  const bitableDry = JSON.parse(
    runPy([
      join(leadScripts, "feishu_bootstrap.py"),
      "init-bitable",
      "--project",
      projMulti,
      "--name",
      "午夜卷宗制作台",
      "--chat-id",
      "oc_demo_123",
      "--with-review-tables",
      "--dry-run",
    ]),
  );
  assert.equal(bitableDry.main_table_field_count, 25);
  assert.equal(bitableDry.review_tables.length, 8);
  assert.equal(bitableDry.pin_to_chat, true);
  assert.ok(Array.isArray(bitableDry.pin_actions) && bitableDry.pin_actions.includes("POST /open-apis/im/v1/pins"));

  const docsDry = JSON.parse(
    runPy([
      join(leadScripts, "feishu_bootstrap.py"),
      "init-docs",
      "--project",
      projMulti,
      "--wiki-space",
      "spc_demo_456",
      "--dry-run",
    ]),
  );
  assert.deepEqual(docsDry.categories, ["剧集", "复盘", "规则变更", "专题"]);

  const pubDry = JSON.parse(
    runPy([
      join(leadScripts, "feishu_bootstrap.py"),
      "publish-doc",
      "--project",
      projMulti,
      "--file",
      join(exampleDir, "AGENTS.md"),
      "--category",
      "规则变更",
      "--title",
      "初始化规范",
      "--dry-run",
    ]),
  );
  assert.equal(pubDry.dry_run, true);
  assert.ok(pubDry.full_title.includes("规则变更"));

  // script_plain, relay_density, text_overlap on example draft
  const draftMd = join(exampleDir, "work/case_s01e01/script/draft.md");
  const plainOutPath = join(TEST_WORK, "draft.plain.txt");
  const plainOut = runPy([join(writeScripts, "script_plain.py"), draftMd, plainOutPath, "--cps", "6.05"]);
  assert.ok(plainOut.includes("跳戏元语言检查: 0 句命中"), `Unexpected script_plain output:\n${plainOut}`);
  assert.ok(existsSync(plainOutPath));

  const relayOut = runPy([join(writeScripts, "relay_density.py"), draftMd]);
  assert.ok(relayOut.includes("转述词"));

  const overlapOut = runPy([
    join(reviewScripts, "text_overlap.py"),
    plainOutPath,
    join(exampleDir, "work/case_s01e01/highlike/benchmark_01.md"),
  ]);
  assert.ok(overlapOut.includes("重合 8 字以上的句子共"));

  console.log("[PASS] All 6 bundled Python scripts verified");
}

function testNpmPack() {
  const raw = execFileSync("npm", ["pack", "--dry-run", "--json"], {
    cwd: REPO_ROOT,
    encoding: "utf8",
    env: { ...process.env, npm_config_cache: join(TEST_WORK, "npm-cache") },
  });
  const parsed = JSON.parse(raw);
  const filePaths = parsed[0].files.map((f) => f.path);
  assert.ok(filePaths.includes("bin/cli.mjs"));
  assert.ok(filePaths.includes("README.md"));
  assert.ok(filePaths.includes("LICENSE"));
  for (const name of EXPECTED_SKILLS) {
    assert.ok(filePaths.includes(`skills/${name}/SKILL.md`), `npm pack missing skills/${name}/SKILL.md`);
  }
  assert.ok(!filePaths.some((p) => p.startsWith("tests/") || p.startsWith(".test-work/")), "tests or .test-work leaked into npm pack");
  console.log(`[PASS] npm pack --dry-run (${filePaths.length} files packaged cleanly)`);
}

function main() {
  cleanTemp();
  mkdirSync(TEST_WORK, { recursive: true });
  try {
    testDesensitization();
    testSkillStructure();
    const projMulti = testCliE2E();
    testPythonScripts(projMulti);
    testNpmPack();
    console.log("\nALL VERIFICATION CHECKS PASSED.");
  } finally {
    cleanTemp();
  }
}

main();
