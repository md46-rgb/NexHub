# NexHub: বাংলা গাইড

NexHub একটা ছোট প্রোগ্রাম, যেখান থেকে ফ্রি ওপেন সোর্স অ্যাপ খুঁজে, নামিয়ে আর চালাতে পারবেন। চাইলে নিজের AI-এর সাথে জুড়েও চালানো যায়। আপনি হ্যাঁ না বলা পর্যন্ত কিছুই নামে না।

## ইনস্টল

আগে [Python](https://www.python.org/downloads/) 3.8 বা নতুন ভার্সন লাগবে।

**Windows (PowerShell):**

```powershell
irm https://raw.githubusercontent.com/md46-rgb/NexHub/main/setup.ps1 | iex
```

**macOS, Linux, WSL:**

```bash
curl -fsSL https://raw.githubusercontent.com/md46-rgb/NexHub/main/setup.sh | sh
```

তারপর কোন কোন অ্যাপ লাগবে বেছে নিন:

```bash
nexhub setup
```

প্রতিটা নামানোর আগে সাইজ, খরচ আর লাইসেন্স দেখিয়ে অনুমতি চাইবে।

## অ্যাপের তালিকা

| অ্যাপ | কাজ | যেটার বদলে | AI দিয়ে |
|---|---|---|---|
| [NexCrawl (Obscura)](https://github.com/md46-rgb/NexCrawl) | ওয়েব পেজ পড়া, লিংক আর স্ক্রিনশট | Hosted scraping tools | হ্যাঁ |
| [Voicebox](https://github.com/jamiepine/voicebox) | লেখাকে নিজের ভয়েসে কথা বানানো | ElevenLabs | হ্যাঁ |
| [Open Notebook](https://github.com/lfnovo/open-notebook) | তথ্য জমিয়ে তা থেকে প্রশ্নের উত্তর | NotebookLM | হ্যাঁ |
| [OpenCode](https://github.com/anomalyco/opencode) | টার্মিনালে কোড লেখার AI | Claude Code | হাতে চালাতে হয় |
| [OpenHands](https://github.com/OpenHands/OpenHands) | সফটওয়্যার বানানোর AI | Devin | হাতে চালাতে হয় |
| [OpenDesign](https://github.com/nexu-io/open-design) | AI দিয়ে ওয়েবসাইট, স্লাইড ডিজাইন | Claude Design | নিজস্ব MCP আছে |
| [OpenCut](https://github.com/OpenCut-app/OpenCut) | ব্রাউজারে ভিডিও এডিট | CapCut | হাতে চালাতে হয় |
| [Meetily](https://github.com/Zackriya-Solutions/meetily) | মিটিং রেকর্ড আর সারাংশ | Paid meeting note apps | হাতে চালাতে হয় |
| [OpenSEO](https://github.com/every-app/open-seo) | কিওয়ার্ড রিসার্চ আর সাইট চেক | Semrush | নিজস্ব MCP আছে |
| [OpenWhispr](https://github.com/OpenWhispr/openwhispr) | কথা বলে টাইপ করা | Wispr Flow | হাতে চালাতে হয় |
| [OpenBot](https://github.com/CopilotKit/OpenBot) | নিজের ব্রাউজারসহ AI সহকর্মী | Grok Bot | হাতে চালাতে হয় |
| [OpenTag](https://github.com/CopilotKit/OpenTag) | Slack ও Teams-এর ভেতরে AI সহকারী | Viktor | হাতে চালাতে হয় |

অ্যাপগুলো ফ্রি, তবে কয়েকটায় AI-এর API key বা অন্য পেইড সার্ভিস লাগে। `nexhub info অ্যাপের-নাম` দিলে আগেই দেখা যায়।

## AI-এর সাথে জোড়া

```bash
nexhub connect
```

যে লেখাটা আসবে, সেটা Claude Desktop, Cursor বা MCP আছে এমন যেকোনো AI অ্যাপের সেটিংসে বসান। তারপর AI-কে বলুন: **"NexHub দিয়ে কী কী করা যায়?"** কোন অ্যাপের কী কাজ, AI বাংলায় বুঝিয়ে দেবে।

- আপনি অনুমতি না দিলে AI কোনো অ্যাপ চালাতে পারবে না: `nexhub allow nexcrawl`
- অনুমতি ফেরত নিতে: `nexhub block nexcrawl`

লাইসেন্স: [MIT](../LICENSE)। প্রতিটা অ্যাপ তাদের নিজস্ব লাইসেন্সে চলে।
