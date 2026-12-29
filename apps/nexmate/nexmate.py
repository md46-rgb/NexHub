#!/usr/bin/env python3
"""NexMate: an AI helper inside Slack, answering with a model on your computer.

No AI key and no paid plan: it talks to Ollama on this computer. Slack needs a
free workspace and an app of your own in Socket Mode, so no public web address
is needed. Run `nexmate setup` to see the three steps.
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

VERSION = "0.1.0"
HOME = Path(os.environ.get("NEXMATE_HOME") or Path.home() / ".nexmate")
OLLAMA = os.environ.get("NEXMATE_OLLAMA_URL", "http://127.0.0.1:11434")
SLACK = os.environ.get("NEXMATE_SLACK_URL", "https://slack.com/api")
MODEL = os.environ.get("NEXMATE_MODEL", "qwen3.5:4b")
PERSONA = ("You are NexMate, a helpful teammate in a Slack workspace. Answer in the language the person used. "
           "Keep answers short and plain, a few sentences unless they ask for more. Slack text has no headings: "
           "use *bold* and - lists. You cannot browse the web or open files; say so instead of inventing an answer.")

SETUP = """NexMate: three steps, all free.

1. Make the Slack app
   Open https://api.slack.com/apps and click Create New App, then From scratch.
   In Socket Mode, turn Socket Mode on. That makes an app-level token (xapp-...).
   In OAuth & Permissions, add these bot scopes: app_mentions:read, chat:write, im:history, im:read, im:write.
   In Event Subscriptions, turn events on and subscribe to app_mention and message.im.
   Install the app to your workspace and copy the bot token (xoxb-...).

2. Tell NexMate the two tokens (they are saved on this computer only)
   nexmate login

3. Start it, and keep this window open
   nexmate run

Then invite it to a channel with /invite @YourApp and write @YourApp hello.
"""


class MateError(Exception):
    """One plain message for the person."""


def config_path():
    return HOME / "config.json"


def load_config():
    try:
        return json.loads(config_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_config(config):
    HOME.mkdir(parents=True, exist_ok=True)
    part = HOME / "config.json.new"
    part.write_text(json.dumps(config, indent=2), encoding="utf-8")
    try:
        os.chmod(part, 0o600)
    except OSError:
        pass
    os.replace(part, config_path())


def post(url, data=None, token=None, timeout=60, form=False):
    headers = {"User-Agent": "NexMate/" + VERSION}
    if token:
        headers["Authorization"] = "Bearer " + token
    if form:
        body, headers["Content-Type"] = urllib.parse.urlencode(data or {}).encode(), "application/x-www-form-urlencoded"
    else:
        body, headers["Content-Type"] = (None if data is None else json.dumps(data).encode()), "application/json"
    request = urllib.request.Request(url, data=body, headers=headers)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8") or "null")
    except urllib.error.HTTPError as error:
        raise MateError("%s answered %d: %s" % (urllib.parse.urlsplit(url).netloc, error.code,
                                                error.read().decode("utf-8", "replace")[:300]))
    except (OSError, ValueError) as error:
        raise MateError("Could not reach %s (%s)" % (urllib.parse.urlsplit(url).netloc, error))


def slack(method, data=None, token=None, form=True):
    config = load_config()
    answer = post("%s/%s" % (SLACK, method), data or {}, token or config.get("bot_token"), form=form)
    if not answer.get("ok"):
        hint = {"invalid_auth": "The token is wrong or was revoked. Run: nexmate login",
                "missing_scope": "The app lacks a permission. Add the scopes from 'nexmate setup' and install it again.",
                "not_in_channel": "Invite it to the channel first: /invite @YourApp"}.get(answer.get("error"), "")
        raise MateError("Slack said '%s'. %s" % (answer.get("error"), hint))
    return answer


def ask_model(messages):
    answer = post(OLLAMA + "/api/chat", {"model": MODEL, "messages": messages, "stream": False,
                                         "think": False, "options": {"num_ctx": 8192}}, timeout=900)
    text = ((answer or {}).get("message") or {}).get("content", "").strip()
    return re.sub(r"(?is)<think>.*?</think>", "", text).strip() or "I had no answer for that."


def model_ready():
    try:
        models = post(OLLAMA + "/api/tags", timeout=5) or {}
    except MateError:
        return False
    return MODEL in [m.get("name") for m in models.get("models") or []]


def reply_for(text, history):
    messages = [{"role": "system", "content": PERSONA}] + history[-8:] + [{"role": "user", "content": text}]
    return ask_model(messages)


def handle(event, me, threads):
    """One Slack event in, one reply out. Returns None when nothing should be said."""
    if event.get("bot_id") or event.get("subtype") or event.get("user") == me:
        return None
    if event.get("type") not in ("app_mention", "message"):
        return None
    if event["type"] == "message" and event.get("channel_type") != "im":
        return None
    text = re.sub(r"<@[^>]+>", "", event.get("text") or "").strip()
    if not text:
        return None
    key = event.get("thread_ts") or event.get("ts")
    history = threads.setdefault(key, [])
    answer = reply_for(text, history)
    history += [{"role": "user", "content": text}, {"role": "assistant", "content": answer}]
    del history[:-16]
    return {"channel": event["channel"], "text": answer, "thread_ts": key}


def run_command(once=False):
    config = load_config()
    if not config.get("bot_token") or not config.get("app_token"):
        raise MateError("No Slack tokens yet. Run: nexmate login")
    if not model_ready():
        raise MateError("The model %s is not ready. Install Ollama, then run: ollama pull %s" % (MODEL, MODEL))
    me = slack("auth.test")["user_id"]
    print("NexMate is listening as %s, with %s. Press Ctrl+C to stop." % (me, MODEL), flush=True)
    threads = {}
    while True:
        url = post(SLACK + "/apps.connections.open", {}, config["app_token"], form=True)["url"]
        try:
            listen(url, me, threads)
        except MateError as error:
            print("Reconnecting after: %s" % error, flush=True)
            time.sleep(3)
        if once:
            return


def listen(url, me, threads):
    try:
        from websockets.sync.client import connect
    except ImportError:
        raise MateError("The websockets package is needed. Run: pip install websockets")
    with connect(url, max_size=None, open_timeout=30) as socket:
        while True:
            message = json.loads(socket.recv())
            if message.get("envelope_id"):
                socket.send(json.dumps({"envelope_id": message["envelope_id"]}))
            if message.get("type") != "events_api":
                continue
            event = ((message.get("payload") or {}).get("event")) or {}
            try:
                said = handle(event, me, threads)
            except MateError as error:
                said = {"channel": event.get("channel"), "text": "Problem: %s" % error,
                        "thread_ts": event.get("thread_ts") or event.get("ts")}
            if said and said.get("channel"):
                try:
                    slack("chat.postMessage", said)
                except MateError as error:
                    print("Could not post: %s" % error, flush=True)


def login_command():
    print("Paste the two tokens from 'nexmate setup'. They are saved on this computer only.")
    config = load_config()
    for key, prefix, label in (("bot_token", "xoxb-", "Bot token (xoxb-...)"), ("app_token", "xapp-", "App-level token (xapp-...)")):
        value = input("%s: " % label).strip()
        if not value.startswith(prefix):
            raise MateError("That does not look like a %s token." % prefix)
        config[key] = value
    save_config(config)
    who = slack("auth.test", token=config["bot_token"])
    print("Saved. Signed in as %s in %s. Start it with: nexmate run" % (who.get("user"), who.get("team")))


def main(argv=None):
    parser = argparse.ArgumentParser(prog="nexmate", description="A free AI helper in Slack, answering from your own computer.")
    parser.add_argument("--version", action="version", version="NexMate " + VERSION)
    commands = parser.add_subparsers(dest="command", metavar="command")
    commands.add_parser("setup", help="show the three setup steps")
    commands.add_parser("login", help="save your Slack tokens")
    commands.add_parser("run", help="start answering in Slack")
    commands.add_parser("status", help="check the model and the Slack tokens")
    commands.add_parser("ask", help="ask the model here, without Slack").add_argument("question")
    args = parser.parse_args(argv)
    try:
        if args.command == "setup":
            print(SETUP)
        elif args.command == "login":
            login_command()
        elif args.command == "run":
            run_command()
        elif args.command == "ask":
            print(reply_for(args.question, []))
        elif args.command == "status":
            config = load_config()
            print("Model %s: %s" % (MODEL, "ready" if model_ready() else "not ready (ollama pull %s)" % MODEL))
            if config.get("bot_token"):
                who = slack("auth.test")
                print("Slack: signed in as %s in %s" % (who.get("user"), who.get("team")))
            else:
                print("Slack: no tokens yet. Run: nexmate login")
        else:
            parser.print_help()
    except MateError as error:
        print("Problem: %s" % error, file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
