# Contracko skills

**AI contract management MCP server by Contracko.** Manage your business contracts with Claude, ChatGPT, Codex, Gemini, Copilot, Cursor, Grok, and other AI tools.

[Contracko](https://contracko.com) is AI contract management software, a contract lifecycle management (CLM) workspace for PDFs and Word files with dates, values, parties, and AI analysis on top. This plugin connects Claude and other assistants to that workspace so they can:

- **Review and analyse contracts with AI.** Surface risks, liabilities and obligations, compare two agreements clause by clause, and quote the sentence behind each finding.
- **Import contracts with CLM, without Parser credits.** Add PDF and Word contracts to your register and extract dates, parties and terms, including bulk imports.
- **Process documents in bulk with Contracko Parser.** The separate Parser product uses Parser credits for standalone extraction and exports. It is not needed to add contracts to your contract register.
- **Set automated reminders.** Add notifications to contract events so the right person hears about them in time.
- **Track renewal and notice deadlines.** List what ends, auto-renews, or needs notice in a given window, across the whole portfolio.

The single `contracko` skill teaches the assistant how to import, review, organise, and file that work, loading workflow references only when needed. The MCP server is the live connection to your workspace.

**No account yet?** Start a [7-day free trial](https://contracko.com) (no credit card). You can also create the trial account on the OAuth screen the first time you connect the server.

[Billing and allowances](skills/contracko/SKILL.md#billing-and-allowances) covers CLM and Parser.

## Usage

Once connected, talk to the assistant the way you would a colleague. These are the jobs people actually run:

| Try asking | What it does |
|---|---|
| I just signed up. Add this contract to Contracko. | Finds the right steps for a first contract, uploads the file, files it, and reads the new record back. |
| We are onboarding. Pull every PDF from this folder, and from our Drive / SharePoint / Box contracts library, into Contracko. | Finds the files (on disk or in cloud storage you already have connected), checks the set with you, downloads or fetches cloud files, imports them, and lets Contracko extract dates, parties, and types. |
| I do not want silent renewals. What needs notice, ends, or auto-renews in the next quarter? Set reminders for all of it. | Lists the dates that matter today, then creates notifications on those contracts so you are notified in time. |
| Compare Acme's MSA to Beta's. Who has the better liability cap, termination, and data-processing terms? | Puts both records side by side, with quoted clauses, so you can choose. |
| Audit our vendor contracts for uncapped liability, one-sided indemnities, and missing notice periods. | Walks the portfolio, flags the risk language, and quotes the sentence behind each finding. |
| Our filing is a mess. Set up MSA, NDA, SOW, and DPA with the fields we actually use, then put each contract in the right folder. | Shapes types and fields, shows visible folders, confirms the destination, then creates folders or files contracts as requested. |
| What should we look at this month? What is urgent, and what are we missing? | Ranks the workspace by urgency and gaps, with a count of how much it looked at. |
| Walk me through a new NDA, send it for signature, and file the signed PDF when it comes back. | Runs the questionnaire, then files the executed copy. Drafting and signing still happen in Contracko. |

## Security

Contracko does not train models on your contracts. Analysis inside the product runs under commercial API terms, with Zero Data Retention where we have it, and we work to get ZDR with every AI subprocessor. See [Security](https://contracko.com/features/security).

Connecting this plugin is different: when Claude, ChatGPT, Codex, or another assistant calls Contracko, contract text is sent to *that* product. Contracko cannot control what they do with it. Turn off model training in that product before using real contracts.

### Local upload policy

Local uploads and client network settings: [import reference](skills/contracko/references/importing-contracts.md#working-the-upload-path).

## Install

1. Open [https://claude.ai/directory/connectors/contracko](https://claude.ai/directory/connectors/contracko), choose **Connect to Claude** and sign in to Contracko.
2. On Pro and above you can also install the **Contracko** plugin (**Customize, Plugins**) for the single contract skill, then connect from its **Connectors** tab.

The directory connector works on every Claude plan, including Free. On Team and Enterprise, an Owner enables it first. Once connected on web or desktop, it also works in the Claude mobile app.

Added Contracko as a custom connector before? Remove that one, or you will see every tool twice.

Contract uploads: [import reference](skills/contracko/references/importing-contracts.md#getting-the-bytes-there).

## Optional feedback

If you ask your assistant to report a problem to Contracko, it will show you the proposed report and ask for approval before sending it. You can decline and continue your task. The report includes a category, a short description of the problem and, optionally, the tool name. Contracko records feedback in PostHog with account, workspace and client information. The assistant must leave out chat history, conversation summaries, contract content, personal data and credentials.

## Get help

See the [MCP setup guide](https://contracko.com/docs/mcp-server) for Claude connection and contract upload instructions.

Want guidance on Contracko? Read the [docs](https://contracko.com/docs) or [contact us](https://contracko.com/contact). That covers the product, your workspace, and anything else you want to talk through.

Policies: [privacy policy](https://contracko.com/legal/privacy-policy) and [terms of service](https://contracko.com/legal/terms-of-service).

Have a question about these skills, a suggestion, or an improvement? [Open a GitHub issue](https://github.com/contracko/contracko-skills/issues).
