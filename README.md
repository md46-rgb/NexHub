<p align="center">
  <img src="assets/banner.svg" alt="NexHub: free open-source apps in one place, for you and your AI" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/license-MIT-a78bfa?style=for-the-badge" alt="License: MIT">
  <img src="https://img.shields.io/badge/Windows_·_macOS_·_Linux-one_command-f472b6?style=for-the-badge" alt="Windows, macOS and Linux">
  <img src="https://img.shields.io/badge/MCP-ready-38bdf8?style=for-the-badge" alt="MCP ready">
</p>

<p align="center">
  <a href="#install">Install</a> ·
  <a href="#apps">Apps</a> ·
  <a href="#connect-your-ai">Connect your AI</a> ·
  <a href="AI-SETUP.md">Set up with AI</a> ·
  <a href="docs/README.bn.md">বাংলা গাইড</a>
</p>

NexHub is a small program that finds, installs and opens free, open-source apps for you. Connect it to your AI, and the AI can explain the apps and use some of them for you. Nothing is downloaded until you say yes.

## Install

You need [Python](https://www.python.org/downloads/) 3.8 or newer.

**Windows** (PowerShell):

```powershell
irm https://raw.githubusercontent.com/md46-rgb/NexHub/main/setup.ps1 | iex
```

**macOS, Linux, WSL:**

```bash
curl -fsSL https://raw.githubusercontent.com/md46-rgb/NexHub/main/setup.sh | sh
```

Then choose your apps:

```bash
nexhub setup
```

NexHub shows what will be downloaded, the size, the cost and the license, and asks before each one.

## Apps

| App | What it is for | Instead of | With your AI | License |
|---|---|---|---|---|
| [NexCrawl (Obscura)](https://github.com/md46-rgb/NexCrawl) | Read web pages, links and screenshots | Hosted scraping tools | Yes | Apache-2.0 |
| [Voicebox](https://github.com/jamiepine/voicebox) | Turn text into speech in your own voices | ElevenLabs | Yes | MIT |
| [Open Notebook](https://github.com/lfnovo/open-notebook) | Keep sources and ask questions about them | NotebookLM | Yes | MIT |
| [OpenCode](https://github.com/anomalyco/opencode) | AI coding agent for the terminal | Claude Code | By hand | MIT |
| [OpenHands](https://github.com/OpenHands/OpenHands) | AI software developer with a web page | Devin | By hand | MIT |
| [OpenDesign](https://github.com/nexu-io/open-design) | Make websites, slides and prototypes with AI | Claude Design | Its own MCP | Apache-2.0 |
| [OpenCut](https://github.com/OpenCut-app/OpenCut) | Edit videos in the browser | CapCut | By hand | MIT |
| [Meetily](https://github.com/Zackriya-Solutions/meetily) | Record, transcribe and summarize meetings | Paid meeting note apps | By hand | MIT |
| [OpenSEO](https://github.com/every-app/open-seo) | Keyword research and site checks | Semrush | Its own MCP | MIT |
| [OpenWhispr](https://github.com/OpenWhispr/openwhispr) | Type with your voice in any app | Wispr Flow | By hand | MIT |
| [OpenBot](https://github.com/CopilotKit/OpenBot) | AI coworkers with their own browser and tools | Grok Bot | By hand | MIT |
| [OpenTag](https://github.com/CopilotKit/OpenTag) | AI helper inside Slack and Microsoft Teams | Viktor | By hand | MIT |

**With your AI:** *Yes* means your AI can use the app through NexHub. *Its own MCP* means the app connects to your AI by itself. *By hand* means NexHub installs or opens it, and you use it yourself.

The apps are free, but some need an AI provider key or another paid service. `nexhub info APP` tells you before you install.

## Use it by hand

```bash
nexhub list                          # all apps and their status
nexhub install voicebox              # set up one app
nexhub open open-notebook            # open an app
nexhub read https://example.com      # read a web page
nexhub shot https://example.com      # screenshot of a web page
nexhub speak "Hello"                 # speak with Voicebox
nexhub ask "What do my notes say?"   # ask Open Notebook
```

## Connect your AI

```bash
nexhub connect
```

This prints the entry to paste into Claude Desktop, Claude Code, Cursor or any other app that supports [MCP](https://modelcontextprotocol.io). Then ask your AI: **"What can NexHub do for me?"** It explains each app in your language.

You stay in control:

- Your AI cannot use an app until you allow it: `nexhub allow nexcrawl`. Undo it with `nexhub block nexcrawl`.
- When your AI wants to install something, you are asked first.
- NexHub runs on your computer and has no account or tracking.

## Good to know

- NexHub does not contain the apps. It gets each one from its own project, under that project's license. Names belong to their owners, and NexHub is not affiliated with them.
- Open Notebook and OpenBot need Docker. OpenCode and OpenHands need Node.js.
- Phones: the hub is for computers. On an iPhone or Android phone, use a cloud terminal such as GitHub Codespaces.
- This is version 0.1. NexCrawl has been tested from install to use. Voicebox and Open Notebook are tested against a stand-in, not the real apps yet.

## License

NexHub is released under the [MIT License](LICENSE). Made by [md46-rgb](https://github.com/md46-rgb).
