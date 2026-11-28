# YouTube Comment Scraper

[English](README.md) | [简体中文](README_ZH.md)

A lightweight, high-speed **YouTube Comment Scraper** with a modern PyQt5 GUI.  
Built directly on YouTube's internal **InnerTube API** (`youtubei/v1/next`), it requires **no headless browser** (such as Selenium/Playwright) and is **not bound by the strict daily quota limits** of the official YouTube Data API v3.

---

## ✨ Key Features

- **Universal URL Parsing**: Supports standard videos (`watch?v=...`), YouTube Shorts (`/shorts/...`), short links (`youtu.be/...`), live streams (`/live/...`), or raw 11-character video IDs.
- **Full Comments & Nested Replies**:
  - Supports sorting by **Top comments** or **Newest first**;
  - Optional **nested reply (thread) expansion** with automatic parent comment ID & author linking;
  - Built-in **Stop & Save** control to gracefully halt scraping at any time while keeping all collected data.
- **Live Preview & Instant Filtering**:
  - Real-time preview table during scraping with keyword filtering (by author or content) and sortable columns (likes, replies).
- **Multi-Format Export**:
  - **Excel (`.xlsx`)**: Styled dual-sheet workbook featuring **Comment Details** (frozen header, auto-fitted columns, hierarchy badges) and **Video & Statistics Summary**;
  - **CSV (`.csv`)**: UTF-8 with BOM encoding for seamless opening in Microsoft Excel;
  - **JSON (`.json`)**: Full structured metadata and comment records.
- **Flexible Network & Privacy Modes**:
  - Supports **Auto-detect System Proxy**, custom HTTP/HTTPS proxy, or direct connection;
  - Runs in **Anonymous Guest Mode** by default for public videos (safe, no login required), with an optional **Cookie Import** dialog for age-restricted or member-only videos.

---

## 🚀 Quick Start

### 1. Install Dependencies

Requires **Python 3.8+**.

```bash
pip install -r requirements.txt
```

### 2. Launch the Application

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
├── YouTube评论采集工具.pyw       # Windows console-free launcher
├── 双击启动.bat                  # Windows one-click batch launcher
├── requirements.txt             # Python dependencies
├── README.md                    # English documentation
├── README_ZH.md                 # Chinese documentation
├── 使用说明.md                   # Detailed Chinese user guide
└── LICENSE                      # MIT License
```

---

## ⚠️ Disclaimer

This project is intended solely for educational purposes, technical research, and personal data analysis. Please comply with YouTube's Terms of Service, maintain reasonable request intervals, and do not use this tool for commercial abuse or unauthorized mass scraping.
