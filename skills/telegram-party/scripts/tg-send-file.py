#!/usr/bin/env python3
"""Send a photo, video, audio or any file to a Telegram chat.

  tg-send-file.py CHAT_ID PATH ["caption"] [--reply MESSAGE_ID] [--topic TOPIC_ID] [--as photo|video|audio|document]
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tg_lib import call_multipart, log, rtl

BY_EXT = {
    ".jpg": "photo", ".jpeg": "photo", ".png": "photo", ".webp": "photo",
    ".mp4": "video", ".mov": "video",
    ".mp3": "audio", ".m4a": "audio",
    ".ogg": "voice", ".oga": "voice",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("chat_id")
    ap.add_argument("path")
    ap.add_argument("caption", nargs="?", default="")
    ap.add_argument("--reply", type=int)
    ap.add_argument("--topic", type=int)
    ap.add_argument("--as", dest="kind", choices=["photo", "video", "audio", "voice", "document"])
    a = ap.parse_args()
    kind = a.kind or BY_EXT.get(os.path.splitext(a.path)[1].lower(), "document")
    if kind == "photo" and os.path.getsize(a.path) > 10 * 1024 * 1024:
        kind = "document"
    fields = {"chat_id": a.chat_id}
    if a.caption:
        fields["caption"] = rtl(a.caption)[:1024]
    if a.reply:
        fields["reply_parameters"] = json.dumps({"message_id": a.reply, "allow_sending_without_reply": True})
    if a.topic:
        fields["message_thread_id"] = a.topic
    method = "send" + kind.capitalize()
    ok = call_multipart(method, fields, kind, a.path).get("ok")
    log("sent.log", {"chat_id": a.chat_id, "file": a.path, "ok": ok})
    print("ok" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
