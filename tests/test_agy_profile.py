"""Run agy-dev against a local Gemini stream and inspect real subagent requests."""

import http.server
import json
import os
from pathlib import Path
import subprocess
import tempfile
import threading
import unittest


ROOT = Path(__file__).resolve().parents[1]


class Gemini(http.server.BaseHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def do_POST(self):
        request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        server = self.server
        tools = {fn["name"] for tool in request["tools"] for fn in tool["functionDeclarations"]}
        prompt = "\n".join(part.get("text", "") for message in [request["systemInstruction"], *request["contents"]]
                           for part in message["parts"])
        part = {"text": "probe ok"}
        if "invoke_subagent" not in tools:
            server.child = prompt, tools
            server.seen.set()
        elif not server.parent:
            server.parent = prompt
            part = {"functionCall": {"name": "invoke_subagent", "args": {
                "TypeName": server.role, "Role": "Protocol tester", "Prompt": "CHILD_JOB: return probe ok",
            }}}
        else:
            # The CLI can resume the parent before the background author reaches the server.
            server.seen.wait(5)
        event = {"candidates": [{"content": {"role": "model", "parts": [part]}, "finishReason": "STOP"}]}
        data = f"data: {json.dumps(event)}\n\n".encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


@unittest.skipUnless(os.environ.get("CLAUDE_DEV_TEST_CLI") == "1", "requires agy and a local HTTP server")
class AgyProfileTests(unittest.TestCase):
    def test_named_agents_share_rules_once_without_parent_history(self):
        with tempfile.TemporaryDirectory() as directory, http.server.ThreadingHTTPServer(
                ("127.0.0.1", 0), Gemini) as server:
            base = Path(directory)
            project = base / "project"
            project.mkdir()
            (project / "AGENTS.md").write_text("PROJECT_RULE\n")
            profile = base / ".agy-dev"
            settings = base / ".gemini/antigravity-cli/settings.json"
            settings.parent.mkdir(parents=True)
            settings.write_text(json.dumps({"modelProvider": "gemini",
                                            "trustedWorkspaces": [str(project), str(profile)]}))
            env = {"PATH": os.environ["PATH"], "HOME": directory, "LANG": "C.UTF-8",
                   "GEMINI_API_KEY": "local-probe-key", "GOOGLE_GEMINI_BASE_URL": f"http://127.0.0.1:{server.server_port}"}
            subprocess.run([ROOT / "install.sh", "--target", "agy"], env=env, cwd=project,
                           capture_output=True, check=True, timeout=15)
            root = (profile / "AGENTS.md").read_text().strip()
            code = root.split("## Code\n", 1)[1].split("\n## ", 1)[0].strip()
            skill = (profile / ".agents/skills/develop/SKILL.md").read_text()
            thread = threading.Thread(target=server.serve_forever)
            thread.start()
            try:
                for role in ("dev", "simplify", "review", "research", "arch"):
                    with self.subTest(role=role):
                        server.role = role
                        server.parent = ""
                        server.seen = threading.Event()
                        result = subprocess.run(
                            [base / ".local/bin/agy-dev", "-p", "PARENT_ONLY", "--print-timeout", "20s"],
                            cwd=project, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=30)
                        self.assertEqual(result.returncode, 0, result.stderr)
                        self.assertTrue(server.seen.is_set(), "No fresh child request")
                        child, tools = server.child
                        self.assertIn(skill.split("description: ", 1)[1].splitlines()[0], server.parent)
                        self.assertNotIn(skill.split("---", 2)[2].strip(), server.parent)
                        for prompt in (server.parent, child):
                            self.assertIn("PROJECT_RULE", prompt)
                            self.assertIn(root, prompt)
                            self.assertEqual(prompt.count(code), 1)
                        self.assertIn("PARENT_ONLY", server.parent)
                        self.assertNotIn("PARENT_ONLY", child)
                        self.assertIn("CHILD_JOB", child)
                        path = ROOT / f"templates/agents/{role}.md"
                        self.assertIn(path.read_text().split("---", 2)[2].strip(), child)
                        expected = {"read_file", "send_message"}
                        if role != "review":
                            expected.add("search_web")
                        if role in ("dev", "simplify"):
                            expected.update({"write_file", "edit_file", "run_command", "manage_task"})
                        # agy also supplies manage_task to read-only roles.
                        self.assertTrue(expected <= tools <= expected | {"manage_task"}, tools)
            finally:
                server.shutdown()
                thread.join()
