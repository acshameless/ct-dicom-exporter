#!/usr/bin/env node
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(__dirname, "..");
const skillSrcDir = path.join(repoRoot, "skills", "cloud-pacs-adapt");

const home = os.homedir();
const TARGETS = {
  claude: path.join(home, ".claude", "skills", "cloud-pacs-adapt"),
  codex: path.join(home, ".codex", "skills", "cloud-pacs-adapt"),
  workbuddy: path.join(home, ".workbuddy-ai", "skills", "cloud-pacs-adapt"),
  antigravity: path.join(home, ".gemini", "config", "skills", "cloud-pacs-adapt"),
};

function printHelp() {
  console.log(`ct-dicom-exporter — Cloud PACS DICOM Export Agent Skill Installer

Usage:
  npx skills add acshameless/ct-dicom-exporter           # Recommended (Agent Skills CLI)
  npx github:acshameless/ct-dicom-exporter [options]     # Direct installer

Options:
  --target <name>   Install target: claude | codex | workbuddy | antigravity | all
                    (can be comma-separated, e.g. --target claude,workbuddy)
  --dir <path>      Install into a custom directory (creates <dir>/cloud-pacs-adapt/SKILL.md)
  -h, --help        Show this help message
`);
}

function copyDir(src, dest) {
  fs.mkdirSync(dest, { recursive: true });
  for (const entry of fs.readdirSync(src, { withFileTypes: true })) {
    const srcPath = path.join(src, entry.name);
    const destPath = path.join(dest, entry.name);
    if (entry.isDirectory()) {
      copyDir(srcPath, destPath);
    } else if (entry.isFile()) {
      fs.copyFileSync(srcPath, destPath);
    }
  }
}

const args = process.argv.slice(2);
if (args.includes("-h") || args.includes("--help")) {
  printHelp();
  process.exit(0);
}

const dirIdx = args.indexOf("--dir");
if (dirIdx !== -1) {
  const customDir = args[dirIdx + 1];
  if (!customDir) {
    console.error("Error: --dir requires a path.");
    process.exit(1);
  }
  const dest = path.resolve(customDir, "cloud-pacs-adapt");
  copyDir(skillSrcDir, dest);
  console.log(`Installed skill 'cloud-pacs-adapt' -> ${dest}`);
  process.exit(0);
}

const targetIdx = args.indexOf("--target");
let selected = [];
if (targetIdx !== -1) {
  const raw = args[targetIdx + 1] || "";
  const names = raw.split(",").map((s) => s.trim().toLowerCase()).filter(Boolean);
  if (names.includes("all")) {
    selected = Object.keys(TARGETS);
  } else {
    for (const n of names) {
      if (!TARGETS[n]) {
        console.error(`Error: unknown target '${n}'. Choose from: ${Object.keys(TARGETS).join(", ")}, all`);
        process.exit(1);
      }
      selected.push(n);
    }
  }
} else {
  for (const [name, dest] of Object.entries(TARGETS)) {
    const rootCfg = path.dirname(path.dirname(dest));
    if (fs.existsSync(rootCfg)) {
      selected.push(name);
    }
  }
  if (selected.length === 0) {
    selected = ["claude", "workbuddy"];
  }
}

for (const name of selected) {
  const dest = TARGETS[name];
  copyDir(skillSrcDir, dest);
  console.log(`✓ [${name}] Installed cloud-pacs-adapt -> ${dest}`);
}

console.log(`
Next step:
  Open your AI coding agent (WorkBuddy / Claude Code / Codex / Antigravity)
  and send your authorized hospital share link + extraction code (if any).
`);
