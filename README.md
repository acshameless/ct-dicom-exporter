# ct-dicom-exporter

快速、异步并发的开源命令行工具，用于将患者已获授权的在线云影像（Cloud PACS）CT 检查导出为标准 **DICOM Part-10 (`.dcm`)** 文件，方便使用 **3D Slicer / Horos / OsiriX / RadiAnt** 进行本地备份、复诊会诊与三维重建。

Fast async CLI tool to export authorized Cloud PACS CT studies into standard **DICOM Part-10 (`.dcm`)** files for personal backup, second opinions, and 3D reconstruction.

---

## Features / 核心特性

- **原生 16-bit 无损像素导出（默认 `--raw`）**：保留完整 CT 值（Hounsfield Units, HU）与空间几何标签（`PixelSpacing`、`SliceThickness`、`ImagePositionPatient`、`ImageOrientationPatient`），可直接用于三维重建与 3D Slicer。
- **高并发异步下载**：基于 `asyncio` + `aiohttp` + 信号量并发控制（默认 10 并发），数百层薄层 CT 约 1 分钟内完成。
- **断点续传与自动重试**：自动跳过已下载切片，支持指数退避重试与会话保活（`renewcacauth`）。
- **按序列筛选**：支持 `--list` 查看所有序列信息，以及 `--series 203,204` 只下载薄层纵隔/肺窗序列。
- **本地 DICOM 质检命令**：内置 `ct-dicom info <dir>` 一键检查切片数量、分辨率、层厚与 Z 轴覆盖范围。
- **模块化 Provider 架构**：通过继承 `BaseProvider` 可轻松扩展支持更多云影像平台。

---

## Supported Platforms / 支持平台

| Provider | Domains | Notes |
| --- | --- | --- |
| `hinacom`（海纳医信 miShare） | `*.medicalimagecloud.com`（含北京医学影像云平台等） | 支持分享链接 + 密码登录，支持全序列与无损 16-bit DICOM |

---

## Installation / 安装

推荐使用 `uv` 或 Python 3.10+ 虚拟环境：

```bash
git clone https://github.com/acshameless/ct-dicom-exporter.git
cd ct-dicom-exporter

# Using uv (recommended)
uv venv && source .venv/bin/activate
uv pip install -e .

# Or using pip
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
```

---

## Usage / 使用方法

### 1. 查看检查包含哪些序列（不下载）

```bash
ct-dicom download "https://bjsyxpt.medicalimagecloud.com:10808/ExamShare/ViewImage/<uuid>?v=0" \
  -p 123456 --list
```

### 2. 下载全部原生 16-bit DICOM 序列

```bash
ct-dicom download "https://bjsyxpt.medicalimagecloud.com:10808/ExamShare/ViewImage/<uuid>?v=0" \
  -p 123456 -o ./my_ct_dicom -c 12
```

### 3. 只下载指定薄层序列（例如纵隔薄层 + 肺窗薄层）

```bash
ct-dicom download "https://bjsyxpt.medicalimagecloud.com:10808/ExamShare/ViewImage/<uuid>?v=0" \
  -p 123456 -s 203,204 -o ./my_ct_thin
```

### 4. 检查本地 DICOM 文件夹几何信息

```bash
ct-dicom info ./my_ct_dicom/series_204_Med_iDose_3
```

---

## Architecture / 项目结构

```text
ct-dicom-exporter/
├── pyproject.toml
├── LICENSE
├── README.md
├── src/ct_dicom_exporter/
│   ├── cli.py                 # CLI 入口 (download / info)
│   ├── dicom_builder.py       # DICOM Part-10 组装、X-ImageFrame 回退与质检
│   └── providers/
│       ├── base.py            # BaseProvider 抽象基类
│       └── hinacom.py         # 海纳医信 miShare 异步并发下载器
└── tests/
    ├── test_dicom_builder.py
    └── test_providers.py
```

---

## Disclaimer / 免责声明

本工具仅用于帮助患者本人及家属备份**已获合法授权访问（拥有分享链接与访问密码）**的个人医学影像数据，用于转诊、会诊、个人健康档案留存或学术研究。请严格遵守当地法律法规、医疗数据隐私保护要求及各平台服务条款，切勿用于任何未经授权的访问或批量抓取行为。
