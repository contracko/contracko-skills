import json
import re
import sys
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build_release_artifacts import load_chatgpt_manifest
from check_versions import check


DESTINATION = r"<([^>\n]*)>|((?:\\.|[^\s()<>\\]|\((?:\\.|[^\s()<>\\])*\))+)"
LINK = re.compile(r"(?:\]\(\s*|^ {0,3}\[[^\]\n]+\]:\s*)(?:" + DESTINATION + ")", re.MULTILINE)
CODE = re.compile(r"(?ms)^ {0,3}(`{3,}|~{3,})[^\n]*\n.*?^ {0,3}\1[ 	]*$|(`+)[^`\n]*\2")
SKILL = "./skills/contracko"
MCP = "https://app.contracko.com/mcp"


def relative_destinations(markdown):
    markdown = CODE.sub("", markdown)
    for angle, bare in LINK.findall(markdown):
        destination = re.sub(r"\\([!-/:-@\[-`{-~])", r"\1", angle or bare)
        url = urlsplit(destination)
        if not (url.scheme or url.netloc or url.path.startswith("/")) and url.path:
            yield unquote(url.path)


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class SourceDistributionTests(unittest.TestCase):
    def test_relative_markdown_links_resolve(self):
        skills = ROOT / "skills/contracko"
        self.assertTrue((skills / "SKILL.md").is_file())
        missing = []
        for source in [ROOT / "README.md", *sorted(skills.rglob("*.md"))]:
            for destination in relative_destinations(source.read_text(encoding="utf-8")):
                if not (source.parent / destination).exists():
                    missing.append(f"{source.relative_to(ROOT)}: {destination}")
        self.assertEqual(missing, [])

    def test_markdown_destinations_cover_images_and_reference_links(self):
        self.assertEqual(
            list(relative_destinations(
                '![image](image.png "title") [label](<my file.md#intro>) '
                '[label](notes%20here.md?view=1) [label](notes(draft).md) '
                '[external](https://example.com) [anchor](#top)\n'
                '[ref]: ../reference.md "title"\n[reference][ref]\n'
                '```md\n[example](example.md)\n```\n'
            )),
            ["image.png", "my file.md", "notes here.md", "notes(draft).md", "../reference.md"],
        )

    def test_repo_plugins_load_the_canonical_skill_and_mcp(self):
        descriptors = {
            ".antigravity-plugin/plugin.json": {"displayName": "Contracko", "logo": "assets/logo.svg"},
            ".claude-plugin/plugin.json": {"skills": [SKILL], "icon": "./assets/icon.png"},
            ".cursor-plugin/plugin.json": {"skills": [SKILL], "mcpServers": "./mcp.json"},
            ".codex-plugin/plugin.json": {"skills": "./skills/"},
        }
        for path, fields in descriptors.items():
            with self.subTest(path=path):
                manifest = load(path)
                self.assertEqual(manifest["name"], "contracko")
                self.assertTrue(isinstance(manifest["description"], str) and manifest["description"].strip())
                self.assertEqual({key: manifest[key] for key in fields}, fields)

        self.assertTrue((ROOT / "assets/icon.png").is_file())
        for path in (".claude-plugin/marketplace.json", ".github/plugin/marketplace.json"):
            plugins = load(path)["plugins"]
            self.assertEqual([(plugin["name"], plugin["source"]) for plugin in plugins], [("contracko", "./")])
        for path in (".mcp.json", "mcp.json"):
            self.assertEqual(load(path)["mcpServers"]["contracko"], {"type": "http", "url": MCP})

    def test_antigravity_plugin(self):
        manifest = load(".antigravity-plugin/plugin.json")
        self.assertTrue((ROOT / manifest["logo"]).is_file())
        self.assertTrue(120 <= len(manifest["description"]) <= 160)
        self.assertTrue(1 <= len(manifest["suggestedPrompts"]) <= 3)
        self.assertEqual(manifest["keywords"], load(".cursor-plugin/plugin.json")["keywords"])
        self.assertEqual(load("mcp_config.json"), {"mcpServers": {"contracko": {"serverUrl": MCP}}})

    def test_antigravity_skill_frontmatter(self):
        for path in (ROOT / "skills").glob("*/SKILL.md"):
            with self.subTest(path=path):
                start, header, _ = path.read_text(encoding="utf-8").split("---\n", 2)
                self.assertEqual(start, "")
                fields = dict(re.findall(r"^(name|description):[ \t]*(.*)$", header, re.MULTILINE))
                self.assertEqual(fields["name"].strip("'\""), path.parent.name)
                description = fields["description"].strip().strip("'\"").strip()
                self.assertTrue(1 <= len(description) <= 1024)

    def test_chatgpt_template_resolves_packaged_assets_and_mcp(self):
        listing = load("packaging/directory-listings.json")["chatgpt"]
        manifest = load_chatgpt_manifest(ROOT, listing["version"])
        self.assertEqual(manifest["name"], "contracko")
        self.assertEqual(manifest["mcpServers"], "./.mcp.json")
        for field in ("logo", "composerIcon"):
            asset = manifest["interface"][field]
            self.assertEqual(asset, "./assets/icon.png")
            self.assertTrue((ROOT / "packaging/chatgpt" / asset).is_file())
        self.assertEqual(load("packaging/chatgpt/.mcp.json")["mcpServers"]["contracko"]["url"], MCP)

    def test_extension_registry_and_packages_agree_on_transport(self):
        gemini = load("gemini-extension.json")
        self.assertEqual(gemini["name"], "contracko")
        self.assertEqual(gemini["contextFileName"], "GEMINI.md")
        self.assertTrue((ROOT / gemini["contextFileName"]).is_file())
        self.assertEqual(gemini["mcpServers"]["contracko"], {
            "httpUrl": MCP, "authProviderType": "dynamic_discovery",
        })

        server = load("server.json")
        npm = load("packages/mcp/package.json")
        self.assertEqual(server["remotes"], [{"type": "streamable-http", "url": MCP}])
        self.assertEqual(server["name"], "com.contracko/contracko")
        self.assertEqual(npm["mcpName"], server["name"])
        self.assertEqual(npm["name"], "@contracko/mcp")
        self.assertEqual([package["identifier"] for package in server["packages"]], [npm["name"]])
        self.assertTrue((ROOT / "packages/mcp" / npm["bin"]["contracko-mcp"]).is_file())
        agent_plugin = load("packages/agent-plugin/mcp.json")
        self.assertEqual(agent_plugin["mcpServers"]["contracko"], server["remotes"][0])
        self.assertEqual(load("packages/agent-plugin/plugin.json")["name"], "contracko")
        self.assertEqual(check(ROOT), npm["version"])
