"""
Stage 6: Assembly — FFmpeg combines animated b-roll, voiceover, captions, and music.
Features: Ken Burns zoom/pan effects, voice ducking, burned-in ASS captions, transitions.
"""

from __future__ import annotations

import logging
import random
import subprocess
from pathlib import Path

from ..config_schema import AppConfig, NicheProfile
from ..utils.helpers import get_audio_duration, ensure_dir

logger = logging.getLogger("verticals.assembly")


class AssemblyStage:
    """Assemble the final video from all generated assets."""

    def __init__(self, config: AppConfig, niche: NicheProfile):
        self.config = config
        self.niche = niche
        self.assembly_cfg = config.assembly
        self.project_cfg = config.project

    def run(
        self,
        image_paths: list[Path],
        voiceover_path: Path,
        ass_path: Path,
        output_dir: Path,
        music_path: Path | None = None,
    ) -> Path:
        """
        Assemble the final video.

        Pipeline:
        1. Calculate per-image duration based on voiceover length
        2. Generate Ken Burns animated clips from each image
        3. Concatenate clips with transitions
        4. Overlay voiceover audio
        5. Burn in ASS captions
        6. Mix background music with voice ducking
        """
        output_dir.mkdir(parents=True, exist_ok=True)
        temp_dir = ensure_dir(output_dir / "assembly_temp")

        # Get voiceover duration
        vo_duration = get_audio_duration(voiceover_path)
        logger.info("Voiceover duration: %.1fs", vo_duration)

        if not image_paths:
            raise RuntimeError("No images available for assembly")

        # Calculate per-image duration
        per_image = vo_duration / len(image_paths)
        logger.info(
            "Per-image duration: %.1fs (%d images)", per_image, len(image_paths)
        )

        # Step 1: Generate Ken Burns clips for each image
        clips = []
        for i, img_path in enumerate(image_paths):
            clip_path = temp_dir / f"clip_{i:02d}.mp4"
            self._generate_ken_burns_clip(img_path, clip_path, per_image, i)
            clips.append(clip_path)
            logger.info(
                "Ken Burns clip %d/%d generated", i + 1, len(image_paths)
            )

        # Step 2: Concatenate clips with transitions
        concat_path = temp_dir / "concat.mp4"
        self._concatenate_clips(clips, concat_path, per_image)
        logger.info("Clips concatenated")

        # Step 3: Build the final video
        output_path = output_dir / "final_video.mp4"
        self._build_final(
            video_path=concat_path,
            voiceover_path=voiceover_path,
            ass_path=ass_path,
            music_path=music_path,
            output_path=output_path,
            total_duration=vo_duration,
        )
        logger.info("Final video assembled: %s", output_path)

        return output_path

    def _generate_ken_burns_clip(
        self,
        image_path: Path,
        output_path: Path,
        duration: float,
        index: int,
    ) -> None:
        """Generate a single Ken Burns animated clip from a static image."""
        kb = self.assembly_cfg.ken_burns
        w = self.project_cfg.resolution.width
        h = self.project_cfg.resolution.height
        fps = self.project_cfg.fps

        if not kb.enabled:
            # Static image — no animation
            cmd = [
                "ffmpeg", "-y", "-loop", "1", "-i", str(image_path),
                "-c:v", self.assembly_cfg.ffmpeg.codec,
                "-t", str(duration),
                "-pix_fmt", self.assembly_cfg.ffmpeg.pix_fmt,
                "-r", str(fps),
                "-s", f"{w}x{h}",
                str(output_path),
            ]
            subprocess.run(cmd, check=True, capture_output=True)
            return

        # Select random effect
        effect = random.choice(kb.effect_types)
        zoom_min, zoom_max = kb.zoom_range
        total_frames = int(duration * fps)

        # Build zoompan filter based on effect type
        if effect == "zoom_in":
            zoom_expr = (
                f"min(zoom+{(zoom_max - zoom_min) / total_frames:.6f},{zoom_max})"
            )
            x_expr = "iw/2-(iw/zoom/2)"
            y_expr = "ih/2-(ih/zoom/2)"
        elif effect == "zoom_out":
            zoom_expr = (
                f"max({zoom_max}-on*{(zoom_max - zoom_min) / total_frames:.6f},"
                f"{zoom_min})"
            )
            x_expr = "iw/2-(iw/zoom/2)"
            y_expr = "ih/2-(ih/zoom/2)"
        elif effect == "pan_left":
            zoom_expr = str(zoom_max)
            x_expr = f"max(iw/zoom*{zoom_max}-on*{kb.pan_speed:.4f},0)"
            y_expr = "ih/2-(ih/zoom/2)"
        elif effect == "pan_right":
            zoom_expr = str(zoom_max)
            x_expr = f"min(on*{kb.pan_speed:.4f},iw/zoom*{zoom_max}-iw/zoom)"
            y_expr = "ih/2-(ih/zoom/2)"
        elif effect == "pan_up":
            zoom_expr = str(zoom_max)
            x_expr = "iw/2-(iw/zoom/2)"
            y_expr = f"max(ih/zoom*{zoom_max}-on*{kb.pan_speed:.4f},0)"
        else:
            # Default: slow zoom in
            zoom_expr = f"min(zoom+0.0005,{zoom_max})"
            x_expr = "iw/2-(iw/zoom/2)"
            y_expr = "ih/2-(ih/zoom/2)"

        filter_str = (
            f"zoompan=z='{zoom_expr}':x='{x_expr}':y='{y_expr}'"
            f":d={total_frames}:s={w}x{h}:fps={fps}"
        )

        cmd = [
            "ffmpeg", "-y",
            "-loop", "1",
            "-i", str(image_path),
            "-vf", filter_str,
            "-c:v", self.assembly_cfg.ffmpeg.codec,
            "-t", str(duration),
            "-pix_fmt", self.assembly_cfg.ffmpeg.pix_fmt,
            "-crf", str(self.assembly_cfg.ffmpeg.crf),
            "-preset", self.assembly_cfg.ffmpeg.preset.value,
            str(output_path),
        ]

        subprocess.run(cmd, check=True, capture_output=True)

    def _concatenate_clips(
        self, clips: list[Path], output_path: Path, per_clip_duration: float
    ) -> None:
        """Concatenate video clips using ffmpeg concat demuxer with transitions."""
        transition = self.assembly_cfg.transitions

        if transition.type == "cut" or len(clips) == 1:
            # Simple concatenation — no transitions
            concat_list = output_path.parent / "concat_list.txt"
            with open(concat_list, "w") as f:
                for clip in clips:
                    f.write(f"file '{clip}'\n")

            cmd = [
                "ffmpeg", "-y",
                "-f", "concat", "-safe", "0",
                "-i", str(concat_list),
                "-c", "copy",
                str(output_path),
            ]
            subprocess.run(cmd, check=True, capture_output=True)
        elif len(clips) == 2:
            # Two-clip xfade — FIX: correct offset calculation
            td = transition.duration
            offset = max(per_clip_duration - td, 0)
            cmd = [
                "ffmpeg", "-y",
                "-i", str(clips[0]), "-i", str(clips[1]),
                "-filter_complex",
                f"[0:v][1:v]xfade=transition=fade:duration={td}:offset={offset:.3f}",
                "-c:v", self.assembly_cfg.ffmpeg.codec,
                "-pix_fmt", self.assembly_cfg.ffmpeg.pix_fmt,
                str(output_path),
            ]
            subprocess.run(cmd, check=True, capture_output=True)
        else:
            # Multi-clip: use concat demuxer (xfade chaining is complex)
            concat_list = output_path.parent / "concat_list.txt"
            with open(concat_list, "w") as f:
                for clip in clips:
                    f.write(f"file '{clip}'\n")

            cmd = [
                "ffmpeg", "-y",
                "-f", "concat", "-safe", "0",
                "-i", str(concat_list),
                "-c:v", self.assembly_cfg.ffmpeg.codec,
                "-pix_fmt", self.assembly_cfg.ffmpeg.pix_fmt,
                "-crf", str(self.assembly_cfg.ffmpeg.crf),
                str(output_path),
            ]
            subprocess.run(cmd, check=True, capture_output=True)

    def _build_final(
        self,
        video_path: Path,
        voiceover_path: Path,
        ass_path: Path,
        music_path: Path | None,
        output_path: Path,
        total_duration: float,
    ) -> None:
        """Build the final video with voiceover, captions, and optional music."""
        mcfg = self.assembly_cfg.music
        fcfg = self.assembly_cfg.ffmpeg

        inputs = [
            "-i", str(video_path),     # 0: video
            "-i", str(voiceover_path),  # 1: voiceover
        ]

        filter_parts = []
        audio_mix = ""

        if music_path and music_path.exists() and mcfg.enabled:
            inputs.extend(["-i", str(music_path)])  # 2: music

            # Music: loop, trim to duration, set volume, fade in/out
            fade_out_start = max(total_duration - mcfg.fade_out, 0)
            filter_parts.append(
                f"[2:a]aloop=loop=-1:size=2e+09,atrim=0:{total_duration},"
                f"volume={mcfg.volume},"
                f"afade=t=in:st=0:d={mcfg.fade_in},"
                f"afade=t=out:st={fade_out_start}:d={mcfg.fade_out}"
                f"[music]"
            )
            filter_parts.append("[1:a]volume=1.0[voice]")
            filter_parts.append(
                "[voice][music]amix=inputs=2:duration=first:dropout_transition=2[aout]"
            )
            audio_mix = "[aout]"
        else:
            audio_mix = "1:a"

        # Escape the ASS path for ffmpeg filter
        ass_escaped = str(ass_path).replace("\\", "/").replace(":", "\\:")

        if filter_parts:
            # We have music mixing — add subtitle filter to video
            video_filter = f"[0:v]ass='{ass_escaped}'[vout]"
            filter_parts.insert(0, video_filter)

            filter_complex = ";".join(filter_parts)

            cmd = [
                "ffmpeg", "-y",
                *inputs,
                "-filter_complex", filter_complex,
                "-map", "[vout]",
                "-map", audio_mix,
                "-c:v", fcfg.codec,
                "-c:a", fcfg.audio_codec,
                "-b:a", fcfg.audio_bitrate,
                "-crf", str(fcfg.crf),
                "-preset", fcfg.preset.value,
                "-pix_fmt", fcfg.pix_fmt,
                "-shortest",
                str(output_path),
            ]
        else:
            # No music — simpler command
            cmd = [
                "ffmpeg", "-y",
                *inputs,
                "-vf", f"ass='{ass_escaped}'",
                "-map", "0:v",
                "-map", "1:a",
                "-c:v", fcfg.codec,
                "-c:a", fcfg.audio_codec,
                "-b:a", fcfg.audio_bitrate,
                "-crf", str(fcfg.crf),
                "-preset", fcfg.preset.value,
                "-pix_fmt", fcfg.pix_fmt,
                "-shortest",
                str(output_path),
            ]

        logger.debug("FFmpeg command: %s", " ".join(cmd))
        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode != 0:
            logger.error("FFmpeg stderr: %s", result.stderr)
            raise RuntimeError(
                f"FFmpeg assembly failed: {result.stderr[-500:]}"
            )

    def find_music(self) -> Path | None:
        """Find a music file from the configured music directory."""
        music_dir = Path(self.assembly_cfg.music.source_dir)
        if not music_dir.exists():
            logger.warning("Music directory not found: %s", music_dir)
            return None

        music_files = list(music_dir.glob("*.mp3")) + list(music_dir.glob("*.wav"))
        if not music_files:
            logger.warning("No music files found in %s", music_dir)
            return None

        selected = random.choice(music_files)
        logger.info("Selected music: %s", selected.name)
        return selected
