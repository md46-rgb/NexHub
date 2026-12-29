import http.server, json, os, subprocess, sys, tempfile, threading, unittest
from pathlib import Path
HERE = Path(__file__).resolve().parent
SEEN = []

class Fake(http.server.BaseHTTPRequestHandler):
    """Answers like Ollama and Slack do."""
    def reply(self, data):
        body = json.dumps(data).encode()
        self.send_response(200); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        self.reply({"models": [{"name": "qwen3.5:4b"}]} if self.path == "/api/tags" else {})
    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode()
        SEEN.append((self.path, raw))
        if self.path == "/api/chat":
            return self.reply({"message": {"content": "<think>hmm</think>Hello!"}})
        if self.path.endswith("/auth.test"):
            return self.reply({"ok": True, "user_id": "U1", "user": "nexmate", "team": "Team"})
        if self.path.endswith("/chat.postMessage"):
            return self.reply({"ok": True})
        self.reply({"ok": False, "error": "missing_scope"})
    def log_message(self, *a): pass

class MateTest(unittest.TestCase):
    def setUp(self):
        SEEN.clear()
        self.folder = tempfile.TemporaryDirectory()
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Fake)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        url = "http://127.0.0.1:%d" % self.server.server_port
        os.environ.update(NEXMATE_HOME=self.folder.name, NEXMATE_OLLAMA_URL=url, NEXMATE_SLACK_URL=url + "/api")
        for name in list(sys.modules):
            if name == "nexmate": del sys.modules[name]
        sys.path.insert(0, str(HERE))
        import nexmate; self.mate = nexmate
    def tearDown(self):
        self.server.shutdown(); self.server.server_close(); self.folder.cleanup()

    def test_answers_a_mention_and_keeps_the_thread(self):
        threads = {}
        said = self.mate.handle({"type": "app_mention", "user": "U2", "channel": "C1", "ts": "1", "text": "<@U1> hi"}, "U1", threads)
        self.assertEqual(said["text"], "Hello!")          # the <think> part is removed
        self.assertEqual(said["thread_ts"], "1")
        self.assertEqual(len(threads["1"]), 2)
        self.mate.handle({"type": "app_mention", "user": "U2", "channel": "C1", "ts": "2", "thread_ts": "1", "text": "more"}, "U1", threads)
        sent = json.loads([raw for path, raw in SEEN if path == "/api/chat"][-1])
        self.assertEqual([m["content"] for m in sent["messages"]][1:], ["hi", "Hello!", "more"])

    def test_stays_quiet_when_it_should(self):
        for event in ({"type": "app_mention", "bot_id": "B1", "channel": "C", "ts": "1", "text": "x"},
                      {"type": "message", "channel_type": "channel", "channel": "C", "ts": "1", "text": "x"},
                      {"type": "message", "channel_type": "im", "subtype": "message_changed", "channel": "C", "ts": "1", "text": "x"},
                      {"type": "app_mention", "user": "U1", "channel": "C", "ts": "1", "text": "<@U1>"}):
            self.assertIsNone(self.mate.handle(event, "U1", {}))
        self.assertEqual([p for p, _ in SEEN if p == "/api/chat"], [])

    def test_direct_message_is_answered(self):
        said = self.mate.handle({"type": "message", "channel_type": "im", "user": "U2", "channel": "D1", "ts": "9", "text": "hey"}, "U1", {})
        self.assertEqual(said["channel"], "D1")

    def test_slack_errors_are_explained(self):
        self.mate.save_config({"bot_token": "xoxb-x", "app_token": "xapp-x"})
        with self.assertRaises(self.mate.MateError) as caught:
            self.mate.slack("conversations.list")
        self.assertIn("lacks a permission", str(caught.exception))

    def test_run_needs_tokens_and_cli_works(self):
        done = subprocess.run([sys.executable, str(HERE / "nexmate.py"), "run"], env=os.environ, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        self.assertEqual(done.returncode, 1)
        self.assertIn(b"nexmate login", done.stdout)
        done = subprocess.run([sys.executable, str(HERE / "nexmate.py"), "ask", "hi"], env=os.environ, stdout=subprocess.PIPE)
        self.assertEqual(done.stdout.strip(), b"Hello!")
        self.assertIn(b"Socket Mode", subprocess.run([sys.executable, str(HERE / "nexmate.py"), "setup"], stdout=subprocess.PIPE).stdout)

    def test_status_without_a_model(self):
        os.environ["NEXMATE_MODEL"] = "missing:1b"
        done = subprocess.run([sys.executable, str(HERE / "nexmate.py"), "status"], env=os.environ, stdout=subprocess.PIPE)
        os.environ["NEXMATE_MODEL"] = "qwen3.5:4b"
        self.assertIn(b"not ready", done.stdout)

if __name__ == "__main__":
    unittest.main()
