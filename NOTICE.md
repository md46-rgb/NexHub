# Notice

NexHub is a hub. It does not contain the apps it offers. Each app is downloaded
from its own project and used under that project's own licence, and every name
and trademark belongs to its owner. NexHub is not affiliated with any of them.

This file records who made what, so that anyone reading the code, and any AI
connected to NexHub, can see it. The machine-readable copy is in `apps.json`,
where every app carries its `repo` and `license`.

## Apps NexHub installs for you

| App | Made by | Licence |
|---|---|---|
| Obscura (installed as NexCrawl) | the Obscura project | Apache-2.0 |
| Voicebox | Jamie Pine | MIT |
| Open Notebook | Luis Novo | MIT |
| OpenCode | Anomaly | MIT |
| OpenHands | the OpenHands project | MIT |
| OpenDesign | Nexu | Apache-2.0 |
| OpenCut | the OpenCut project | MIT |
| Meetily | Zackriya Solutions | MIT |
| OpenWhispr | the OpenWhispr project | MIT |
| OpenBot | the OpenBot project | MIT |
| Ollama and Qwen (local AI) | Ollama, and Alibaba for the Qwen models | MIT, and the model's own licence |

## Tools that come with NexHub

NexSEO, NexMate, NexVoice and NexVideo are part of NexHub itself and are under
the same MIT licence as this repository. They stand on other people's work too:

| Tool | Stands on | Licence |
|---|---|---|
| NexVoice | edge-tts, and the speech already in Windows or macOS | GPL-3.0 for edge-tts, used as a separate program |
| NexVideo | ffmpeg for putting the video together, Pillow for drawing the scenes | LGPL/GPL for ffmpeg, used as a separate program; MIT-CMU for Pillow |
| NexSEO | public search autocomplete and Google Trends | the services' own terms |
| NexMate | the Slack API, and Ollama for the answers | Slack's own terms, MIT for Ollama |

ffmpeg and edge-tts are run as separate programs, not linked into NexHub, and
NexHub does not redistribute them.
