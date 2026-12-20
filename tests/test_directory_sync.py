import hashlib
import json
import sys
import unittest
from http.client import IncompleteRead
from pathlib import Path
from urllib.error import HTTPError


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from check_directory_sync import (
    API,
    CLAUDE,
    CONTRACT,
    CURSOR,
    GITHUB,
    MAIN,
    NPM,
    RAW,
    REGISTRY,
    ROOT,
    run,
    validate_listings,
)


MAIN_SHA = "1" * 40
CLAUDE_SHA = "2" * 40
CURSOR_SHA = "3" * 40
TAG_SHA = "4" * 40
TAG_OBJECT = "5" * 40
PIN_SHA = "b" * 40
SKILL = "skills/contracko/SKILL.md"
EVENTS = "skills/contracko/references/events.md"
APP_REPOSITORY = "contracko/app"
SURFACE_PATH = "docs/mcp-public-surface.json"
PIN_PATH = "src/lib/server/mcp/skill.generated.json"
SURFACE_URL = f"https://raw.githubusercontent.com/{APP_REPOSITORY}/main/{SURFACE_PATH}"
PIN_URL = f"https://raw.githubusercontent.com/{APP_REPOSITORY}/main/{PIN_PATH}"
CONFIG = {"repository": APP_REPOSITORY, "surface": SURFACE_PATH, "pin": PIN_PATH, "token": True}
ANNOTATIONS = {
    "auth_validate": {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
    "clm_update_contract": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
    "clm_delete_notifications": {"readOnlyHint": False, "destructiveHint": True, "idempotentHint": True, "openWorldHint": False},
}
SKILL_BYTES = b"# Contracko skill\n"
EVENTS_BYTES = b"# Events\n"
ARTIFACTS = {
    "contracko-agent-plugin-chatgpt.zip": b"chatgpt candidate",
}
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
VENDORS = {
    "mcpRegistry": {"kind": "registry", "state": "active", "verification": "automated", "versionSource": "manifest"},
    "npm": {"kind": "package", "state": "active", "verification": "automated", "versionSource": "manifest"},
    "githubRelease": {"kind": "release", "state": "active", "verification": "automated", "versionSource": "manifest"},
    "cursor": {"kind": "marketplace", "state": "active", "verification": "automated", "versionSource": "manifest"},
    "geminiCli": {"kind": "client", "state": "documented", "verification": "docs", "versionSource": "manifest"},
    "cline": {"kind": "client", "state": "documented", "verification": "docs", "versionSource": "none"},
    "glama": {"kind": "directory", "state": "absent", "verification": "community", "versionSource": "none"},
}


def tree(files):
    return {
        "truncated": False,
        "tree": [{"path": path, "mode": "100644", "type": "blob", "sha": sha} for path, sha in files.items()],
    }


def resource(path, body):
    return {"uri": f"skill://contracko/{path}", "digest": "sha256:" + hashlib.sha256(body).hexdigest(), "size": len(body)}


class DirectorySyncTests(unittest.TestCase):
    def setUp(self):
        self.refs = (
            f"{MAIN_SHA}\t{MAIN}\n{CLAUDE_SHA}\t{CLAUDE}\n"
            f"{TAG_OBJECT}\trefs/tags/v1.10.0\n{TAG_SHA}\trefs/tags/v1.10.0^{{}}\n"
            f"{'7' * 40}\trefs/tags/v1.9.9\n{'8' * 40}\trefs/tags/v2.0.0-rc.1\n"
        )
        self.config = dict(CONFIG)
        self.listings = {
            "mcpRegistry": dict(VENDORS["mcpRegistry"]),
            "npm": dict(VENDORS["npm"]),
            "githubRelease": dict(VENDORS["githubRelease"]),
            "cursor": dict(VENDORS["cursor"]),
            "geminiCli": dict(VENDORS["geminiCli"]),
            "cline": dict(VENDORS["cline"]),
            "glama": dict(VENDORS["glama"]),
            "claude": {
                "kind": "portal", "state": "active", "verification": "automated", "versionSource": "pinned",
                "pluginName": "contracko", "version": "2.0.0", "appealHold": False,
            },
            "chatgpt": {
                "kind": "portal", "state": "active", "verification": "portal", "versionSource": "pinned",
                "pluginName": "contracko", "version": "3.0.0", "listingId": "plugin_asdk_app_" + "a" * 32,
                "artifact": {
                    "name": "contracko-agent-plugin-chatgpt.zip",
                    "sha256": hashlib.sha256(ARTIFACTS["contracko-agent-plugin-chatgpt.zip"]).hexdigest(),
                },
            },
            "muse": {
                "kind": "portal", "state": "candidate", "verification": "surface", "versionSource": "pinned",
                "version": "1.10.0", "toolCount": 3, "tools": {"read": 1, "write": 1, "sensitive": 1},
            },
        }
        self.surface = {
            "tools": [
                {"name": name, "annotations": dict(annotations), "requiredScopes": []}
                for name, annotations in ANNOTATIONS.items()
            ],
        }
        self.contract = {
            "revision": "9" * 40,
            "tools": [{"name": name, "annotations": dict(annotations)} for name, annotations in ANNOTATIONS.items()],
        }
        self.pin = {"revision": PIN_SHA, "manifest": {"resources": [resource("SKILL.md", SKILL_BYTES), resource("references/events.md", EVENTS_BYTES)]}}
        self.descriptor = {
            "name": "com.contracko/contracko",
            "remotes": [{"type": "streamable-http", "url": "https://app.contracko.com/mcp"}],
            "packages": [{"registryType": "npm", "identifier": "@contracko/mcp", "version": "1.10.0"}],
        }
        self.registry = {
            "server": {
                "name": "com.contracko/contracko",
                "version": "1.10.0",
                "remotes": [{"type": "streamable-http", "url": "https://app.contracko.com/mcp"}],
                "packages": [{"registryType": "npm", "identifier": "@contracko/mcp", "version": "1.10.0"}],
            },
        }
        self.release = {
            "tag_name": "v1.10.0",
            "assets": [
                {"name": name, "state": "uploaded", "browser_download_url": f"https://assets.example/{name}"}
                for name in (
                    "contracko.zip", "contracko-chat.zip", "contracko-agent-plugin.zip",
                    "contracko-agent-plugin-chatgpt.zip", "contracko-openclaw.zip", "contracko-hermes.zip",
                )
            ],
        }
        self.responses = {
            f"{RAW}/{MAIN_SHA}/packaging/manifest.json": {"version": "1.10.0"},
            f"{RAW}/{MAIN_SHA}/packaging/directory-listings.json": self.listings,
            f"{RAW}/{MAIN_SHA}/server.json": self.descriptor,
            f"{RAW}/{MAIN_SHA}/packaging/claude/plugin.json": {"name": "contracko"},
            f"{RAW}/{CLAUDE_SHA}/.claude-plugin/plugin.json": {"name": "contracko", "version": "2.0.0"},
            f"{RAW}/{CURSOR_SHA}/.cursor-plugin/plugin.json": {"name": "contracko", "version": "1.10.0"},
            f"{API}/git/trees/{MAIN_SHA}?recursive=1": tree(FILES),
            f"{API}/git/trees/{TAG_SHA}?recursive=1": tree(FILES),
            f"{API}/git/trees/{CLAUDE_SHA}?recursive=1": tree(CLAUDE_FILES),
            f"{API}/git/trees/{CURSOR_SHA}?recursive=1": tree(FILES),
            f"{API}/releases/latest": self.release,
            f"{API}/compare/{PIN_SHA}...{MAIN_SHA}": {"status": "ahead"},
            NPM: {"name": "@contracko/mcp", "version": "1.10.0"},
            REGISTRY.format("com.contracko%2Fcontracko"): self.registry,
            CURSOR: f'<a href="{GITHUB}/blob/{CURSOR_SHA}/{SKILL}">Contracko</a>',
            SURFACE_URL: self.surface,
            PIN_URL: self.pin,
        }
        self.blobs = {
            f"{RAW}/{PIN_SHA}/{SKILL}": SKILL_BYTES,
            f"{RAW}/{PIN_SHA}/{EVENTS}": EVENTS_BYTES,
            "https://assets.example/contracko-agent-plugin-chatgpt.zip": ARTIFACTS["contracko-agent-plugin-chatgpt.zip"],
        }

    def get_report(self):
        def read(url):
            self.assertIn(url, self.responses)
            body = self.responses[url]
            if isinstance(body, Exception):
                raise body
            return body if isinstance(body, str) else json.dumps(body)

        def read_bytes(url):
            self.assertIn(url, self.blobs)
            return self.blobs[url]

        def local(path):
            self.assertEqual(path, CONTRACT)
            return json.dumps(self.contract)

        report, status = run(read, lambda: self.refs, read_bytes, local, self.config)
        return report, report["checks"], status

    def test_numeric_tag_order_and_independent_directory_versions(self):
        report, checks, status = self.get_report()
        self.assertEqual(status, 0)
        self.assertEqual(checks["tag"]["commit"], TAG_SHA)
        self.assertEqual(checks["tag"]["observed"], "v1.10.0")
        for surface in ("tag", "claude", "cursor", "npm", "github", "registry", "surface", "appPin", "muse"):
            self.assertEqual(checks[surface]["status"], "synced", surface)
        self.assertEqual(checks["chatgpt"]["status"], "manual")
        self.assertEqual(checks["chatgpt"]["expected"], "3.0.0")
        self.assertEqual(report["vendors"]["cline"]["status"], "documented")
        self.assertEqual(report["vendors"]["glama"]["status"], "manual")

    def test_surface_publishes_tool_counts_and_the_contract_baseline(self):
        _, checks, status = self.get_report()
        self.assertEqual(status, 0)
        self.assertEqual(checks["surface"]["toolCount"], 3)
        self.assertEqual(checks["surface"]["tools"], {"read": 1, "write": 1, "sensitive": 1})
        self.assertEqual(checks["muse"]["toolCount"], 3)
        self.assertIsNone(checks["muse"]["action"])
        self.assertEqual(checks["appPin"]["revision"], PIN_SHA)
        self.assertEqual(checks["appPin"]["ancestry"], "ahead")

    def test_stale_content_and_missing_assets_have_specific_actions(self):
        for sha, files in ((TAG_SHA, FILES), (CLAUDE_SHA, CLAUDE_FILES), (CURSOR_SHA, FILES)):
            self.responses[f"{API}/git/trees/{sha}?recursive=1"] = tree({**files, SKILL: "0" * 40})
        self.release["assets"].pop()
        self.responses[NPM] = {"name": "@contracko/mcp", "version": "1.9.9"}
        _, checks, status = self.get_report()
        self.assertEqual(status, 1)
        for surface in ("tag", "claude", "cursor"):
            self.assertEqual(checks[surface]["changedFiles"], [SKILL])
            self.assertEqual(checks[surface]["status"], "drift")
        self.assertIn("resubmit", checks["claude"]["action"])
        self.assertIn("Cursor Marketplace", checks["cursor"]["action"])
        self.assertIn("npm stage approve", checks["npm"]["action"])
        self.assertEqual(checks["github"]["missingAssets"], ["contracko-hermes.zip"])

    def test_registry_must_publish_the_manifest_version_and_descriptor(self):
        self.registry["server"]["version"] = "1.9.9"
        _, checks, status = self.get_report()
        self.assertEqual(status, 1)
        self.assertEqual(checks["registry"]["status"], "drift")
        self.assertEqual(checks["registry"]["observed"], "1.9.9")
        self.assertIn("MCP Registry", checks["registry"]["action"])
        self.registry["server"]["version"] = "1.10.0"
        self.registry["server"]["packages"] = [{"registryType": "npm", "identifier": "@contracko/other", "version": "1.10.0"}]
        _, checks, status = self.get_report()
        self.assertEqual(status, 1)
        self.assertEqual(checks["registry"]["status"], "drift")

    def test_pack_metadata_must_match_the_published_surface(self):
        self.surface["tools"][2]["annotations"]["destructiveHint"] = False
        _, checks, status = self.get_report()
        self.assertEqual(status, 1)
        self.assertEqual(checks["muse"]["status"], "drift")
        self.assertEqual(checks["muse"]["tools"], {"read": 1, "write": 2, "sensitive": 0})
        self.assertIn("3 tools", checks["muse"]["action"])

    def test_contract_baseline_drift_names_the_changed_tools(self):
        self.contract["tools"][1]["annotations"]["readOnlyHint"] = True
        _, checks, status = self.get_report()
        self.assertEqual(status, 1)
        self.assertEqual(checks["surface"]["status"], "drift")
        self.assertEqual(checks["surface"]["changedTools"], ["clm_update_contract"])
        self.assertIn("contract baseline", checks["surface"]["action"])

    def test_unconfigured_surface_is_manual_rather_than_passing(self):
        self.config = {"repository": "", "surface": "", "pin": "", "token": False}
        _, checks, status = self.get_report()
        self.assertEqual(status, 0)
        self.assertEqual(checks["surface"]["status"], "manual")
        self.assertEqual(checks["appPin"]["status"], "manual")
        self.assertIn("CONTRACKO_APP_REPOSITORY", checks["surface"]["action"])

    def test_unreadable_surface_needs_the_read_token(self):
        self.responses[SURFACE_URL] = HTTPError(SURFACE_URL, 404, "Not Found", None, None)
        self.config["token"] = False
        _, checks, status = self.get_report()
        self.assertEqual(status, 0)
        self.assertEqual(checks["surface"]["status"], "manual")
        self.assertEqual(checks["muse"]["status"], "manual")
        self.assertIn("CONTRACKO_APP_TOKEN", checks["surface"]["action"])
        self.config["token"] = True
        _, checks, status = self.get_report()
        self.assertEqual(status, 2)
        self.assertEqual(checks["surface"]["status"], "unknown")

    def test_app_pin_digests_and_ancestry_are_enforced(self):
        self.blobs[f"{RAW}/{PIN_SHA}/{SKILL}"] = b"# changed skill\n"
        _, checks, status = self.get_report()
        self.assertEqual(status, 1)
        self.assertEqual(checks["appPin"]["changedPaths"], ["SKILL.md"])
        self.assertIn("Re-pin the app", checks["appPin"]["action"])
        self.blobs[f"{RAW}/{PIN_SHA}/{SKILL}"] = SKILL_BYTES
        self.responses[f"{API}/compare/{PIN_SHA}...{MAIN_SHA}"] = {"status": "diverged"}
        _, checks, status = self.get_report()
        self.assertEqual(status, 1)
        self.assertEqual(checks["appPin"]["ancestry"], "diverged")
        self.assertIn("reviewed commit", checks["appPin"]["action"])

    def test_chatgpt_artifact_digest_must_match_the_release_asset(self):
        self.blobs["https://assets.example/contracko-agent-plugin-chatgpt.zip"] = b"other payload"
        _, checks, status = self.get_report()
        self.assertEqual(status, 1)
        self.assertEqual(checks["chatgpt"]["status"], "drift")
        self.assertIn("Upload the reviewed", checks["chatgpt"]["action"])
        self.release["assets"] = [asset for asset in self.release["assets"] if not asset["name"].endswith("chatgpt.zip")]
        _, checks, status = self.get_report()
        self.assertEqual(status, 1)
        self.assertIsNone(checks["chatgpt"]["artifactDigest"])

    def test_malformed_vendor_entries_are_rejected(self):
        cases = (
            {"kind": "marketplace-typo"},
            {"verification": "guessed"},
            {"versionSource": "pinned", "version": "latest"},
            {"toolCount": 4, "tools": {"read": 1, "write": 1, "sensitive": 1}},
            {"toolCount": 3, "tools": {"read": 3}},
        )
        for override in cases:
            with self.subTest(override=override):
                listings = {**self.listings, "muse": {**self.listings["muse"], **override}}
                with self.assertRaises(ValueError):
                    validate_listings(listings)

    def test_active_hold_suppresses_claude_resubmission_even_when_ref_is_missing(self):
        self.listings["claude"]["appealHold"] = True
        self.refs = self.refs.replace(f"{CLAUDE_SHA}\t{CLAUDE}\n", "")
        _, checks, status = self.get_report()
        self.assertEqual(status, 0)
        self.assertEqual(checks["claude"]["status"], "held")
        self.assertEqual(checks["claude"]["underlyingStatus"], "drift")
        self.assertEqual(checks["claude"]["action"], "Keep the Claude directory release on hold until the appeal is cleared.")

    def test_unavailable_surfaces_are_distinct_from_confirmed_drift(self):
        self.responses[CURSOR] = "<html><title>Marketplace</title></html>"
        self.responses[NPM] = HTTPError(NPM, 404, "Not Found", None, None)
        self.responses[f"{API}/releases/latest"] = HTTPError(API, 429, "Too Many Requests", None, None)
        _, checks, status = self.get_report()
        self.assertEqual(status, 2)
        self.assertEqual(checks["cursor"]["status"], "unknown")
        self.assertEqual(checks["npm"]["status"], "drift")
        self.assertEqual(checks["github"]["error"], "HTTP 429")

    def test_cursor_checks_the_mcp_descriptor_declared_by_its_manifest(self):
        self.responses[f"{API}/git/trees/{CURSOR_SHA}?recursive=1"] = tree({**FILES, "mcp.json": "0" * 40})
        _, checks, status = self.get_report()
        self.assertEqual(status, 1)
        self.assertEqual(checks["cursor"]["changedFiles"], ["mcp.json"])

    def test_interrupted_response_reports_unavailability_without_lifting_hold(self):
        self.listings["claude"]["appealHold"] = True
        self.responses[f"{API}/git/trees/{CLAUDE_SHA}?recursive=1"] = IncompleteRead(b"")
        self.responses[CURSOR] = IncompleteRead(b"")
        _, checks, status = self.get_report()
        self.assertEqual(status, 2)
        self.assertEqual(checks["claude"]["status"], "held")
        self.assertEqual(checks["claude"]["underlyingStatus"], "unknown")
        self.assertEqual(checks["cursor"]["status"], "unknown")


class ShippedVendorMatrixTests(unittest.TestCase):
    def test_vendor_matrix_is_valid_and_keeps_the_directory_contract(self):
        listings = json.loads((ROOT / "packaging/directory-listings.json").read_text())
        validate_listings(listings)
        self.assertEqual(
            set(listings),
            {
                "mcpRegistry", "npm", "githubRelease", "cursor", "geminiCli", "cline", "claude", "chatgpt", "muse",
                "lobehub", "clawhub", "skillsSh", "glama", "smithery", "pulseMcp", "mcpSo", "dockerMcp",
                "mcpMarket", "awesomeLists",
            },
        )
        self.assertEqual(listings["claude"]["version"], "1.2.10")
        self.assertIs(listings["claude"]["appealHold"], True)
        self.assertEqual(listings["muse"]["toolCount"], 67)
        self.assertEqual(listings["muse"]["tools"], {"read": 28, "write": 10, "sensitive": 29})
        self.assertEqual(
            listings["chatgpt"]["artifact"]["sha256"],
            "410c895aafb71db6c6ed816a4c4d465af74e1523fc6328bbfba0ed2a36743b78",
        )


if __name__ == "__main__":
    unittest.main()
