# 🎬 Verticals

> **AI-powered short-form video pipeline with niche intelligence.**

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Version](https://img.shields.io/badge/version-0.1.0-orange.svg)](https://github.com/rajuX75/verticals)

Verticals automates the entire short-form video creation process — from researching live facts to uploading a finished, captioned video to YouTube. What makes it different is **niche intelligence**: YAML profiles that shape every stage of the pipeline for specific audiences, without requiring any prompt engineering.

---

## 📑 Table of Contents

- [Features](#-features)
- [Pipeline Stages](#-pipeline-stages)
- [Quick Start](#-quick-start)
- [System Requirements](#-system-requirements)
- [Installation](#-installation)
- [API Keys Setup](#-api-keys-setup)
- [Configuration](#%EF%B8%8F-configuration)
- [Usage & CLI Commands](#-usage--cli-commands)
  - [All Free Providers](#-all-free-no-paid-apis)
  - [All Paid Providers](#-all-paid-premium-quality)
  - [Mixed Free + Paid Providers](#-mixed-free--paid-best-of-both-worlds)
  - [CLI Reference](#-full-cli-reference)
- [Niche Intelligence](#-niche-intelligence)
- [YouTube Upload Setup](#-youtube-upload-setup)
- [Project Structure](#-project-structure)
- [Troubleshooting](#-troubleshooting)
- [License](#-license)

---

## ✨ Features

- **7-Stage Pipeline** — Research → Script → Visuals → Voice → Captions → Assembly → Upload
- **Niche Intelligence** — YAML profiles that tune every stage for specific audiences
- **Multi-Provider Support** — Choose your preferred LLM, image generator, and TTS engine
- **Interactive TUI** — Beautiful terminal UI with menus, progress bars, and rich output
- **Ken Burns Effects** — Animated zoom/pan on static images for cinematic feel
- **Karaoke Captions** — Word-by-word highlighted subtitles (ASS) burned into video
- **YouTube Auto-Upload** — Direct upload with title, description, tags, thumbnail, and captions
- **Voice Ducking** — Background music automatically ducks under voiceover
- **Anti-Hallucination** — Research stage grounds the LLM in real facts via web search
- **`.env` Auto-Loading** — API keys loaded automatically from `.env` file via python-dotenv

---

## 📋 Pipeline Stages

| Stage | What it does | Providers |
|-------|-------------|-----------|
| 🔍 **Research** | DuckDuckGo search + source scraping | DuckDuckGo |
| ✍️ **Script** | LLM writes niche-aware voiceover script | OpenRouter (Claude, GPT-4o, Gemini, Llama, etc.) |
| 🎨 **Visuals** | Generates 3–5 b-roll frames | Gemini Imagen, Replicate (Flux), Pexels, Pixabay |
| 🎙️ **Voice** | Text-to-speech voiceover | Edge TTS (free), ElevenLabs, Kokoro, macOS say |
| 💬 **Captions** | Word-level timestamps → ASS + SRT | OpenAI Whisper |
| 🎬 **Assembly** | Ken Burns effects + voice ducking | FFmpeg |
| 📤 **Upload** | Publish to YouTube (private) | YouTube Data API v3 |

---

## 🚀 Quick Start

```bash
# 1. Clone the repository
git clone https://github.com/rajuX75/verticals.git
cd verticals

# 2. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate        # Linux/macOS
# .venv\Scripts\activate         # Windows

# 3. Install the package
pip install -e .

# 4. Copy env template and add your API keys
cp .env.example .env
# Edit .env with your actual API keys

# 5. Run interactive mode
verticals

# Or generate directly
verticals generate "OpenAI just released GPT-5" --niche tech
```

---

## 🔧 System Requirements

| Requirement | Details |
|-------------|---------|
| **Python** | 3.10 or higher |
| **FFmpeg** | Required — with libx264 codec support |
| **Internet** | Required for APIs (search, LLM, image gen, TTS) |
| **Disk Space** | ~500 MB for Whisper base model (downloaded on first run) |
| **OS** | Linux, macOS, Windows |

### Installing FFmpeg

<details>
<summary><b>macOS</b></summary>

```bash
brew install ffmpeg
```
</details>

<details>
<summary><b>Ubuntu / Debian</b></summary>

```bash
sudo apt update && sudo apt install -y ffmpeg
```
</details>

<details>
<summary><b>Windows</b></summary>

1. Download from [ffmpeg.org/download.html](https://ffmpeg.org/download.html)
2. Extract to `C:\ffmpeg`
3. Add `C:\ffmpeg\bin` to your system PATH
4. Verify: `ffmpeg -version`

Or via [Chocolatey](https://chocolatey.org/):
```powershell
choco install ffmpeg
```
</details>

### Verify FFmpeg Installation

```bash
ffmpeg -version     # Should show version info
ffprobe -version    # Should also be available
```

---

## 📦 Installation

### From Source (Recommended)

```bash
git clone https://github.com/rajuX75/verticals.git
cd verticals
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

### With Development Dependencies

```bash
pip install -e ".[dev]"
```

### With Kokoro TTS (Local, Optional)

```bash
pip install -e ".[kokoro]"
```

### Verify Installation

```bash
verticals check    # Runs system dependency check
verticals --version
```

---

## 🔑 API Keys Setup

Verticals uses several external services. **Only OpenRouter is required** — everything else is optional depending on which providers you choose.

### Step 1: Copy the Environment Template

```bash
cp .env.example .env
```

### Step 2: Get Your API Keys

#### 🔴 Required: OpenRouter (LLM for Script Generation)

1. Go to [openrouter.ai](https://openrouter.ai/) and create an account
2. Navigate to [openrouter.ai/keys](https://openrouter.ai/keys)
3. Click **"Create Key"**
4. Copy the key (starts with `sk-or-v1-...`)

```bash
# Add to .env file:
VERTICALS_OPENROUTER_API_KEY=sk-or-v1-your-key-here
```

> **💡 Tip:** OpenRouter gives you access to 100+ models (Claude, GPT-4, Gemini, Llama, etc.) through a single API. Many models have free tiers.

#### 🟡 Optional: Visual Provider Keys

Choose **one** visual provider:

<details>
<summary><b>Google Gemini Imagen (recommended, has free tier)</b></summary>

1. Go to [aistudio.google.com/apikey](https://aistudio.google.com/apikey)
2. Click **"Create API Key"**
3. Select or create a Google Cloud project
4. Copy the key

```bash
VERTICALS_GEMINI_API_KEY=AIza...
```
</details>

<details>
<summary><b>Replicate (Flux/SDXL, paid)</b></summary>

1. Go to [replicate.com](https://replicate.com/) and sign up
2. Navigate to [replicate.com/account/api-tokens](https://replicate.com/account/api-tokens)
3. Create a new token

```bash
VERTICALS_REPLICATE_API_TOKEN=r8_...
```
</details>

<details>
<summary><b>Pexels (free stock photos)</b></summary>

1. Go to [pexels.com/api/](https://www.pexels.com/api/)
2. Click **"Get Started"** and create an account
3. Your API key is shown on the dashboard

```bash
VERTICALS_PEXELS_API_KEY=your-pexels-key
```
</details>

<details>
<summary><b>Pixabay (free stock photos)</b></summary>

1. Go to [pixabay.com/api/docs/](https://pixabay.com/api/docs/)
2. Create an account
3. Your API key is shown at the top of the docs page

```bash
VERTICALS_PIXABAY_API_KEY=your-pixabay-key
```
</details>

#### 🟡 Optional: ElevenLabs (Premium TTS)

> Only needed if you select `elevenlabs` as voice provider. **Edge TTS is free and works great as default.**

1. Go to [elevenlabs.io](https://elevenlabs.io/) and create an account
2. Navigate to [elevenlabs.io/app/settings/api-keys](https://elevenlabs.io/app/settings/api-keys)
3. Copy your API key

```bash
VERTICALS_ELEVENLABS_API_KEY=your-elevenlabs-key
```

### Step 3: Add Keys to .env

Edit your `.env` file:

```bash
VERTICALS_OPENROUTER_API_KEY=sk-or-v1-your-actual-key
VERTICALS_GEMINI_API_KEY=AIza-your-gemini-key
# ... add others as needed
```

> **⚠️ Never commit `.env` or API keys to Git!** The `.gitignore` already excludes `.env` and `secrets/`.

---

## ⚙️ Configuration

Everything is controlled from `config.yaml`. Environment variables (loaded from `.env`) override values in the YAML file.

### Environment Variable Mapping

| Env Variable | Config Path | Purpose |
|-------------|------------|---------|
| `VERTICALS_OPENROUTER_API_KEY` | `llm.api_key` | LLM access via OpenRouter |
| `VERTICALS_GEMINI_API_KEY` | `visuals.gemini.api_key` | Google Imagen image generation |
| `VERTICALS_REPLICATE_API_TOKEN` | `visuals.replicate.api_token` | Replicate (Flux/SDXL) images |
| `VERTICALS_PEXELS_API_KEY` | `visuals.pexels.api_key` | Pexels stock photos |
| `VERTICALS_PIXABAY_API_KEY` | `visuals.pixabay.api_key` | Pixabay stock photos |
| `VERTICALS_ELEVENLABS_API_KEY` | `voice.elevenlabs.api_key` | ElevenLabs premium TTS |

### Key Configuration Sections

```yaml
# config.yaml — main sections
project:       # Output directory, resolution, format
llm:           # OpenRouter model selection, retries
research:      # DuckDuckGo settings, scraping limits
script:        # Target duration, word count, platforms
visuals:       # Image provider, number of images, cropping
voice:         # TTS provider, voice selection
captions:      # Whisper model, ASS/SRT styling
assembly:      # Ken Burns, transitions, music, FFmpeg
upload:        # YouTube OAuth, privacy, captions
niches:        # Niche profile directory
```

See `config.yaml` for the full annotated configuration.

---

## 🖥️ Usage & CLI Commands

### Interactive Mode

Run `verticals` without arguments to launch the interactive TUI. It guides you step-by-step through all options:

```bash
verticals
```

The interactive mode will walk you through:
1. **Niche selection** — Choose your audience profile
2. **Topic input** — Enter the video topic
3. **Model selection** — Pick the LLM for script generation
4. **Visual provider** — Choose image generation source
5. **Voice provider** — Choose text-to-speech engine
6. **Stage selection** — Toggle which pipeline stages to run
7. **Upload confirmation** — Optional YouTube upload

---

### 🆓 All Free (No Paid APIs)

Generate videos using **only free providers** — no credit card needed for any service.

> **Required keys:** `VERTICALS_OPENROUTER_API_KEY` (free tier models) + `VERTICALS_PEXELS_API_KEY` or `VERTICALS_PIXABAY_API_KEY`

```bash
# ── Pexels (stock photos) + Edge TTS (free voice) + Free LLM ──

verticals generate "5 AI tools that will replace your job in 2025" \
  --niche tech \
  --model google/gemini-2.5-flash \
  --visual-provider pexels \
  --voice-provider edge_tts \
  --skip-upload

# ── Pixabay (stock photos) + Edge TTS + Free LLM ──

verticals generate "How intermittent fasting actually works" \
  --niche fitness \
  --model meta-llama/llama-3.1-70b-instruct \
  --visual-provider pixabay \
  --voice-provider edge_tts \
  --skip-upload

# ── Gemini Imagen (free tier) + Edge TTS + DeepSeek (cheap/free) ──

verticals generate "Bitcoin just hit a new all-time high" \
  --niche crypto \
  --model deepseek/deepseek-chat \
  --visual-provider gemini \
  --voice-provider edge_tts \
  --skip-upload

# ── Gemini Imagen + Edge TTS + Gemini Flash (all Google free tier) ──

verticals generate "Scientists just discovered a new planet" \
  --niche science \
  --model google/gemini-2.5-flash \
  --visual-provider gemini \
  --voice-provider edge_tts \
  --skip-upload

# ── Pexels + Kokoro TTS (local, open source) + Free LLM ──
# Note: requires pip install -e ".[kokoro]"

verticals generate "Top 5 indie games you missed this year" \
  --niche gaming \
  --model meta-llama/llama-3.1-70b-instruct \
  --visual-provider pexels \
  --voice-provider kokoro \
  --skip-upload

# ── Free with specific stages only (skip visuals if no image key) ──

verticals generate "Morning routine for productivity" \
  --niche lifestyle \
  --model google/gemini-2.5-flash \
  --visual-provider pexels \
  --voice-provider edge_tts \
  --stages research,script,voice,captions \
  --skip-upload
```

**Free Provider Summary:**

| Component | Free Option | Notes |
|-----------|------------|-------|
| LLM (Script) | `google/gemini-2.5-flash`, `meta-llama/llama-3.1-70b-instruct`, `deepseek/deepseek-chat` | Free tiers on OpenRouter |
| Visuals | `pexels`, `pixabay`, `gemini` | Pexels/Pixabay = stock photos; Gemini has generous free tier |
| Voice | `edge_tts`, `kokoro`, `macos_say` | Edge TTS recommended (300+ voices, zero cost) |
| Captions | Whisper (local) | Runs locally, no API cost |
| Assembly | FFmpeg (local) | Runs locally |

---

### 💰 All Paid (Premium Quality)

Generate the highest quality videos using **premium providers** across the board.

> **Required keys:** `VERTICALS_OPENROUTER_API_KEY` + `VERTICALS_REPLICATE_API_TOKEN` + `VERTICALS_ELEVENLABS_API_KEY`

```bash
# ── Claude Sonnet 4 + Replicate Flux + ElevenLabs ──

verticals generate "OpenAI just released GPT-5 and everything changes" \
  --niche tech \
  --model anthropic/claude-sonnet-4 \
  --visual-provider replicate \
  --voice-provider elevenlabs \
  --skip-upload

# ── GPT-4o + Replicate + ElevenLabs + Full pipeline with upload ──

verticals generate "The stock market is about to crash — here's why" \
  --niche finance \
  --model openai/gpt-4o \
  --visual-provider replicate \
  --voice-provider elevenlabs

# ── Mistral Large + Replicate + ElevenLabs (multilingual) ──

verticals generate "Quantum computing explained in 60 seconds" \
  --niche science \
  --model mistralai/mistral-large-latest \
  --visual-provider replicate \
  --voice-provider elevenlabs \
  --skip-upload

# ── Premium with custom config file ──

verticals -c my-premium-config.yaml generate "Why everyone is wrong about crypto" \
  --niche crypto \
  --model anthropic/claude-sonnet-4 \
  --visual-provider replicate \
  --voice-provider elevenlabs \
  --skip-upload
```

**Paid Provider Summary:**

| Component | Paid Option | Cost | Quality |
|-----------|-----------|------|---------|
| LLM (Script) | `anthropic/claude-sonnet-4`, `openai/gpt-4o` | ~$0.003–0.015/1K tokens | Best script quality |
| Visuals | `replicate` (Flux/SDXL) | ~$0.003–0.01/image | AI-generated, custom visuals |
| Voice | `elevenlabs` | ~$0.30/1K chars | Most natural, human-like TTS |

---

### 🔀 Mixed Free + Paid (Best of Both Worlds)

Combine free and paid providers to balance quality vs. cost.

```bash
# ── Premium LLM + Free visuals + Free voice ──
# Best scripts, but zero cost on images and voice

verticals generate "Apple just killed the iPhone" \
  --niche tech \
  --model anthropic/claude-sonnet-4 \
  --visual-provider pexels \
  --voice-provider edge_tts \
  --skip-upload

# ── Free LLM + AI images + Free voice ──
# Save on LLM costs, get custom AI visuals

verticals generate "How to build muscle in 30 days" \
  --niche fitness \
  --model google/gemini-2.5-flash \
  --visual-provider gemini \
  --voice-provider edge_tts \
  --skip-upload

# ── Free LLM + Free visuals + Premium voice ──
# Natural-sounding voiceover without LLM/image costs

verticals generate "This crypto will 100x in 2025" \
  --niche crypto \
  --model deepseek/deepseek-chat \
  --visual-provider pexels \
  --voice-provider elevenlabs \
  --skip-upload

# ── Premium LLM + Gemini visuals (free) + ElevenLabs voice (paid) ──
# High quality script + voice, free AI-generated images

verticals generate "The scariest AI demo you've never seen" \
  --niche tech \
  --model openai/gpt-4o \
  --visual-provider gemini \
  --voice-provider elevenlabs \
  --skip-upload

# ── Budget premium: DeepSeek (cheap) + Replicate (paid) + Edge TTS (free) ──

verticals generate "GTA 6 just leaked and it looks insane" \
  --niche gaming \
  --model deepseek/deepseek-chat \
  --visual-provider replicate \
  --voice-provider edge_tts \
  --skip-upload

# ── Premium with selected stages only ──
# Only run research + script + voice (skip visuals and assembly)

verticals generate "10 Python tricks senior devs use" \
  --niche tech \
  --model anthropic/claude-sonnet-4 \
  --voice-provider elevenlabs \
  --stages research,script,voice \
  --skip-upload
```

**Mix & Match Quick Reference:**

| Budget | LLM | Visuals | Voice | Est. Cost/Video |
|--------|-----|---------|-------|----------------|
| **$0 (free)** | `gemini-2.5-flash` | `pexels` | `edge_tts` | Free |
| **$0 (free)** | `deepseek-chat` | `pixabay` | `edge_tts` | Free |
| **$0 (free)** | `llama-3.1-70b` | `gemini` | `kokoro` | Free |
| **~$0.01** | `gemini-2.5-flash` | `gemini` | `edge_tts` | Near-free |
| **~$0.05** | `claude-sonnet-4` | `pexels` | `edge_tts` | Script only |
| **~$0.10** | `deepseek-chat` | `replicate` | `edge_tts` | Images only |
| **~$0.15** | `gemini-2.5-flash` | `pexels` | `elevenlabs` | Voice only |
| **~$0.30** | `claude-sonnet-4` | `replicate` | `elevenlabs` | Full premium |

---

### 📖 Full CLI Reference

```bash
# ─────────────────────────────────────────────
# Interactive mode (full TUI with menus)
# ─────────────────────────────────────────────
verticals

# ─────────────────────────────────────────────
# Direct generation (non-interactive)
# ─────────────────────────────────────────────
verticals generate "your topic here"

# With all options:
verticals generate "your topic" \
  --niche NICHE_NAME \
  --model MODEL_ID \
  --visual-provider PROVIDER \
  --voice-provider PROVIDER \
  --stages STAGE1,STAGE2,... \
  --skip-upload

# ─────────────────────────────────────────────
# Option details
# ─────────────────────────────────────────────

# --niche, -n      Niche profile name (from ./niches/*.yaml)
#                   Options: tech, finance, science, fitness, gaming, lifestyle, crypto
#                   Default: tech

# --model, -m      OpenRouter model ID
#                   Options: google/gemini-2.5-flash, anthropic/claude-sonnet-4,
#                            openai/gpt-4o, meta-llama/llama-3.1-70b-instruct,
#                            mistralai/mistral-large-latest, deepseek/deepseek-chat
#                   Default: google/gemini-2.5-flash

# --visual-provider, -v    Image generation provider
#                           Options: gemini, replicate, pexels, pixabay
#                           Default: gemini

# --voice-provider         Text-to-speech provider
#                           Options: edge_tts, elevenlabs, kokoro, macos_say
#                           Default: edge_tts

# --stages, -s     Comma-separated list of stages to run
#                   Options: research,script,visuals,voice,captions,assembly,upload
#                   Default: all stages

# --skip-upload    Skip the YouTube upload stage
#                   Default: false (upload is included)

# ─────────────────────────────────────────────
# Utility commands
# ─────────────────────────────────────────────

# List available niches
verticals niches

# List available LLM models
verticals models

# System dependency check (ffmpeg, packages, API keys)
verticals check

# Show version
verticals --version

# Help
verticals --help
verticals generate --help

# Use custom config file
verticals -c /path/to/config.yaml
verticals -c /path/to/config.yaml generate "topic" --niche tech
```

---

## 🧠 Niche Intelligence

Niche profiles are YAML files in `./niches/` that control the entire pipeline's behavior for a specific audience. Each profile shapes:

- **Script tone, hooks, and CTAs** — writing style for the target audience
- **Visual style and subjects** — what images should look like
- **Voice pacing and energy** — how the voiceover should sound
- **Caption styling** — highlight colors, font weight
- **Music mood** — what background music fits
- **Thumbnail design** — layout and style guidance

### Example: `niches/tech.yaml`

```yaml
name: tech
display_name: "Tech & AI News"

script:
  tone: "informed, slightly opinionated, conversational"
  pacing: "fast, dense with facts, no filler"
  hooks:
    - pattern: "contrarian_take"
      template: "Everyone is celebrating {topic}. Here's why that's a problem."
    - pattern: "breaking_news"
      template: "This just happened and nobody is talking about it."
  cta_variants:
    - "Follow for daily tech breakdowns."
    - "Subscribe. I cover AI news nobody else is talking about."
  forbidden: ["like and subscribe", "smash that bell", "what's up guys"]

visuals:
  style: "clean, minimal, dark backgrounds, neon accents"
  mood: "futuristic, sleek, professional"
  subjects: ["circuit boards", "code on screens", "server rooms"]
  avoid: ["stock photo people smiling at laptops"]

voice:
  suggested_voices:
    edge_tts: "en-US-GuyNeural"

captions:
  highlight_color: "#00FF88"

thumbnail:
  style: "dark background, bold white/green text, product or face focus"
```

### Available Niches

| Niche | File | Tone |
|-------|------|------|
| 🖥️ Tech & AI | `tech.yaml` | Informed, opinionated, conversational |
| 💰 Finance | `finance.yaml` | Authoritative, data-driven, urgent |
| 🔬 Science | `science.yaml` | Curious, awe-inspired, educational |
| 💪 Fitness | `fitness.yaml` | Motivational, direct, energetic |
| 🎮 Gaming | `gaming.yaml` | Excited, insider knowledge, irreverent |
| 🌿 Lifestyle | `lifestyle.yaml` | Warm, relatable, thoughtful |
| ₿ Crypto | `crypto.yaml` | Analytical, urgent, informed insider |

### Creating Custom Niches

Copy any existing niche file and modify it:

```bash
cp niches/tech.yaml niches/your_niche.yaml
# Edit the new file to match your audience
```

---

## 📤 YouTube Upload Setup

YouTube upload requires OAuth2 credentials from Google Cloud Console. This is a one-time setup.

### Step 1: Create a Google Cloud Project

1. Go to [console.cloud.google.com](https://console.cloud.google.com/)
2. Click **"Select a project"** → **"New Project"**
3. Name it (e.g., "Verticals Uploader") and create it

### Step 2: Enable YouTube Data API v3

1. Go to **APIs & Services** → **Library**
2. Search for **"YouTube Data API v3"**
3. Click **Enable**

### Step 3: Create OAuth2 Credentials

1. Go to **APIs & Services** → **Credentials**
2. Click **"Create Credentials"** → **"OAuth client ID"**
3. If prompted, configure the **OAuth consent screen**:
   - User type: **External**
   - App name: "Verticals"
   - Add your email
   - Add scope: `youtube.upload` and `youtube.force-ssl`
4. For Application type, select **"Desktop app"**
5. Click **Create**
6. Download the JSON file

### Step 4: Save the Credentials

```bash
# Move the downloaded file to the secrets directory
mv ~/Downloads/client_secret_*.json ./secrets/client_secret.json
```

### Step 5: First-Time Authentication

The first time you run the upload stage, a browser window will open asking you to authorize the app. After authorizing, credentials are saved to `./secrets/youtube_credentials.json` for future use.

> **Note:** Uploads default to **private**. Change `upload.youtube.privacy` in `config.yaml` to `unlisted` or `public`.

---

## 📁 Project Structure

```
verticals/
├── config.yaml                 # Master configuration
├── pyproject.toml              # Python package config
├── LICENSE                     # MIT License
├── README.md                   # This file
├── .env.example                # Environment variable template
├── .env                        # Your API keys (git-ignored)
├── .gitignore                  # Git ignore rules
├── niches/                     # Niche intelligence profiles
│   ├── tech.yaml
│   ├── finance.yaml
│   ├── science.yaml
│   ├── fitness.yaml
│   ├── gaming.yaml
│   ├── lifestyle.yaml
│   └── crypto.yaml
├── src/verticals/
│   ├── __init__.py             # Package version
│   ├── cli.py                  # Click + Questionary CLI
│   ├── pipeline.py             # Pipeline orchestrator
│   ├── config_schema.py        # Pydantic models
│   ├── config_loader.py        # YAML + .env + env var loader
│   ├── stages/
│   │   ├── research.py         # DuckDuckGo + scraping
│   │   ├── scriptwriter.py     # LLM script generation
│   │   ├── visuals.py          # Image generation/fetching
│   │   ├── voice.py            # Text-to-speech
│   │   ├── captions.py         # Whisper → ASS + SRT
│   │   ├── assembly.py         # FFmpeg video assembly
│   │   └── upload.py           # YouTube upload
│   ├── providers/              # Provider adapters (extensible)
│   └── utils/
│       ├── helpers.py          # Shared utilities
│       └── logging_setup.py    # Rich logging config
├── assets/music/               # Background music files (.mp3/.wav)
├── secrets/                    # YouTube OAuth credentials (git-ignored)
└── output/                     # Generated videos (git-ignored)
```

---

## 🔍 Troubleshooting

### "OpenRouter API key not set"
```bash
# Option 1: Add to .env file
echo 'VERTICALS_OPENROUTER_API_KEY=sk-or-v1-your-key' >> .env

# Option 2: Export as environment variable
export VERTICALS_OPENROUTER_API_KEY="sk-or-v1-..."
```

### "ffmpeg not found"
Install FFmpeg (see [System Requirements](#-system-requirements)).

### "Whisper model download is slow"
The first run downloads the Whisper model (~140 MB for `base`). Use `tiny` for faster downloads:
```yaml
# config.yaml
captions:
  whisper_model: "tiny"
```

### "LLM returned invalid JSON"
The script parser has fallback logic, but some models are better at structured output. Try:
```bash
verticals generate "topic" --model google/gemini-2.5-flash
```

### "No images generated"
Check your visual provider API key is set:
```bash
verticals check
```

### "YouTube upload: client secrets not found"
Follow the [YouTube Upload Setup](#-youtube-upload-setup) section above.

### ".env file not loading"
Make sure `python-dotenv` is installed:
```bash
pip install python-dotenv
# Or reinstall verticals:
pip install -e .
```

### Edge TTS fails
Edge TTS requires internet. If you get connection errors, check your network or try:
```bash
pip install --upgrade edge-tts
```

### Interactive mode exits silently
If the interactive menu closes without running, try:
1. Make sure you're running in a proper terminal (not piped or redirected)
2. Check your API key is set: `verticals check`
3. Run with a custom config: `verticals -c config.yaml`

---

## 📄 License

[MIT](LICENSE) — made by [@rajuX75](https://github.com/rajuX75)
