#!/usr/bin/env python3
"""Send a text message to a Telegram chat.

  tg-send.py CHAT_ID "text" [--reply MESSAGE_ID] [--topic TOPIC_ID]
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tg_lib import call, log, rtl

LIMIT = 4000


def chunks(text):
    while len(text) > LIMIT:
        cut = text.rfind("\n", 0, LIMIT)
        cut = cut if cut > LIMIT // 2 else LIMIT
        yield text[:cut]
        text = text[cut:].lstrip("\n")
    yield text


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("chat_id")
    ap.add_argument("text")
    ap.add_argument("--reply", type=int)
    ap.add_argument("--topic", type=int)
    a = ap.parse_args()
    if a.text == "-":
        a.text = sys.stdin.read()
    ok = True
    for i, part in enumerate(chunks(rtl(a.text))):
        p = {"chat_id": a.chat_id, "text": part}
        if a.reply and i == 0:
            p["reply_parameters"] = json.dumps({"message_id": a.reply, "allow_sending_without_reply": True})
        if a.topic:
            p["message_thread_id"] = a.topic
        ok = call("sendMessage", p, timeout=30).get("ok") and ok
    log("sent.log", {"chat_id": a.chat_id, "reply_to": a.reply, "ok": ok, "text": a.text[:160]})
    print("ok" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
