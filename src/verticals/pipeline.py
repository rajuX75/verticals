"""
Pipeline Orchestrator — Runs all stages in sequence with progress tracking.
This is the core engine that connects research → script → visuals → voice → captions → assembly → upload.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.progress import (
    Progress,
    SpinnerColumn,
    TextColumn,
    BarColumn,
    TimeElapsedColumn,
)
from rich.table import Table

from .config_schema import AppConfig, NicheProfile
from .stages.research import ResearchStage, ResearchResult
from .stages.scriptwriter import ScriptStage, ScriptOutput
from .stages.visuals import VisualsStage
from .stages.voice import VoiceStage
from .stages.captions import CaptionsStage, CaptionData
from .stages.assembly import AssemblyStage
from .stages.upload import UploadStage, UploadResult
from .utils.helpers import ensure_dir, slugify, timestamp_id, save_json

logger = logging.getLogger("verticals.pipeline")
console = Console()


@dataclass
class PipelineResult:
    """Complete result from a pipeline run."""

    topic: str
    niche: str
    project_dir: Path = Path(".")
    research: ResearchResult | None = None
    script: ScriptOutput | None = None
    image_paths: list[Path] = field(default_factory=list)
    thumbnail_path: Path | None = None
    voiceover_path: Path | None = None
    ass_path: Path | None = None
    srt_path: Path | None = None
    caption_data: CaptionData | None = None
    video_path: Path | None = None
    upload_results: list[UploadResult] = field(default_factory=list)
    timings: dict[str, float] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)


STAGE_NAMES = [
    ("research", "🔍 Research"),
    ("script", "✍️  Script"),
    ("visuals", "🎨 Visuals"),
    ("voice", "🎙️  Voice"),
    ("captions", "💬 Captions"),
    ("assembly", "🎬 Assembly"),
    ("upload", "📤 Upload"),
]


class Pipeline:
    """Orchestrate the full video generation pipeline."""

    def __init__(
        self,
        config: AppConfig,
        niche: NicheProfile,
        stages_to_run: list[str] | None = None,
        skip_upload: bool = False,
    ):
        self.config = config
        self.niche = niche
        self.skip_upload = skip_upload

        # Determine which stages to run
        all_stages = [s[0] for s in STAGE_NAMES]
        if stages_to_run:
            self.stages_to_run = [s for s in all_stages if s in stages_to_run]
        else:
            self.stages_to_run = all_stages

        if skip_upload and "upload" in self.stages_to_run:
            self.stages_to_run.remove("upload")

    def run(self, topic: str) -> PipelineResult:
        """Execute the full pipeline for a given topic."""
        # Create project directory
        project_id = f"{slugify(topic)}_{timestamp_id()}"
        project_dir = ensure_dir(Path(self.config.project.output_dir) / project_id)

        result = PipelineResult(
            topic=topic,
            niche=self.niche.name,
            project_dir=project_dir,
        )

        console.print(
            Panel(
                f"[bold cyan]Topic:[/] {topic}\n"
                f"[bold cyan]Niche:[/] {self.niche.display_name}\n"
                f"[bold cyan]Output:[/] {project_dir}\n"
                f"[bold cyan]Stages:[/] {' → '.join(self.stages_to_run)}",
                title="[bold green]🚀 Verticals Pipeline[/]",
                border_style="green",
            )
        )

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TimeElapsedColumn(),
            console=console,
        ) as progress:
            overall = progress.add_task(
                "[bold]Pipeline Progress",
                total=len(self.stages_to_run),
            )

            # ── Stage 1: Research ──
            if "research" in self.stages_to_run:
                task = progress.add_task("🔍 Researching...", total=None)
                t0 = time.time()
                try:
                    research_stage = ResearchStage(self.config, self.niche)
                    result.research = research_stage.run(topic)
                    result.timings["research"] = time.time() - t0
                    progress.update(task, completed=True, description="🔍 Research ✓")
                except Exception as e:
                    result.errors.append(f"Research: {e}")
                    logger.error("Research failed: %s", e)
                    progress.update(task, description="🔍 Research ✗")
                progress.update(overall, advance=1)

            # ── Stage 2: Script ──
            if "script" in self.stages_to_run and result.research:
                task = progress.add_task("✍️  Writing script...", total=None)
                t0 = time.time()
                try:
                    script_stage = ScriptStage(self.config, self.niche)
                    result.script = script_stage.run(topic, result.research)
                    result.timings["script"] = time.time() - t0

                    # Save script output
                    save_json(result.script.to_dict(), project_dir / "script.json")
                    (project_dir / "voiceover.txt").write_text(
                        result.script.voiceover_script, encoding="utf-8"
                    )
                    progress.update(task, completed=True, description="✍️  Script ✓")
                except Exception as e:
                    result.errors.append(f"Script: {e}")
                    logger.error("Script failed: %s", e)
                    progress.update(task, description="✍️  Script ✗")
                progress.update(overall, advance=1)

            # ── Stage 3: Visuals ──
            if "visuals" in self.stages_to_run and result.script:
                task = progress.add_task("🎨 Generating visuals...", total=None)
                t0 = time.time()
                try:
                    visuals_stage = VisualsStage(self.config, self.niche)
                    images_dir = ensure_dir(project_dir / "images")
                    result.image_paths = visuals_stage.run(
                        result.script.broll_prompts, images_dir
                    )

                    # Generate thumbnail
                    if result.script.thumbnail_prompt:
                        result.thumbnail_path = visuals_stage.generate_thumbnail(
                            result.script.thumbnail_prompt, images_dir
                        )

                    result.timings["visuals"] = time.time() - t0
                    progress.update(task, completed=True, description="🎨 Visuals ✓")
                except Exception as e:
                    result.errors.append(f"Visuals: {e}")
                    logger.error("Visuals failed: %s", e)
                    progress.update(task, description="🎨 Visuals ✗")
                progress.update(overall, advance=1)

            # ── Stage 4: Voice ──
            if "voice" in self.stages_to_run and result.script:
                task = progress.add_task("🎙️  Synthesizing voice...", total=None)
                t0 = time.time()
                try:
                    voice_stage = VoiceStage(self.config, self.niche)
                    audio_dir = ensure_dir(project_dir / "audio")
                    result.voiceover_path = voice_stage.run(
                        result.script.voiceover_script, audio_dir
                    )
                    result.timings["voice"] = time.time() - t0
                    progress.update(task, completed=True, description="🎙️  Voice ✓")
                except Exception as e:
                    result.errors.append(f"Voice: {e}")
                    logger.error("Voice failed: %s", e)
                    progress.update(task, description="🎙️  Voice ✗")
                progress.update(overall, advance=1)

            # ── Stage 5: Captions ──
            if "captions" in self.stages_to_run and result.voiceover_path:
                task = progress.add_task("💬 Generating captions...", total=None)
                t0 = time.time()
                try:
                    captions_stage = CaptionsStage(self.config, self.niche)
                    captions_dir = ensure_dir(project_dir / "captions")
                    result.ass_path, result.srt_path, result.caption_data = (
                        captions_stage.run(result.voiceover_path, captions_dir)
                    )
                    result.timings["captions"] = time.time() - t0
                    progress.update(task, completed=True, description="💬 Captions ✓")
                except Exception as e:
                    result.errors.append(f"Captions: {e}")
                    logger.error("Captions failed: %s", e)
                    progress.update(task, description="💬 Captions ✗")
                progress.update(overall, advance=1)

            # ── Stage 6: Assembly ──
            if (
                "assembly" in self.stages_to_run
                and result.image_paths
                and result.voiceover_path
                and result.ass_path
            ):
                task = progress.add_task("🎬 Assembling video...", total=None)
                t0 = time.time()
                try:
                    assembly_stage = AssemblyStage(self.config, self.niche)
                    music_path = assembly_stage.find_music()
                    result.video_path = assembly_stage.run(
                        image_paths=result.image_paths,
                        voiceover_path=result.voiceover_path,
                        ass_path=result.ass_path,
                        output_dir=project_dir,
                        music_path=music_path,
                    )
                    result.timings["assembly"] = time.time() - t0
                    progress.update(task, completed=True, description="🎬 Assembly ✓")
                except Exception as e:
                    result.errors.append(f"Assembly: {e}")
                    logger.error("Assembly failed: %s", e)
                    progress.update(task, description="🎬 Assembly ✗")
                progress.update(overall, advance=1)

            # ── Stage 7: Upload ──
            if "upload" in self.stages_to_run and result.video_path:
                task = progress.add_task("📤 Uploading...", total=None)
                t0 = time.time()
                try:
                    upload_stage = UploadStage(self.config, self.niche)
                    metadata = (
                        result.script.platform_metadata if result.script else {}
                    )
                    result.upload_results = upload_stage.run(
                        video_path=result.video_path,
                        metadata=metadata,
                        srt_path=result.srt_path,
                        thumbnail_path=result.thumbnail_path,
                    )
                    result.timings["upload"] = time.time() - t0
                    progress.update(task, completed=True, description="📤 Upload ✓")
                except Exception as e:
                    result.errors.append(f"Upload: {e}")
                    logger.error("Upload failed: %s", e)
                    progress.update(task, description="📤 Upload ✗")
                progress.update(overall, advance=1)

        # Print summary
        self._print_summary(result)

        # Save pipeline result metadata
        self._save_metadata(result)

        return result

    def _print_summary(self, result: PipelineResult) -> None:
        """Print a rich summary of the pipeline run."""
        table = Table(
            title="Pipeline Summary",
            show_header=True,
            header_style="bold magenta",
        )
        table.add_column("Stage", style="cyan")
        table.add_column("Status", justify="center")
        table.add_column("Time", justify="right")
        table.add_column("Details")

        stage_details: dict[str, str] = {
            "research": (
                f"{len(result.research.search_results)} results"
                if result.research
                else "—"
            ),
            "script": (
                f"{result.script.word_count} words, "
                f"~{result.script.estimated_duration_sec:.0f}s"
                if result.script
                else "—"
            ),
            "visuals": (
                f"{len(result.image_paths)} images"
                if result.image_paths
                else "—"
            ),
            "voice": (
                str(result.voiceover_path.name)
                if result.voiceover_path
                else "—"
            ),
            "captions": "ASS + SRT" if result.ass_path else "—",
            "assembly": (
                str(result.video_path.name) if result.video_path else "—"
            ),
            "upload": (
                ", ".join(r.url for r in result.upload_results)
                if result.upload_results
                else "—"
            ),
        }

        error_stages = {e.split(":")[0].strip().lower() for e in result.errors}

        for stage_id, stage_label in STAGE_NAMES:
            if stage_id not in self.stages_to_run:
                continue

            timing = result.timings.get(stage_id, 0)
            time_str = f"{timing:.1f}s" if timing else "—"

            if stage_id.lower() in error_stages:
                status = "❌"
            elif timing > 0:
                status = "✅"
            else:
                status = "⏭️"

            details = stage_details.get(stage_id, "—")

            table.add_row(stage_label, status, time_str, details)

        # Total time
        total_time = sum(result.timings.values())
        table.add_row("", "", f"[bold]{total_time:.1f}s[/]", "", style="bold")

        console.print("\n")
        console.print(table)

        if result.errors:
            console.print(f"\n[bold red]Errors ({len(result.errors)}):[/]")
            for err in result.errors:
                console.print(f"  [red]• {err}[/]")

        if result.video_path:
            console.print(
                f"\n[bold green]✅ Video ready:[/] {result.video_path}"
            )

        console.print(f"[dim]Project directory: {result.project_dir}[/]\n")

    def _save_metadata(self, result: PipelineResult) -> None:
        """Save pipeline metadata to JSON."""
        metadata = {
            "topic": result.topic,
            "niche": result.niche,
            "project_dir": str(result.project_dir),
            "timings": result.timings,
            "errors": result.errors,
            "video_path": str(result.video_path) if result.video_path else None,
            "upload_results": [
                {"platform": r.platform, "url": r.url, "video_id": r.video_id}
                for r in result.upload_results
            ],
        }

        if result.script:
            metadata["script"] = result.script.to_dict()

        save_json(metadata, result.project_dir / "pipeline_metadata.json")
