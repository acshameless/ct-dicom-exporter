---
name: cloud-pacs-adapt
display_name: 云影像无损导出（全模态 DICOM）
display_name_en: Cloud PACS Lossless DICOM Exporter
description: 现场适配任意支持浏览器分享打开的医院云影像/电子云胶片链接，在本地把本人或法定监护人合法授权的 CT、核磁共振（MRI/MR）、PET-CT、DR/CR（X光）、超声（US）、乳腺钼靶（MG）、DSA 等全模态医学影像导出为标准无损 DICOM Part-10 (.dcm)。不依赖任何特定代码仓库，仅基于用户授权的分享链接与页面公开只读请求生成独立本地脚本。遇到图形/滑块/短信验证码、扫码登录或反机器人门禁时，要求用户手动验证，绝不破解或绕过。触发词：云影像下载、云胶片导出、DICOM 导出、核磁下载、MRI 导出、PETCT 下载、适配医院、share link to DICOM、export cloud PACS。
description_zh: 在本地将本人合法授权的医院电子云胶片（CT / 核磁 MRI / PET-CT / DR / 超声等全模态）无损导出为标准 DICOM (.dcm) 原片，不绕过任何验证、默认低并发保护医院接口。
description_en: Locally export authorized hospital Cloud PACS medical imaging (CT, MRI, PET-CT, DR, US) into standard lossless DICOM Part-10 (.dcm) files without bypassing any verification gates.
version: 1.2.3
author: acshameless
---

# 全模态云影像本地导出适配 Skill（纯用户授权、本地执行）

本 Skill 让 AI 助手在**不依赖任何现成下载器或代码仓库**的前提下，针对**用户本人合法授权的单个医院云影像分享链接**（支持 **CT、核磁共振 MRI/MR、PET-CT、DR/CR、超声 US、乳腺钼靶 MG、DSA/XA** 等一切可在浏览器打开的云胶片），分析该页面的公开只读接口，并生成一个独立、低并发、可在本机运行的无损 DICOM 导出脚本。

## 运行方式（隐私不出本机）

在 **WorkBuddy / Claude Code / Codex / Antigravity** 等本地编程 Agent 中安装本 Skill 后，分析与下载均在用户本机执行，影像与凭据不经过任何第三方服务器（密码/提取码仍建议通过交互提示或环境变量安全输入）。

## 安装方式（任选其一）

- **通用一键安装（推荐）**：
  ```bash
  npx skills add acshameless/ct-dicom-exporter
  ```
- **直接通过 GitHub 运行本仓库安装器**：
  ```bash
  npx github:acshameless/ct-dicom-exporter
  ```
- **手动安装**：
  - **WorkBuddy**：将 `skills/cloud-pacs-adapt/` 复制到 `~/.workbuddy-ai/skills/cloud-pacs-adapt/`
  - **Claude Code**：复制到 `~/.claude/skills/cloud-pacs-adapt/`（或项目内 `.claude/skills/cloud-pacs-adapt/`）
  - **Codex**：复制到 `~/.codex/skills/cloud-pacs-adapt/`
  - **Antigravity**：复制到 `~/.gemini/config/skills/cloud-pacs-adapt/`

## 硬性合规红线（必须逐条遵守，违反即停止）

1. **仅本人/监护人授权**：只处理用户明确确认属于本人或法定监护人合法授权的这一份检查；禁止枚举、查询或导出其他患者或其他检查的数据。
2. **绝不破解或绕过任何验证**：不得求解、自动化或绕过图形验证码、滑块拼图、短信/邮箱验证码、扫码登录、登录态、反爬虫或 PoW/反机器人校验。遇到门禁必须暂停，要求用户本人在自己的浏览器手动完成验证，仅复用其验证后的会话凭据。
3. **官方渠道优先**：先确认平台是否自带「下载原始 DICOM」按钮，或提醒用户可携带证件前往医院**放射科 / 病案室**拷贝原始光盘/数据。
4. **低并发、只读、不伤系统**：只发起正常看片所需的只读请求；默认并发 **4～6**，硬上限 **≤ 10**，内置 `429 / Retry-After` 与 5xx 指数退避，绝不对医院服务器造成异常负载。
5. **纯本地、强脱敏**：脚本只运行在用户本机；日志、进度与报错必须隐藏 query、Token、密码；若医院或平台方对自动化访问有限制或遇复杂私有签名/强混淆，不强行破解，直接停止并提示走院内官方渠道。
6. **无损优先、诚实标注、不做诊断**：优先原盘 `.dcm`；其次原始像素 + 标签组装标准 Part-10；若平台为服务端渲染（仅有 8-bit 有损 JPG/PNG 压缩图），必须**第一时间诚实告知「浏览器端无法获取无损原始 DICOM，建议去医院放射科/病案室拷盘」**，绝不把有损图伪装成无损 DICOM；不提供任何诊疗或建模建议。

## 执行规程

### 第 0 步 · 启动版本自检与授权确认

1. **轻量版本检查（3 秒超时，失败静默跳过）**：
   - 核对当前 `SKILL.md` 顶部的 `version` 与官方仓库最新版本（`https://raw.githubusercontent.com/acshameless/ct-dicom-exporter/main/skills/cloud-pacs-adapt/SKILL.md`）；
   - 若远端有更高版本，先提示用户「发现新版本 `vX.Y.Z`（当前 `v1.2.0`），是否立即更新？」，用户确认后执行对应更新命令（如 `npx github:acshameless/ct-dicom-exporter --target workbuddy` 或 `npx skills add acshameless/ct-dicom-exporter`），并重新读取新版 `SKILL.md` 后再继续；
   - 若网络不通或超时（> 3 秒），直接跳过不阻塞当前任务。
2. **授权确认**：用一句话确认：这份检查是否为本人或法定监护人合法授权？未明确则先询问再继续。

### 第 1 步 · 输入预处理（含二维码）、门禁与冷存状态检查

检查用户输入与分享链接，确认是否为二维码图片，以及是否存在提取码、扫码登录、短信验证码、图形/滑块验证码、反机器人门禁或历史检查归档解冻提示：

- **二维码照片 / 截图输入**：若用户提供的是纸质报告二维码拍照或云胶片二维码截图（可附带提取码），必须**纯本地离线解码**提取其中的 `https://` 链接（macOS 可用 `swift` 调用 CoreImage `CIDetector`，跨平台可用 `pyzbar` / `opencv-python` / `zbarimg`），**严禁把二维码图片上传到任何第三方在线解码网站**；解码后再按正常链接流程执行（支持一次发多张二维码图片）。
- **仅需提取码**：运行脚本时通过交互输入（`--prompt-password`）或环境变量提供，禁止写死在代码或命令行历史中。
- **需要手动验证**：立即暂停，说明用户在浏览器中需要完成的操作，等用户手动验证完成后再复用其已验证的页面 URL / 会话凭据。绝不尝试自动破解。
- **冷存归档（Archive / Cold Storage）**：老检查若返回「正在解冻/加载，请稍后再试」，不要死循环狂刷，明确提示用户等待医院后台解冻后再运行。

### 第 1.5 步 · 多链接批处理与「防误报不能访问」规程（极其重要）

当用户一次发送 **2 个或多个分享链接**时，**严禁并发探测、严禁共用会话、严禁单次探测失败就轻率宣判「链接不能访问」**！必须严格逐条执行以下 5 条防误报规则：

1. **URL 清洗与独立提取**：先剔除每条链接首尾可能粘连的空格、换行、中文/英文标点（`，。；、)）】>`）与不可见字符，再逐条放入数组；命令行中每个 URL 必须用双引号包裹（防止 macOS `zsh` 解析 `?` / `#` 报错）。
2. **串行处理 + 独立干净会话**：逐条链接**串行**完成「解析 → 鉴权 → 导出」，每条链接必须新建独立的 HTTP 会话（清空 Cookie / `Authorization` / `X-Auth-Token` / `X-Signature` / `Referer`），**绝对禁止把第 1 个链接的会话头或 Cookie 串台带给第 2 个链接**；两条链接之间间隔 **1～2 秒**，避免瞬时并发触发医院 WAF 限流/封禁。
3. **禁止用 `HEAD` 或裸 UA 探测**：很多医院短链网关（如天翼云/阿里云 WAF）会拒绝 `HEAD` 请求或默认 `curl`/`python-urllib` UA。探测一律使用标准浏览器 `User-Agent` 的 **`GET` 请求**（`allow_redirects=False` 检查 `302 Location`）；遇到 `403` / `429` / `502` / `503` / 连接重置 / 超时时，**必须退避 2～3 秒至少重试 2 次**。
4. **每条链接独立字段探测（防新老检查差异误报）**：同一家医院的不同日期检查返回字段可能不同（例如新检查原片在 `originalPath`，老检查 `originalPath` 为 `null`、原片在 `anonymousLosslessPath`）。**绝不可把第 1 条链接探测到的字段名写死硬套到第 2 条链接**，必须对每条链接独立按优先级探测全部候选无损字段。
5. **宣判「无法访问」前的强制自查**：若某条链接最终仍失败，必须向用户如实汇报**具体失败阶段 + HTTP 状态码 / 脱敏错误码**（如「短链 302 成功，但 `findExamInfo` 返回状态码 `XXX`」或「返回 404 已过期」），**不得笼统回复「该链接不能访问」**；同时不得因为其中 1 条链接失败就中断其余正常链接的导出。

### 第 2 步 · 穿透「报告 + 影像合集入口页」并分析公开浏览请求

很多医院分享链接并非直接进入阅片器，而是先打开一个**「检查报告 + 电子胶片 + 原始影像」合集入口页**（需再点击「查看影像 / 2D 影像 / 云胶片」才会进入真正的看片页）。分析时按以下顺序推进：

0. **先识别并穿透合集入口页（Report + Image Hub）**：
   - 若落地页是报告详情页、微信 H5 卡片页或导航页（如 `#/report`、`#/shared`、报告+胶片双 Tab 页），**不要停留在入口页就误判「没有影像接口」**；
   - 查看入口页接口返回值与前端路由/按钮事件，找出「查看影像 / 2D 影像 / 云胶片」的实际跳转地址或字段（如 `imageUrl` / `viewerUrl` / `dicomUrl` / `#/viewer2D` / `mini.html` / `/tui2/viewer`），并复用该入口页签发的临时会话凭证进入真正的影像查看接口；
   - **合集多检查防越权**：若入口页同时列出「历史检查列表」或多项检查，**严禁自动全量导出所有历史检查**——默认只绑定当前分享对应的那一项检查；若无法唯一确定或用户想下多项，须先向用户展示脱敏清单（检查日期 + 模态 + 部位），由用户明确勾选后再逐条下载。
   - 若用户同时需要该合集页自带的官方 PDF 检查报告，可顺带询问是否一并保存（仅在页面自带公开报告 PDF 接口时）。

随后仅查看浏览器正常打开影像页时的公开 HTML、前端配置/脚本与同站只读接口，快速归类：

1. **模式 A · 原生 `.dcm` 对象存储直链**（如汇医慧影、部分区域影像云）：
   - 先检查短链是否 `302 Location` 跳转到同厂商查看器，再从前端配置找到实际 API 域名；
   - 实例 JSON 中按优先级寻找原生无损字段：`originalPath` → `losslessPath` → `originalTagFixPath` → `anonymousOriginalPath` → `anonymousLosslessPath` → `dcmUrl` → `dicomUrl`（历史老检查常仅保留匿名无损字段），切勿误拿 `jpgPath` 缩略图；
   - 请求官方对象存储（OBS/OSS）时**绝不转发**医院 Token / Cookie / `Referer`。
2. **模式 B · VNA / Orthanc 后端原生 `.dcm` 接口**（如联影 uCloud / 联影云胶片、TUI2）：
   - 注意 Hash 路由（如 `/film/#/shared?code=...`）中 Base64 字符 `%2B`（`+`）必须用 `unquote` 还原而不能被 `parse_qs` 误转成空格；
   - 若前端同时依赖 `Authorization` 与 `Cookie`，仅向白名单 Origin 发送且 `allow_redirects=False`。
3. **模式 C · 标准 DICOMweb（WADO-RS / WADO-URI / QIDO-RS）**（如飞图、OHIF/Cornerstone3D 架构）：
   - WADO-RS 常返回 `multipart/related; type="application/dicom"`，**必须先按 `boundary` 拆包提取纯 `.dcm` 字节**，绝不能把 HTTP multipart 头直接写进 `.dcm` 文件。
4. **模式 D · 原始像素流 + 独立 JSON 标签组装**（如海纳医信及同类平台）：
   - 注意长下载需会话保活；Topogram/MPR Raw 像素末尾可能附带 1-bit Overlay 平面（`rows*cols/8` 字节）；16-bit 原始像素首字节恰好为 `0xFF 0x4F` 时不可误判为 J2K；JP2 容器需先剥离 `jp2c` 盒再封装。
5. **模式 E · 服务端实时渲染（仅下发 8-bit 窗宽窗位 JPG/PNG/WebP）**（如部分锐珂、联众、东软睿影纯服务端渲染视图）：
   - 浏览器端根本没有原始 DICOM / HU 像素数据，**直接如实止损**，提醒用户走医院放射科/病案室拷贝原始光盘。
6. **通用约束**：所有请求必须严格绑定到当前分享对应的 `StudyUID` / `AccessionNumber` / `examId`，防止串号；遇复杂私有加密或强混淆直接止损。

### 第 3 步 · 全模态 DICOM 避坑清单（CT / MRI / PET-CT / DR / US / MG / DSA）

不同影像模态差异巨大，**切勿按 CT 单一假设写死校验逻辑**：

- **PET-CT（`PT` + `CT` 双模态混合）**：同一次检查常同时包含 `CT` 和 `PT` 序列，必须保留在同一个检查目录下，且完整保留 `FrameOfReferenceUID`、`RadiopharmaceuticalInformationSequence`、`DecayCorrection`、`RescaleSlope`/`RescaleIntercept`、`Units`（如 `BQML`），否则无法做 PET-CT 融合与 SUV 计算。
- **核磁共振（MRI / MR）**：
  - 很多 MR 序列**没有** `RescaleSlope`/`RescaleIntercept`，不可强制要求；
  - DWI（多 b 值）或 DCE 动态增强（4D）序列中不同切片可能有相同 `SliceLocation`，排序须用 `InstanceNumber`（其次 `SOPInstanceUID`），切勿按 `SliceLocation` 去重。
- **多帧动态影像（Enhanced MR/CT、超声 US 动态切面、DSA/XA 造影电影）**：
  - 原生 `.dcm` 直出时必须**允许 `NumberOfFrames > 1`**，单文件体积上限需适当放宽至 **256 MiB**（防止大动态 DICOM 被截断）。
- **彩色与反相灰度（US 彩超、PET 伪彩、DR/CR/乳腺钼靶 MG）**：
  - 彩色图像常见 `SamplesPerPixel = 3`（`RGB` / `YBR_FULL` / `YBR_FULL_422`）或 8-bit，自组装像素长度必须按 `Rows * Columns * SamplesPerPixel * (BitsAllocated // 8) * NumberOfFrames` 计算，不能写死 `* 2`；
  - DR/MG 常为 `MONOCHROME1`（白底黑骨）且分辨率可达 `4096×4096`，必须原样保留 `PhotometricInterpretation`，绝不可硬改为 `MONOCHROME2`。
- **非图像 DICOM 对象（剂量报告 `SR`、标注 `PR`、关键图像 `KO`、封装 PDF `DOC`）**：
  - 允许无 `PixelData`，校验时对 `Modality in ("SR", "PR", "KO", "DOC")` 或对应 SOPClassUID 放行。

### 第 4 步 · 编写独立本地脚本（推荐 Python 3.10+ / `aiohttp` / `pydicom`）

**必选安全底线（每次必须包含）**：
- **HTTPS + 严格白名单**：仅允许分享域名、同厂商查看器/API 域名及官方对象存储域名，拒绝非 HTTPS、未知主机、带 `user:pass@` 的 URL；所有携带认证头的请求设置 `allow_redirects=False`，绝不向对象存储转发认证头。
- **礼貌并发与有界响应**：`asyncio.Semaphore`（默认 `6`，硬上限 `10`）+ connect/read/total 超时 + `429`/`Retry-After` 与 5xx 指数退避（注意 Python 3.11+ 中 `TimeoutError` 须先于 `OSError` 捕获）；使用流式分块读取（`iter_chunked(65536)` 累计计数，避免单次 `content.read(limit)` 截断大 JSON）限制响应体上限（JSON ≤ 16 MiB，单帧 ≤ 64 MiB，多帧动态影像 ≤ 256 MiB）。
- **安全落盘与校验**：临时文件 + `os.replace` 原子写入，拒绝符号链接与路径穿越，POSIX 下目录 `0700` / 文件 `0600`；目录命名按 `<主模态小写>_<检查日期>_<描述>`（如 `ct_20261224_CT_Chest`、`mr_20261110_头颅平扫`、`petct_20261201_全身`），多链接写入同一父目录时自动分建子目录防止混淆；每片用 `pydicom.dcmread` 校验可读性与 `SOPInstanceUID`/`StudyInstanceUID`（非图像对象放行）；逐片记录失败原因并脱敏。
- **安全输入**：支持 `--url-stdin` / 环境变量 / `--prompt-password`（避免含 `access_token` 的 URL 进入 shell 历史）；示例命令中的 URL 一律用双引号包裹（兼容 macOS `zsh`）。

**按需增强（脚本长度允许时加入）**：
- `.dicom-manifest.json`（SHA-256 + 序列号 + UID）可校验断点续传，切换检查时拒绝复用同一目录；
- `--list`（仅看序列）、`--series`（按序列下载）、`-o`（自定义目录）、`--no-metadata`。

### 第 5 步 · 先小后全、验证交付

1. **先验单张**：先只下 1 个序列的前 1～2 张切片，用 `pydicom` 打印 `Modality`、`SOPClassUID`、分辨率、`NumberOfFrames`、层厚、`PixelSpacing`、`PhotometricInterpretation` 确认无损正确。
2. **全量导出**：确认后再下载全部序列，汇总模态、序列数、切片总数、失败数与输出目录。
3. **复核与清理提醒**：提示用户用 **Weasis / 3D Slicer / Horos / RadiAnt** 打开复核（PET-CT 融合推荐 3D Slicer / Weasis）；提醒用完后及时删除含会话凭据的临时脚本，切勿将真实链接、提取码或患者影像上传到任何公开渠道。
