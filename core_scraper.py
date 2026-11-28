# -*- coding: utf-8 -*-
"""
YouTube 评论全量采集核心引擎 (基于 InnerTube 内部接口)
支持普通视频、Shorts、youtu.be 短链接与裸视频 ID，支持楼中楼回复采集与多格式导出。
"""

import csv
import json
import os
import re
import threading
import time
import urllib.request
from datetime import datetime
from typing import Callable, Dict, List, Optional, Tuple

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
import requests


DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Accept-Encoding": "gzip, deflate",
}


def extract_video_id(url_or_id: str) -> Optional[str]:
    """从各种格式的 YouTube 链接或直接 ID 中提取 11 位视频 ID。"""
    text = (url_or_id or "").strip()
    if not text:
        return None

    # 直接是 11 位 ID
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", text):
        return text

    patterns = [
        r"(?:v=|\/v\/|youtu\.be\/|\/embed\/|\/shorts\/|\/live\/)([A-Za-z0-9_-]{11})",
        r"watch\?.*?v=([A-Za-z0-9_-]{11})",
    ]
    for pat in patterns:
        m = re.search(pat, text)
        if m:
            return m.group(1)
    return None


def sanitize_filename(name: str, max_len: int = 60) -> str:
    """清理文件名中的非法字符并限制长度。"""
    cleaned = re.sub(r'[\\/:*?"<>|\r\n\t]+', "_", name or "").strip(" ._")
    if not cleaned:
        cleaned = "YouTube视频"
    return cleaned[:max_len].strip()


def parse_cookies(raw_cookie: str) -> Dict[str, str]:
    """
    解析浏览器导出的 JSON 格式 Cookie 或标准分号分隔 Cookie 字符串。
    返回适合 requests 使用的 dict。
    """
    text = (raw_cookie or "").strip()
    if not text:
        return {}

    if text.startswith("[") or text.startswith("{"):
        try:
            data = json.loads(text)
            if isinstance(data, list):
                return {
                    str(c["name"]): str(c["value"])
                    for c in data
                    if isinstance(c, dict) and "name" in c and "value" in c
                }
            if isinstance(data, dict):
                return {str(k): str(v) for k, v in data.items()}
        except json.JSONDecodeError:
            pass

    cookie_dict = {}
    for pair in text.split(";"):
        if "=" in pair:
            k, v = pair.split("=", 1)
            k, v = k.strip(), v.strip()
            if k:
                cookie_dict[k] = v
    return cookie_dict


def build_proxies(proxy_mode: str, custom_proxy: str = "") -> Optional[Dict[str, str]]:
    """
    构造 requests 使用的代理配置：
    - 'auto': 读取 Windows 系统代理
    - 'custom': 使用手动指定的代理地址
    - 'none': 禁用代理直连
    """
    if proxy_mode == "none":
        return {"http": None, "https": None}

    if proxy_mode == "custom":
        addr = (custom_proxy or "").strip()
        if not addr:
            return None
        if "://" not in addr:
            addr = f"http://{addr}"
        return {"http": addr, "https": addr}

    # auto: 尝试读取系统代理
    sys_proxies = urllib.request.getproxies()
    if sys_proxies:
        http_p = sys_proxies.get("http") or sys_proxies.get("https")
        https_p = sys_proxies.get("https") or sys_proxies.get("http")
        res = {}
        if http_p:
            res["http"] = http_p if "://" in http_p else f"http://{http_p}"
        if https_p:
            res["https"] = https_p if "://" in https_p else f"http://{https_p}"
        if res:
            return res
    return None


def _parse_int(val) -> int:
    """安全转换点赞/回复数字，兼容逗号及中英文单位（K/万）。"""
    if isinstance(val, int):
        return val
    s = str(val or "0").strip().replace(",", "")
    if not s:
        return 0
    try:
        if "万" in s:
            return int(float(s.replace("万", "")) * 10000)
        if s.upper().endswith("K"):
            return int(float(s[:-1]) * 1000)
        if s.upper().endswith("M"):
            return int(float(s[:-1]) * 1000000)
        return int(float(s))
    except (ValueError, TypeError):
        return 0


def _extract_runs_text(obj: dict) -> str:
    """提取 runs 数组拼接文本或 simpleText。"""
    if not isinstance(obj, dict):
        return ""
    if "simpleText" in obj:
        return str(obj["simpleText"])
    runs = obj.get("runs")
    if isinstance(runs, list):
        return "".join(str(r.get("text", "")) for r in runs if isinstance(r, dict))
    return ""


class YouTubeCommentScraper:
    """基于 InnerTube API 的轻量级 YouTube 评论采集器。"""

    def __init__(
        self,
        proxies: Optional[Dict[str, str]] = None,
        cookies: Optional[Dict[str, str]] = None,
        delay: float = 0.35,
        timeout: int = 15,
    ):
        self.session = requests.Session()
        self.session.headers.update(DEFAULT_HEADERS)
        if cookies:
            self.session.cookies.update(cookies)
        self.proxies = proxies
        self.delay = max(0.0, float(delay))
        self.timeout = timeout

    def _get(self, url: str) -> str:
        resp = self.session.get(url, proxies=self.proxies, timeout=self.timeout)
        resp.raise_for_status()
        return resp.text

    def _post_next(self, api_key: str, client_version: str, token: str, video_id: str) -> dict:
        endpoint = f"https://www.youtube.com/youtubei/v1/next?key={api_key}"
        payload = {
            "context": {
                "client": {
                    "clientName": "WEB",
                    "clientVersion": client_version,
                    "hl": "zh-CN",
                    "gl": "US",
                }
            },
            "continuation": token,
        }
        headers = {
            "Content-Type": "application/json",
            "Origin": "https://www.youtube.com",
            "Referer": f"https://www.youtube.com/watch?v={video_id}",
        }
        resp = self.session.post(
            endpoint, json=payload, headers=headers, proxies=self.proxies, timeout=self.timeout
        )
        resp.raise_for_status()
        return resp.json()

    @staticmethod
    def _find_comment_section_token(yt_data: dict) -> Optional[str]:
        """精确查找评论区 sectionIdentifier='comment-item-section' 或 targetId='comments-section' 内的 token。"""
        stack = [yt_data]
        while stack:
            node = stack.pop()
            if isinstance(node, dict):
                if (
                    node.get("sectionIdentifier") == "comment-item-section"
                    or node.get("targetId") == "comments-section"
                ):
                    m = re.search(r'"continuationCommand":\s*\{"token":\s*"([^"]+)"', json.dumps(node))
                    if m:
                        return m.group(1)
                for v in node.values():
                    if isinstance(v, (dict, list)):
                        stack.append(v)
            elif isinstance(node, list):
                for item in node:
                    if isinstance(item, (dict, list)):
                        stack.append(item)
        return None

    @staticmethod
    def _extract_panel_comment_meta(yt_data: dict) -> Tuple[str, int, Dict[str, Tuple[str, bool]]]:
        """从 engagementPanels 中提取总评论数与排序入口 token。"""
        cnt_text = ""
        cnt_num = 0
        sort_tokens: Dict[str, Tuple[str, bool]] = {}
        for panel in yt_data.get("engagementPanels", []):
            ep = panel.get("engagementPanelSectionListRenderer", {})
            if ep.get("panelIdentifier") != "engagement-panel-comments-section":
                continue
            header = ep.get("header", {}).get("engagementPanelTitleHeaderRenderer", {})
            c_info = _extract_runs_text(header.get("contextualInfo", {}))
            if c_info:
                cnt_text = c_info
                cnt_num = _parse_int(c_info)
            for sm in (
                header.get("menu", {})
                .get("sortFilterSubMenuRenderer", {})
                .get("subMenuItems", [])
            ):
                title = sm.get("title", "")
                stok = (
                    sm.get("serviceEndpoint", {})
                    .get("continuationCommand", {})
                    .get("token")
                )
                if stok:
                    sort_tokens[title] = (stok, sm.get("selected", False))
            break
        return cnt_text, cnt_num, sort_tokens

    @staticmethod
    def _extract_video_metadata(html: str, video_id: str) -> dict:
        """从 HTML 的 ytInitialPlayerResponse 中提取视频基本信息。"""
        meta = {
            "video_id": video_id,
            "video_url": f"https://www.youtube.com/watch?v={video_id}",
            "title": "",
            "author": "",
            "channel_id": "",
            "view_count": 0,
            "length_seconds": 0,
            "publish_date": "",
            "total_comment_count_text": "未知",
            "total_comment_count": 0,
        }
        m_player = re.search(r"var ytInitialPlayerResponse\s*=\s*(\{.*?\});(?:var |</script>)", html)
        if m_player:
            try:
                pr = json.loads(m_player.group(1))
                vd = pr.get("videoDetails", {})
                mf = pr.get("microformat", {}).get("playerMicroformatRenderer", {})
                meta["title"] = vd.get("title", "")
                meta["author"] = vd.get("author", "")
                meta["channel_id"] = vd.get("channelId", "")
                meta["view_count"] = _parse_int(vd.get("viewCount", 0))
                meta["length_seconds"] = _parse_int(vd.get("lengthSeconds", 0))
                meta["publish_date"] = mf.get("publishDate", "")
            except json.JSONDecodeError:
                pass

        if not meta["title"]:
            m_title = re.search(r"<title>(.*?)</title>", html)
            if m_title:
                meta["title"] = m_title.group(1).replace(" - YouTube", "").strip()
        return meta

    @staticmethod
    def _parse_entities_from_response(
        data: dict,
        is_reply: bool = False,
        parent_id: str = "",
        parent_author: str = "",
    ) -> Tuple[List[dict], Dict[str, dict], Optional[str]]:
        """
        从 /youtubei/v1/next 响应中解析评论实体与下一页 continuation token。
        同时兼容新版 commentEntityPayload 与旧版 commentRenderer。
        返回: (comments_list, thread_meta_map, next_token)
        """
        parsed_comments: List[dict] = []
        seen_local = set()

        # 收集 commentThreadRenderer 中的补充信息（是否置顶、回复 continuation token）
        thread_info_by_id: Dict[str, dict] = {}
        next_token = None

        for ep in data.get("onResponseReceivedEndpoints", []):
            cmd = ep.get("reloadContinuationItemsCommand") or ep.get("appendContinuationItemsAction")
            if not isinstance(cmd, dict):
                continue
            for item in cmd.get("continuationItems", []):
                if not isinstance(item, dict):
                    continue
                if "continuationItemRenderer" in item:
                    cir = item["continuationItemRenderer"]
                    # 避免把按钮加载更多回复当作主列表下一页
                    tok = (
                        cir.get("continuationEndpoint", {})
                        .get("continuationCommand", {})
                        .get("token")
                    )
                    if tok:
                        next_token = tok
                    else:
                        tok_btn = (
                            cir.get("button", {})
                            .get("buttonRenderer", {})
                            .get("command", {})
                            .get("continuationCommand", {})
                            .get("token")
                        )
                        if tok_btn:
                            next_token = tok_btn

                if "commentThreadRenderer" in item:
                    ctr = item["commentThreadRenderer"]
                    cvm = ctr.get("commentViewModel", {}).get("commentViewModel", {})
                    cid = cvm.get("commentId", "")
                    is_pinned = False
                    # 旧版或 viewModel 检查置顶徽标
                    if "pinnedText" in str(cvm) or "pinnedCommentBadge" in str(ctr):
                        is_pinned = True

                    reply_tokens = []
                    for rc in ctr.get("replies", {}).get("commentRepliesRenderer", {}).get("contents", []):
                        if "continuationItemRenderer" in rc:
                            rtok = (
                                rc["continuationItemRenderer"]
                                .get("continuationEndpoint", {})
                                .get("continuationCommand", {})
                                .get("token")
                            )
                            if rtok:
                                reply_tokens.append(rtok)

                    if cid:
                        thread_info_by_id[cid] = {
                            "is_pinned": is_pinned,
                            "reply_tokens": reply_tokens,
                        }

                    # 旧版 commentRenderer 兜底
                    if "comment" in ctr and "commentRenderer" in ctr["comment"]:
                        cr = ctr["comment"]["commentRenderer"]
                        ocid = cr.get("commentId", "")
                        if ocid and ocid not in seen_local:
                            seen_local.add(ocid)
                            base_url = (
                                cr.get("authorEndpoint", {})
                                .get("browseEndpoint", {})
                                .get("canonicalBaseUrl", "")
                            )
                            parsed_comments.append(
                                {
                                    "id": ocid,
                                    "level": "回复" if is_reply else "主评论",
                                    "parent_id": parent_id,
                                    "parent_author": parent_author,
                                    "author": _extract_runs_text(cr.get("authorText", {})),
                                    "content": _extract_runs_text(cr.get("contentText", {})),
                                    "likes": _parse_int(_extract_runs_text(cr.get("voteCount", {}))),
                                    "published_time": _extract_runs_text(cr.get("publishedTimeText", {})),
                                    "replies": _parse_int(cr.get("replyCount", 0)),
                                    "is_pinned": "是" if "pinnedCommentBadge" in cr else "否",
                                    "is_hearted": "否",
                                    "author_url": f"https://www.youtube.com{base_url}" if base_url else "",
                                }
                            )

        # 新版 frameworkUpdates.entityBatchUpdate.mutations 解析
        mutations = data.get("frameworkUpdates", {}).get("entityBatchUpdate", {}).get("mutations", [])
        heart_states: Dict[str, bool] = {}
        for m in mutations:
            pl = m.get("payload", {})
            if "engagementToolbarStateEntityPayload" in pl:
                et = pl["engagementToolbarStateEntityPayload"]
                heart_states[et.get("key", "")] = (
                    et.get("heartState") == "TOOLBAR_HEART_STATE_HEARTED"
                )

        for m in mutations:
            pl = m.get("payload", {})
            if "commentEntityPayload" not in pl:
                continue
            cp = pl["commentEntityPayload"]
            props = cp.get("properties", {})
            cid = props.get("commentId", "")
            if not cid or cid in seen_local:
                continue
            seen_local.add(cid)

            author_obj = cp.get("author", {})
            base_url = (
                author_obj.get("channelCommand", {})
                .get("innertubeCommand", {})
                .get("browseEndpoint", {})
                .get("canonicalBaseUrl", "")
            )
            toolbar = cp.get("toolbar", {})
            tb_key = props.get("toolbarStateKey", "")
            t_meta = thread_info_by_id.get(cid, {})

            # 判断二级回复标识（如果 commentId 中包含 "."，其前半段即 parent_id）
            actual_is_reply = is_reply or (props.get("replyLevel", 0) > 0) or ("." in cid)
            inferred_parent_id = parent_id or (cid.split(".", 1)[0] if "." in cid else "")

            parsed_comments.append(
                {
                    "id": cid,
                    "level": "回复" if actual_is_reply else "主评论",
                    "parent_id": inferred_parent_id if actual_is_reply else "",
                    "parent_author": parent_author if actual_is_reply else "",
                    "author": author_obj.get("displayName", ""),
                    "content": props.get("content", {}).get("content", ""),
                    "likes": _parse_int(toolbar.get("likeCountNotliked", "0")),
                    "published_time": props.get("publishedTime", ""),
                    "replies": _parse_int(toolbar.get("replyCount", "0")),
                    "is_pinned": "是" if t_meta.get("is_pinned") else "否",
                    "is_hearted": "是" if heart_states.get(tb_key) else "否",
                    "author_url": f"https://www.youtube.com{base_url}" if base_url else "",
                }
            )

        return parsed_comments, thread_info_by_id, next_token

    def scrape(
        self,
        url_or_id: str,
        sort_by: str = "top",
        max_comments: int = 0,
        include_replies: bool = False,
        stop_event: Optional[threading.Event] = None,
        on_log: Optional[Callable[[str], None]] = None,
        on_meta: Optional[Callable[[dict], None]] = None,
        on_progress: Optional[Callable[[List[dict], int], None]] = None,
    ) -> Tuple[dict, List[dict]]:
        """
        执行完整采集流程。
        :param sort_by: 'top' (最热门) 或 'newest' (最新)
        :param max_comments: 0 表示不限制（全量），>0 表示达到该数量后停止
        :param include_replies: 是否同时展开并抓取楼中楼二级回复
        """
        def log(msg: str):
            if on_log:
                on_log(msg)

        video_id = extract_video_id(url_or_id)
        if not video_id:
            raise ValueError("无法识别有效的 YouTube 视频链接或视频 ID")

        watch_url = f"https://www.youtube.com/watch?v={video_id}"
        log(f"正在解析视频页面: {watch_url}")
        html = self._get(watch_url)

        m_key = re.search(r'"INNERTUBE_API_KEY":"(.*?)"', html)
        m_ver = re.search(r'"INNERTUBE_CLIENT_VERSION":"(.*?)"', html)
        if not m_key:
            raise RuntimeError("未能从页面提取 INNERTUBE_API_KEY，可能网络受限或页面格式异常")

        api_key = m_key.group(1)
        client_version = m_ver.group(1) if m_ver else "2.20261123.00.00"

        meta = self._extract_video_metadata(html, video_id)
        log(f"视频标题: {meta['title']} | 作者: {meta['author']}")

        m_initial = re.search(r"var ytInitialData\s*=\s*(\{.*?\});</script>", html)
        if not m_initial:
            raise RuntimeError("未能提取 ytInitialData，可能该视频不存在或需登录 Cookie 查看")

        yt_data = json.loads(m_initial.group(1))
        panel_cnt_text, panel_cnt_num, panel_sort_tokens = self._extract_panel_comment_meta(yt_data)
        if panel_cnt_num > 0:
            meta["total_comment_count_text"] = panel_cnt_text
            meta["total_comment_count"] = panel_cnt_num

        init_token = self._find_comment_section_token(yt_data)
        if not init_token:
            log("警告：未找到评论区入口，该视频可能已关闭评论或暂无评论。")
            if on_meta:
                on_meta(meta)
            return meta, []

        # 如果从 panel 中已经获取到了目标排序的 token，直接优先选用
        selected_init_token = init_token
        if sort_by == "newest" and panel_sort_tokens:
            for k, (stok, selected) in panel_sort_tokens.items():
                if not selected and ("新" in k or "Newest" in k):
                    selected_init_token = stok
                    log("已锁定【最新评论】入口直接拉取...")
                    break

        # 第一次请求，获取排序菜单、评论总数及首页评论
        log("正在初始化评论区与统计总评论数...")
        first_resp = self._post_next(api_key, client_version, selected_init_token, video_id)

        # 解析 commentsHeaderRenderer（若 panel 未拿到总评论数，此处可补充）
        sort_tokens = dict(panel_sort_tokens)
        for ep in first_resp.get("onResponseReceivedEndpoints", []):
            cmd = ep.get("reloadContinuationItemsCommand") or {}
            for it in cmd.get("continuationItems", []):
                if "commentsHeaderRenderer" in it:
                    chr_data = it["commentsHeaderRenderer"]
                    cnt_text = _extract_runs_text(chr_data.get("countText", {}))
                    cnt_num = _parse_int(_extract_runs_text(chr_data.get("commentsCount", {})))
                    if cnt_num > 0 or cnt_text:
                        meta["total_comment_count_text"] = cnt_text or str(cnt_num)
                        meta["total_comment_count"] = cnt_num
                    for sm in (
                        chr_data.get("sortMenu", {})
                        .get("sortFilterSubMenuRenderer", {})
                        .get("subMenuItems", [])
                    ):
                        title = sm.get("title", "")
                        stok = (
                            sm.get("serviceEndpoint", {})
                            .get("continuationCommand", {})
                            .get("token")
                        )
                        if stok and title not in sort_tokens:
                            sort_tokens[title] = (stok, sm.get("selected", False))

        if on_meta:
            on_meta(meta)
        log(f"页面显示总评论数（含回复）: {meta['total_comment_count_text']}")

        # 若前面未从 panel 获取排序 token，且用户要求按最新，则通过 sort_tokens 切换
        active_resp = first_resp
        if sort_by == "newest" and selected_init_token == init_token and len(sort_tokens) >= 2:
            newest_tok = None
            for k, (stok, selected) in sort_tokens.items():
                if not selected and ("新" in k or "Newest" in k):
                    newest_tok = stok
                    break
            if not newest_tok:
                for k, (stok, selected) in sort_tokens.items():
                    if not selected:
                        newest_tok = stok
                        break
            if newest_tok:
                log("切换至【最新评论】排序重新拉取...")
                if self.delay > 0:
                    time.sleep(self.delay)
                active_resp = self._post_next(api_key, client_version, newest_tok, video_id)

        all_comments: List[dict] = []
        seen_ids = set()
        page = 1
        cur_resp = active_resp

        while cur_resp:
            if stop_event and stop_event.is_set():
                log("检测到停止信号，正在安全结束并保存已采集数据...")
                break

            batch, thread_meta, next_token = self._parse_entities_from_response(cur_resp)
            new_comments = []
            for c in batch:
                if c["id"] not in seen_ids:
                    seen_ids.add(c["id"])
                    all_comments.append(c)
                    new_comments.append(c)
                    if max_comments > 0 and len(all_comments) >= max_comments:
                        break

            log(f"第 {page} 页: 新增 {len(new_comments)} 条评论 | 累计 {len(all_comments)} 条")
            if on_progress and new_comments:
                on_progress(new_comments, len(all_comments))

            # 若开启楼中楼采集，针对本页刚抓取且存在 reply_tokens 的主评论展开回复
            if include_replies and new_comments and not (max_comments > 0 and len(all_comments) >= max_comments):
                for c in new_comments:
                    if (stop_event and stop_event.is_set()) or (max_comments > 0 and len(all_comments) >= max_comments):
                        break
                    t_meta = thread_meta.get(c["id"], {})
                    for r_tok in t_meta.get("reply_tokens", []):
                        if (stop_event and stop_event.is_set()) or (max_comments > 0 and len(all_comments) >= max_comments):
                            break
                        cur_rtok = r_tok
                        while cur_rtok:
                            if (stop_event and stop_event.is_set()) or (max_comments > 0 and len(all_comments) >= max_comments):
                                break
                            if self.delay > 0:
                                time.sleep(min(self.delay, 0.25))
                            try:
                                r_resp = self._post_next(api_key, client_version, cur_rtok, video_id)
                                r_batch, _, next_rtok = self._parse_entities_from_response(
                                    r_resp,
                                    is_reply=True,
                                    parent_id=c["id"],
                                    parent_author=c["author"],
                                )
                                added_rep = []
                                for rc in r_batch:
                                    if rc["id"] not in seen_ids:
                                        seen_ids.add(rc["id"])
                                        all_comments.append(rc)
                                        added_rep.append(rc)
                                        if max_comments > 0 and len(all_comments) >= max_comments:
                                            break
                                if on_progress and added_rep:
                                    on_progress(added_rep, len(all_comments))
                                if max_comments > 0 and len(all_comments) >= max_comments:
                                    break
                                if not next_rtok or next_rtok == cur_rtok:
                                    break
                                cur_rtok = next_rtok
                            except Exception as re_err:
                                log(f"展开回复时出现异常 (已跳过): {re_err}")
                                break

            if max_comments > 0 and len(all_comments) >= max_comments:
                log(f"已达到预设上限 ({max_comments} 条)，停止继续翻页。")
                break

            if not next_token:
                log("已到达评论区最后一页，全量采集完成。")
                break

            if self.delay > 0:
                time.sleep(self.delay)
            page += 1
            try:
                cur_resp = self._post_next(api_key, client_version, next_token, video_id)
            except Exception as e:
                log(f"第 {page} 页请求中断: {e}")
                break

        return meta, all_comments


def export_to_excel(video_meta: dict, comments: List[dict], save_path: str, sort_by_likes: bool = True):
    """将视频概览和评论列表导出为精美的双 Sheet Excel 文件。"""
    wb = openpyxl.Workbook()

    # ---------- Sheet 1: 评论明细 ----------
    ws = wb.active
    ws.title = "评论明细"

    headers = [
        "序号",
        "层级",
        "评论者昵称",
        "评论正文",
        "获赞数",
        "回复数",
        "发布时间",
        "是否置顶",
        "作者红心",
        "评论ID",
        "父评论ID",
        "回复对象",
        "评论者主页",
    ]
    ws.append(headers)

    header_font = Font(name="微软雅黑", size=10, bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="1677FF", end_color="1677FF", fill_type="solid")
    center_align = Alignment(horizontal="center", vertical="center")
    left_align = Alignment(horizontal="left", vertical="center", wrap_text=True)
    thin_side = Side(border_style="thin", color="E5E7EB")
    thin_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

    for col_idx in range(1, len(headers) + 1):
        c = ws.cell(row=1, column=col_idx)
        c.font = header_font
        c.fill = header_fill
        c.alignment = center_align
        c.border = thin_border
    ws.row_dimensions[1].height = 26
    ws.freeze_panes = "A2"

    data_rows = (
        sorted(comments, key=lambda x: x.get("likes", 0), reverse=True)
        if sort_by_likes
        else comments
    )

    body_font = Font(name="微软雅黑", size=10)
    reply_fill = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid")

    for idx, c in enumerate(data_rows, 1):
        row_vals = [
            idx,
            c.get("level", "主评论"),
            c.get("author", ""),
            c.get("content", ""),
            c.get("likes", 0),
            c.get("replies", 0),
            c.get("published_time", ""),
            c.get("is_pinned", "否"),
            c.get("is_hearted", "否"),
            c.get("id", ""),
            c.get("parent_id", ""),
            c.get("parent_author", ""),
            c.get("author_url", ""),
        ]
        ws.append(row_vals)
        r_idx = ws.max_row
        is_rep = c.get("level") == "回复"
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=r_idx, column=col_idx)
            cell.font = body_font
            cell.border = thin_border
            if is_rep:
                cell.fill = reply_fill
            if col_idx in (1, 2, 5, 6, 7, 8, 9):
                cell.alignment = center_align
            else:
                cell.alignment = left_align

    col_widths = {
        "A": 8, "B": 10, "C": 22, "D": 56, "E": 10, "F": 10,
        "G": 16, "H": 10, "I": 10, "J": 22, "K": 22, "L": 18, "M": 36,
    }
    for col_letter, width in col_widths.items():
        ws.column_dimensions[col_letter].width = width

    # ---------- Sheet 2: 视频与统计概况 ----------
    ws_info = wb.create_sheet("视频与统计概况")
    main_cnt = sum(1 for c in comments if c.get("level") == "主评论")
    rep_cnt = sum(1 for c in comments if c.get("level") == "回复")
    total_likes = sum(c.get("likes", 0) for c in comments)

    summary_rows = [
        ("项目", "信息详情"),
        ("视频标题", video_meta.get("title", "")),
        ("视频链接", video_meta.get("video_url", "")),
        ("博主名称", video_meta.get("author", "")),
        ("频道 ID", video_meta.get("channel_id", "")),
        ("视频播放量", video_meta.get("view_count", 0)),
        ("视频时长 (秒)", video_meta.get("length_seconds", 0)),
        ("发布时间", video_meta.get("publish_date", "")),
        ("页面标注总评论数", video_meta.get("total_comment_count_text", "")),
        ("本次实际采集总条数", len(comments)),
        ("其中：主评论条数", main_cnt),
        ("其中：楼中楼回复条数", rep_cnt),
        ("采集评论累计获赞数", total_likes),
        ("采集完成时间", datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
    ]
    for r_i, (k, v) in enumerate(summary_rows, 1):
        ws_info.append([k, v])
        c1 = ws_info.cell(row=r_i, column=1)
        c2 = ws_info.cell(row=r_i, column=2)
        c1.border = thin_border
        c2.border = thin_border
        if r_i == 1:
            c1.font = header_font
            c2.font = header_font
            c1.fill = header_fill
            c2.fill = header_fill
            c1.alignment = center_align
            c2.alignment = center_align
        else:
            c1.font = Font(name="微软雅黑", size=10, bold=True)
            c2.font = body_font
            c1.alignment = left_align
            c2.alignment = left_align

    ws_info.column_dimensions["A"].width = 24
    ws_info.column_dimensions["B"].width = 68

    os.makedirs(os.path.dirname(os.path.abspath(save_path)), exist_ok=True)
    wb.save(save_path)


def export_to_csv(comments: List[dict], save_path: str, sort_by_likes: bool = True):
    """导出为带 UTF-8 BOM 的 CSV 文件。"""
    data_rows = (
        sorted(comments, key=lambda x: x.get("likes", 0), reverse=True)
        if sort_by_likes
        else comments
    )
    os.makedirs(os.path.dirname(os.path.abspath(save_path)), exist_ok=True)
    fieldnames = [
        "序号", "层级", "评论者昵称", "评论正文", "获赞数", "回复数",
        "发布时间", "是否置顶", "作者红心", "评论ID", "父评论ID", "回复对象", "评论者主页"
    ]
    with open(save_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(fieldnames)
        for idx, c in enumerate(data_rows, 1):
            writer.writerow([
                idx,
                c.get("level", "主评论"),
                c.get("author", ""),
                c.get("content", ""),
                c.get("likes", 0),
                c.get("replies", 0),
                c.get("published_time", ""),
                c.get("is_pinned", "否"),
                c.get("is_hearted", "否"),
                c.get("id", ""),
                c.get("parent_id", ""),
                c.get("parent_author", ""),
                c.get("author_url", ""),
            ])


def export_to_json(video_meta: dict, comments: List[dict], save_path: str, sort_by_likes: bool = True):
    """导出为结构化 JSON 文件。"""
    data_rows = (
        sorted(comments, key=lambda x: x.get("likes", 0), reverse=True)
        if sort_by_likes
        else comments
    )
    os.makedirs(os.path.dirname(os.path.abspath(save_path)), exist_ok=True)
    payload = {
        "video_meta": video_meta,
        "scraped_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "total_scraped": len(data_rows),
        "comments": data_rows,
    }
    with open(save_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
