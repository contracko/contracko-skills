import hashlib
import json
import os
import sys
import unittest
from http.client import IncompleteRead
from pathlib import Path
from unittest import mock
from urllib.error import HTTPError


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import check_directory_sync

from check_directory_sync import (
    API,
    AUTHORIZED,
    CLAUDE,
    CURSOR,
    GITHUB,
    MAIN,
    NPM,
    RAW,
    REGISTRY,
    ROOT,
    TOKEN,
    request_headers,
    run,
    validate_listings,
)


MAIN_SHA = "1" * 40
CLAUDE_SHA = "2" * 40
CURSOR_SHA = "3" * 40
TAG_SHA = "4" * 40
TAG_OBJECT = "5" * 40
SKILL = "skills/contracko/SKILL.md"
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
    "lobehub": {"kind": "directory", "state": "active", "verification": "community", "versionSource": "none"},
    "muse": {"kind": "portal", "state": "candidate", "verification": "portal", "versionSource": "pinned", "version": "1.10.0"},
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
            "mcpRegistry": dict(VENDORS["mcpRegistry"]),
            "npm": dict(VENDORS["npm"]),
            "githubRelease": dict(VENDORS["githubRelease"]),
            "cursor": dict(VENDORS["cursor"]),
            "geminiCli": dict(VENDORS["geminiCli"]),
            "cline": dict(VENDORS["cline"]),
            "lobehub": dict(VENDORS["lobehub"]),
            "muse": dict(VENDORS["muse"]),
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
        }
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
            NPM: {"name": "@contracko/mcp", "version": "1.10.0"},
            REGISTRY.format("com.contracko%2Fcontracko"): self.registry,
            CURSOR: f'<a href="{GITHUB}/blob/{CURSOR_SHA}/{SKILL}">Contracko</a>',
        }
        self.blobs = {
            "https://assets.example/contracko-agent-plugin-chatgpt.zip": ARTIFACTS["contracko-agent-plugin-chatgpt.zip"],
        }

    def readers(self):
        def read(url):
            self.assertIn(url, self.responses)
            body = self.responses[url]
            if isinstance(body, Exception):
                raise body
            return body if isinstance(body, str) else json.dumps(body)

        def read_bytes(url):
            self.assertIn(url, self.blobs)
            return self.blobs[url]

        return read, read_bytes

    def get_report(self):
        read, read_bytes = self.readers()
        report, status = run(read, lambda: self.refs, read_bytes)
        return report, report["checks"], status

    def test_numeric_tag_order_and_independent_directory_versions(self):
        report, checks, status = self.get_report()
        self.assertEqual(status, 0)
        self.assertEqual(checks["tag"]["commit"], TAG_SHA)
        self.assertEqual(checks["tag"]["observed"], "v1.10.0")
        self.assertEqual(set(checks), {"tag", "claude", "chatgpt", "cursor", "npm", "github", "registry"})
        for name in ("tag", "claude", "cursor", "npm", "github", "registry"):
            self.assertEqual(checks[name]["status"], "synced", name)
        self.assertEqual(checks["chatgpt"]["status"], "manual")
        self.assertEqual(checks["chatgpt"]["expected"], "3.0.0")
        self.assertEqual(report["vendors"]["cline"]["status"], "documented")
        self.assertEqual(report["vendors"]["lobehub"]["status"], "manual")
        self.assertEqual(report["vendors"]["muse"]["status"], "manual")
        self.assertEqual(report["vendors"]["muse"]["state"], "candidate")

    def test_stale_content_and_missing_assets_have_specific_actions(self):
        for sha, files in ((TAG_SHA, FILES), (CLAUDE_SHA, CLAUDE_FILES), (CURSOR_SHA, FILES)):
            self.responses[f"{API}/git/trees/{sha}?recursive=1"] = tree({**files, SKILL: "0" * 40})
        self.release["assets"].pop()
        self.responses[NPM] = {"name": "@contracko/mcp", "version": "1.9.9"}
        _, checks, status = self.get_report()
        self.assertEqual(status, 1)
        for name in ("tag", "claude", "cursor"):
            self.assertEqual(checks[name]["changedFiles"], [SKILL])
            self.assertEqual(checks[name]["status"], "drift")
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

    def test_registry_compares_remote_transport_types(self):
        self.registry["server"]["remotes"] = [{"type": "sse", "url": "https://app.contracko.com/mcp"}]
        _, checks, status = self.get_report()
        self.assertEqual(status, 1)
        self.assertEqual(checks["registry"]["status"], "drift")
        self.assertIn("MCP Registry", checks["registry"]["action"])

    def test_unreadable_descriptor_only_marks_the_registry_unknown(self):
        for failure in (TimeoutError("timed out"), "not json"):
            with self.subTest(failure=type(failure).__name__):
                self.responses[f"{RAW}/{MAIN_SHA}/server.json"] = failure
                _, checks, status = self.get_report()
                self.assertEqual(status, 2)
                self.assertEqual(checks["registry"]["status"], "unknown")
                for name in ("tag", "npm", "cursor"):
                    self.assertEqual(checks[name]["status"], "synced", name)

    def test_truncated_release_asset_is_unknown_rather_than_drift(self):
        asset = next(entry for entry in self.release["assets"] if entry["name"] == "contracko-agent-plugin-chatgpt.zip")
        payload = ARTIFACTS["contracko-agent-plugin-chatgpt.zip"]
        asset["size"] = len(payload) + 1
        _, checks, status = self.get_report()
        self.assertEqual(status, 2)
        self.assertEqual(checks["chatgpt"]["status"], "unknown")
        asset["size"] = len(payload)
        _, checks, status = self.get_report()
        self.assertEqual(status, 0)
        self.assertEqual(checks["chatgpt"]["status"], "manual")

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
            {"verification": "surface"},
            {"versionSource": "pinned", "version": "latest"},
        )
        for override in cases:
            with self.subTest(override=override):
                listings = {**self.listings, "cursor": {**self.listings["cursor"], **override}}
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

    def test_interrupted_response_reports_unavailability_without_lifting_hold(self):
        self.listings["claude"]["appealHold"] = True
        self.responses[f"{API}/git/trees/{CLAUDE_SHA}?recursive=1"] = IncompleteRead(b"")
        self.responses[CURSOR] = IncompleteRead(b"")
        _, checks, status = self.get_report()
        self.assertEqual(status, 2)
        self.assertEqual(checks["claude"]["status"], "held")
        self.assertEqual(checks["claude"]["underlyingStatus"], "unknown")
        self.assertEqual(checks["cursor"]["status"], "unknown")

    def test_confirmed_drift_outranks_an_unobservable_source(self):
        self.responses[CURSOR] = "<html><title>Marketplace</title></html>"
        self.responses[f"{API}/releases/latest"] = HTTPError(API, 429, "Too Many Requests", None, None)
        self.responses[NPM] = {"name": "@contracko/mcp", "version": "1.9.9"}
        _, checks, status = self.get_report()
        self.assertEqual(status, 1)
        self.assertEqual(checks["npm"]["status"], "drift")
        self.assertEqual(checks["cursor"]["status"], "unknown")
        self.assertEqual(checks["github"]["error"], "HTTP 429")

    def test_unknown_only_run_reports_drift_free_uncertainty(self):
        self.responses[NPM] = HTTPError(NPM, 429, "Too Many Requests", None, None)
        self.responses[CURSOR] = IncompleteRead(b"")
        _, checks, status = self.get_report()
        self.assertEqual(status, 2)
        self.assertEqual(checks["npm"]["status"], "unknown")
        self.assertEqual(checks["cursor"]["status"], "unknown")
        self.assertEqual({name for name, check in checks.items() if check["status"] == "drift"}, set())

    def test_an_unreadable_repository_reports_that_the_check_could_not_run(self):
        self.refs = f"{CLAUDE_SHA}\t{CLAUDE}\n"
        read, read_bytes = self.readers()
        report, status = run(read, lambda: self.refs, read_bytes)
        self.assertEqual(status, 3)
        self.assertEqual(report["error"], "ValueError")
        self.assertNotIn("checks", report)

    def test_authorization_header_stays_inside_the_repository_api(self):
        with mock.patch.dict(os.environ, {TOKEN: "review-token"}):
            self.assertEqual(request_headers(f"{API}/releases/latest")["Authorization"], "Bearer review-token")
            self.assertEqual(request_headers(AUTHORIZED)["Authorization"], "Bearer review-token")
            for url in (
                f"{RAW}/{MAIN_SHA}/packaging/manifest.json",
                CURSOR,
                NPM,
                REGISTRY.format("com.contracko%2Fcontracko"),
                "https://api.github.com/repos/contracko/contracko-skills-archive/releases/latest",
                "https://api.github.com/repos/contracko/contracko",
                "https://api.github.com/user",
            ):
                self.assertNotIn("Authorization", request_headers(url), url)
                self.assertEqual(request_headers(url)["User-Agent"], "contracko-directory-sync")
        with mock.patch.dict(os.environ, {TOKEN: ""}):
            self.assertNotIn("Authorization", request_headers(f"{API}/releases/latest"))

    def test_cursor_checks_the_mcp_descriptor_declared_by_its_manifest(self):
        self.responses[f"{API}/git/trees/{CURSOR_SHA}?recursive=1"] = tree({**FILES, "mcp.json": "0" * 40})
        _, checks, status = self.get_report()
        self.assertEqual(status, 1)
        self.assertEqual(checks["cursor"]["changedFiles"], ["mcp.json"])


class DownloadIntegrityTests(unittest.TestCase):
    def fetch(self, body, declared):
        response = mock.MagicMock()
        response.__enter__.return_value.headers.get.return_value = None if declared is None else str(declared)
        response.__enter__.return_value.read.return_value = body
        with mock.patch.object(check_directory_sync, "urlopen", return_value=response):
            return check_directory_sync.fetch_bytes("https://assets.example/contracko-agent-plugin-chatgpt.zip")

    def test_matching_content_length_is_accepted(self):
        self.assertEqual(self.fetch(b"zip payload", 11), b"zip payload")

    def test_absent_content_length_is_accepted(self):
        self.assertEqual(self.fetch(b"zip payload", None), b"zip payload")

    def test_truncated_content_length_is_refused(self):
        with self.assertRaises(ValueError):
            self.fetch(b"zip payload", 12)


class ShippedVendorMatrixTests(unittest.TestCase):
    def test_vendor_matrix_is_valid_and_keeps_the_directory_contract(self):
        listings = json.loads((ROOT / "packaging/directory-listings.json").read_text())
        validate_listings(listings)
        self.assertEqual(
            set(listings),
            {
                "mcpRegistry", "npm", "githubRelease", "cursor", "claude", "chatgpt", "muse",
                "geminiCli", "cline", "lobehub", "clawhub", "skillsSh",
            },
        )
        self.assertEqual(listings["claude"]["version"], "1.2.10")
        self.assertIs(listings["claude"]["appealHold"], True)
        self.assertEqual(
            listings["chatgpt"]["artifact"]["sha256"],
            "357251262cfa88c307951d0a44b3f6097fbd781194cc5f74a174f4c1d533ea61",
        )
        self.assertEqual(
            {field for listing in listings.values() for field in listing} & {"toolCount", "tools"},
            set(),
        )


if __name__ == "__main__":
    unittest.main()
