"""Tests for scripts/docs-only-write.py, the hook that keeps doc agents in docs/.

Standard library only: python3 -m unittest discover -s plugins/dev-workflow/tests
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(__file__), "..", "scripts", "docs-only-write.py")


def run_hook(payload):
    """Run the hook with a payload (dict, or raw str) and return its exit code."""
    data = payload if isinstance(payload, str) else json.dumps(payload)
    result = subprocess.run(
        [sys.executable, SCRIPT], input=data, capture_output=True, text=True, check=False
    )
    return result.returncode


class DocsOnlyWriteTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.project = os.path.realpath(self._tmp.name)
        os.makedirs(os.path.join(self.project, "docs"))
        os.makedirs(os.path.join(self.project, "src"))

    def tearDown(self):
        self._tmp.cleanup()

    def payload(self, agent, path):
        p = {"cwd": self.project, "tool_name": "Write", "tool_input": {"file_path": path}}
        if agent is not None:
            p["agent_type"] = agent
        return p

    # Doc agents: allowed inside docs/, blocked everywhere else.
    def test_doc_agents_may_write_docs(self):
        for agent in ("investigator", "planner", "reviewer", "validator"):
            with self.subTest(agent=agent):
                self.assertEqual(run_hook(self.payload(f"dev-workflow:{agent}", "docs/04-review.md")), 0)

    def test_absolute_path_inside_docs_allowed(self):
        path = os.path.join(self.project, "docs", "x.md")
        self.assertEqual(run_hook(self.payload("dev-workflow:reviewer", path)), 0)

    def test_doc_agents_blocked_outside_docs(self):
        for agent in ("investigator", "planner", "reviewer", "validator"):
            with self.subTest(agent=agent):
                self.assertEqual(run_hook(self.payload(f"dev-workflow:{agent}", "src/app.py")), 2)

    def test_dotdot_escape_blocked(self):
        self.assertEqual(run_hook(self.payload("dev-workflow:reviewer", "docs/../src/app.py")), 2)
        self.assertEqual(run_hook(self.payload("dev-workflow:reviewer", "../outside.md")), 2)

    def test_lookalike_dir_blocked(self):
        # "docs-old/" starts with "docs" but is not inside docs/.
        self.assertEqual(run_hook(self.payload("dev-workflow:reviewer", "docs-old/x.md")), 2)

    def test_symlink_out_of_docs_blocked(self):
        os.symlink(os.path.join(self.project, "src"), os.path.join(self.project, "docs", "link"))
        self.assertEqual(run_hook(self.payload("dev-workflow:reviewer", "docs/link/app.py")), 2)

    def test_notebook_path_checked(self):
        p = {"cwd": self.project, "agent_type": "dev-workflow:planner",
             "tool_input": {"notebook_path": "src/nb.ipynb"}}
        self.assertEqual(run_hook(p), 2)

    # Fail closed for doc agents when input is unusable.
    def test_missing_path_blocked(self):
        p = {"cwd": self.project, "agent_type": "dev-workflow:reviewer", "tool_input": {}}
        self.assertEqual(run_hook(p), 2)

    def test_unparseable_input_blocked(self):
        self.assertEqual(run_hook("not json"), 2)

    # Everyone else is left alone.
    def test_main_session_unrestricted(self):
        self.assertEqual(run_hook(self.payload(None, "src/app.py")), 0)

    def test_worker_unrestricted(self):
        self.assertEqual(run_hook(self.payload("dev-workflow:worker", "src/app.py")), 0)

    def test_other_plugins_reviewer_unrestricted(self):
        self.assertEqual(run_hook(self.payload("other-plugin:reviewer", "src/app.py")), 0)


if __name__ == "__main__":
    unittest.main()
