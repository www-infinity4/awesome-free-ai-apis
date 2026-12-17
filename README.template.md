<div align="center">

<a href="https://github.com/RitOnchain/awesome-free-ai-apis">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.png">
    <img alt="Awesome Free AI APIs: every free LLM API key worth having, verified, with Claude Code setups" src="assets/banner-light.png" width="100%">
  </picture>
</a>

<br/>

[![Awesome](https://awesome.re/badge-flat2.svg)](https://github.com/RitOnchain/awesome-free-ai-apis)
[![Stars](https://img.shields.io/github/stars/RitOnchain/awesome-free-ai-apis?style=flat-square&logo=github&color=D97757)](https://github.com/RitOnchain/awesome-free-ai-apis/stargazers)
[![Providers](https://img.shields.io/badge/free_providers-{{COUNT_PROVIDERS}}-D97757?style=flat-square)](providers/README.md)
[![Models](https://img.shields.io/badge/free_models-{{COUNT_MODELS}}-D97757?style=flat-square)](models/README.md)
[![No card](https://img.shields.io/badge/no_credit_card-{{COUNT_NOCARD}}-D97757?style=flat-square)](providers/no-card.md)
[![Verified](https://img.shields.io/badge/last_verified-{{VERIFIED_BADGE}}-1f7a5a?style=flat-square)](changelog/free-tier-changes.md)
[![Checks](https://img.shields.io/github/actions/workflow/status/RitOnchain/awesome-free-ai-apis/checks.yml?branch=main&style=flat-square&label=checks&logo=github)](https://github.com/RitOnchain/awesome-free-ai-apis/actions/workflows/checks.yml)
[![License](https://img.shields.io/badge/license-MIT_%2B_CC_BY_4.0-1F1E1D?style=flat-square)](LICENSE)

[![Follow @RitOnchain](https://img.shields.io/badge/Follow-@RitOnchain-000000?style=for-the-badge&logo=x&logoColor=white)](https://x.com/intent/follow?screen_name=RitOnchain)
[![Learn the maths](https://img.shields.io/badge/Learn_the_maths-hft.md-1f7a5a?style=for-the-badge)](https://hft.md)
[![Claude Code tools](https://img.shields.io/badge/Claude_Code_tools-quants.md-2b4c7e?style=for-the-badge)](https://quants.md)

**[🔑 Providers](providers/README.md)** &nbsp;·&nbsp;
**[🧠 Models](models/README.md)** &nbsp;·&nbsp;
**[🤖 Claude Code](guides/claude-code-with-free-models.md)** &nbsp;·&nbsp;
**[🚀 Quickstart](guides/quickstart.md)** &nbsp;·&nbsp;
**[🔁 Failover](guides/failover-and-rate-limits.md)** &nbsp;·&nbsp;
**[💻 Local](local/README.md)** &nbsp;·&nbsp;
**[🪦 Graveyard](changelog/graveyard.md)**

<sub>⭐ If this saves you money, star the repo so others can find it, and follow <a href="https://x.com/RitOnchain">@RitOnchain</a> for new free AI APIs almost every day.</sub><br/><br/><a href="https://oneclickaeo.ai"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/sponsors/oneclickaeo-supported-dark.png"><img alt="Supported by OneClick AEO" src="assets/sponsors/oneclickaeo-supported-light.png" width="100%"></picture></a>

</div>

---

## ⚡ What is this?

The most complete, **hand-verified** list of AI APIs you can use **for free**, plus everything you need to actually use them: base URLs, model IDs, real limits, copy-paste code, and setups for **Claude Code**, Cursor, Codex and every major framework.

- 🔑 **{{COUNT_PROVIDERS}} providers**: {{COUNT_PERMANENT}} permanent free tiers, {{COUNT_RENEWABLE}} with renewing credits, {{COUNT_TRIAL}} one-time trials. **{{COUNT_NOCARD}} need no credit card.**
- 🧠 **{{COUNT_MODELS}} free model routes** ({{COUNT_FAMILIES}} distinct models): chat, reasoning, coding, vision, embeddings, speech, image and video
- 🤖 **{{COUNT_ANTHROPIC}} providers speak the Anthropic API**, so they plug straight into **Claude Code**
- 📄 **A page for every provider**: what's free, limits, sign-up friction, base URL, every model ID, curl + Python + Claude Code snippets
- 🔁 **Failover-ready**: the same model free on up to {{MAX_HOSTS}} hosts, plus a runnable router that rotates when you hit a 429
- 🪦 **Honest about change**: {{COUNT_CHANGES}} logged changes and a graveyard of {{COUNT_ENDED}} free tiers that ended
- 🚫 **No resellers of closed models.** Nothing here hands out "free GPT/Claude" from a stolen or shared key.

> [!TIP]
> **Fastest path:** grab a free key from [Google AI Studio](providers/google-ai-studio.md), [Groq](providers/groq.md) or [OpenRouter](providers/openrouter.md) (no card, 2 minutes), then run [`examples/python/basic.py`](examples/python/basic.py). Want zero sign-up? [BlockRun](providers/blockrun.md) and [Kilo AI Gateway](providers/kilo-ai-gateway.md) work with **no account at all**.

{{ASK_CLAUDE_README}}

---

## 🧭 Pick your path

[Omni 289](scripts/omni289/) groups **smart** and **intelligent** offline. Try `python scripts/omni289/omni.py smart`.

| I want… | Start with | Then |
|---|---|---|
| 🚀 **A free key in 2 minutes** | [Quickstart](guides/quickstart.md) | [Choosing a provider](guides/choosing-a-provider.md) |
| 🤖 **Free models inside Claude Code** | [Claude Code with free models](guides/claude-code-with-free-models.md) | [Anthropic-compatible providers](providers/anthropic-compatible.md) |
| 🛠️ **Cursor / Codex / OpenCode / Cline** | [Coding tools setup](tools/coding-tools.md) | [Failover & rate limits](guides/failover-and-rate-limits.md) |
| 🧱 **To build an app or agent** | [Frameworks](guides/frameworks.md) | [Python examples](examples/README.md) |
| 💳 **No card, no phone, no hassle** | [No-card providers](providers/no-card.md) | [Permanent free tiers](providers/permanent-free.md) |
| 🔢 **Embeddings / RAG for free** | [Embedding models](models/embeddings.md) | [Privacy & commercial use](guides/privacy-and-commercial-use.md) |
| 🔒 **Unlimited & private** | [Local & self-hosted](local/README.md) | [Claude Code offline](guides/claude-code-with-free-models.md#option-c-fully-local-and-offline) |
| 🇪🇺 **EU hosting / GDPR** | [OVH AI Endpoints](providers/ovh-ai-endpoints.md) · [Munito](providers/munito.md) · [Regolo](providers/regolo-ai.md) | [Privacy guide](guides/privacy-and-commercial-use.md) |

[![Open in Claude Code](https://img.shields.io/badge/Open_in_Claude_Code-→-191919?style=for-the-badge&logo=claude&logoColor=D97757)](https://claude.ai/code/new?q=Read%20README.md%2C%20data%2Fproviders.json%20and%20guides%2Fchoosing-a-provider.md.%20Ask%20me%203%20quick%20questions%20%28what%20I%20am%20building%2C%20my%20country%2C%20whether%20I%20can%20add%20a%20card%20or%20phone%29%20one%20at%20a%20time%2C%20then%20recommend%20my%20best%203%20free%20providers%20with%20a%20failover%20order%2C%20and%20write%20me%20a%20working%20.env%20and%20a%20Python%20client%20that%20rotates%20between%20them.&repo=RitOnchain%2Fawesome-free-ai-apis)

<sub>☝️ Opens this repo in Claude Code. Claude reads every provider and builds you a personal free-API stack with working code.</sub>

---

## 🏆 Best picks by need

{{TABLE_PICKS}}

---

## 🟢 Permanent free tiers ({{COUNT_PERMANENT}})

Ongoing free access with rate limits that **reset**. These are the ones to build on.

{{LEGEND}}

{{TABLE_PERMANENT}}

<sub>Every provider name links to its page with base URL, all model IDs and copy-paste code. Full details: [all providers](providers/README.md).</sub>

## 🔁 Renewable credits ({{COUNT_RENEWABLE}})

A free allowance that **refills** every day, week or month.

{{TABLE_RENEWABLE}}

<details>
<summary><b>🎁 One-time trial credits ({{COUNT_TRIAL}})</b>: click to expand</summary>

<br/>

A one-time credit or token grant for new accounts. Good for testing big models; not for production.

{{TABLE_TRIAL}}

</details>

🆕 **New this month:** {{LIST_NEW}}

---

## 🤖 Free models in Claude Code

Claude Code talks to the Anthropic Messages API. These free providers expose one **natively**: set three variables and go.

```bash
export ANTHROPIC_BASE_URL="https://api.z.ai/api/anthropic"   # any URL from the table below
export ANTHROPIC_AUTH_TOKEN="your-free-key"
export ANTHROPIC_MODEL="glm-4.7-flash"
claude
```

{{TABLE_ANTHROPIC}}

Every other provider works through a small proxy, and local models work fully offline: **[full Claude Code guide →](guides/claude-code-with-free-models.md)** · [all {{COUNT_ANTHROPIC}} Anthropic-compatible providers →](providers/anthropic-compatible.md)

---

## 🧠 The most widely available free models

The same model on many hosts = free **failover**. [All {{COUNT_MODELS}} free models →](models/README.md) · [Full multi-provider table →](models/multi-provider.md)

{{TABLE_TOP_MODELS}}

**By type:** [👁️ Vision](models/vision.md) · [🔢 Embeddings & rerank](models/embeddings.md) · [🎙️ Speech & audio](models/speech-and-audio.md) · [🎨 Image & video](models/image-and-video.md)

---

## 💻 Unlimited and private: run it locally

{{COUNT_LOCAL}} tools that give you an OpenAI-compatible server on `localhost`, with no limits and no sign-up: {{LIST_LOCAL}}. [Local guide →](local/README.md)

---

## 📚 Guides

| Guide | What you get |
|---|---|
| [🚀 Quickstart](guides/quickstart.md) | Your first free API call in 2 minutes (Python, JS, curl) |
| [🧭 Choosing a provider](guides/choosing-a-provider.md) | A decision tree: speed, context, privacy, region, card/phone |
| [🤖 Claude Code with free models](guides/claude-code-with-free-models.md) | Native Anthropic endpoints, proxies for everything else, fully offline mode |
| [🛠️ Coding tools](tools/coding-tools.md) | Cursor, Codex CLI, OpenCode, Claude Code: exact config |
| [🧱 Frameworks](guides/frameworks.md) | LangChain, LlamaIndex, CrewAI, Pydantic AI, Vercel AI SDK, LiteLLM, n8n, Dify… |
| [🔁 Failover & rate limits](guides/failover-and-rate-limits.md) | Beat HTTP 429: rotation, backoff, a LiteLLM router config |
| [🔒 Privacy & commercial use](guides/privacy-and-commercial-use.md) | Who logs your prompts, who trains on them, what you can ship |
| [❓ FAQ](guides/faq.md) | Is it really free? Why did my key stop working? And more |
| [🧪 Examples](examples/README.md) | Runnable Python, Node and curl, including an automatic failover client |

---

## 🪦 The graveyard

Free tiers die fast. **{{COUNT_ENDED}} have ended**, most recently {{LIST_GRAVE}}. [See them all →](changelog/graveyard.md) · [Full change log ({{COUNT_CHANGES}} entries) →](changelog/free-tier-changes.md)

---

## 🌐 More from @RitOnchain

| | What it is | Best pages |
|---|---|---|
| **[hft.md](https://hft.md/)** | Quant finance and the maths behind AI in interactive 3D: 21 lessons, 94 formulas, interview bank | [Course](https://hft.md/learn/) · [Formulas](https://hft.md/formulas/) · [Questions](https://hft.md/questions/) · [1,569 AI prompts](https://hft.md/prompts/) |
| **[quants.md](https://quants.md/)** | The library of Claude Code components: MCP servers, skills, agents, hooks, commands | [MCP servers](https://quants.md/mcps/) · [Skills](https://quants.md/skills/) · [Agents](https://quants.md/agents/) · [Starter stacks](https://quants.md/collections/) |
| **[awesome-claude-trading](https://github.com/RitOnchain/awesome-claude-trading)** | Learn quant trading with Claude: 44 strategies, 13 runnable backtests, 100 prompts | [Learning map](https://github.com/RitOnchain/awesome-claude-trading/blob/main/learning-map/README.md) |
| **[100x-claude-engineer](https://github.com/RitOnchain/100x-claude-engineer)** | A Claude Code plugin: code like a team of 100 senior engineers | [Install](https://github.com/RitOnchain/100x-claude-engineer#install) |

---

## 🙌 Contribute

Found a new free API, a changed limit or a dead link? [Open an issue](https://github.com/RitOnchain/awesome-free-ai-apis/issues/new/choose) or send a PR: edit one entry in [`data/providers.json`](data/providers.json), run `python scripts/build.py`, done. Rules in [CONTRIBUTING.md](CONTRIBUTING.md). In Claude Code, `/add-provider <url>` does it for you.

## ⭐ Support

If this helped you, **star the repo** (it helps others find it) and **[follow @RitOnchain on 𝕏](https://x.com/intent/follow?screen_name=RitOnchain)** for new free AI APIs, models and Claude tricks almost every day.

## ⚖️ License & disclaimer

Code: MIT. Written content and data: CC BY 4.0. Share it, remix it, just credit **@RitOnchain** with a link back. See [LICENSE](LICENSE) and [DISCLAIMER.md](DISCLAIMER.md). Free tiers change without notice; always check the provider's own terms before relying on one. Use free tiers fairly: please don't abuse them, or we all lose them.

Unofficial community project. Not affiliated with or endorsed by Anthropic or any provider listed. Claude is a trademark of Anthropic, PBC; other names are trademarks of their owners.

{{FOOTER}}

---

## BubblesOS Session 2

[Read BubblesOS_Session2.md](docs/BubblesOS_Session2.md) · [Open the raw Markdown](https://raw.githubusercontent.com/www-infinity4/awesome-free-ai-apis/main/docs/BubblesOS_Session2.md)

Staging only. This revision still needs a fix for replay of an older checkpoint from the same writer.
