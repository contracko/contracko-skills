# Package maintenance

## Versioning

`packaging/manifest.json` holds the version shared by the plugin, extension, MCP Registry and npm packages. Copy version changes to the client manifests and the npm lockfile's root package fields, then regenerate the directory package:

```bash
python3 scripts/build_release_artifacts.py --write-directory
python3 scripts/check_versions.py --tag vX.Y.Z
python3 scripts/build_release_artifacts.py --check-directory
```

Dependency and protocol versions are separate. Add user-visible changes to [CHANGELOG.md](CHANGELOG.md).

## Release and directory sync order

1. Deploy the MCP change to app staging and verify the affected tools against staging.
2. Land the corresponding canonical skills and client manifest updates on skills main. Regenerate the Agent Plugins package and re-pin the app on staging to the merged skills commit.
3. Release the app to production after verifying the staging pin. Confirm the production MCP endpoint serves the released contract.
4. Tag the reviewed skills commit, publish the GitHub release with all plugin bundles and approve the staged npm publication.
5. Run `python3 scripts/check_directory_sync.py --live`, follow the directory actions, and run it again after publication. Verify connector listings without public version evidence in their publisher portals, including ChatGPT. Use the existing listing identities and their independently managed versions from [directory-listings.json](packaging/directory-listings.json).

[Directory sync](.github/workflows/directory-sync.yml) runs the same read-only check every week, after each `v*` tag and on demand. It uploads the JSON report, fails on confirmed drift and warns when a source cannot be observed. [Directory sync enforcement](#directory-sync-enforcement) describes the contract.

## Directory sync enforcement

[directory-listings.json](packaging/directory-listings.json) is the vendor matrix. Every destination Contracko publishes to has one entry that states what it is, how its version is set and how it is verified:

| Field | Meaning |
| --- | --- |
| `kind` | `registry`, `package`, `release`, `marketplace`, `portal`, `directory` or `client`. |
| `state` | `active` (live listing), `absent` (probed, nothing published), `candidate` (submission pending), `unverified` (could not be observed) or `documented` (install instructions only). |
| `verification` | `automated` (the check reads a public source), `surface` (tool counts compared with the published MCP surface), `portal` (publisher portal, reviewed by hand), `community` (third-party directory we do not control) or `docs` (documented install path). |
| `versionSource` | `manifest` (the shared version), `pinned` (its own reviewed `version`) or `none` (no version surface). |

`scripts/check_directory_sync.py` compares those entries with read-only public sources. It never writes to a directory, submits a listing or authenticates to a portal.

| Comparison | Source | Drift means |
| --- | --- | --- |
| Release tree | `main` against the latest stable tag over the packaged paths | The tag does not carry the current skills, manifests or bundles. |
| MCP Registry | The published entry against `server.json` | The registry serves an older name, version, remote or npm package. |
| npm | `@contracko/mcp/latest` against the shared version | The reviewed package was not published, or the dist-tag is behind. |
| GitHub release | Tag and uploaded assets against the packaged set | A bundle is missing. |
| Cursor | The listing page's pinned skill commit and descriptor | The marketplace points at an older skill tree. |
| Claude | `claude-directory-release` against the packaged tree and its pinned version | The branch tree differs from the candidate the builder produces. |
| ChatGPT | The recorded artifact digest against the asset on the release | The reviewed upload payload is not the published asset. |
| MCP surface | The app's published surface against `tests/fixtures/mcp-contract.json` and every recorded tool count | The contract baseline or a pack's tool counts lag the live surface. |
| App skill pin | The pinned revision's skill digests and its ancestry | The app ships skill content that `main` does not contain. |

Statuses are `synced`, `drift`, `unknown`, `held`, `manual` and `documented`. Exit status `1` means drift, `2` means a configured source could not be observed, and `0` means every observed source agrees. `manual`, `documented` and `held` never change the exit status. A held listing reports its underlying status and stays paused; set `claude.appealHold` to `false` only after the appeal clears.

The surface and app-pin comparisons read a repository this project keeps private. Set the `CONTRACKO_APP_REPOSITORY`, `CONTRACKO_SURFACE_PATH` and `CONTRACKO_APP_PIN_PATH` repository variables and the read-only `CONTRACKO_APP_TOKEN` secret to enable them. Without that configuration both comparisons report `manual` and name what to set, so an unconfigured run never reports agreement it did not check.

Directories we do not control (`community`) and publisher portals (`portal`) are inventoried rather than probed, because their pages are client-rendered or rate limited. Confirm them in their portals when the report names them. Every entry keeps its own reviewed version, so a directory can lag the shared release without changing a manifest. `tests/test_directory_sync.py` pins the matrix, the Claude hold and the recorded pack counts.

## Build and release

`skills/` is canonical. The builder generates `packages/agent-plugin/` and release ZIPs from that tree and `packaging/manifest.json`. Do not edit generated files directly. The ChatGPT archive uses its [manifest and skill variants](packaging/chatgpt/README.md); other archives retain the canonical skill files.

Build release archives with `bash build-zips.sh`. Archive paths and timestamps are fixed. The generic Agent Plugins archive records the source commit; the ChatGPT archive does not. Identical source files and configuration produce identical archives.

## Directory candidates

The validation workflow builds Claude and ChatGPT candidates twice and compares the ZIPs before uploading them. Download the artifacts named for the reviewed source commit and check their SHA-256 digests against the workflow summary. To build the same ZIPs locally, run `python3 scripts/build_directory_candidates.py`. Each listing uses its own version in `packaging/directory-listings.json`; the unified release still uses `packaging/manifest.json`.

The Claude ZIP is the complete tree for `claude-directory-release`. Pause branch promotion and directory resubmission until the appeal clears and `claude.appealHold` is set to false in [directory-listings.json](packaging/directory-listings.json). Once promotion is approved, start from the current remote branch tip in a clean worktree, replace the tracked tree with the extracted candidate, and commit. Include deletions of any files missing from the candidate. Verify that the committed tree matches the extracted ZIP and have that exact commit reviewed. Set `reviewed_commit` to its full SHA. From the repository with `origin` pointing to Contracko's GitHub repository, run:

```sh
git fetch origin refs/heads/claude-directory-release &&
  test "$(git rev-parse "${reviewed_commit:?Set the reviewed commit SHA}^")" = "$(git rev-parse FETCH_HEAD)" &&
  git push --no-follow-tags origin "$reviewed_commit:refs/heads/claude-directory-release"
```

If the parent check fails or the remote rejects the push, prepare and review a new commit from the current branch tip. ChatGPT accepts its ZIP directly; the workflow only builds and uploads candidates as CI artifacts.

[Release CI](.github/workflows/release.yml) checks the version against the `vX.Y.Z` tag, builds from the tagged commit and attaches `dist/*.zip` to the GitHub release. It stages `@contracko/mcp` on npm using trusted publishing; a maintainer completes publication with `npm stage approve` and two-factor authentication.

## Public installation links

- [Claude connector](https://claude.ai/directory/connectors/contracko)
- [Claude Code installation](README.md#install)
- [ChatGPT](https://chatgpt.com/plugins/plugin_asdk_app_6ac8e9b10f548191ab1ed190c3b0ccab)
- [Cursor Marketplace](https://cursor.com/marketplace/contracko)
- [Codex, Copilot, Gemini CLI, Cline and other clients](README.md#install)
- [OpenClaw setup](packaging/openclaw/README.md) and [Hermes setup](packaging/hermes/README.md)
- [npm launcher for stdio clients](https://www.npmjs.com/package/@contracko/mcp): `npx -y @contracko/mcp@1.3.0` connects to `https://app.contracko.com/mcp`.
- [Copyable setup prompt](https://contracko.com/mcp/install/prompt.md)
- [Release downloads](https://github.com/contracko/contracko-skills/releases/latest)

For Claude chat, download `contracko.zip` from the release, not GitHub's source ZIP. `contracko-chat.zip` is a byte-identical compatibility alias. Client connection, consent, update and safety instructions remain in [README.md](README.md#install).
