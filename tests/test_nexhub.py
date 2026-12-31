import http.server
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import nexhub  # noqa: E402

SEEN = []


class FakeApps(http.server.BaseHTTPRequestHandler):
    """Answers like Voicebox and Open Notebook do."""

    def reply(self, data, code=200):
        body = json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/page.html":  # a small web page, for the SEO check
            body = b"<html><head><title>A page about coffee beans</title></head><body><h1>Coffee</h1></body></html>"
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        pages = {"/health": {"status": "healthy"}, "/profiles": [{"id": "1", "name": "Rina", "language": "en"}],
                 "/api/notebooks": [{"id": "notebook:1", "name": "Café", "source_count": 2}],
                 "/api/models/defaults": {"default_chat_model": "model:1"},
                 "/api/tags": {"models": [{"name": "qwen3.5:4b"}]}}
        self.reply(pages[self.path]) if self.path in pages else self.reply({"detail": "no"}, 404)

    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        SEEN.append((self.path, data))
        if self.path == "/api/chat":  # like Ollama: first ask for a tool, then answer with what it returned
            last = data["messages"][-1]
            message = {"role": "assistant", "content": "Done: " + last["content"]} if last["role"] == "tool" else {
                "role": "assistant", "content": "", "tool_calls": [{"function": {"name": "voice_speak", "arguments": {"text": "hi"}}}]}
            return self.reply({"message": message})
        self.reply({"/speak": {"id": "g"}, "/api/sources/json": {"id": "source:1"}, "/api/notebooks": {"id": "notebook:2", "name": "x"},
                    "/api/search": {"results": [{"title": "hit"}]}, "/api/search/ask/simple": {"answer": "42"}}[self.path])

    def log_message(self, *args):
        pass


class Session:
    """A small MCP client."""

    def __init__(self, env, ask=None):
        self.ask, self.asked, self.number = ask, [], 0
        self.process = subprocess.Popen([sys.executable, str(ROOT / "nexhub.py"), "mcp"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=env)
        self.start = self.request("initialize", {"protocolVersion": "2025-06-18", "capabilities": {"elicitation": {}} if ask is not None else {}})
        self.write({"method": "notifications/initialized"})

    def write(self, message):
        self.process.stdin.write((json.dumps(dict(message, jsonrpc="2.0"), ensure_ascii=False) + "\n").encode("utf-8"))
        self.process.stdin.flush()

    def request(self, method, params=None):
        self.number += 1
        self.write({"id": self.number, "method": method, "params": params or {}})
        while True:
            message = json.loads(self.process.stdout.readline())
            if message.get("method") == "elicitation/create":
                self.asked.append(message["params"]["message"])
                self.write({"id": message["id"], "result": {"action": "accept", "content": {"allow": self.ask}}})
            elif message.get("id") == self.number:
                return message

    def tool(self, name, **arguments):
        result = self.request("tools/call", {"name": name, "arguments": arguments})["result"]
        return result["content"][0]["text"], result.get("isError", False)

    def close(self):
        self.process.stdin.close()
        self.process.wait(10)
        self.process.stdout.close()


class HubTest(unittest.TestCase):
    def setUp(self):
        SEEN.clear()
        self.folder = tempfile.TemporaryDirectory()
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), FakeApps)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        url = "http://127.0.0.1:%d" % self.server.server_port
        self.env = dict(os.environ, NEXHUB_HOME=self.folder.name, NEXHUB_VOICEBOX_URL=url, NEXHUB_OPEN_NOTEBOOK_URL=url, NEXHUB_LOCAL_AI_URL=url, PYTHONUTF8="0")
        self.env.pop("NEXHUB_TEST_STDIN", None)

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.folder.cleanup()

    def run_hub(self, *args, typed=None):
        env = dict(self.env, NEXHUB_TEST_STDIN="1") if typed is not None else self.env
        return subprocess.run([sys.executable, str(ROOT / "nexhub.py"), *args], input=(typed or "").encode(), env=env,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT)

    def allow(self, app):
        done = self.run_hub("allow", app, typed="y\n")
        self.assertEqual(done.returncode, 0, done.stdout)

    def test_catalog(self):
        for app_id, app in nexhub.APPS.items():
            for key in ("title", "name", "for", "instead_of", "repo", "license", "platforms", "size", "cost", "install", "ai", "ai_note"):
                self.assertIn(key, app, app_id)
            nexhub.plan(app_id)

    def test_install_needs_a_yes(self):
        done = self.run_hub("install", "voicebox")
        self.assertEqual(done.returncode, 1)
        self.assertIn(b"needs your permission", done.stdout)
        self.assertIn(b"Skipped", self.run_hub("install", "voicebox", typed="n\n").stdout)

    def test_setup_downloads_nothing_without_a_choice(self):
        done = self.run_hub("setup", typed="\n")
        self.assertEqual(done.returncode, 0)
        self.assertIn(b"nexhub connect", done.stdout)

    def test_ai_is_blocked_until_allowed(self):
        client = Session(self.env)
        text, bad = client.tool("voice_speak", text="hi")
        self.assertTrue(bad)
        self.assertIn("nexhub allow voicebox", text)
        self.assertEqual(SEEN, [])
        self.allow("voicebox")
        self.assertFalse(client.tool("voice_speak", text="Olá", voice="Rina")[1])
        self.assertEqual(SEEN, [("/speak", {"text": "Olá", "profile": "Rina"})])
        self.run_hub("block", "voicebox")
        self.assertTrue(client.tool("voice_speak", text="hi")[1])
        client.close()

    def test_ai_can_explain(self):
        client = Session(self.env)
        self.assertIn("own language", client.start["result"]["instructions"])
        apps = json.loads(client.tool("hub_apps")[0])
        self.assertEqual(len(apps), len(nexhub.APPS))
        self.assertIn("ElevenLabs", [a["instead_of"] for a in apps])
        self.assertIn("messages", client.request("prompts/get", {"name": "guide"})["result"])
        client.close()

    def test_notes(self):
        self.allow("open-notebook")
        client = Session(self.env)
        self.assertIn("Café", client.tool("notes_notebooks")[0])
        self.assertIn("source:1", client.tool("notes_add", notebook_id="notebook:1", url="https://example.com")[0])
        self.assertIn("hit", client.tool("notes_search", query="x")[0])
        self.assertEqual(client.tool("notes_ask", question="x")[0], "42")
        self.assertTrue(client.tool("notes_add", notebook_id="notebook:1")[1])
        self.assertTrue(client.tool("notes_search", query="x", other="y")[1])
        self.assertIn("error", client.request("nothing/here"))
        client.close()

    def test_ai_install_asks_the_person(self):
        client = Session(self.env)
        self.assertIn("nexhub install voicebox", client.tool("hub_install", app="voicebox")[0])
        client.close()
        client = Session(self.env, ask=False)
        self.assertIn("said no", client.tool("hub_install", app="nexcrawl")[0])
        self.assertIn("70 MB", client.asked[0])
        self.assertFalse((Path(self.folder.name) / "logs").exists())
        client.close()

    def test_local_ai_uses_an_app_only_after_a_yes(self):
        done = self.run_hub("chat", "say hi", typed="n\n")
        self.assertIn(b"The person said no", done.stdout)
        self.assertNotIn("/speak", [path for path, _ in SEEN])
        done = self.run_hub("chat", "say hi", typed="y\n")
        self.assertIn(b"Done: Voicebox accepted", done.stdout)
        self.assertIn(("/speak", {"text": "hi"}), SEEN)

    def test_local_ai_says_what_is_missing(self):
        self.env["NEXHUB_LOCAL_AI_URL"] = "http://127.0.0.1:9"
        done = self.run_hub("chat", "hi")
        self.assertEqual(done.returncode, 1)
        self.assertIn(b"not running", done.stdout)

    def test_old_app_name_still_works(self):
        self.assertIn(b"NexCrawl", self.run_hub("info", "nexcrawl").stdout)
        (Path(self.folder.name) / "config.json").write_text('{"ai_allowed": ["nexcrawl"]}')
        self.assertIn(b"allowed", self.run_hub("list").stdout)

    def test_bundled_tools_install_and_run(self):
        for app_id in ("nexseo", "nexmate"):
            done = self.run_hub("install", app_id, typed="y\nn\n")
            self.assertEqual(done.returncode, 0, done.stdout)
            self.assertIn(b"Ready. Run:", done.stdout)
            self.assertTrue((Path(self.folder.name) / "apps" / app_id).exists())
        self.assertIn(b"installed", self.run_hub("list").stdout)
        self.allow("nexseo")
        client = Session(self.env)
        text, bad = client.tool("seo_check", url="http://127.0.0.1:%d/page.html" % self.server.server_port)
        self.assertFalse(bad, text)
        self.assertIn('"problems"', text)
        self.assertTrue(client.tool("seo_check", url="not-a-url")[1])
        client.close()

    def test_a_bundled_tool_must_be_installed_first(self):
        client = Session(self.env)
        self.allow("nexseo")
        text, bad = client.tool("seo_keywords", word="coffee")
        self.assertTrue(bad)
        self.assertIn("nexhub install nexseo", text)
        client.close()

    def test_doctor_prints_each_section(self):
        done = self.run_hub("doctor")
        text = done.stdout.decode()
        for part in ("APPS", "OUR OWN TOOLS", "LOCAL AI", "CONNECTIONS"):
            self.assertIn(part, text)
        after = text.split("OUR OWN TOOLS", 1)[1].split("LOCAL AI", 1)[0]
        self.assertIn("NexSEO", after)          # the tools are under their own heading
        self.assertIn("Ollama", text.split("LOCAL AI", 1)[1])

    def test_a_bundled_tool_refreshes_itself_after_an_update(self):
        self.run_hub("install", "nexseo", typed="y\nn\n")
        folder = Path(self.folder.name) / "apps" / "nexseo"
        tool = folder / "nexseo.py"
        tool.write_text("print('old one')", encoding="utf-8")     # pretend an older version is on disk
        (folder / "installed-with.txt").write_text("0.0.1", encoding="utf-8")
        self.allow("nexseo")
        client = Session(self.env)
        text, bad = client.tool("seo_check", url="http://127.0.0.1:%d/page.html" % self.server.server_port)
        client.close()
        self.assertFalse(bad, text)                                # it put the current one back and ran it
        self.assertIn('"problems"', text)
        self.assertNotIn("old one", tool.read_text(encoding="utf-8"))

    def test_someone_elses_limit_is_a_wait_not_a_failure(self):
        import nexhub
        def busy():
            raise nexhub.HubError("trends.google.com is busy right now and asked us to wait.")
        name, ok, detail = nexhub.one_check("Trend", busy)
        self.assertEqual(ok, "WAIT")
        self.assertIn("busy right now", detail)
        name, ok, detail = nexhub.one_check("Other", lambda: (_ for _ in ()).throw(nexhub.HubError("broken")))
        self.assertIs(ok, False)

    def test_first_idea_reads_json(self):
        import nexhub
        nexhub.seo_keywords = lambda word, country="us": '[\n "coffee beans",\n "best coffee beans"\n]'
        self.assertEqual(nexhub.first_idea("coffee beans"), "2 ideas, first: coffee beans")

    def test_doctor_reports_everything(self):
        done = self.run_hub("doctor")
        self.assertIn(b"APPS", done.stdout)
        self.assertIn(b"OUR OWN TOOLS", done.stdout)
        self.assertIn(b"not installed. Run: nexhub install nexseo", done.stdout)
        self.assertIn(b"checks passed", done.stdout)
        self.assertEqual(done.returncode, 1)          # nothing is set up yet, so it reports failures
        for app_id in ("nexseo", "nexmate"):
            self.run_hub("install", app_id, typed="y\nn\n")
        done = self.run_hub("doctor")
        self.assertIn(b"TODO NexMate", done.stdout)   # the model answers, but there are no Slack tokens yet
        self.assertIn(b"Needs setup from you: NexMate", done.stdout)
        self.assertIn(b"PASS Local model", done.stdout)
        self.assertNotIn(b"Traceback", done.stdout)

    def test_the_plan_names_every_download(self):
        for app_id, app in nexhub.APPS.items():
            package = app["install"].get("pip")
            if package:
                self.assertIn(package, nexhub.plan(app_id))
                self.assertNotIn("Nothing else is downloaded", nexhub.plan(app_id))

    def test_an_opened_page_is_not_called_installed(self):
        text = nexhub.finished("voicebox")
        self.assertNotIn("Done", text)
        self.assertIn("not installed yet", text)
        self.assertIn("voice profile", text)
        self.assertEqual(nexhub.finished("nexseo"), "Done: NexSEO")

    def test_a_missing_voice_is_explained(self):
        class NoVoice(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                body = b'{"detail":"No voice profile resolved. Pass `profile`."}'
                self.rfile.read(int(self.headers["Content-Length"]))
                self.send_response(400)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        server = http.server.HTTPServer(("127.0.0.1", 0), NoVoice)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.env["NEXHUB_VOICEBOX_URL"] = "http://127.0.0.1:%d" % server.server_port
        done = self.run_hub("speak", "Hello")
        server.shutdown()
        server.server_close()
        self.assertEqual(done.returncode, 1)
        self.assertIn(b"create a voice profile", done.stdout)
        self.assertNotIn(b"detail", done.stdout)

    def test_web_address_is_checked(self):
        for bad in ("file:///etc/passwd", "--help", "example.com", ""):
            with self.assertRaises(nexhub.HubError):
                nexhub.web_read(bad)


if __name__ == "__main__":
    unittest.main()
