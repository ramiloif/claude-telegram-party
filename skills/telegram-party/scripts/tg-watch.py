#!/usr/bin/env python3
"""Wait for new Telegram messages, print them as JSON, and exit.

Run it in the background. When it exits, handle the printed messages,
then start it again. The offset file means nothing is lost between runs.
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tg_lib import allowed_users, call, download, env, load_routes, log, state_dir

POLL = int(env("TG_POLL_TIMEOUT", "50"))
ACK = env("TG_ACK_EMOJI", "👀")
VOICE = env("TG_VOICE", "0") in ("1", "true", "yes", "on")
SHOW_OTHERS = env("TG_SHOW_OTHERS", "0") in ("1", "true", "yes", "on")
OFFSET_FILE = os.path.join(state_dir(), "offset.txt")
ALLOWED = allowed_users()
ROUTES = load_routes()
SERVICE_KEYS = (
    "forum_topic_created", "forum_topic_edited", "forum_topic_closed",
    "forum_topic_reopened", "migrate_from_chat_id", "pinned_message",
)
MEDIA_KINDS = ("voice", "audio", "photo", "video", "video_note", "animation", "document", "sticker")

if not ALLOWED:
    sys.exit("TG_ALLOWED_USERS is empty. Set it to your Telegram user id (run tg-whoami.py to find it).")

_model = None


def transcribe(path):
    global _model
    import subprocess
    import numpy as np
    if _model is None:
        from faster_whisper import WhisperModel
        _model = WhisperModel(env("TG_WHISPER_MODEL", "small"), device="cpu", compute_type="int8")
    raw = subprocess.run(
        ["ffmpeg", "-nostdin", "-loglevel", "error", "-i", path, "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
        capture_output=True, check=True,
    ).stdout
    audio = np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0
    segs, info = _model.transcribe(audio, language=env("TG_WHISPER_LANG") or None, beam_size=1)
    return " ".join(s.text.strip() for s in segs), info.language


def incoming_dir(chat_id):
    route = ROUTES.get(chat_id) or {}
    if route.get("folder"):
        return os.path.join(os.path.expanduser(route["folder"]), "incoming")
    return os.path.expanduser(env("TG_INCOMING_DIR", os.path.join(state_dir(), "incoming")))


def load_offset():
    try:
        return int(open(OFFSET_FILE).read().strip())
    except Exception:
        return 0


def save_offset(v):
    with open(OFFSET_FILE, "w") as f:
        f.write(str(v))


def react(chat_id, message_id):
    if not ACK:
        return
    try:
        call("setMessageReaction", {
            "chat_id": chat_id, "message_id": message_id,
            "reaction": json.dumps([{"type": "emoji", "emoji": ACK}]),
        }, timeout=15)
    except Exception:
        pass


def handle(m):
    chat = m.get("chat") or {}
    chat_id = chat.get("id")
    sender = m.get("from") or {}
    if ROUTES and chat_id not in ROUTES:
        log("other-chats.log", {"chat_id": chat_id, "title": chat.get("title"), "from": sender.get("id"), "text": (m.get("text") or "")[:200]})
        return None
    if any(k in m for k in SERVICE_KEYS):
        return None
    trusted = sender.get("id") in ALLOWED
    if not trusted:
        log("others.log", {"chat_id": chat_id, "from": sender.get("id"), "name": sender.get("first_name"), "text": (m.get("text") or "")[:200]})
        if not SHOW_OTHERS:
            return None

    kind = next((k for k in MEDIA_KINDS if k in m), "text")
    item = {
        "chat_id": chat_id,
        "chat_title": chat.get("title") or chat.get("first_name"),
        "message_id": m["message_id"],
        "kind": kind,
        "text": m.get("text") or m.get("caption") or "",
        "trusted": trusted,
    }
    if not trusted:
        item["from"] = {"id": sender.get("id"), "name": sender.get("first_name"), "username": sender.get("username")}
    route = ROUTES.get(chat_id)
    if route:
        item["route"] = route

    if trusted:
        react(chat_id, m["message_id"])

    f = (m.get("photo") or [None])[-1] or m.get("document") or m.get("video") or m.get("voice") or m.get("audio") or m.get("video_note")
    if f and trusted:
        try:
            item["saved"] = download(f["file_id"], os.path.join(incoming_dir(chat_id), f"{chat_id}-{m['message_id']}"))
        except Exception as e:
            item["save_failed"] = str(e)[:160]

    if VOICE and kind in ("voice", "audio", "video_note") and item.get("saved"):
        try:
            said, lang = transcribe(item["saved"])
            item["transcript"] = said
            item["transcript_language"] = lang
        except Exception as e:
            item["transcript_failed"] = str(e)[:160]

    rt = m.get("reply_to_message") or {}
    if rt and "forum_topic_created" not in rt and rt.get("message_id") != m.get("message_thread_id"):
        item["reply_to"] = rt.get("message_id")
        if rt.get("text") or rt.get("caption"):
            item["reply_to_text"] = (rt.get("text") or rt.get("caption"))[:300]
    if m.get("is_topic_message"):
        item["topic_id"] = m.get("message_thread_id")
    return item


def main():
    offset = load_offset()
    while True:
        try:
            res = call("getUpdates", {
                "offset": offset, "timeout": POLL,
                "allowed_updates": json.dumps(["message", "my_chat_member"]),
            }, timeout=POLL + 20)
        except Exception as e:
            log("errors.log", {"error": str(e)[:200]})
            time.sleep(10)
            continue
        batch = []
        for u in res.get("result", []):
            offset = u["update_id"] + 1
            mc = u.get("my_chat_member")
            if mc:
                c = mc.get("chat") or {}
                status = (mc.get("new_chat_member") or {}).get("status")
                log("other-chats.log", {"event": "bot_membership", "chat_id": c.get("id"), "title": c.get("title"), "status": status})
                if (mc.get("from") or {}).get("id") in ALLOWED:
                    batch.append({"event": "bot_membership", "chat_id": c.get("id"), "chat_title": c.get("title"), "status": status})
                continue
            m = u.get("message")
            if not m:
                continue
            item = handle(m)
            if item:
                batch.append(item)
        save_offset(offset)
        if batch:
            print(json.dumps(batch, ensure_ascii=False, indent=1))
            sys.exit(0)


if __name__ == "__main__":
    main()
