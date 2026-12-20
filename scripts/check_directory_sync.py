#!/usr/bin/env python3
"""Report release, vendor and directory drift using read-only public observations."""

import argparse
import hashlib
import json
import os
import re
import subprocess
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

from build_directory_candidates import listing_version
from build_release_artifacts import COMMIT_PATTERN, VERSION_PATTERN

REPOSITORY = "contracko/contracko-skills"
GITHUB = f"https://github.com/{REPOSITORY}"
API = f"https://api.github.com/repos/{REPOSITORY}"
RAW = f"https://raw.githubusercontent.com/{REPOSITORY}"
CURSOR = "https://cursor.com/marketplace/contracko"
NPM = "https://registry.npmjs.org/@contracko%2fmcp/latest"
REGISTRY = "https://registry.modelcontextprotocol.io/v0/servers/{}/versions/latest"
MAIN = "refs/heads/main"
CLAUDE = "refs/heads/claude-directory-release"
SKILL = "skills/contracko/SKILL.md"
CONTRACT = "tests/fixtures/mcp-contract.json"
ROOT = Path(__file__).resolve().parents[1]
HINTS = ("destructiveHint", "idempotentHint", "openWorldHint", "readOnlyHint")
CLASSES = ("read", "write", "sensitive")
KINDS = {"registry", "package", "release", "marketplace", "portal", "directory", "client"}
STATES = {"active", "absent", "candidate", "unverified", "documented"}
VERIFICATIONS = {"automated", "surface", "portal", "community", "docs"}
VERSION_SOURCES = {"manifest", "pinned", "none"}
CHECKED = {
    "mcpRegistry": "registry",
    "npm": "npm",
    "githubRelease": "github",
    "cursor": "cursor",
    "chatgpt": "chatgpt",
    "claude": "claude",
    "muse": "muse",
}
DECLARED = {"portal": "manual", "surface": "manual", "community": "manual", "docs": "documented"}
APP_REPOSITORY = "CONTRACKO_APP_REPOSITORY"
APP_SURFACE = "CONTRACKO_SURFACE_PATH"
APP_PIN = "CONTRACKO_APP_PIN_PATH"
APP_TOKEN = "CONTRACKO_APP_TOKEN"
AUTHORIZED = ("https://api.github.com/", "https://raw.githubusercontent.com/")
CONFIG_ACTION = (
    f"Set {APP_REPOSITORY}, {APP_SURFACE}, {APP_PIN} and {APP_TOKEN} so the published MCP surface "
    f"and the app skill pin are compared with this repository."
)
STABLE_TAG = re.compile(r"refs/tags/v((?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*))")
RELEASE_INPUTS = (
    "skills/", ".agents/plugins/", ".claude-plugin/", ".codex-plugin/", ".cursor-plugin/",
    ".github/plugin/", "packages/", "packaging/chatgpt/", "packaging/directory/", "packaging/manifest.json",
    "packaging/NOTICE.md", "assets/", "agent-setup/", "scripts/build_release_artifacts.py",
    "build-zips.sh", "LICENSE", "GEMINI.md", "gemini-extension.json", ".mcp.json", "mcp.json", "server.json",
)
RELEASE_ASSETS = {
    "contracko.zip", "contracko-chat.zip", "contracko-agent-plugin.zip",
    "contracko-agent-plugin-chatgpt.zip", "contracko-openclaw.zip", "contracko-hermes.zip",
}
OBSERVATION_ERRORS = (OSError, ValueError, KeyError, TypeError, HTTPException, subprocess.SubprocessError)


def request_headers(url):
    headers = {"User-Agent": "contracko-directory-sync"}
    token = os.environ.get(APP_TOKEN, "").strip()
    if token and url.startswith(AUTHORIZED):
        headers["Authorization"] = f"Bearer {token}"
    return headers


def fetch(url):
    request = Request(url, headers=request_headers(url))
    with urlopen(request, timeout=20) as response:
        body = response.read(8_000_001)
        if len(body) > 8_000_000:
            raise ValueError("response exceeds size limit")
        return body.decode("utf-8")


def fetch_bytes(url):
    request = Request(url, headers={**request_headers(url), "Accept": "application/zip"})
    with urlopen(request, timeout=60) as response:
        body = response.read(8_000_001)
        if len(body) > 8_000_000:
            raise ValueError("response exceeds size limit")
        return body


def read_local(relative):
    return (ROOT / relative).read_text()


def configuration():
    repository = os.environ.get(APP_REPOSITORY, "").strip()
    paths = {APP_SURFACE: os.environ.get(APP_SURFACE, "").strip(), APP_PIN: os.environ.get(APP_PIN, "").strip()}
    if not repository and not any(paths.values()):
        return None
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository):
        raise ValueError(f"{APP_REPOSITORY} must be an owner/name pair")
    for name, path in paths.items():
        parts = path.split("/")
        if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_./-]*", path) or any(part in ("", ".", "..") for part in parts):
            raise ValueError(f"{name} must be a repository-relative path")
    return {
        "repository": repository,
        "surface": paths[APP_SURFACE],
        "pin": paths[APP_PIN],
        "token": bool(os.environ.get(APP_TOKEN, "").strip()),
    }


def remote_refs():
    return subprocess.check_output(
        ["git", "ls-remote", GITHUB + ".git", MAIN, CLAUDE, "refs/tags/v*"],
        text=True, timeout=20,
    )


def parse_refs(text):
    refs = {}
    for line in text.splitlines():
        sha, ref = line.split("\t")
        if not COMMIT_PATTERN.fullmatch(sha):
            raise ValueError("invalid Git object ID")
        refs[ref] = sha
    if MAIN not in refs:
        raise ValueError("main ref missing")
    return refs


def latest_tag(refs):
    tags = [
        (tuple(map(int, match[1].split("."))), ref)
        for ref in refs if (match := STABLE_TAG.fullmatch(ref))
    ]
    if not tags:
        return None, None
    _, ref = max(tags)
    return ref.removeprefix("refs/tags/"), refs.get(ref + "^{}", refs[ref])


def require_version(value):
    if not isinstance(value, str) or not VERSION_PATTERN.fullmatch(value):
        raise ValueError("expected a semantic version")
    return value


def read_tree(read, sha):
    body = json.loads(read(f"{API}/git/trees/{sha}?recursive=1"))
    if body["truncated"] is not False:
        raise ValueError("GitHub tree response was truncated")
    return {
        entry["path"]: (entry["mode"], entry["sha"])
        for entry in body["tree"] if entry["type"] != "tree"
    }


def selected(tree, paths):
    prefixes = tuple(path for path in paths if path.endswith("/"))
    return {
        name: entry for name, entry in tree.items()
        if name in paths or name.startswith(prefixes)
    }


def changed(expected, observed):
    return sorted(path for path in expected.keys() | observed.keys() if expected.get(path) != observed.get(path))


def result(drift, action, **evidence):
    return {"status": "drift" if drift else "synced", "action": action if drift else None, **evidence}


def observe(check, retry, missing_action=None):
    try:
        return check()
    except HTTPError as error:
        if error.code == 404 and missing_action is not None:
            return result(True, missing_action, observed=None)
        return {"status": "unknown", "action": retry, "error": f"HTTP {error.code}"}
    except OBSERVATION_ERRORS as error:
        return {"status": "unknown", "action": retry, "error": type(error).__name__}


def check_cursor(read, main_tree, version, action):
    page = read(CURSOR)
    pattern = re.escape(GITHUB) + r"/blob/([a-f0-9]{40})/skills/contracko/SKILL\.md(?=[\"'?#<\\])"
    commits = set(re.findall(pattern, page))
    if len(commits) != 1:
        raise ValueError("Cursor listing does not identify a unique published skill commit")
    sha = commits.pop()
    manifest = json.loads(read(f"{RAW}/{sha}/.cursor-plugin/plugin.json"))
    observed_version = require_version(manifest["version"])
    paths = ("skills/", ".cursor-plugin/", ".mcp.json", "mcp.json")
    files = changed(selected(main_tree, paths), selected(read_tree(read, sha), paths))
    return result(observed_version != version or files, action, observed=observed_version, commit=sha, changedFiles=files)


def check_claude(read, sha, main, main_tree, listing):
    version = listing_version(listing, "Claude")
    hold = listing.get("appealHold", True)
    if type(hold) is not bool:
        raise ValueError("Claude appealHold must be boolean")
    action = (
        f"Build the Claude {version} directory candidate from {main}, obtain approval to promote "
        f"its reviewed tree to {CLAUDE}, then resubmit it in the Claude directory portal."
    )

    def compare():
        if sha is None:
            return result(True, action, observed=None, expected=version)
        path = ".claude-plugin/plugin.json"
        manifest = json.loads(read(f"{RAW}/{sha}/{path}"))
        template = json.loads(read(f"{RAW}/{main}/packaging/claude/plugin.json"))
        observed_version = require_version(manifest["version"])
        expected = selected(main_tree, ("skills/", ".mcp.json", "LICENSE"))
        expected[".claude-plugin/icon.png"] = main_tree["assets/icon.png"]
        expected["README.md"] = main_tree["packaging/claude/README.md"]
        tree = read_tree(read, sha)
        files = changed(expected, {name: entry for name, entry in tree.items() if name != path})
        if manifest != {**template, "version": version}:
            files.append(path)
        return result(files, action, expected=version, observed=observed_version, commit=sha, changedFiles=files)

    entry = observe(compare, "Verify the Claude directory ref and rerun the drift check.")
    if hold:
        return {
            **entry, "status": "held", "underlyingStatus": entry["status"],
            "action": "Keep the Claude directory release on hold until the appeal is cleared.",
        }
    return entry


def check_github(read, tag, action):
    release = json.loads(read(f"{API}/releases/latest"))
    observed = release["tag_name"]
    if not isinstance(observed, str) or not observed.startswith("v"):
        raise ValueError("expected a release tag")
    require_version(observed[1:])
    missing = sorted(RELEASE_ASSETS - {asset["name"] for asset in release["assets"] if asset["state"] == "uploaded"})
    return result(observed != tag or missing, action, observed=observed, expected=tag, missingAssets=missing)


def check_npm(read, version, action):
    package = json.loads(read(NPM))
    if package["name"] != "@contracko/mcp":
        raise ValueError("unexpected npm package")
    observed = require_version(package["version"])
    return result(observed != version, action, observed=observed, expected=version)


def check_registry(read, version, descriptor):
    name = descriptor.get("name")
    if not isinstance(name, str) or not name:
        raise ValueError("server.json must declare its registry name")
    page = json.loads(read(REGISTRY.format(quote(name, safe=""))))
    server = page.get("server") or {}
    observed = require_version(server.get("version"))
    remotes = {entry.get("url") for entry in server.get("remotes", []) if isinstance(entry, dict)}
    packages = {
        (entry.get("registryType"), entry.get("identifier"), entry.get("version"))
        for entry in server.get("packages", []) if isinstance(entry, dict)
    }
    expected_remotes = {entry.get("url") for entry in descriptor.get("remotes", []) if isinstance(entry, dict)}
    expected_packages = {
        (entry.get("registryType"), entry.get("identifier"), entry.get("version"))
        for entry in descriptor.get("packages", []) if isinstance(entry, dict)
    }
    drift = observed != version or server.get("name") != name or remotes != expected_remotes or packages != expected_packages
    action = f"Publish server.json for {version} to the MCP Registry from the released tag and rerun the drift check."
    return result(drift, action, observed=observed, expected=version, name=name)


def chatgpt_action(version, listing_id):
    return (
        f"Verify the ChatGPT listing in its publisher portal against the candidate built from main. "
        f"If stale, upload contracko-agent-plugin-chatgpt.zip to the existing Contracko listing "
        f"{listing_id} for {version}."
    )


def check_chatgpt(read, read_bytes, listing):
    version = listing_version(listing, "ChatGPT")
    listing_id = listing["listingId"]
    if not isinstance(listing_id, str) or not re.fullmatch(r"plugin_asdk_app_[a-f0-9]{32}", listing_id):
        raise ValueError("invalid ChatGPT listing ID")
    artifact = listing.get("artifact")
    if not isinstance(artifact, dict):
        return {"status": "manual", "expected": version, "listingId": listing_id, "action": chatgpt_action(version, listing_id)}
    name = artifact.get("name")
    digest = artifact.get("sha256")
    if not isinstance(name, str) or not name.endswith(".zip"):
        raise ValueError("ChatGPT listing artifact must name a ZIP")
    if not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest):
        raise ValueError("ChatGPT listing artifact needs its SHA-256 digest")
    release = json.loads(read(f"{API}/releases/latest"))
    asset = next((entry for entry in release.get("assets", []) if entry.get("name") == name and entry.get("state") == "uploaded"), None)
    if asset is None:
        return result(
            True, f"Publish {name} on the released tag, then upload that exact asset to the ChatGPT listing.",
            expected=version, listingId=listing_id, artifact=name, artifactDigest=None,
        )
    observed = hashlib.sha256(read_bytes(asset["browser_download_url"])).hexdigest()
    if observed != digest:
        return result(
            True, f"Upload the reviewed {name} for {version} to the ChatGPT listing, or record its current digest.",
            expected=version, listingId=listing_id, artifact=name,
            artifactDigest={"expected": digest, "observed": observed},
        )
    return {
        "status": "manual", "expected": version, "listingId": listing_id,
        "artifact": name, "artifactDigest": observed, "action": chatgpt_action(version, listing_id),
    }


def classify(annotations, scopes):
    if annotations.get("readOnlyHint") is True:
        return "read"
    if annotations.get("destructiveHint") is True or annotations.get("openWorldHint") is True or "parser:compute" in scopes:
        return "sensitive"
    return "write"


def surface_facts(document):
    tools = document["tools"]
    if not isinstance(tools, list) or not tools:
        raise ValueError("public surface must list its tools")
    counts = dict.fromkeys(CLASSES, 0)
    hints = {}
    call_only = 0
    for tool in tools:
        name = tool["name"]
        annotations = tool["annotations"]
        scopes = tool.get("requiredScopes", [])
        if not isinstance(name, str) or not name:
            raise ValueError("public surface tool names are malformed")
        if not isinstance(annotations, dict) or not isinstance(scopes, list):
            raise ValueError("public surface tool annotations are malformed")
        counts[classify(annotations, scopes)] += 1
        hints[name] = tuple(annotations.get(hint) for hint in HINTS)
        call_only += int(tool.get("callOnly") is True)
    return {"toolCount": len(tools), "callOnly": call_only, "tools": counts, "hints": hints}


def changed_tools(surface, contract):
    published = surface["hints"]
    expected = {
        tool["name"]: tuple(tool["annotations"].get(hint) for hint in HINTS)
        for tool in contract["tools"]
    }
    return sorted(name for name in published.keys() | expected.keys() if published.get(name) != expected.get(name))


def unavailable_surface(error, config):
    return {
        "status": "unknown" if config["token"] else "manual",
        "error": error,
        "action": (
            f"Verify the published path, or provide {APP_TOKEN} when the repository is private, then rerun the drift check."
            if not config["token"]
            else "Verify the published surface path and rerun the drift check."
        ),
    }


def app_url(config, path, ref="main"):
    return f"https://raw.githubusercontent.com/{config['repository']}/{ref}/{path}"


def check_surface(read, local, config):
    if config is None or not config["surface"]:
        return {"status": "manual", "action": CONFIG_ACTION}
    try:
        document = json.loads(read(app_url(config, config["surface"])))
    except HTTPError as error:
        return unavailable_surface(f"HTTP {error.code}", config)
    except OBSERVATION_ERRORS as error:
        return unavailable_surface(type(error).__name__, config)
    surface = surface_facts(document)
    drift = changed_tools(surface, json.loads(local(CONTRACT)))
    return result(
        bool(drift),
        "Re-pin the contract baseline to the released catalog, then update the skills that reuse its arguments.",
        toolCount=surface["toolCount"], callOnly=surface["callOnly"], tools=surface["tools"], changedTools=drift,
    )


def check_app_pin(read, read_bytes, config, main):
    if config is None or not config["pin"]:
        return {"status": "manual", "action": CONFIG_ACTION}
    try:
        pin = json.loads(read(app_url(config, config["pin"])))
    except HTTPError as error:
        return unavailable_surface(f"HTTP {error.code}", config)
    except OBSERVATION_ERRORS as error:
        return unavailable_surface(type(error).__name__, config)
    revision = pin["revision"]
    if not isinstance(revision, str) or not COMMIT_PATTERN.fullmatch(revision):
        raise ValueError("app skill pin revision must be a commit ID")
    resources = pin["manifest"]["resources"]
    if not isinstance(resources, list) or not resources:
        raise ValueError("app skill pin must list its skill resources")
    stale = []
    for resource in resources:
        uri = resource["uri"]
        if not isinstance(uri, str) or not uri.startswith("skill://contracko/"):
            raise ValueError("app skill pin resource is outside the contracko skill")
        path = uri.removeprefix("skill://contracko/")
        body = read_bytes(f"{RAW}/{revision}/skills/contracko/{path}")
        digest = "sha256:" + hashlib.sha256(body).hexdigest()
        if digest != resource.get("digest") or len(body) != resource.get("size"):
            stale.append(path)
    ancestry = json.loads(read(f"{API}/compare/{revision}...{main}")).get("status")
    unreviewed = ancestry not in ("ahead", "identical")
    action = f"Re-pin the app to a reviewed commit on {REPOSITORY} main and rebuild its skill bundle."
    return result(bool(stale) or unreviewed, action, revision=revision, ancestry=ancestry, changedPaths=stale)


def check_pack(listing, fact, label):
    if fact is None:
        return {
            "status": "manual",
            "action": f"Record the {label} tool counts from the published surface, then rerun the drift check.",
        }
    declared = {key: (listing.get("tools") or {}).get(key) for key in CLASSES}
    drift = listing.get("toolCount") != fact["toolCount"] or declared != fact["tools"]
    action = (
        f"Update the {label} submission to {fact['toolCount']} tools "
        f"({fact['tools']['read']} Read, {fact['tools']['write']} Write, {fact['tools']['sensitive']} Sensitive)."
    )
    return result(drift, action, toolCount=fact["toolCount"], tools=fact["tools"], declared=declared)


def validate_listings(listings):
    if not isinstance(listings, dict) or not listings:
        raise ValueError("directory listings must be a non-empty object")
    for name, listing in listings.items():
        if not isinstance(listing, dict):
            raise ValueError(f"{name}: listing must be an object")
        for field, allowed in (("kind", KINDS), ("state", STATES), ("verification", VERIFICATIONS), ("versionSource", VERSION_SOURCES)):
            value = listing.get(field)
            if value is not None and value not in allowed:
                raise ValueError(f"{name}: unknown {field}")
        if listing.get("versionSource") == "pinned":
            try:
                require_version(listing.get("version"))
            except ValueError:
                raise ValueError(f"{name}: pinned listing requires a semantic version") from None
        if "toolCount" in listing:
            tools = listing.get("tools")
            if not isinstance(tools, dict) or set(tools) != set(CLASSES):
                raise ValueError(f"{name}: tool counts must name read, write and sensitive")
            if any(type(tools[key]) is not int or tools[key] < 0 for key in CLASSES) or sum(tools.values()) != listing["toolCount"]:
                raise ValueError(f"{name}: tool counts must be non-negative integers that sum to the declared total")


def vendor_report(listings, checks):
    report = {}
    for name, listing in listings.items():
        entry = checks.get(CHECKED[name]) if name in CHECKED else None
        report[name] = {
            "kind": listing.get("kind"),
            "state": listing.get("state"),
            "verification": listing.get("verification"),
            "status": entry["status"] if entry is not None else DECLARED.get(listing.get("verification"), "manual"),
        }
    return report


def inspect(read, refs, read_bytes, local, config):
    main = refs[MAIN]
    tag, release_commit = latest_tag(refs)
    main_tree = read_tree(read, main)
    if SKILL not in main_tree:
        raise ValueError("canonical skill is missing on main")
    version = require_version(json.loads(read(f"{RAW}/{main}/packaging/manifest.json"))["version"])
    listings = json.loads(read(f"{RAW}/{main}/packaging/directory-listings.json"))
    validate_listings(listings)
    descriptor = json.loads(read(f"{RAW}/{main}/server.json"))
    release_action = f"After app production is live, create a reviewed release from main with updated bundles and tag v{version}; bump the version first if that tag already exists."

    def compare_tag():
        if release_commit is None:
            return result(True, release_action, observed=None)
        tag_tree = read_tree(read, release_commit)
        files = changed(selected(main_tree, RELEASE_INPUTS), selected(tag_tree, RELEASE_INPUTS))
        return result(tag != f"v{version}" or files, release_action, observed=tag, commit=release_commit, changedFiles=files)

    cursor_action = "After the bundle release, submit the current Contracko plugin revision in the Cursor Marketplace publisher portal and verify the listing's source links."
    npm_action = f"After the bundle release, approve the staged @contracko/mcp {version} publication with npm stage approve and verify the latest dist-tag."
    github_action = f"Verify the release workflow for {tag or f'v{version}'} and publish its complete ZIP set on GitHub."
    surface = observe(
        lambda: check_surface(read, local, config),
        "Verify the app surface configuration and rerun the drift check.",
    )
    facts = surface if "toolCount" in surface else None
    checks = {
        "tag": observe(compare_tag, "Verify the tagged Git tree and rerun the drift check."),
        "claude": observe(lambda: check_claude(read, refs.get(CLAUDE), main, main_tree, listings["claude"]),
                          "Verify the Claude listing configuration and rerun the drift check."),
        "chatgpt": observe(lambda: check_chatgpt(read, read_bytes, listings["chatgpt"]),
                           "Verify the ChatGPT listing configuration and rerun the drift check."),
        "cursor": observe(lambda: check_cursor(read, main_tree, version, cursor_action),
                          "Verify the Cursor listing's public source revision and rerun the drift check."),
        "npm": observe(lambda: check_npm(read, version, npm_action),
                       "Verify npm registry availability and rerun the drift check.", npm_action),
        "github": observe(lambda: check_github(read, tag, github_action),
                          "Verify GitHub Releases availability and rerun the drift check.", github_action),
        "registry": observe(lambda: check_registry(read, version, descriptor),
                            "Verify MCP Registry availability and rerun the drift check."),
        "surface": surface,
        "appPin": observe(lambda: check_app_pin(read, read_bytes, config, main),
                          "Verify app repository access and rerun the drift check."),
    }
    if "muse" in listings:
        checks["muse"] = observe(lambda: check_pack(listings["muse"], facts, "Muse"),
                                 "Verify the Muse surface metadata and rerun the drift check.")
    return {
        "main": {"commit": main, "version": version},
        "latestTag": tag,
        "vendors": vendor_report(listings, checks),
        "checks": checks,
    }


def run(read=fetch, get_refs=remote_refs, read_bytes=fetch_bytes, local=read_local, config=None):
    try:
        report = inspect(read, parse_refs(get_refs()), read_bytes, local, config)
    except OBSERVATION_ERRORS as error:
        return {
            "error": type(error).__name__,
            "detail": str(error)[:300],
            "action": "Verify the public main ref and release configuration.",
        }, 2
    statuses = {check["status"] for check in report["checks"].values()}
    return report, 2 if "unknown" in statuses else int("drift" in statuses)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", required=True, help="Query public distribution sources.")
    parser.parse_args()
    try:
        config = configuration()
    except ValueError as error:
        report = {"error": type(error).__name__, "detail": str(error), "action": "Fix the directory sync variables."}
        print(json.dumps(report, indent=2, sort_keys=True))
        return 2
    report, status = run(config=config)
    print(json.dumps(report, indent=2, sort_keys=True))
    return status


if __name__ == "__main__":
    raise SystemExit(main())
