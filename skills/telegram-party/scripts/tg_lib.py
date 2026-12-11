import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import uuid


def env(name, default=""):
    return (os.environ.get(name) or default).strip()


def token():
    t = env("TELEGRAM_BOT_TOKEN")
    if not t:
        sys.exit("TELEGRAM_BOT_TOKEN is not set. Add it as an environment variable (never in code).")
    return t


def api_url(method):
    return f"https://api.telegram.org/bot{token()}/{method}"


def call(method, params=None, timeout=70):
    data = urllib.parse.urlencode(params or {}).encode()
    with urllib.request.urlopen(api_url(method), data=data, timeout=timeout) as r:
        return json.load(r)


def call_multipart(method, fields, file_field, file_path, timeout=120):
    boundary = uuid.uuid4().hex
    parts = []
    for k, v in fields.items():
        parts.append(
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode()
        )
    name = os.path.basename(file_path)
    with open(file_path, "rb") as fh:
        blob = fh.read()
    parts.append(
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"{file_field}\"; filename=\"{name}\"\r\n"
        f"Content-Type: application/octet-stream\r\n\r\n".encode()
        + blob
        + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode())
    req = urllib.request.Request(
        api_url(method),
        data=b"".join(parts),
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def download(file_id, dst):
    fp = call("getFile", {"file_id": file_id}, timeout=30)["result"]["file_path"]
    if not os.path.splitext(dst)[1]:
        dst += os.path.splitext(fp)[1]
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    urllib.request.urlretrieve(f"https://api.telegram.org/file/bot{token()}/{fp}", dst)
    return dst


def state_dir():
    d = os.path.expanduser(env("TG_STATE_DIR", "~/.claude-telegram-party"))
    os.makedirs(d, exist_ok=True)
    return d


def log(name, obj):
    try:
        with open(os.path.join(state_dir(), name), "a") as f:
            f.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), **obj}, ensure_ascii=False) + "\n")
    except Exception:
        pass


def rtl(text):
    if not re.search("[֐-׿؀-ۿ]", text):
        return text
    return "\n".join(("‏" + l) if l and not l.startswith("‏") else l for l in text.split("\n"))


def load_routes():
    path = env("TG_ROUTES")
    if not path:
        return {}
    with open(os.path.expanduser(path)) as f:
        return {int(k): v for k, v in json.load(f).items()}


def allowed_users():
    return {int(x) for x in re.split(r"[,\s]+", env("TG_ALLOWED_USERS")) if x}
