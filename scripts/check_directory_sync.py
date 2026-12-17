#!/usr/bin/env python3
"""Report release and directory drift using read-only public observations."""

import argparse
import json
import re
import subprocess
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from build_directory_candidates import listing_version
from build_release_artifacts import COMMIT_PATTERN, VERSION_PATTERN

REPOSITORY = "contracko/contracko-skills"
GITHUB = f"https://github.com/{REPOSITORY}"
API = f"https://api.github.com/repos/{REPOSITORY}"
RAW = f"https://raw.githubusercontent.com/{REPOSITORY}"
CURSOR = "https://cursor.com/marketplace/contracko"
NPM = "https://registry.npmjs.org/@contracko%2fmcp/latest"
MAIN = "refs/heads/main"
CLAUDE = "refs/heads/claude-directory-release"
SKILL = "skills/contracko/SKILL.md"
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


def fetch(url):
    request = Request(url, headers={"User-Agent": "contracko-directory-sync"})
    with urlopen(request, timeout=20) as response:
        body = response.read(8_000_001)
        if len(body) > 8_000_000:
            raise ValueError("response exceeds size limit")
        return body.decode("utf-8")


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


def inspect(read, refs):
    main = refs[MAIN]
    tag, release_commit = latest_tag(refs)
    main_tree = read_tree(read, main)
    if SKILL not in main_tree:
        raise ValueError("canonical skill is missing on main")
    version = require_version(json.loads(read(f"{RAW}/{main}/packaging/manifest.json"))["version"])
    listings = json.loads(read(f"{RAW}/{main}/packaging/directory-listings.json"))
    release_action = f"After app production is live, create a reviewed release from main with updated bundles and tag v{version}; bump the version first if that tag already exists."

    def compare_tag():
        if release_commit is None:
            return result(True, release_action, observed=None)
        tag_tree = read_tree(read, release_commit)
        files = changed(selected(main_tree, RELEASE_INPUTS), selected(tag_tree, RELEASE_INPUTS))
        return result(tag != f"v{version}" or files, release_action, observed=tag, commit=release_commit, changedFiles=files)

    def check_chatgpt():
        listing = listings["chatgpt"]
        chatgpt_version = listing_version(listing, "ChatGPT")
        listing_id = listing["listingId"]
        if not isinstance(listing_id, str) or not re.fullmatch(r"plugin_asdk_app_[a-f0-9]{32}", listing_id):
            raise ValueError("invalid ChatGPT listing ID")
        return {
            "status": "manual",
            "expected": chatgpt_version,
            "listingId": listing_id,
            "action": (
                f"Verify the ChatGPT listing in its publisher portal against the candidate built from {main}. "
                f"If stale, upload contracko-agent-plugin-chatgpt.zip to the existing Contracko listing "
                f"{listing_id} with a new listing version."
            ),
        }

    cursor_action = "After the bundle release, submit the current Contracko plugin revision in the Cursor Marketplace publisher portal and verify the listing's source links."
    npm_action = f"After the bundle release, approve the staged @contracko/mcp {version} publication with npm stage approve and verify the latest dist-tag."
    github_action = f"Verify the release workflow for {tag or f'v{version}'} and publish its complete ZIP set on GitHub."
    return {
        "main": {"commit": main, "version": version},
        "latestTag": tag,
        "checks": {
            "tag": observe(compare_tag, "Verify the tagged Git tree and rerun the drift check."),
            "claude": observe(lambda: check_claude(read, refs.get(CLAUDE), main, main_tree, listings["claude"]),
                              "Verify the Claude listing configuration and rerun the drift check."),
            "chatgpt": observe(check_chatgpt, "Verify the ChatGPT listing configuration and rerun the drift check."),
            "cursor": observe(lambda: check_cursor(read, main_tree, version, cursor_action),
                              "Verify the Cursor listing's public source revision and rerun the drift check."),
            "npm": observe(lambda: check_npm(read, version, npm_action),
                           "Verify npm registry availability and rerun the drift check.", npm_action),
            "github": observe(lambda: check_github(read, tag, github_action),
                              "Verify GitHub Releases availability and rerun the drift check.", github_action),
        },
    }


def run(read=fetch, get_refs=remote_refs):
    try:
        report = inspect(read, parse_refs(get_refs()))
    except OBSERVATION_ERRORS as error:
        return {"error": type(error).__name__, "action": "Verify the public main ref and release configuration."}, 2
    statuses = {check["status"] for check in report["checks"].values()}
    return report, 2 if "unknown" in statuses else int("drift" in statuses)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", required=True, help="Query public distribution sources.")
    parser.parse_args()
    report, status = run()
    print(json.dumps(report, indent=2, sort_keys=True))
    return status


if __name__ == "__main__":
    raise SystemExit(main())
