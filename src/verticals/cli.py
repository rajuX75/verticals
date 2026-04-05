"""
Verticals CLI — Interactive command-line interface with rich TUI.
Features: multi-select menus, configurable stages, model selection.
"""

from __future__ import annotations

import sys
import time

import click
import questionary
from questionary import Style
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import box

from . import __version__
from .config_loader import load_config, load_niche_profile, list_available_niches
from .config_schema import AppConfig, NicheProfile
from .pipeline import Pipeline, STAGE_NAMES
from .utils.logging_setup import setup_logging
from .utils.helpers import check_ffmpeg

console = Console()

# ── Custom questionary style ────────────────────────────────────────────────
CUSTOM_STYLE = Style([
    ("qmark", "fg:cyan bold"),
    ("question", "fg:white bold"),
    ("answer", "fg:green bold"),
    ("pointer", "fg:cyan bold"),
    ("highlighted", "fg:cyan bold"),
    ("selected", "fg:green"),
    ("separator", "fg:magenta"),
    ("instruction", "fg:yellow"),
    ("text", "fg:white"),
])


def _print_banner() -> None:
    """Print the application banner."""
    banner = f"""
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║   ██╗   ██╗███████╗██████╗ ████████╗██╗ ██████╗ █████╗ ██╗  ║
║   ██║   ██║██╔════╝██╔══██╗╚══██╔══╝██║██╔════╝██╔══██╗██║  ║
║   ██║   ██║█████╗  ██████╔╝   ██║   ██║██║     ███████║██║  ║
║   ╚██╗ ██╔╝██╔══╝  ██╔══██╗   ██║   ██║██║     ██╔══██║██║  ║
║    ╚████╔╝ ███████╗██║  ██║   ██║   ██║╚██████╗██║  ██║███████╗ ║
║     ╚═══╝  ╚══════╝╚═╝  ╚═╝   ╚═╝   ╚═╝ ╚═════╝╚═╝  ╚═╝╚══════╝ ║
║                                                              ║
║           AI Video Pipeline with Niche Intelligence          ║
║                        v{__version__}                              ║
╚══════════════════════════════════════════════════════════════╝
"""
    console.print(banner, style="bold cyan")


def _print_config_summary(config: AppConfig, niche: NicheProfile) -> None:
    """Print a summary of current configuration."""
    table = Table(
        title="Active Configuration",
        box=box.ROUNDED,
        show_header=False,
        title_style="bold yellow",
    )
    table.add_column("Setting", style="cyan", width=22)
    table.add_column("Value", style="white")

    table.add_row("LLM Model", config.llm.model)
    table.add_row("Visual Provider", config.visuals.provider.value)
    table.add_row("Voice Provider", config.voice.provider.value)
    table.add_row("Whisper Model", config.captions.whisper_model.value)
    table.add_row("Niche", f"{niche.display_name} ({niche.name})")
    table.add_row("Video Format", config.project.video_format.value)
    table.add_row(
        "Resolution",
        f"{config.project.resolution.width}x{config.project.resolution.height}",
    )
    table.add_row("Output Dir", config.project.output_dir)

    console.print(table)
    console.print()


# ── Interactive Mode ─────────────────────────────────────────────────────────


def _ask_select(message: str, choices: list, **kwargs) -> str:
    """Wrapper around questionary.select that retries on None/empty result."""
    max_retries = 3
    for attempt in range(max_retries):
        result = questionary.select(
            message,
            choices=choices,
            style=CUSTOM_STYLE,
            **kwargs,
        ).ask()

        if result is not None:
            return result

        if attempt < max_retries - 1:
            console.print(
                "[yellow]⚠ No selection detected. Please try again.[/]"
            )
            time.sleep(0.1)  # Small delay to flush keyboard buffer
        else:
            console.print("[yellow]Cancelled — no selection made.[/]")
            sys.exit(0)

    # Should not reach here, but just in case
    sys.exit(0)


def _ask_text(message: str, **kwargs) -> str:
    """Wrapper around questionary.text that retries on empty/None result."""
    max_retries = 3
    for attempt in range(max_retries):
        result = questionary.text(
            message,
            style=CUSTOM_STYLE,
            validate=lambda text: True if len(text.strip()) > 0 else "Please enter a value.",
            **kwargs,
        ).ask()

        if result is not None and result.strip():
            return result.strip()

        if attempt < max_retries - 1:
            console.print(
                "[yellow]⚠ Empty input detected. Please enter a value.[/]"
            )
            time.sleep(0.1)  # Small delay to flush keyboard buffer
        else:
            console.print("[yellow]Cancelled — no input provided.[/]")
            sys.exit(0)

    # Should not reach here, but just in case
    sys.exit(0)


def interactive_mode(config_path: str) -> None:
    """Launch the full interactive CLI experience."""
    _print_banner()

    # Load config (this now auto-loads .env via python-dotenv)
    config = load_config(config_path)
    setup_logging(config.project.log_level.value, config.project.log_file)

    # Preflight checks
    if not check_ffmpeg():
        console.print("[bold red]✗ ffmpeg not found![/] Please install ffmpeg first.")
        console.print("  brew install ffmpeg  (macOS)")
        console.print("  sudo apt install ffmpeg  (Linux)")
        sys.exit(1)

    # Check for API key
    if not config.llm.api_key or config.llm.api_key.strip() in ("", "sk-or-v1-"):
        console.print(
            "[bold red]✗ OpenRouter API key not set![/]\n"
            "  Set via environment variable:\n"
            "    export VERTICALS_OPENROUTER_API_KEY='sk-or-v1-...'\n"
            "  Or add it to your .env file\n"
            "  Or add it to config.yaml under llm.api_key\n"
            "  Get a key at: https://openrouter.ai/keys"
        )
        sys.exit(1)

    try:
        # Step 1: Select niche
        available_niches = list_available_niches(config.niches.directory)
        if not available_niches:
            console.print("[red]No niche profiles found![/] Add YAML files to ./niches/")
            sys.exit(1)

        niche_name = _ask_select(
            "Select niche profile:",
            choices=available_niches,
            default=(
                config.project.default_niche
                if config.project.default_niche in available_niches
                else available_niches[0]
            ),
        )

        try:
            niche = load_niche_profile(niche_name, config.niches.directory)
        except FileNotFoundError as e:
            console.print(f"[bold red]✗ Niche profile error:[/] {e}")
            sys.exit(1)
        except Exception as e:
            console.print(f"[bold red]✗ Failed to load niche '{niche_name}':[/] {e}")
            sys.exit(1)

        console.print(f"[green]✓[/] Niche: [bold]{niche.display_name}[/]\n")

        # Step 2: Enter topic
        topic = _ask_text(
            "Enter your video topic:",
            instruction="(Be specific — e.g., 'OpenAI GPT-5 release and its impact on coding')",
        )

        console.print(f"[green]✓[/] Topic: [bold]{topic}[/]\n")

        # Step 3: Select LLM model
        model_choices = [
            questionary.Choice(
                title=f"{m.name} — {m.description}",
                value=m.id,
            )
            for m in config.llm.model_choices
        ]

        if model_choices:
            selected_model = _ask_select(
                "Select AI model for script generation:",
                choices=model_choices,
            )

            if selected_model:
                config.llm.model = selected_model

        # Step 4: Select visual provider
        visual_provider = _ask_select(
            "Select image generation provider:",
            choices=[
                questionary.Choice("Gemini Imagen (Google, free tier)", value="gemini"),
                questionary.Choice("Replicate (Flux/SDXL, paid)", value="replicate"),
                questionary.Choice("Pexels (free stock photos)", value="pexels"),
                questionary.Choice("Pixabay (free stock photos)", value="pixabay"),
            ],
            default=config.visuals.provider.value,
        )

        if visual_provider:
            from .config_schema import VisualProvider

            config.visuals.provider = VisualProvider(visual_provider)

        # Step 5: Select voice provider
        voice_provider = _ask_select(
            "Select text-to-speech provider:",
            choices=[
                questionary.Choice(
                    "Edge TTS (free, 300+ voices, recommended)", value="edge_tts"
                ),
                questionary.Choice("ElevenLabs (premium, most natural)", value="elevenlabs"),
                questionary.Choice("Kokoro (local, open source)", value="kokoro"),
                questionary.Choice("macOS say (fallback, macOS only)", value="macos_say"),
            ],
            default=config.voice.provider.value,
        )

        if voice_provider:
            from .config_schema import VoiceProvider

            config.voice.provider = VoiceProvider(voice_provider)

        # Step 6: Select stages to run
        stage_choices = [
            questionary.Choice(
                title=label,
                value=stage_id,
                checked=True,
            )
            for stage_id, label in STAGE_NAMES
        ]

        selected_stages = questionary.checkbox(
            "Select pipeline stages to run:",
            choices=stage_choices,
            style=CUSTOM_STYLE,
            instruction="(Space to toggle, Enter to confirm)",
        ).ask()

        if not selected_stages:
            console.print("[yellow]No stages selected. Exiting.[/]")
            sys.exit(0)

        # Step 7: Additional options
        skip_upload = "upload" not in selected_stages
        if not skip_upload:
            skip_upload = not questionary.confirm(
                "Upload to YouTube when done?",
                default=False,
                style=CUSTOM_STYLE,
            ).ask()

        # Print config summary
        _print_config_summary(config, niche)

        # Confirm
        proceed = questionary.confirm(
            "Ready to generate video. Proceed?",
            default=True,
            style=CUSTOM_STYLE,
        ).ask()

        if not proceed:
            console.print("[yellow]Cancelled.[/]")
            sys.exit(0)

        # Run pipeline
        pipeline = Pipeline(
            config=config,
            niche=niche,
            stages_to_run=selected_stages,
            skip_upload=skip_upload,
        )

        result = pipeline.run(topic)

        # ── Build panel content safely ──
        if result.video_path:
            content = (
                f"[bold green]Video generated successfully![/]\n\n"
                f"📁 Project: {result.project_dir}\n"
                f"🎬 Video: {result.video_path}"
            )
            if result.script:
                content += f"\n📊 Script: {result.script.word_count} words"

            console.print(
                Panel(
                    content,
                    title="[bold]🎉 Complete[/]",
                    border_style="green",
                )
            )

    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted. Exiting.[/]")
        sys.exit(0)
    except Exception as e:
        console.print(f"\n[bold red]✗ Error:[/] {e}")
        console.print("[dim]Run with --config config.yaml or check verticals.log for details.[/]")
        sys.exit(1)


# ── Click CLI Commands ───────────────────────────────────────────────────────


@click.group(invoke_without_command=True)
@click.option("--config", "-c", default="config.yaml", help="Path to config.yaml")
@click.version_option(__version__, prog_name="verticals")
@click.pass_context
def main(ctx: click.Context, config: str) -> None:
    """Verticals — AI-powered short-form video pipeline with niche intelligence."""
    ctx.ensure_object(dict)
    ctx.obj["config_path"] = config

    if ctx.invoked_subcommand is None:
        interactive_mode(config)


@main.command()
@click.argument("topic")
@click.option("--niche", "-n", default=None, help="Niche profile name")
@click.option("--model", "-m", default=None, help="OpenRouter model ID")
@click.option(
    "--visual-provider",
    "-v",
    type=click.Choice(["gemini", "replicate", "pexels", "pixabay"]),
)
@click.option(
    "--voice-provider",
    type=click.Choice(["edge_tts", "elevenlabs", "kokoro", "macos_say"]),
)
@click.option(
    "--stages", "-s", default=None, help="Comma-separated list of stages to run"
)
@click.option("--skip-upload", is_flag=True, help="Skip the upload stage")
@click.pass_context
def generate(
    ctx: click.Context,
    topic: str,
    niche: str | None,
    model: str | None,
    visual_provider: str | None,
    voice_provider: str | None,
    stages: str | None,
    skip_upload: bool,
) -> None:
    """Generate a video for the given topic (non-interactive mode)."""
    config_path = ctx.obj["config_path"]
    config = load_config(config_path)
    setup_logging(config.project.log_level.value, config.project.log_file)

    _print_banner()

    # Validate API key
    if not config.llm.api_key or config.llm.api_key.strip() in ("", "sk-or-v1-"):
        console.print(
            "[bold red]✗ OpenRouter API key not set![/] "
            "Set VERTICALS_OPENROUTER_API_KEY or add to config.yaml"
        )
        sys.exit(1)

    # Apply overrides
    niche_name = niche or config.project.default_niche
    niche_profile = load_niche_profile(niche_name, config.niches.directory)

    if model:
        config.llm.model = model

    if visual_provider:
        from .config_schema import VisualProvider

        config.visuals.provider = VisualProvider(visual_provider)

    if voice_provider:
        from .config_schema import VoiceProvider

        config.voice.provider = VoiceProvider(voice_provider)

    stages_list = stages.split(",") if stages else None

    _print_config_summary(config, niche_profile)

    pipeline = Pipeline(
        config=config,
        niche=niche_profile,
        stages_to_run=stages_list,
        skip_upload=skip_upload,
    )

    pipeline.run(topic)


@main.command()
@click.pass_context
def niches(ctx: click.Context) -> None:
    """List all available niche profiles."""
    config = load_config(ctx.obj["config_path"])
    available = list_available_niches(config.niches.directory)

    table = Table(title="Available Niche Profiles", box=box.ROUNDED)
    table.add_column("Name", style="cyan bold")
    table.add_column("Display Name", style="white")
    table.add_column("Tone", style="dim")

    for name in available:
        try:
            profile = load_niche_profile(name, config.niches.directory)
            table.add_row(name, profile.display_name, profile.script.tone[:50])
        except Exception:
            table.add_row(name, "⚠️ Error loading", "")

    console.print(table)


@main.command()
@click.pass_context
def models(ctx: click.Context) -> None:
    """List available LLM models."""
    config = load_config(ctx.obj["config_path"])

    table = Table(title="Available LLM Models", box=box.ROUNDED)
    table.add_column("ID", style="cyan")
    table.add_column("Name", style="bold")
    table.add_column("Description", style="dim")
    table.add_column("Active", justify="center")

    for m in config.llm.model_choices:
        active = "✓" if m.id == config.llm.model else ""
        table.add_row(m.id, m.name, m.description, f"[green]{active}[/]")

    console.print(table)


@main.command()
@click.pass_context
def check(ctx: click.Context) -> None:
    """Check system dependencies and configuration."""
    config = load_config(ctx.obj["config_path"])

    console.print("[bold]System Check[/]\n")

    # FFmpeg
    ffmpeg_ok = check_ffmpeg()
    console.print(f"  {'✅' if ffmpeg_ok else '❌'} ffmpeg")

    # FFprobe
    from .utils.helpers import check_ffprobe

    ffprobe_ok = check_ffprobe()
    console.print(f"  {'✅' if ffprobe_ok else '❌'} ffprobe")

    # Python packages
    packages = {
        "openai": "OpenAI SDK (OpenRouter)",
        "duckduckgo_search": "DuckDuckGo Search",
        "edge_tts": "Edge TTS",
        "whisper": "OpenAI Whisper",
        "PIL": "Pillow (image processing)",
        "rich": "Rich (CLI UI)",
        "questionary": "Questionary (menus)",
        "pydantic": "Pydantic (config validation)",
        "httpx": "HTTPX (async HTTP)",
        "bs4": "BeautifulSoup4 (web scraping)",
        "dotenv": "python-dotenv (.env support)",
    }

    for pkg, desc in packages.items():
        try:
            __import__(pkg)
            console.print(f"  ✅ {desc}")
        except ImportError:
            console.print(f"  ❌ {desc}")

    # API keys
    console.print("\n[bold]API Keys[/]\n")

    def _is_valid_key(key: str, prefix: str = "") -> bool:
        """Check if an API key is actually set (not just a placeholder prefix)."""
        if not key:
            return False
        key = key.strip()
        if not key:
            return False
        if prefix and key == prefix:
            return False
        return True

    keys = {
        "OpenRouter": (_is_valid_key(config.llm.api_key, "sk-or-v1-"), True),
        "Gemini": (_is_valid_key(config.visuals.gemini.api_key, "AIza"), False),
        "Replicate": (_is_valid_key(config.visuals.replicate.api_token), False),
        "Pexels": (_is_valid_key(config.visuals.pexels.api_key), False),
        "Pixabay": (_is_valid_key(config.visuals.pixabay.api_key), False),
        "ElevenLabs": (_is_valid_key(config.voice.elevenlabs.api_key), False),
    }

    for name, (configured, required) in keys.items():
        if required:
            status = "✅ configured" if configured else "❌ REQUIRED — not set"
        else:
            status = "✅ configured" if configured else "⬜ not set (optional)"
        console.print(f"  {status} — {name}")


if __name__ == "__main__":
    main()
