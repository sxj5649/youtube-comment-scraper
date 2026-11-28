# YouTube Comment Scraper (YouTube 评论全量采集工具)

[English](README.md) | [简体中文](README_ZH.md)

一个轻量、高速、带图形化界面的 **YouTube 评论全量采集工具**。  
基于 YouTube InnerTube 内部协议直连采集，无需启动庞大的无头浏览器，也不受官方 Data API v3 每日配额限制。

---

## ✨ 核心特性

- **全链接格式自适应**：支持标准视频 (`watch?v=...`)、Shorts 短视频、分享短链接 (`youtu.be/...`)、直播回放 (`live/...`) 及 11 位视频 ID。
- **主评论 + 楼中楼全量采集**：
  - 支持按 **最热门评论 (Top)** 或 **最新评论 (Newest)** 排序采集；
  - 支持一键展开每条主评论下的二级楼中楼回复，并自动关联父评论 ID 与回复对象；
  - 支持随时点击【停止并保存】，安全落盘已采集到的所有数据。
- **实时预览与筛选**：边采边预览，支持关键词实时过滤及按获赞数、回复数表头排序。
- **多格式一键导出**：
  - **Excel (`.xlsx`)**：包含【评论明细】与【视频与统计概况】双 Sheet，带样式美化、自动列宽与冻结首行；
  - **CSV (`.csv`)**：UTF-8 with BOM，Excel 双击打开不乱码；
  - **JSON (`.json`)**：包含完整视频元数据及结构化评论列表。
- **灵活的网络与安全设置**：
  - 支持自动检测 Windows 系统代理、手动指定代理地址或直连；
  - 默认使用**匿名访客模式**（无需登录即可采集公开视频），仅针对年龄限制或会员视频提供可选 Cookie 导入弹窗。

---

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 启动工具

- **方式一（Windows 推荐）**：直接双击 `双击启动.bat` 或 `YouTube评论采集工具.pyw`（无控制台黑窗直接弹出界面）。
- **方式二（命令行）**：
  ```bash
  python main_gui.py
  ```

---

## 📁 项目结构

```text
.
├── core_scraper.py              # InnerTube 核心采集引擎与 Excel/CSV/JSON 导出模块
├── main_gui.py                  # PyQt5 现代图形界面主程序
├── YouTube评论采集工具.pyw       # Windows 无黑窗启动入口
├── 双击启动.bat                  # Windows 一键启动批处理
├── requirements.txt             # Python 依赖清单
├── README.md                    # 英文说明文档
├── README_ZH.md                 # 中文说明文档
├── 使用说明.md                   # 中文详细使用指南
└── LICENSE                      # MIT 开源协议
```

---

## ⚠️ 免责声明

本项目仅供学习、技术交流与个人数据分析研究使用。请遵守目标平台的服务条款（Terms of Service），合理控制请求频率，切勿用于任何商业滥用或违规用途。
