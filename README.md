# ct-dicom-exporter (Agent Skill)

> 官网：https://ct.shameless.top · 让本地 AI 编程工具在**你自己的电脑本地**，将本人合法授权的医院电子云胶片（**CT、核磁共振 MRI、PET-CT、DR/CR、超声 US、乳腺钼靶 MG、DSA** 等一切支持浏览器分享打开的医学影像）导出为标准无损 **DICOM Part-10 (`.dcm`)** 原片，不依赖特定医院适配仓库。

本仓库提供通用 **Agent Skill（`cloud-pacs-adapt`）**，适用于 **WorkBuddy、Claude Code、Codex、Antigravity** 等支持 `SKILL.md` 的本地 AI 编程工具。

> 💡 如需预适配好的独立 Python 命令行工具（内置海纳医信 / 联影云影像 / 复旦中山 / TUI2 等实测支持），请前往配套 CLI 仓库：**[acshameless/ct-dicom-exporter-cli](https://github.com/acshameless/ct-dicom-exporter-cli)**。

---

## 一键安装 Skill（支持 `npx`）

### 方式一：使用通用 Agent Skills CLI（推荐）

支持 WorkBuddy、Claude Code、Codex、Antigravity 等主流工具：

```bash
npx skills add acshameless/ct-dicom-exporter
```

### 方式二：直接运行本仓库安装脚本（零依赖）

自动检测本机已安装的 AI 工具目录并写入 `cloud-pacs-adapt/SKILL.md`：

```bash
# 自动检测已安装的 AI 工具
npx github:acshameless/ct-dicom-exporter

# 指定安装目标（claude / codex / workbuddy / antigravity / all）
npx github:acshameless/ct-dicom-exporter --target workbuddy
npx github:acshameless/ct-dicom-exporter --target claude,codex
```

### 方式三：手动复制 `SKILL.md`

将 [`skills/cloud-pacs-adapt/`](skills/cloud-pacs-adapt/SKILL.md) 复制到对应工具的 skills 目录：

| AI 工具 | Skill 安装目录 |
| --- | --- |
| **WorkBuddy** | `~/.workbuddy-ai/skills/cloud-pacs-adapt/` |
| **Claude Code** | `~/.claude/skills/cloud-pacs-adapt/`（或项目内 `.claude/skills/cloud-pacs-adapt/`） |
| **Codex** | `~/.codex/skills/cloud-pacs-adapt/` |
| **Antigravity** | `~/.gemini/config/skills/cloud-pacs-adapt/` |

---

## 使用方式

1. 安装 `cloud-pacs-adapt` Skill；
2. 打开你的本地 AI 编程工具（WorkBuddy / Claude Code / Codex / Antigravity），直接发送你本人合法授权的医院云影像分享链接（有提取码时在运行脚本阶段安全输入）；
3. AI 会在本机分析公开只读接口、先验证单张无损切片，确认后再低并发导出全套 `.dcm` 原片；
4. 用 **Weasis / 3D Slicer / Horos / RadiAnt** 打开复核，用完后及时清理含会话凭据的临时脚本。

---

## 支持模态与平台架构全景

| 维度 | 说明 |
| --- | --- |
| **支持影像模态** | **CT、核磁共振（MRI/MR）、PET-CT（PT+CT 融合）、DR/CR（X光）、超声（US 单帧/多帧）、乳腺钼靶（MG）、DSA/XA** 等所有标准 DICOM 影像 |
| **原生直出型**（可直接无损导出） | 联影 uCloud / 联影云胶片（如泰康医疗、复旦中山）、汇医慧影（含短链 302 与历史 `anonymousLosslessPath` 回退）、TUI2 / Orthanc（需用户手动过验证，如厦大中山）、WADO-RS / DICOMweb（如飞图、OHIF 等） |
| **像素+标签组装型**（可无损组装） | 海纳医信（如北大肿瘤 / 北京 114 / 重庆 12320 等 `*.medicalimagecloud.com`） |
| **服务端渲染型**（如实止损） | 部分锐珂 Carestream、联众 eImage、东软睿影等仅向浏览器下发 8-bit 渲染图而不暴露原片的平台——Skill 会第一时间诚实告知，建议携带证件前往医院放射科/病案室拷盘 |

---

## 合规与安全底线

1. **仅限本人或法定监护人合法授权**：只处理你本人有权查阅、复制的个人医学影像，严禁枚举或访问他人数据。
2. **绝不破解或绕过任何验证**：不求解、不绕过图形/滑块/短信验证码、扫码登录或反机器人校验；遇到门禁须由用户本人在浏览器手动完成验证。
3. **官方渠道优先**：优先确认医院是否自带官方 DICOM 下载按钮，或携带证件前往放射科/病案室拷贝。
4. **低并发、只读、不伤系统**：默认 4～6 并发，硬上限 ≤ 10，内置 `429/Retry-After` 与 5xx 退避，绝不对医院服务器造成异常负载。
5. **不做医疗诊断**：本 Skill 仅用于本地留存原始 `.dcm` 文件，阅片与病情判断请务必以医院正式报告和主治医生为准。

---

## 仓库结构

```text
ct-dicom-exporter/
├── skills/
│   └── cloud-pacs-adapt/
│       └── SKILL.md       # 标准 Agent Skill（兼容 npx skills add）
├── bin/
│   └── cli.mjs            # 零依赖 npx 安装脚本
├── docs/                  # 官网静态文件（https://ct.shameless.top）
├── package.json
├── README.md
└── LICENSE
```
