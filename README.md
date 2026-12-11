# claude-telegram-party 🎉

Talk to Claude Code from Telegram. Send a message (or a photo, file, or voice note) to your bot, Claude does the work, and replies in the same chat. One bot can serve many groups, each routed to its own project.

It is a [Claude Code skill](https://code.claude.com/docs/en/skills) plus a few small Python scripts. Standard library only, no server, no webhook, no extra cost.

## How it works

```
You (Telegram) ──► Bot ──► tg-watch.py (long-poll, waits up to 50s)
                               │  message arrives → reacts 👀, saves files,
                               │  prints JSON, exits
                               ▼
                         Claude Code reads it, restarts the listener,
                         does the work, replies with tg-send.py
```

- **Long polling**: `getUpdates` with a 50 second timeout. Idle costs nothing.
- **Exit on message**: the listener exits as soon as something arrives, so Claude is woken up. Claude restarts it immediately.
- **Offset file**: remembers the last message handled, so nothing is lost or repeated, even if the session restarts.
- **Allowlist**: only Telegram user ids in `TG_ALLOWED_USERS` can give instructions.
- **Routes**: map each group's chat id to a name and folder in `routes.json`. One bot, many projects.
- **Files**: photos, documents, videos and voice notes are downloaded to an `incoming/` folder.
- **Voice (optional)**: local, free transcription with [faster-whisper](https://github.com/SYSTRAN/faster-whisper), any language, auto-detected. Off by default.

## Quick start

1. **Create a bot**: in Telegram, open [@BotFather](https://t.me/BotFather), send `/newbot`, pick a name, copy the token. For groups, also send `/setprivacy` → your bot → **Disable**.
2. **Add the token as an environment variable** `TELEGRAM_BOT_TOKEN` (never in code):
   - Claude Code on the web: [claude.ai/code](https://claude.ai/code) → environment selector under the message box → gear icon on your environment → **Environment variables** → `TELEGRAM_BOT_TOKEN=...` → **Save changes**. Under **Network access**, choose **Limited** and add `api.telegram.org` to **Allowed domains** (or choose **Full**). Start a new session.
   - Local Claude Code: `export TELEGRAM_BOT_TOKEN=...` in your shell profile.
3. **Install the skill**:
   ```bash
   git clone https://github.com/ramiloif/claude-telegram-party
   # for you, on this machine:
   cp -r claude-telegram-party/skills/telegram-party ~/.claude/skills/
   # or for a repo (works in cloud sessions too), then commit:
   cp -r claude-telegram-party/skills/telegram-party your-repo/.claude/skills/
   ```
   - Cloud sessions and Claude Projects: upload [`telegram-party.zip`](telegram-party.zip) at [claude.ai/customize/skills/yours](https://claude.ai/customize/skills/yours), or commit the folder to a repo's `.claude/skills/`.
4. **Say to Claude**: "start the Telegram party". It runs `tg-whoami.py` to find your user id, asks you to set `TG_ALLOWED_USERS`, then starts listening.

## Configuration

| Variable | Default | |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | required | From @BotFather |
| `TG_ALLOWED_USERS` | required | Comma-separated Telegram user ids |
| `TG_STATE_DIR` | `~/.claude-telegram-party` | Offset file and logs |
| `TG_ROUTES` | none | Path to your `routes.json` (see `routes.example.json`) |
| `TG_INCOMING_DIR` | `$TG_STATE_DIR/incoming` | Where files land for unrouted chats |
| `TG_ACK_EMOJI` | `👀` | "Seen" reaction, empty to disable |
| `TG_VOICE` | `0` | `1` to transcribe voice notes (`pip install -r requirements-voice.txt`, needs `ffmpeg`) |
| `TG_WHISPER_MODEL` | `small` | Any faster-whisper model |
| `TG_WHISPER_LANG` | auto | Force a language, e.g. `en` |
| `TG_SHOW_OTHERS` | `0` | `1` to also show messages from non-allowlisted people, marked untrusted |

## Scripts

| Script | Use |
|---|---|
| `tg-watch.py` | Wait for messages, print JSON, exit |
| `tg-send.py CHAT_ID "text" [--reply ID] [--topic ID]` | Send a reply (`-` reads text from stdin) |
| `tg-send-file.py CHAT_ID PATH ["caption"] [--reply ID]` | Send a photo, video, audio or file |
| `tg-whoami.py` | Check the token, show your user id and chat ids |

## Safety

Anyone on the allowlist can steer your Claude session, so keep it to people you trust. Messages from others are ignored (or, with `TG_SHOW_OTHERS=1`, shown as untrusted information). Keep the token out of code and chats. If it leaks, `/revoke` it in BotFather.

## License

MIT
