## Commit and PR text
This repository is public. Commit messages, PR titles and descriptions, comments, release notes and code comments describe what changed and, where it helps readers, the user-facing effect. Keep them short and factual, and leave out internal planning, tooling, process and business details.

## MCP distribution

For each MCP change, follow the [release and directory sync order](DISTRIBUTION.md#release-and-directory-sync-order).

1. Validate the MCP change on app staging.
2. Land the matching skills and client manifest changes on skills main, then re-pin the app to that skills commit on staging.
3. Release the app to production and verify its MCP endpoint.
4. Tag and publish the plugin bundles and npm package.
5. Resubmit or verify the client directory listings and run the read-only drift check. Keep any listing with an active appeal hold paused.
