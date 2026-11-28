# YouTube Comment Scraper (GUI)

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue?logo=python&logoColor=white)](https://www.python.org/)
[![GUI](https://img.shields.io/badge/GUI-PyQt5-41CD52?logo=qt&logoColor=white)](https://pypi.org/project/PyQt5/)
[![Platform](https://img.shields.io/badge/Platform-Windows-0078D6?logo=windows&logoColor=white)](#)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/sxj5649/youtube-comment-scraper?style=social)](https://github.com/sxj5649/youtube-comment-scraper)

[English](README.md) | [简体中文](README_ZH.md)

A lightweight, high-speed **YouTube & Shorts Comment Scraper** with a modern PyQt5 desktop GUI — **scrape and export YouTube comments to Excel, CSV, or JSON without an API key or daily quota limits**.

Built directly on YouTube's internal **InnerTube API** (`youtubei/v1/next`), it requires **no headless browser** (such as Selenium/Playwright) and extracts hundreds of comments in just seconds.

---

## 📸 Interface Preview

![YouTube Comment Scraper GUI](docs/screenshot_gui.png)

---

## ✨ Key Features

- **No API Key & No Quota Limit**: Bypasses the strict 10,000-unit daily quota of the official YouTube Data API v3 by querying the InnerTube JSON endpoint directly.
- **Universal URL Parsing**: Supports standard YouTube videos (`watch?v=...`), **YouTube Shorts** (`/shorts/...`), short links (`youtu.be/...`), live stream replays (`/live/...`), and raw 11-character video IDs.
- **Full Comments & Nested Replies (Threads)**:
  - Sort by **Top comments** or **Newest first**;
  - Optional **nested reply expansion** with automatic parent comment ID & author linking;
  - Built-in **Stop & Save** control to gracefully halt scraping at any time while saving all collected data.
- **Live Preview & Instant Filtering**:
  - Real-time preview table during scraping with instant keyword filtering (by author or comment text) and sortable columns (likes, replies).
- **One-Click Export to Excel / CSV / JSON**:
  - **Excel (`.xlsx`)**: Styled dual-sheet workbook featuring **Comment Details** (frozen header, auto-fitted columns, pinned/hearted badges) and **Video & Statistics Summary**;
  - **CSV (`.csv`)**: UTF-8 with BOM encoding for seamless display in Microsoft Excel;
  - **JSON (`.json`)**: Complete structured video metadata and comment records.
- **Flexible Network & Privacy Modes**:
  - Supports **Auto-detect System Proxy**, custom HTTP/HTTPS proxy, or direct connection;
  - Runs in **Anonymous Guest Mode** by default for public videos (safe, no login required), with an optional **Cookie Import** dialog for age-restricted or member-only videos.

---

## 🚀 Quick Start

### Option 1: Standalone Windows Executable (No Python Required)

Download the latest packaged `.zip` / `.exe` from the [**Releases**](https://github.com/sxj5649/youtube-comment-scraper/releases) page, extract it, and double-click to run.

### Option 2: Run from Source

Requires **Python 3.8+**.

```bash
git clone https://github.com/sxj5649/youtube-comment-scraper.git
cd youtube-comment-scraper
pip install -r requirements.txt
```

- **Windows (Recommended)**: Double-click `双击启动.bat` or `YouTube评论采集工具.pyw` to launch without a console window.
- **Command Line**:
  ```bash
  python main_gui.py
  ```

---

## 📁 Project Structure

```text
.
├── core_scraper.py              # InnerTube scraping engine & Excel/CSV/JSON exporters
├── main_gui.py                  # PyQt5 desktop GUI application
├── docs/screenshot_gui.png      # GUI preview screenshot
├── YouTube评论采集工具.pyw       # Windows console-free launcher
├── 双击启动.bat                  # Windows one-click batch launcher
├── requirements.txt             # Python dependencies
├── README.md                    # English documentation
├── README_ZH.md                 # Chinese documentation
├── 使用说明.md                   # Detailed Chinese user guide
└── LICENSE                      # MIT License
```

---

## 🤝 Contact & Connect

If you are interested in **Python automation, web scraping, AI tools, or building fun side projects**, feel free to connect with me on WeChat! Looking forward to meeting like-minded friends and developers.

<p align="left">
  <img src="docs/wechat_qr.png" width="220" alt="WeChat QR Code" />
</p>

*(Please mention **GitHub** when adding me!)*

---

## ⚠️ Disclaimer

This project is intended solely for educational purposes, technical research, and personal data analysis. Please comply with YouTube's Terms of Service, maintain reasonable request intervals, and do not use this tool for commercial abuse or unauthorized mass scraping.
