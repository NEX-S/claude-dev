"""Check installed Codex overlays and, optionally, scripted local Responses requests."""

import http.server
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading
import tomllib
import unittest


ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "templates" / "codex"
CODEX = shutil.which("codex")


class CodexProfileTests(unittest.TestCase):
    def test_roles_use_supported_overrides_and_preserve_model_inheritance(self):
        config = tomllib.loads((TEMPLATES / "config.toml").read_text())
        self.assertEqual(config["model_auto_compact_token_limit"], 800000)
        self.assertNotIn("model", config)
        self.assertNotIn("model_reasoning_effort", config)
        self.assertEqual(config["model_instructions_file"], "instructions.md")
        self.assertEqual(config["agents"].pop("max_concurrent_threads_per_session"), 9)
        self.assertEqual(set(config["agents"]), {"research", "arch", "dev", "simplify", "review"})
        self.assertEqual({path.stem for path in (TEMPLATES / "agents").glob("*.toml")},
                         set(config["agents"]))
        for name, registration in config["agents"].items():
            with self.subTest(role=name):
                path = (TEMPLATES / registration["config_file"]).resolve()
                self.assertTrue(path.is_relative_to(TEMPLATES.resolve()))
                role = tomllib.loads(path.read_text())
                # Subagent instructions do not create a separate permission boundary.
                self.assertEqual(set(role), {"name", "description", "developer_instructions"})
                self.assertEqual(role["name"], name)
                self.assertEqual(role["description"], registration["description"])
                self.assertTrue(role["developer_instructions"].strip())
                self.assertNotIn("model", role)
                self.assertNotIn("model_reasoning_effort", role)

    @unittest.skipUnless(CODEX and shutil.which("bun"), "Codex CLI and Bun are required")
    def test_installed_native_overlay_preserves_base_configuration(self):
        with tempfile.TemporaryDirectory(prefix="codex-overlay-test-") as directory:
            root = Path(directory)
            home, project = root / "home with (spaces)", root / "project"
            native = home / ".codex"
            native.mkdir(parents=True)
            project.mkdir()
            (project / ".git").mkdir()
            (project / "AGENTS.md").write_text("PROJECT_INSTRUCTIONS_MARKER\n")
            (native / "AGENTS.md").write_text("DEFAULT_INSTRUCTIONS_MARKER\n")
            (native / "AGENTS.override.md").write_text("DEFAULT_OVERRIDE_MARKER\n")
            base = native / "config.toml"
            base.write_text(
                'developer_instructions = "BASE_DEVELOPER_MARKER"\n'
                'model = "base-model-marker"\n'
                'model_provider = "base-provider"\n'
                'model_reasoning_effort = "high"\n'
                'sandbox_mode = "read-only"\n'
                'approval_policy = "on-request"\n'
                'cli_auth_credentials_store = "file"\n'
                '[model_providers.base-provider]\n'
                'name = "Base provider"\n'
                'base_url = "http://127.0.0.1:1/v1"\n'
                'wire_api = "responses"\n'
                'requires_openai_auth = false\n'
            )
            auth = native / "auth.json"
            auth.write_text(json.dumps({"auth_mode": "apikey", "OPENAI_API_KEY": "sk-local-overlay-test"}))
            history = native / "history.jsonl"
            history.write_text("{\"probe\":\"preserve history\"}\n")
            preserved = {path: path.read_bytes() for path in (base, auth, history)}
            env = {
                "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                "HOME": str(home),
                "XDG_CONFIG_HOME": str(root / "config"),
                "XDG_CACHE_HOME": str(root / "cache"),
                "XDG_DATA_HOME": str(root / "data"),
                "LANG": "C.UTF-8",
            }

            def run(*args, expected=0):
                result = subprocess.run(args, cwd=project, env=env, capture_output=True,
                                        text=True, timeout=20)
                self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
                return result

            run(str(ROOT / "install.sh"), "--home", str(home), "--target", "codex")
            wrapper = str(home / ".local/bin/codex-dev")
            profile = native / "dev.config.toml"
            installed = tomllib.loads(profile.read_text())
            self.assertEqual(installed["model_auto_compact_token_limit"], 800000)
            self.assertFalse(installed["analytics"]["enabled"])
            self.assertFalse(installed["feedback"]["enabled"])
            self.assertEqual(installed["otel"], {
                "exporter": "none", "trace_exporter": "none", "metrics_exporter": "none",
            })
            self.assertTrue(installed["notice"]["hide_full_access_warning"])
            instructions = home / ".codex-dev/instructions.md"
            self.assertEqual(installed["model_instructions_file"], str(instructions))
            self.assertEqual(instructions.read_bytes(), (TEMPLATES / "instructions.md").read_bytes())
            workflow = home / ".codex-dev/skills/develop/SKILL.md"
            expected_root = (ROOT / "templates/CLAUDE.md").read_text().replace(
                "skills/develop/SKILL.md", f"<{workflow}>")
            self.assertEqual(installed["developer_instructions"], expected_root)
            expected_agents = tomllib.loads((TEMPLATES / "config.toml").read_text())["agents"]
            self.assertEqual(installed["agents"]["max_concurrent_threads_per_session"],
                             expected_agents.pop("max_concurrent_threads_per_session"))
            for name, registration in expected_agents.items():
                self.assertEqual(installed["agents"][name], {
                    **registration,
                    "config_file": str(home / ".codex-dev" / registration["config_file"]),
                })
                self.assertEqual(Path(installed["agents"][name]["config_file"]).read_bytes(),
                                 (TEMPLATES / registration["config_file"]).read_bytes())
            self.assertEqual(workflow.read_bytes(), (ROOT / "templates/skills/develop/SKILL.md").read_bytes())

            for command, development in ((CODEX, False), (wrapper, True)):
                with self.subTest(command=command):
                    result = run(command, "--no-daemon", "debug", "prompt-input")
                    text = "\n".join(part.get("text", "") for item in json.loads(result.stdout)
                                     for part in item.get("content", []))
                    self.assertIn("PROJECT_INSTRUCTIONS_MARKER", text)
                    self.assertIn("DEFAULT_OVERRIDE_MARKER", text)
                    self.assertNotIn("DEFAULT_INSTRUCTIONS_MARKER", text)
                    self.assertEqual(expected_root.strip() in text, development)
                    self.assertEqual("BASE_DEVELOPER_MARKER" in text, not development)
                    self.assertEqual(str(workflow) in text, development)
                    self.assertNotIn(workflow.read_text().split("---", 2)[2].strip(), text)
                    description = workflow.read_text().split("description: ", 1)[1].splitlines()[0]
                    self.assertNotIn(description, text)
                    permissions = next(part["text"] for item in json.loads(result.stdout)
                                       for part in item.get("content", [])
                                       if part.get("text", "").startswith("<permissions instructions>"))
                    self.assertIn('`sandbox_mode` is `danger-full-access`' if development else
                                  '`sandbox_mode` is `read-only`', permissions)
                    self.assertEqual("Approval policy is currently never" in permissions, development)

            # The OpenAI transport includes base instructions in the rendered input;
            # the generic Responses transport sends them separately from that list.
            result = run(wrapper, "-c", 'model_provider="openai"', "--model", "gpt-6.1-sol",
                         "--no-daemon", "debug", "prompt-input")
            text = "\n".join(part.get("text", "") for item in json.loads(result.stdout)
                             for part in item.get("content", []))
            self.assertIn(instructions.read_text().strip(), text)

            # Wrong base values must remain visible to native validation through the overlay.
            for field, replacement in (("model", 'model = 123'),
                                       ("model_provider", 'model_provider = "missing-provider-marker"')):
                with self.subTest(base_field=field):
                    original = preserved[base].decode()
                    line = next(line for line in original.splitlines() if line.startswith(field + " ="))
                    base.write_text(original.replace(line, replacement))
                    rejected = run(wrapper, "--no-daemon", "debug", "prompt-input", expected=1)
                    self.assertIn("string" if field == "model" else "missing-provider-marker", rejected.stderr)
                    base.write_bytes(preserved[base])

            for path, original in preserved.items():
                self.assertEqual(path.read_bytes(), original, str(path))
            self.assertFalse((home / ".codex-dev/auth.json").exists())
            # Profile flags are intentionally unsupported by Codex's account-management commands.
            rejected = run(wrapper, "login", "status", expected=1)
            self.assertIn("--profile only applies", rejected.stderr)

    @unittest.skipUnless(os.environ.get("CLAUDE_DEV_TEST_CLI") == "1", "requires a local HTTP server")
    def test_fresh_subagent_gets_role_and_project_but_not_parent_history(self):
        prompts = {}
        child_seen = threading.Event()

        class Responses(http.server.BaseHTTPRequestHandler):
            def log_message(self, *_args):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                prompt = "\n".join(part.get("text", part.get("encrypted_content", ""))
                                   for message in body["input"] for part in message.get("content", []))
                if not prompts:
                    prompts["parent"] = prompt
                    item = {
                        "type": "function_call", "name": "spawn_agent", "namespace": "collaboration",
                        "call_id": "delegate", "id": "fc_delegate",
                        "arguments": json.dumps({"agent_type": role, "task_name": "probe",
                                                 "message": "CHILD_JOB", "fork_turns": "none"}),
                    }
                else:
                    # The parent can resume before the child makes its first request.
                    if any(m.get("recipient") == "/root/probe" for m in body["input"]):
                        prompts["child"] = prompt
                        child_seen.set()
                    else:
                        child_seen.wait(5)
                    item = {"type": "message", "role": "assistant", "id": "msg_done",
                            "content": [{"type": "output_text", "text": "done"}]}
                events = [
                    {"type": "response.output_item.done", "item": item},
                    {"type": "response.completed", "response": {"id": "resp_probe", "status": "completed"}},
                ]
                data = "".join(f"data: {json.dumps(event)}\n\n" for event in events).encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

        with tempfile.TemporaryDirectory() as directory, http.server.ThreadingHTTPServer(
                ("127.0.0.1", 0), Responses) as server:
            home = Path(directory)
            project = home / "project"
            project.mkdir()
            (project / "AGENTS.md").write_text("PROJECT_RULE\n")
            env = {"PATH": os.environ["PATH"], "HOME": directory, "LANG": "C.UTF-8"}
            subprocess.run([ROOT / "install.sh", "--target", "codex"], cwd=project, env=env,
                           capture_output=True, check=True, timeout=20)
            (home / ".codex/config.toml").write_text(
                'model = "gpt-6.1-sol"\nmodel_provider = "probe"\n'
                '[model_providers.probe]\nname = "Probe"\nwire_api = "responses"\n'
                f'base_url = "http://127.0.0.1:{server.server_port}/v1"\n'
                'requires_openai_auth = false\nrequest_max_retries = 0\nstream_max_retries = 0\n'
            )
            thread = threading.Thread(target=server.serve_forever)
            thread.start()
            try:
                code = (ROOT / "templates/CLAUDE.md").read_text().split("## Code\n", 1)[1].split("\n## ", 1)[0].strip()
                for role in ("dev", "simplify", "review"):
                    with self.subTest(role=role):
                        prompts.clear()
                        child_seen.clear()
                        result = subprocess.run(
                            [home / ".local/bin/codex-dev", "--no-daemon", "exec",
                             "--skip-git-repo-check", "PARENT_ONLY"], cwd=project, env=env,
                            capture_output=True, text=True, timeout=20)
                        self.assertEqual(result.returncode, 0, result.stderr)
                        self.assertIn("PARENT_ONLY", prompts["parent"])
                        self.assertIn("child", prompts.keys())
                        child = prompts["child"]
                        expected = tomllib.loads((TEMPLATES / f"agents/{role}.toml").read_text())
                        self.assertIn(expected["developer_instructions"].strip(), child)
                        self.assertIn("CHILD_JOB", child)
                        self.assertIn("PROJECT_RULE", child)
                        self.assertEqual(child.count(code), 0 if role == "review" else 1)
                        self.assertNotIn("PARENT_ONLY", child)
                        self.assertNotIn(str(home / ".codex-dev/skills/develop/SKILL.md"), child)
            finally:
                server.shutdown()
                thread.join()


if __name__ == "__main__":
    unittest.main()
