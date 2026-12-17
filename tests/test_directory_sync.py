import json
import sys
import unittest
from http.client import IncompleteRead
from pathlib import Path
from urllib.error import HTTPError


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from check_directory_sync import API, CLAUDE, CURSOR, GITHUB, MAIN, NPM, RAW, run


MAIN_SHA = "1" * 40
CLAUDE_SHA = "2" * 40
CURSOR_SHA = "3" * 40
TAG_SHA = "4" * 40
TAG_OBJECT = "5" * 40
SKILL = "skills/contracko/SKILL.md"
FILES = {
    SKILL: "a" * 40,
    ".mcp.json": "b" * 40,
    "LICENSE": "c" * 40,
    "assets/icon.png": "d" * 40,
    "packaging/claude/README.md": "e" * 40,
    ".cursor-plugin/plugin.json": "f" * 40,
    "mcp.json": "9" * 40,
}
CLAUDE_FILES = {
    SKILL: FILES[SKILL],
    ".mcp.json": FILES[".mcp.json"],
    "LICENSE": FILES["LICENSE"],
    ".claude-plugin/icon.png": FILES["assets/icon.png"],
    ".claude-plugin/plugin.json": "6" * 40,
    "README.md": FILES["packaging/claude/README.md"],
}


def tree(files):
    return {
        "truncated": False,
        "tree": [{"path": path, "mode": "100644", "type": "blob", "sha": sha} for path, sha in files.items()],
    }


class DirectorySyncTests(unittest.TestCase):
    def setUp(self):
        self.refs = (
            f"{MAIN_SHA}\t{MAIN}\n{CLAUDE_SHA}\t{CLAUDE}\n"
            f"{TAG_OBJECT}\trefs/tags/v1.10.0\n{TAG_SHA}\trefs/tags/v1.10.0^{{}}\n"
            f"{'7' * 40}\trefs/tags/v1.9.9\n{'8' * 40}\trefs/tags/v2.0.0-rc.1\n"
        )
        self.listings = {
            "claude": {"pluginName": "contracko", "version": "2.0.0", "appealHold": False},
            "chatgpt": {
                "pluginName": "contracko", "version": "3.0.0", "listingId": "plugin_asdk_app_" + "a" * 32,
            },
        }
        self.release = {
            "tag_name": "v1.10.0",
            "assets": [{"name": name, "state": "uploaded"} for name in (
                "contracko.zip", "contracko-chat.zip", "contracko-agent-plugin.zip",
                "contracko-agent-plugin-chatgpt.zip", "contracko-openclaw.zip", "contracko-hermes.zip",
            )],
        }
        self.responses = {
            f"{RAW}/{MAIN_SHA}/packaging/manifest.json": {"version": "1.10.0"},
            f"{RAW}/{MAIN_SHA}/packaging/directory-listings.json": self.listings,
            f"{RAW}/{MAIN_SHA}/packaging/claude/plugin.json": {"name": "contracko"},
            f"{RAW}/{CLAUDE_SHA}/.claude-plugin/plugin.json": {"name": "contracko", "version": "2.0.0"},
            f"{RAW}/{CURSOR_SHA}/.cursor-plugin/plugin.json": {"name": "contracko", "version": "1.10.0"},
            f"{API}/git/trees/{MAIN_SHA}?recursive=1": tree(FILES),
            f"{API}/git/trees/{TAG_SHA}?recursive=1": tree(FILES),
            f"{API}/git/trees/{CLAUDE_SHA}?recursive=1": tree(CLAUDE_FILES),
            f"{API}/git/trees/{CURSOR_SHA}?recursive=1": tree(FILES),
            f"{API}/releases/latest": self.release,
            NPM: {"name": "@contracko/mcp", "version": "1.10.0"},
            CURSOR: f'<a href="{GITHUB}/blob/{CURSOR_SHA}/{SKILL}">Contracko</a>',
        }

    def get_report(self):
        def read(url):
            self.assertIn(url, self.responses)
            body = self.responses[url]
            if isinstance(body, Exception):
                raise body
            return body if isinstance(body, str) else json.dumps(body)

        report, status = run(read, lambda: self.refs)
        return report["checks"], status

    def test_numeric_tag_order_and_independent_directory_versions(self):
        checks, status = self.get_report()
        self.assertEqual(status, 0)
        self.assertEqual(checks["tag"]["commit"], TAG_SHA)
        self.assertEqual(checks["tag"]["observed"], "v1.10.0")
        for surface in ("tag", "claude", "cursor", "npm", "github"):
            self.assertEqual(checks[surface]["status"], "synced", surface)
        self.assertEqual(checks["chatgpt"]["status"], "manual")
        self.assertEqual(checks["chatgpt"]["expected"], "3.0.0")

    def test_stale_content_and_missing_assets_have_specific_actions(self):
        for sha, files in ((TAG_SHA, FILES), (CLAUDE_SHA, CLAUDE_FILES), (CURSOR_SHA, FILES)):
            self.responses[f"{API}/git/trees/{sha}?recursive=1"] = tree({**files, SKILL: "0" * 40})
        self.release["assets"].pop()
        self.responses[NPM] = {"name": "@contracko/mcp", "version": "1.9.9"}
        checks, status = self.get_report()
        self.assertEqual(status, 1)
        for surface in ("tag", "claude", "cursor"):
            self.assertEqual(checks[surface]["changedFiles"], [SKILL])
            self.assertEqual(checks[surface]["status"], "drift")
        self.assertIn("resubmit", checks["claude"]["action"])
        self.assertIn("Cursor Marketplace", checks["cursor"]["action"])
        self.assertIn("npm stage approve", checks["npm"]["action"])
        self.assertEqual(checks["github"]["missingAssets"], ["contracko-hermes.zip"])

    def test_active_hold_suppresses_claude_resubmission_even_when_ref_is_missing(self):
        self.listings["claude"]["appealHold"] = True
        self.refs = self.refs.replace(f"{CLAUDE_SHA}\t{CLAUDE}\n", "")
        checks, status = self.get_report()
        self.assertEqual(status, 0)
        self.assertEqual(checks["claude"]["status"], "held")
        self.assertEqual(checks["claude"]["underlyingStatus"], "drift")
        self.assertEqual(checks["claude"]["action"], "Keep the Claude directory release on hold until the appeal is cleared.")

    def test_unavailable_surfaces_are_distinct_from_confirmed_drift(self):
        self.responses[CURSOR] = "<html><title>Marketplace</title></html>"
        self.responses[NPM] = HTTPError(NPM, 404, "Not Found", None, None)
        self.responses[f"{API}/releases/latest"] = HTTPError(API, 429, "Too Many Requests", None, None)
        checks, status = self.get_report()
        self.assertEqual(status, 2)
        self.assertEqual(checks["cursor"]["status"], "unknown")
        self.assertEqual(checks["npm"]["status"], "drift")
        self.assertEqual(checks["github"]["error"], "HTTP 429")

    def test_cursor_checks_the_mcp_descriptor_declared_by_its_manifest(self):
        self.responses[f"{API}/git/trees/{CURSOR_SHA}?recursive=1"] = tree({**FILES, "mcp.json": "0" * 40})
        checks, status = self.get_report()
        self.assertEqual(status, 1)
        self.assertEqual(checks["cursor"]["changedFiles"], ["mcp.json"])

    def test_interrupted_response_reports_unavailability_without_lifting_hold(self):
        self.listings["claude"]["appealHold"] = True
        self.responses[f"{API}/git/trees/{CLAUDE_SHA}?recursive=1"] = IncompleteRead(b"")
        self.responses[CURSOR] = IncompleteRead(b"")
        checks, status = self.get_report()
        self.assertEqual(status, 2)
        self.assertEqual(checks["claude"]["status"], "held")
        self.assertEqual(checks["claude"]["underlyingStatus"], "unknown")
        self.assertEqual(checks["cursor"]["status"], "unknown")
