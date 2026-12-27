#!/usr/bin/env python3
"""Export Microsoft To Do lists, tasks, notes and steps to Markdown.

Standard library only. Talks to graph.microsoft.com only. Read-only (GET requests).

Usage:
    MS_TODO_TOKEN="$(pbpaste)" python3 ms_todo_exporter.py
    python3 ms_todo_exporter.py -o notes --skip-completed --lang en

Token: sign in to Graph Explorer (https://developer.microsoft.com/graph/graph-explorer),
consent to Tasks.Read, then copy the token from the "Access token" tab.

Messages and output labels are available in English and Japanese (--lang en|ja).
"""
import argparse
import getpass
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

GRAPH = "https://graph.microsoft.com/v1.0"

MESSAGES = {
    "en": {
        "desc": "Export Microsoft To Do to Markdown",
        "help_output": "output folder (default: todo_export)",
        "help_skip": "exclude completed tasks",
        "help_json": "also save the raw API data as raw.json",
        "help_lang": "language of messages and output labels (default: from your locale)",
        "prompt": "Paste your access token and press Enter (input is hidden): ",
        "empty_token": "The token is empty.",
        "bad_url": "Aborted: unexpected URL: {url}",
        "err401": "The token is invalid or expired (tokens last about an hour). Get a new one.",
        "err403": "Permission denied. Consent to Tasks.Read in Graph Explorer.",
        "count": "{path}  ({n} tasks)",
        "done": "Done: {lists} lists / {tasks} tasks -> {out}/",
        "untitled": "(untitled)",
        "due": "Due",
        "reminder": "Reminder",
        "completed": "Completed",
        "created": "Created",
        "importance": "Importance",
        "high": "High",
        "recurrence": "Recurring",
        "yes": "Yes",
        "categories": "Categories",
        "attachments": "Attachments",
        "attach_note": "Yes (not downloaded by this script)",
        "steps": "Steps",
        "notes": "Notes",
    },
    "ja": {
        "desc": "Microsoft To Do を Markdown にエクスポート",
        "help_output": "出力フォルダー (既定: todo_export)",
        "help_skip": "完了済みタスクを除外",
        "help_json": "取得した生データも raw.json に保存",
        "help_lang": "メッセージと出力の見出しの言語 (既定: ロケールから判定)",
        "prompt": "アクセストークンを貼り付けて Enter (表示されません): ",
        "empty_token": "トークンが空です。",
        "bad_url": "想定外のURLのため中止: {url}",
        "err401": "トークンが無効か期限切れです (有効期限は1時間程度)。取り直してください。",
        "err403": "権限不足です。Graph Explorer で Tasks.Read に同意してください。",
        "count": "{path}  ({n} 件)",
        "done": "完了: {lists} リスト / {tasks} タスク → {out}/",
        "untitled": "(無題)",
        "due": "期限",
        "reminder": "リマインダー",
        "completed": "完了日",
        "created": "作成日",
        "importance": "重要度",
        "high": "高",
        "recurrence": "繰り返し",
        "yes": "あり",
        "categories": "カテゴリ",
        "attachments": "添付ファイル",
        "attach_note": "あり(本スクリプトでは未取得)",
        "steps": "ステップ",
        "notes": "メモ",
    },
}

T = MESSAGES["en"]


def default_lang():
    """Japanese if the locale says so, English otherwise."""
    for var in ("LC_ALL", "LC_MESSAGES", "LANG"):
        value = os.environ.get(var)
        if value:
            return "ja" if value.lower().startswith("ja") else "en"
    return "en"


def api_get(url, token):
    """GET a URL and return its JSON. The token is never sent anywhere but graph.microsoft.com."""
    if not url.startswith("https://graph.microsoft.com/"):
        raise RuntimeError(T["bad_url"].format(url=url))
    headers = {
        "Authorization": f"Bearer {token}",
        "Prefer": 'outlook.body-content-type="text"',
    }
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=60) as res:
                return json.load(res)
        except urllib.error.HTTPError as e:
            if e.code in (429, 503, 504) and attempt < 4:
                time.sleep(int(e.headers.get("Retry-After") or 2 ** attempt))
                continue
            raise


def paged(url, token):
    """Yield every item, following @odata.nextLink."""
    while url:
        data = api_get(url, token)
        yield from data.get("value", [])
        url = data.get("@odata.nextLink")


def fetch_tasks(list_id, token):
    base = f"{GRAPH}/me/todo/lists/{urllib.parse.quote(list_id, safe='')}/tasks"
    try:
        return list(paged(f"{base}?$expand=checklistItems&$top=100", token))
    except urllib.error.HTTPError as e:
        if e.code != 400:
            raise
    # If $expand is rejected, fetch the steps task by task
    tasks = list(paged(f"{base}?$top=100", token))
    for t in tasks:
        tid = urllib.parse.quote(t["id"], safe="")
        t["checklistItems"] = list(paged(f"{base}/{tid}/checklistItems", token))
    return tasks


class _Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.out = []

    def handle_starttag(self, tag, attrs):
        if tag in ("br", "p", "div", "li"):
            self.out.append("\n")

    def handle_data(self, data):
        self.out.append(data)


def body_text(task):
    body = task.get("body") or {}
    text = body.get("content") or ""
    if body.get("contentType") == "html":
        p = _Text()
        p.feed(text)
        text = "".join(p.out)
    text = text.replace("\r\n", "\n")
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def local_dt(value, with_time=False):
    """Format a Graph date-time (a string or {dateTime, timeZone}) in local time."""
    if not value:
        return ""
    raw = value.get("dateTime", "") if isinstance(value, dict) else value
    m = re.match(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)", raw)
    if not m:
        return raw
    dt = datetime.strptime(m.group(1), "%Y-%m-%dT%H:%M:%S")
    dt = dt.replace(tzinfo=timezone.utc).astimezone()
    return dt.strftime("%Y-%m-%d %H:%M" if with_time else "%Y-%m-%d")


def render_task(t):
    done = t.get("status") == "completed"
    lines = [f"## {'✅' if done else '⬜'} {(t.get('title') or T['untitled']).strip()}"]
    meta = [
        (T["due"], local_dt(t.get("dueDateTime"))),
        (T["reminder"], local_dt(t.get("reminderDateTime"), True)),
        (T["completed"], local_dt(t.get("completedDateTime"))),
        (T["created"], local_dt(t.get("createdDateTime"))),
        (T["importance"], T["high"] if t.get("importance") == "high" else ""),
        (T["recurrence"], T["yes"] if t.get("recurrence") else ""),
        (T["categories"], ", ".join(t.get("categories") or [])),
        (T["attachments"], T["attach_note"] if t.get("hasAttachments") else ""),
    ]
    meta = [f"- {k}: {v}" for k, v in meta if v]
    if meta:
        lines += [""] + meta
    steps = t.get("checklistItems") or []
    if steps:
        lines += ["", f"**{T['steps']}**", ""]
        steps = sorted(steps, key=lambda s: s.get("createdDateTime") or "")
        lines += [f"- [{'x' if s.get('isChecked') else ' '}] {s.get('displayName', '')}" for s in steps]
    note = body_text(t)
    if note:
        lines += ["", f"**{T['notes']}**", "", note]
    return "\n".join(lines).rstrip() + "\n"


def safe_name(name, used):
    base = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", name).strip(" .") or "list"
    cand, n = base, 2
    while cand.lower() in used:
        cand, n = f"{base} ({n})", n + 1
    used.add(cand.lower())
    return cand


def main():
    global T
    # Read --lang first so that --help itself is shown in the chosen language
    pre = argparse.ArgumentParser(add_help=False)
    pre.add_argument("--lang", choices=sorted(MESSAGES), default=default_lang())
    T = MESSAGES[pre.parse_known_args()[0].lang]

    ap = argparse.ArgumentParser(description=T["desc"])
    ap.add_argument("-o", "--output", default="todo_export", help=T["help_output"])
    ap.add_argument("--skip-completed", action="store_true", help=T["help_skip"])
    ap.add_argument("--json", action="store_true", help=T["help_json"])
    ap.add_argument("--lang", choices=sorted(MESSAGES), default=default_lang(), help=T["help_lang"])
    args = ap.parse_args()

    token = os.environ.get("MS_TODO_TOKEN") or getpass.getpass(T["prompt"])
    token = token.strip()
    if not token:
        sys.exit(T["empty_token"])

    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    used, raw, total = set(), [], 0
    try:
        for lst in paged(f"{GRAPH}/me/todo/lists?$top=100", token):
            tasks = fetch_tasks(lst["id"], token)
            raw.append({"list": lst, "tasks": tasks})
            if args.skip_completed:
                tasks = [t for t in tasks if t.get("status") != "completed"]
            # Open tasks first, then by creation date
            tasks.sort(key=lambda t: (t.get("status") == "completed", t.get("createdDateTime") or ""))
            name = lst.get("displayName") or "list"
            parts = [f"# {name}\n"] + [render_task(t) for t in tasks]
            path = out / f"{safe_name(name, used)}.md"
            path.write_text("\n".join(parts), encoding="utf-8")
            total += len(tasks)
            print(T["count"].format(path=path, n=len(tasks)))
    except urllib.error.HTTPError as e:
        hint = {401: T["err401"], 403: T["err403"]}.get(e.code) or e.read().decode("utf-8", "replace")[:500]
        sys.exit(f"HTTP {e.code}: {hint}")

    if args.json:
        (out / "raw.json").write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")
    print(T["done"].format(lists=len(raw), tasks=total, out=out))


if __name__ == "__main__":
    main()
