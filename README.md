<p align="center">
  <img src="assets/banner.svg" alt="NexHub: free open-source apps in one place, for you and your AI" width="100%">
</p>

<h1 align="center">NexHub</h1>

<p align="center">
  <b>Free, open-source apps in one place, for you and your AI.</b>
</p>

<h3 align="center">⭐ Star this repo if you find it helpful!</h3>

<p align="center">
  <a href="https://github.com/md46-rgb/NexHub/actions/workflows/test.yml"><img src="https://img.shields.io/github/actions/workflow/status/md46-rgb/NexHub/test.yml?branch=main&style=for-the-badge&label=Tests" alt="Test status"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-2ea043?style=for-the-badge&logo=opensourceinitiative&logoColor=white" alt="License: MIT"></a>
  <img src="https://img.shields.io/badge/Python-3.8+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.8 or newer">
  <a href="https://github.com/md46-rgb/NexHub/issues"><img src="https://img.shields.io/badge/Contributions-Welcome-a855f7?style=for-the-badge&logo=githubsponsors&logoColor=white" alt="Contributions welcome"></a>
</p>

---

<p align="center">
  <a href="#install"><img src="https://img.shields.io/badge/One_command_install-0ea5e9?style=for-the-badge&logo=gnubash&logoColor=white" alt="One command install"></a>
  <img src="https://img.shields.io/badge/Asks_before_every_download-f59e0b?style=for-the-badge" alt="Asks before every download">
  <a href="#connect-your-ai"><img src="https://img.shields.io/badge/MCP_server-6366f1?style=for-the-badge&logo=modelcontextprotocol&logoColor=white" alt="MCP server"></a>
  <img src="https://img.shields.io/badge/No_account-10b981?style=for-the-badge" alt="No account">
</p>

---

<p align="center">
  <img src="https://img.shields.io/badge/Windows-0078D4?style=for-the-badge" alt="Windows">
  <img src="https://img.shields.io/badge/macOS-111827?style=for-the-badge&logo=apple&logoColor=white" alt="macOS">
  <img src="https://img.shields.io/badge/Linux-FCC624?style=for-the-badge&logo=linux&logoColor=black" alt="Linux">
  <img src="https://img.shields.io/badge/Claude-D97757?style=for-the-badge&logo=claude&logoColor=white" alt="Claude">
  <img src="https://img.shields.io/badge/Cursor-111827?style=for-the-badge&logo=cursor&logoColor=white" alt="Cursor">
</p>

<p align="center">
  <a href="#install">Install</a> ·
  <a href="#apps">Apps</a> ·
  <a href="#connect-your-ai">Connect your AI</a> ·
  <a href="AI-SETUP.md">Set up with AI</a>
</p>

NexHub finds, installs and opens free, open-source apps for you. Connect it to your AI, and the AI can explain the apps and use some of them for you. Nothing is downloaded until you say yes.

## See it work

<p align="center">
  <img src="assets/demo.svg" alt="Terminal: choosing an app in NexHub and reading a web page" width="100%">
</p>

## How it works

<p align="center">
  <img src="assets/how-it-works.svg" alt="Install the hub, choose apps, say yes, then use them by hand or with your AI" width="100%">
</p>

## Install

You need [Python](https://www.python.org/downloads/) 3.8 or newer.

1. Install the hub.

   **Windows** (PowerShell):

   ```powershell
   irm https://raw.githubusercontent.com/md46-rgb/NexHub/main/setup.ps1 | iex
   ```

   **macOS, Linux, WSL:**

   ```bash
   curl -fsSL https://raw.githubusercontent.com/md46-rgb/NexHub/main/setup.sh | sh
   ```

2. Choose your apps.

   ```bash
   nexhub setup
   ```

NexHub shows what will be downloaded, the size, the cost and the license, and asks before each one.

## Apps

| What it is | App | What it is for | Instead of | With your AI | License |
|---|---|---|---|---|---|
| **Web Page Reader** | [NexCrawl (Obscura)](https://github.com/md46-rgb/NexCrawl) | Read web pages, links and screenshots | Hosted scraping tools | Yes | Apache-2.0 |
| **Voice Maker** | [Voicebox](https://github.com/jamiepine/voicebox) | Turn text into speech in your own voices | ElevenLabs | Yes | MIT |
| **Notes Q&A** | [Open Notebook](https://github.com/lfnovo/open-notebook) | Keep sources and ask questions about them | NotebookLM | Yes | MIT |
| **Terminal Coder** | [OpenCode](https://github.com/anomalyco/opencode) | AI coding agent for the terminal | Claude Code | By hand | MIT |
| **Web Coder** | [OpenHands](https://github.com/OpenHands/OpenHands) | AI software developer with a web page | Devin | By hand | MIT |
| **Design Maker** | [OpenDesign](https://github.com/nexu-io/open-design) | Make websites, slides and prototypes with AI | Claude Design | Its own MCP | Apache-2.0 |
| **Video Editor** | [OpenCut](https://github.com/OpenCut-app/OpenCut) | Edit videos in the browser | CapCut | By hand | MIT |
| **Meeting Notes** | [Meetily](https://github.com/Zackriya-Solutions/meetily) | Record, transcribe and summarize meetings | Paid meeting note apps | By hand | MIT |
| **SEO Research** | **NexSEO** (ours) | Keyword ideas, trends and page checks | Semrush | Yes | MIT |
| **Text to Speech** | **NexVoice** (ours) | Turn any text into a speech file, in your own language | ElevenLabs | Yes | MIT |
| **Video Maker** | **NexVideo** (ours) | Build an exact video from a written plan, with voice-over | InVideo | Yes | MIT |
| **Slack Helper** | **NexMate** (ours) | An AI helper in Slack, answering from your computer | Viktor | It is an AI | MIT |
| **Voice Typing** | [OpenWhispr](https://github.com/OpenWhispr/openwhispr) | Type with your voice in any app | Wispr Flow | By hand | MIT |
| **AI Coworkers** | [OpenBot](https://github.com/CopilotKit/OpenBot) | AI coworkers with their own browser and tools | Grok Bot | By hand | MIT |
| **Free Local AI** | [Qwen 3.5 4B](https://ollama.com/library/qwen3.5) with [Ollama](https://github.com/ollama/ollama) | Chat with NexHub when you have no AI of your own | A paid AI plan | It is an AI | Apache-2.0, MIT |

The first column says what each app does. The apps keep the names their makers gave them.

**With your AI:** *Yes* means your AI can use the app through NexHub. *Its own MCP* means the app connects to your AI by itself. *By hand* means NexHub installs or opens it, and you use it yourself.

Every app here is free to use. Some can use an AI model, and a paid provider would cost money — the free local AI below avoids that. `nexhub info APP` tells you before you install.

**NexSEO** and **NexMate** are ours, and they come with NexHub. They replace two apps that needed a paid account:

- **NexSEO** finds keyword ideas from Google and DuckDuckGo autocomplete, shows how interest moved on Google Trends, and checks a page for SEO problems. It shows interest as a 0 to 100 trend score, not searches per month: no free source gives that number, and a made-up one is worse than none.
- **NexMate** answers in Slack using the local AI on your computer, so there is no AI key. It needs a free Slack workspace and an app of your own in Socket Mode. Run `nexmate setup` for the three steps.

## Commands

```text
nexhub setup                 choose apps to install
nexhub list                  show all apps and their status
nexhub info APP              size, cost and license of an app
nexhub install APP           install an app, after asking
nexhub open APP              open an app

nexhub connect               show how to connect your AI
nexhub chat                  talk to the free local AI
nexhub allow APP             let your AI use an app
nexhub block APP             stop your AI from using an app

nexhub keywords WORD         keyword ideas            (NexSEO)
nexhub seo URL               check a page for SEO     (NexSEO)
nexhub read URL              read a web page          (NexCrawl)
nexhub shot URL              screenshot of a page     (NexCrawl)
nexhub speak "Hello"         speak text aloud         (Voicebox)
nexhub search "words"        search your sources      (Open Notebook)
nexhub ask "question"        ask about your sources   (Open Notebook)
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

## No AI of your own?

NexHub can set up a free one that runs on your computer:

```bash
nexhub install local-ai
nexhub chat
```

It uses [Ollama](https://ollama.com/download) to run Qwen 3.5 4B, a 3 to 4 GB download. There is no account and no cost, and your chats stay on your computer. It can explain the apps and use the ones you allow, such as reading a web page. It is a small model, so it can be slow and it can be wrong.

## Requirements

| For | Needs |
|---|---|
| NexHub | Python 3.8 or newer on Windows, macOS or Linux |
| Open Notebook, OpenBot | Docker |
| OpenCode | Node.js |
| OpenHands | Node.js 24 or newer, and uv |
| NexMate | The local AI, a free Slack workspace, and the websockets package |
| Local AI | Ollama, and 8 GB of memory or more |
| iPhone, Android | A cloud terminal such as GitHub Codespaces. The hub is for computers |

## Disclaimer

> [!WARNING]
> This is version 0.8. What has been tested so far:
>
> - **From install to use, on Windows, macOS and Linux:** NexCrawl.
> - **From install to use, on Windows:** NexVoice, NexVideo, NexSEO keyword ideas and page checks, and the local AI.
> - **Installs and starts:** OpenCode on Windows and Linux, OpenHands on Linux. Voicebox installs and connects on Windows; speaking also needs a voice profile that you create in Voicebox.
> - **Only against a stand-in, not the real app yet:** Open Notebook, and NexMate's Slack connection.
> - **Can be unavailable:** Google Trends in NexSEO, because Google limits how often it can be asked.
>
> The other apps are not tested by NexHub.
>
> NexHub does not contain the apps. It gets each one from its own project, under that project's license. Names belong to their owners, and NexHub is not affiliated with them. Who made what is recorded in [NOTICE.md](NOTICE.md).

## License

NexHub is released under the [MIT License](LICENSE). Made by [md46-rgb](https://github.com/md46-rgb).

<p align="center">
  <a href="https://github.com/md46-rgb"><img src="assets/footer.svg" alt="Made by MD Mahfuj" width="100%"></a>
</p>
