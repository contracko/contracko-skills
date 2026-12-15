#!/usr/bin/env python3
"""Build Claude and ChatGPT directory candidates at their configured versions."""

import argparse
import json
import tempfile
from pathlib import Path

from build_release_artifacts import (
    ROOT,
    VERSION_PATTERN,
    build_chatgpt_archive,
    check_directory_package,
    copy_tree,
    validate_output_path,
    write_bytes,
    zip_tree,
)


def listing_version(listing, platform: str) -> str:
    if not isinstance(listing, dict) or listing.get("pluginName") != "contracko":
        raise ValueError(f"{platform} listing name must remain contracko")
    version = listing.get("version")
    if not isinstance(version, str) or not VERSION_PATTERN.fullmatch(version):
        raise ValueError(f"{platform} listing requires a semantic version")
    return version


def build_claude_archive(output: Path, version: str) -> None:
    template = ROOT / "packaging" / "claude"
    manifest = json.loads((template / "plugin.json").read_text())
    if manifest.get("name") != "contracko":
        raise ValueError("Claude manifest name must remain contracko")
    if manifest.get("version", version) != version:
        raise ValueError("Claude manifest version differs from the listing")
    if manifest.get("skills") != ["./skills/contracko"] or manifest.get("icon") != "./.claude-plugin/icon.png":
        raise ValueError("Claude manifest must point to its packaged skill and icon")
    manifest["version"] = version

    with tempfile.TemporaryDirectory() as temporary:
        package = Path(temporary)
        write_bytes(package / ".claude-plugin/plugin.json", (json.dumps(manifest, indent=2) + "\n").encode())
        write_bytes(package / ".claude-plugin/icon.png", (ROOT / "assets/icon.png").read_bytes())
        for name, source in (
            (".mcp.json", ROOT / ".mcp.json"),
            ("LICENSE", ROOT / "LICENSE"),
            ("README.md", template / "README.md"),
        ):
            write_bytes(package / name, source.read_bytes())
        copy_tree(ROOT / "skills", package / "skills")
        zip_tree(package, output / "contracko-agent-plugin-claude.zip")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist/directory-candidates")
    args = parser.parse_args()
    try:
        listings = json.loads((ROOT / "packaging/directory-listings.json").read_text())
        claude_version = listing_version(listings.get("claude"), "Claude")
        chatgpt_version = listing_version(listings.get("chatgpt"), "ChatGPT")
        check_directory_package()
        output = validate_output_path(args.output)
        build_claude_archive(output, claude_version)
        build_chatgpt_archive(output, chatgpt_version)
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
