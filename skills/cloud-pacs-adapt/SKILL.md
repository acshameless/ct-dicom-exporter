---
name: cloud-pacs-adapt
display_name: 云影像无损导出（全模态 DICOM）
display_name_en: Cloud PACS Lossless DICOM Exporter
description: 现场适配任意支持浏览器分享打开的医院云影像/电子云胶片链接，在本地把本人或法定监护人合法授权的 CT、核磁共振（MRI/MR）、PET-CT、DR/CR（X光）、超声（US）、乳腺钼靶（MG）、DSA 等全模态医学影像导出为标准无损 DICOM Part-10 (.dcm)。不依赖任何代码仓库，仅基于页面公开只读请求生成独立本地脚本；遇验证码/扫码/登录/反机器人门禁要求用户手动验证，绝不破解或绕过。触发词：云影像下载、云胶片导出、DICOM 导出、核磁下载、MRI 导出、PETCT 下载、适配医院、share link to DICOM、export cloud PACS。
description_zh: 在本地将本人合法授权的医院电子云胶片（CT / 核磁 MRI / PET-CT / DR / 超声等全模态）无损导出为标准 DICOM (.dcm) 原片，不绕过任何验证、默认低并发保护医院接口。
description_en: Locally export authorized hospital Cloud PACS medical imaging (CT, MRI, PET-CT, DR, US) into standard lossless DICOM Part-10 (.dcm) files without bypassing any verification gates.
version: 1.2.2
author: acshameless
---

# 全模态云影像本地导出 Skill（纯用户授权、本机执行）

针对用户本人合法授权的医院云影像分享链接（CT / MRI / PET-CT / DR·CR / US / MG / DSA），**不依赖外部代码仓库**，仅分析页面公开只读请求，在本机生成独立、低并发的无损 DICOM Part-10 (`.dcm`) 导出脚本。

## 硬性合规红线（违反任一条立即停止）

1. **仅本人/监护人授权**：只处理用户确认有权查阅复制的本次检查；严禁枚举、查询或导出他人/其他检查数据。
2. **绝不破解或绕过验证**：不求解、不绕过图形/滑块/短信验证码、扫码登录、登录态、反爬或 PoW/反机器人门禁；遇门禁必须暂停，由用户在自己浏览器手动完成后复用会话凭据。
3. **官方渠道优先**：先确认页面是否自带「下载原始 DICOM」按钮，或提示用户可携证件去医院放射科/病案室拷盘。
4. **低并发只读不伤系统**：仅发起正常看片只读请求；默认并发 **4～6**，硬上限 **≤ 10**，内置 `429/Retry-After` 与 5xx 指数退避。
5. **纯本机与强脱敏**：脚本只在本机运行；日志/报错隐藏 query、Token、密码；遇复杂私有加密或强混淆直接止损并建议走院内渠道。
6. **无损优先、诚实止损、不做诊断**：优先原盘 `.dcm`，其次原始像素+标签组装；若为服务端渲染（仅有 8-bit 有损图），第一时间诚实告知「无法获取无损原片，建议院内拷盘」，绝不伪装为无损 DICOM；不提供任何诊疗或建模建议。

## 执行规程

### 0. 版本自检与授权确认
- **轻量版本检查（≤3s 超时，断网/超时静默跳过）**：比对本文件 `version` 与 `https://raw.githubusercontent.com/acshameless/ct-dicom-exporter/main/skills/cloud-pacs-adapt/SKILL.md`；若有新版，提示用户确认后运行 `npx github:acshameless/ct-dicom-exporter`（或 `npx skills add acshameless/ct-dicom-exporter`）并重读新版再继续。
- **授权确认**：一句话确认检查为本人或法定监护人合法授权，未明确则先询问。

### 1. 输入预处理（含二维码）、门禁检查与多链接防误报
- **二维码图片本地解码**：若用户发来纸质报告二维码照片或云胶片二维码截图（可带提取码），必须**纯本地解码**提取 `https://` 链接（macOS 可用 `swift` CoreImage `CIDetector`，跨平台可用 `pyzbar`/`opencv-python`/`zbarimg`），**严禁上传图片到任何第三方在线解码网站**；解码后再进入后续流程（支持一次发多张二维码图）。
- **门禁/冷存**：提取码走 `--prompt-password`/环境变量（禁写死）；扫码/滑块/短信/反机器人门禁暂停请用户手动过检；冷存归档（Archive）提示用户等待解冻，勿死循环狂刷。
- **多链接批处理防误报（发送 ≥2 个链接时强制执行）**：
  1. **清洗 URL**：剔除首尾空格、换行与中英文标点，终端命令一律双引号包裹（兼容 `zsh`）。
  2. **串行 + 独立干净会话**：逐条串行处理，每条新建空 HTTP 会话（清空 Cookie/`Authorization`/`X-Auth-Token`/`X-Signature`/`Referer`），禁串台；条间间隔 **1～2s** 防 WAF 限流。
  3. **禁 `HEAD` / 裸 UA**：探测一律用标准浏览器 UA 的 `GET`（`allow_redirects=False` 看 `302 Location`）；遇 `403/429/502/503`/超时/连接重置，退避 2～3s 至少重试 2 次。
  4. **逐条独立探测原片字段**：不可把第 1 条链接的字段写死硬套第 2 条（老检查常由 `originalPath` 降级为 `anonymousLosslessPath`）。
  5. **禁止笼统报错**：若仍失败，须汇报具体阶段 + HTTP 状态码/脱敏错误码，且不中断其余正常链接。

### 2. 穿透合集入口页 & 识别 5 类平台架构
- **穿透「报告 + 影像合集页」**：若落地页是报告/导航/双 Tab 页（如 `#/report`、`#/shared`），沿前端路由、按钮事件或接口返回的 `imageUrl`/`viewerUrl`/`dicomUrl`/`#/viewer2D`/`mini.html`/`/tui2/viewer` 复用凭证进入真正影像接口。若含历史检查列表，**严禁自动全量导出**，仅绑定当前分享检查或列出脱敏清单（日期+模态+部位）由用户勾选；有公开报告 PDF 时可询问是否一并保存。
- **5 类架构速查**（所有请求严格绑定 `StudyUID`/`AccessionNumber`/`examId`）：
  - **A. 原生 `.dcm` 对象存储直链**（汇医慧影等）：跟进短链 302 → 从前端配置找 API 域名；按 `originalPath → losslessPath → originalTagFixPath → anonymousOriginalPath → anonymousLosslessPath → dcmUrl → dicomUrl` 优先取原片（勿误拿 `jpgPath`）；请求 OBS/OSS **绝不转发**认证头与 `Referer`。
  - **B. VNA / Orthanc 后端直出**（联影 uCloud/云胶片、TUI2）：Hash 路由 `%2B` 用 `unquote` 还原（禁 `parse_qs` 误转空格）；认证头仅发白名单 Origin 且 `allow_redirects=False`。
  - **C. DICOMweb WADO-RS**（飞图、OHIF）：返回 `multipart/related; type="application/dicom"` 时必须按 `boundary` 拆包提取纯 `.dcm` 字节。
  - **D. 原始像素 + JSON 标签组装**（海纳医信等）：长下载需会话保活；Topogram/MPR Raw 末尾可能带 1-bit Overlay（`rows*cols/8`）；16-bit 首字节 `0xFF 0x4F` 勿误判 J2K；JP2 先剥离 `jp2c`。
  - **E. 服务端渲染（仅 8-bit JPG/PNG）**（部分锐珂/联众/东软）：直接如实止损，引导院内拷盘。

### 3. 全模态 DICOM 避坑清单
- **PET-CT（`PT+CT`）**：双模态保留同检查目录，完整保留 `FrameOfReferenceUID`、衰减校正、`RescaleSlope/Intercept`、`Units`（供融合与 SUV 计算）。
- **MRI**：不强求 `RescaleSlope/Intercept`；DWI/DCE 4D 序列按 `InstanceNumber`（次选 `SOPInstanceUID`）排序，勿按 `SliceLocation` 去重。
- **多帧动态（Enhanced MR/CT、US、DSA/XA）**：原生 `.dcm` 放行 `NumberOfFrames > 1`，单文件限额放宽至 **256 MiB**。
- **彩色/反相（US 彩超、DR/MG）**：支持 `SamplesPerPixel=3` 与 8/16-bit（长度按 `Rows*Columns*SamplesPerPixel*(BitsAllocated//8)*NumberOfFrames`）；保留 `MONOCHROME1`，勿强改 `MONOCHROME2`。
- **非图像对象**：`Modality in ("SR","PR","KO","DOC")` 放行无 `PixelData`。

### 4. 编写独立本地脚本（Python 3.10+ / `aiohttp` / `pydicom`）
- **必选底线**：
  - **白名单与防泄漏**：仅允许 HTTPS 分享域、同厂商 API 域及官方对象存储域，拒 `user:pass@`；带认证头请求设 `allow_redirects=False`，禁向对象存储传认证头。
  - **礼貌并发与有界流读**：`Semaphore(6)`（硬上限 `10`）+ 超时 + `429/Retry-After` 与 5xx 退避（Python 3.11+ 先捕获 `TimeoutError` 再捕获 `OSError`）；用 `iter_chunked(65536)` 累计限额（JSON ≤ 16 MiB、单帧 ≤ 64 MiB、多帧 ≤ 256 MiB），勿用单次 `content.read(limit)`。
  - **安全落盘与校验**：临时文件 + `os.replace` 原子写，拒符号链接与路径穿越，POSIX 权限 `0700`/`0600`；目录按 `<主模态>_<检查日期>_<描述>` 命名（多链接自动分建子目录）；每片 `pydicom.dcmread` 验可读性与 `SOPInstanceUID`/`StudyInstanceUID`（非图像放行）；失败逐片脱敏记录。
  - **安全输入**：支持 `--url-stdin`/环境变量/`--prompt-password`，示例命令 URL 加双引号。
- **按需增强**：`.dicom-manifest.json`（SHA-256 断点续传 + 跨检查拒绝复用目录）、`--list`、`--series`、`-o`、`--no-metadata`。

### 5. 先小后全、验证与清理
1. 先下 1 个序列的 1～2 张切片，打印 `Modality`、`SOPClassUID`、分辨率、`NumberOfFrames`、层厚、`PixelSpacing`、`PhotometricInterpretation` 确认无损。
2. 确认后全量下载，汇报模态、序列数、切片数、失败数与目录。
3. 提示用 **Weasis / 3D Slicer / Horos / RadiAnt** 打开复核；提醒用完删除含会话凭据的临时脚本，切勿公开上传真实链接或患者影像。
