# YouTube 评论全量采集工具 (YouTube Comment Scraper)

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue?logo=python&logoColor=white)](https://www.python.org/)
[![GUI](https://img.shields.io/badge/GUI-PyQt5-41CD52?logo=qt&logoColor=white)](https://pypi.org/project/PyQt5/)
[![Platform](https://img.shields.io/badge/Platform-Windows-0078D6?logo=windows&logoColor=white)](#)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/sxj5649/youtube-comment-scraper?style=social)](https://github.com/sxj5649/youtube-comment-scraper)

[English](README.md) | [简体中文](README_ZH.md)

一个轻量、高速、带现代图形化界面的 **YouTube / Shorts 评论全量采集工具** —— **无需 API 密钥、无需启动无头浏览器、无每日配额限制，一键导出 YouTube 评论到 Excel / CSV / JSON**。

基于 YouTube InnerTube 内部协议（`youtubei/v1/next`）直连采集，秒级抓取主评论及二级楼中楼回复。

---

## 📸 界面预览

![YouTube Comment Scraper GUI](docs/screenshot_gui.png)

---

## ✨ 核心特性

- **无需 API 密钥 & 无配额限制**：绕开官方 YouTube Data API v3 每天 10,000 单位的严格配额限制，直接通过内部协议轻量高速拉取。
- **全链接格式自适应**：支持标准视频 (`watch?v=...`)、**YouTube Shorts 短视频**、分享短链接 (`youtu.be/...`)、直播回放 (`live/...`) 及 11 位视频 ID。
- **主评论 + 楼中楼全量采集**：
  - 支持按 **最热门评论 (Top)** 或 **最新评论 (Newest)** 排序采集；
  - 支持一键展开每条主评论下的**二级楼中楼回复**，并自动关联父评论 ID 与回复对象；
  - 支持随时点击【停止并保存】，安全落盘已采集到的所有数据。
- **实时预览与筛选**：边采边预览，支持关键词实时过滤及按获赞数、回复数表头排序。
- **多格式一键导出**：
  - **Excel (`.xlsx`)**：包含【评论明细】（带置顶/红心标记、冻结首行、自动列宽）与【视频与统计概况】双 Sheet；
  - **CSV (`.csv`)**：UTF-8 with BOM，Excel 双击打开不乱码；
  - **JSON (`.json`)**：包含完整视频元数据及结构化评论列表。
- **灵活的网络与安全设置**：
  - 支持自动检测 Windows 系统代理、手动指定代理地址或直连；
  - 默认使用**免登录匿名访客模式**（无需 Cookie 即可采集公开视频，安全无账号风险），仅针对年龄限制或会员视频提供可选 Cookie 导入弹窗。

---

## 🚀 快速开始

### 方式一：下载 Windows 免安装版（无需安装 Python）

前往仓库右侧 [**Releases**](https://github.com/sxj5649/youtube-comment-scraper/releases) 页面下载打包好的压缩包，解压后直接双击运行即可。

### 方式二：从源码运行

需要 **Python 3.8+**。

```bash
git clone https://github.com/sxj5649/youtube-comment-scraper.git
cd youtube-comment-scraper
pip install -r requirements.txt
```

- **Windows（推荐）**：直接双击 `双击启动.bat` 或 `YouTube评论采集工具.pyw`（无控制台黑窗直接弹出界面）。
- **命令行**：
  ```bash
  python main_gui.py
  ```

---

## 📁 项目结构

```text
.
├── core_scraper.py              # InnerTube 核心采集引擎与 Excel/CSV/JSON 导出模块
├── main_gui.py                  # PyQt5 现代图形界面主程序
├── docs/screenshot_gui.png      # 图形界面预览截图
├── YouTube评论采集工具.pyw       # Windows 无黑窗启动入口
├── 双击启动.bat                  # Windows 一键启动批处理
├── requirements.txt             # Python 依赖清单
├── README.md                    # 英文说明文档
├── README_ZH.md                 # 中文说明文档
├── 使用说明.md                   # 中文详细使用指南
└── LICENSE                      # MIT 开源协议
```

---

## 🤝 联系作者 · 结识同道

如果你也对 **Python 自动化、数据采集、AI 工具开发或折腾有趣的小项目** 感兴趣，欢迎扫码加我微信，期待结识更多志同道合的朋友一起交流、探讨想法！

<p align="left">
  <img src="docs/wechat_qr.png" width="220" alt="微信二维码" />
</p>

*（添加好友时请备注：**GitHub**，方便认识～）*

---

## ⚠️ 免责声明

本项目仅供学习、技术交流与个人数据分析研究使用。请遵守目标平台的服务条款（Terms of Service），合理控制请求频率，切勿用于任何商业滥用或违规用途。
