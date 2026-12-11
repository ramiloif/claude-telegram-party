#!/usr/bin/env python3
"""Setup helper: checks the bot token and lists who wrote to the bot recently.

Send any message to your bot (or in a group with it), then run this.
It prints your user id (for TG_ALLOWED_USERS) and each chat id (for routes.json).
It does not consume messages, so the watcher still sees them.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tg_lib import call


def main():
    me = call("getMe", timeout=20)
    if not me.get("ok"):
        sys.exit("Token rejected by Telegram. Check TELEGRAM_BOT_TOKEN.")
    bot = me["result"]
    print(f"Bot: @{bot.get('username')}  (reads all group messages: {bot.get('can_read_all_group_messages')})")
    if not bot.get("can_read_all_group_messages"):
        print("  Tip: in BotFather run /setprivacy -> Disable, then remove and re-add the bot to your groups.")
    hook = call("getWebhookInfo", timeout=20).get("result", {})
    if hook.get("url"):
        print(f"  Warning: a webhook is set ({hook['url']}). Long polling will not work until you delete it:")
        print("  curl https://api.telegram.org/bot$TELEGRAM_BOT_TOKEN/deleteWebhook")
    ups = call("getUpdates", {"timeout": 0}, timeout=30).get("result", [])
    if not ups:
        print("\nNo recent messages. Send your bot a message (or post in a group it's in) and run this again.")
        return
    users, chats = {}, {}
    for u in ups:
        m = u.get("message") or u.get("my_chat_member") or {}
        f, c = m.get("from") or {}, m.get("chat") or {}
        if f.get("id"):
            users[f["id"]] = f"{f.get('first_name', '')} @{f.get('username', '')}".strip()
        if c.get("id"):
            chats[c["id"]] = f"{c.get('type')}: {c.get('title') or c.get('first_name', '')}"
    print("\nPeople (put yours in TG_ALLOWED_USERS):")
    for k, v in users.items():
        print(f"  {k}  {v}")
    print("\nChats (use these ids in routes.json or with tg-send.py):")
    for k, v in chats.items():
        print(f"  {k}  {v}")


if __name__ == "__main__":
    main()
