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
- [CLI Commands](#-cli-commands)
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

# 4. Set your OpenRouter API key
export VERTICALS_OPENROUTER_API_KEY="sk-or-v1-..."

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
export VERTICALS_OPENROUTER_API_KEY="sk-or-v1-your-key-here"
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
export VERTICALS_GEMINI_API_KEY="AIza..."
```
</details>

<details>
<summary><b>Replicate (Flux/SDXL, paid)</b></summary>

1. Go to [replicate.com](https://replicate.com/) and sign up
2. Navigate to [replicate.com/account/api-tokens](https://replicate.com/account/api-tokens)
3. Create a new token

```bash
export VERTICALS_REPLICATE_API_TOKEN="r8_..."
```
</details>

<details>
<summary><b>Pexels (free stock photos)</b></summary>

1. Go to [pexels.com/api/](https://www.pexels.com/api/)
2. Click **"Get Started"** and create an account
3. Your API key is shown on the dashboard

```bash
export VERTICALS_PEXELS_API_KEY="your-pexels-key"
```
</details>

<details>
<summary><b>Pixabay (free stock photos)</b></summary>

1. Go to [pixabay.com/api/docs/](https://pixabay.com/api/docs/)
2. Create an account
3. Your API key is shown at the top of the docs page

```bash
export VERTICALS_PIXABAY_API_KEY="your-pixabay-key"
```
</details>

#### 🟡 Optional: ElevenLabs (Premium TTS)

> Only needed if you select `elevenlabs` as voice provider. **Edge TTS is free and works great as default.**

1. Go to [elevenlabs.io](https://elevenlabs.io/) and create an account
2. Navigate to [elevenlabs.io/app/settings/api-keys](https://elevenlabs.io/app/settings/api-keys)
3. Copy your API key

```bash
export VERTICALS_ELEVENLABS_API_KEY="your-elevenlabs-key"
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

Everything is controlled from `config.yaml`. Environment variables override values in the YAML file.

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

## 🖥️ CLI Commands

```bash
# Interactive mode (full TUI with menus)
verticals

# Direct generation
verticals generate "topic" --niche tech --model google/gemini-2.5-flash

# Direct generation with all options
verticals generate "topic" \
  --niche tech \
  --model anthropic/claude-sonnet-4 \
  --visual-provider gemini \
  --voice-provider edge_tts \
  --stages research,script,visuals,voice,captions,assembly \
  --skip-upload

# List available niches
verticals niches

# List available models
verticals models

# System dependency check
verticals check

# Show version
verticals --version

# Use custom config file
verticals -c /path/to/config.yaml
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
│   ├── config_loader.py        # YAML + env var loader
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
export VERTICALS_OPENROUTER_API_KEY="sk-or-v1-..."
# Or add it to your .env file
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

### Edge TTS fails
Edge TTS requires internet. If you get connection errors, check your network or try:
```bash
pip install --upgrade edge-tts
```

---

## 📄 License

[MIT](LICENSE) — made by [@rajuX75](https://github.com/rajuX75)
