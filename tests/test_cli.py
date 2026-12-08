import json
from pathlib import Path
import subprocess
import sys
import unittest

from repo_audit import analyze, markdown

SCRIPT = str(Path(__file__).resolve().parents[1] / "repo_audit.py")


class CliTests(unittest.TestCase):
    def run_cli(self, data, *args):
        return subprocess.run([sys.executable, SCRIPT, "-", *args], input=data,
                              text=True, capture_output=True)

    def test_empty_stdin_json(self):
        result = self.run_cli("[]", "--format", "json")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout)["repository_count"], 0)
        self.assertEqual(result.stderr, "")

    def test_bad_json_and_metadata_exit_two_without_traceback(self):
        for data in ("{", '[{"full_name":"alice/x"}]'):
            result = self.run_cli(data)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, "")
            self.assertNotIn("Traceback", result.stderr)

    def test_missing_file(self):
        result = subprocess.run([sys.executable, SCRIPT, "/nonexistent/audit.json"],
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("repo-audit:", result.stderr)

    def test_markdown_escapes_untrusted_cells(self):
        report = analyze([dict(full_name="alice/<b>|`x\n", stargazers_count=16,
                               fork=False, archived=False, private=True)])
        output = markdown(report)
        self.assertIn("alice/&lt;b&gt;&#124;&#96;x", output)
        self.assertNotIn("<b>", output)
        self.assertIn("| 16 | 128 | 112 | missing-description, private |", output)


if __name__ == "__main__":
    unittest.main()
