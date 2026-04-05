"""
Stage 5: Captions — Whisper word-level timestamps → ASS + SRT subtitle files.
ASS: burned-in with word-by-word highlight (karaoke-style).
SRT: uploaded to YouTube for closed captions.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path

from ..config_schema import AppConfig, NicheProfile
from ..utils.helpers import hex_to_ass_color

logger = logging.getLogger("verticals.captions")


@dataclass
class WordTimestamp:
    """A single word with its timing information."""

    word: str
    start: float  # seconds
    end: float  # seconds


@dataclass
class CaptionData:
    """Complete caption data with word-level timestamps."""

    words: list[WordTimestamp] = field(default_factory=list)
    full_text: str = ""
    language: str = "en"
    duration: float = 0.0


class CaptionsStage:
    """Generate ASS and SRT subtitle files from voiceover audio."""

    def __init__(self, config: AppConfig, niche: NicheProfile):
        self.config = config
        self.niche = niche
        self.captions_cfg = config.captions

    def run(
        self, audio_path: Path, output_dir: Path
    ) -> tuple[Path, Path, CaptionData]:
        """
        Transcribe audio → generate ASS and SRT files.
        Returns: (ass_path, srt_path, caption_data)
        """
        output_dir.mkdir(parents=True, exist_ok=True)

        # Step 1: Whisper transcription with word-level timestamps
        logger.info(
            "Transcribing with Whisper (model: %s)",
            self.captions_cfg.whisper_model.value,
        )
        caption_data = self._transcribe(audio_path)
        logger.info(
            "Transcribed %d words, duration: %.1fs",
            len(caption_data.words),
            caption_data.duration,
        )

        # Step 2: Generate ASS subtitles (burned-in with highlights)
        ass_path = output_dir / "captions.ass"
        self._generate_ass(caption_data, ass_path)
        logger.info("ASS captions saved: %s", ass_path)

        # Step 3: Generate SRT subtitles (for YouTube upload)
        srt_path = output_dir / "captions.srt"
        self._generate_srt(caption_data, srt_path)
        logger.info("SRT captions saved: %s", srt_path)

        return ass_path, srt_path, caption_data

    def _transcribe(self, audio_path: Path) -> CaptionData:
        """Run Whisper transcription with word-level timestamps."""
        import whisper

        device = self.captions_cfg.device
        if device == "auto":
            import torch

            device = "cuda" if torch.cuda.is_available() else "cpu"

        model = whisper.load_model(
            self.captions_cfg.whisper_model.value,
            device=device,
        )

        result = model.transcribe(
            str(audio_path),
            language=self.captions_cfg.language,
            word_timestamps=True,
            verbose=False,
        )

        words = []
        for segment in result.get("segments", []):
            for w in segment.get("words", []):
                words.append(
                    WordTimestamp(
                        word=w["word"].strip(),
                        start=w["start"],
                        end=w["end"],
                    )
                )

        return CaptionData(
            words=words,
            full_text=result.get("text", ""),
            language=result.get("language", "en"),
            duration=words[-1].end if words else 0.0,
        )

    def _generate_ass(self, data: CaptionData, output_path: Path) -> None:
        """
        Generate ASS subtitle file with word-by-word karaoke highlight.
        Shows N words at a time, highlighting the current word.
        """
        cfg = self.captions_cfg.ass

        # Use niche highlight color if available
        niche_color = self.niche.captions.highlight_color
        if niche_color.startswith("#"):
            highlight_color = hex_to_ass_color(niche_color)
        else:
            highlight_color = cfg.highlight_color

        # ASS header
        header = f"""[Script Info]
Title: Verticals Captions
ScriptType: v4.00+
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709
PlayResX: {self.config.project.resolution.width}
PlayResY: {self.config.project.resolution.height}

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{cfg.font_name},{cfg.font_size},{cfg.primary_color},{highlight_color},{cfg.outline_color},{cfg.back_color},-1,0,0,0,100,100,0,0,1,{cfg.outline_width},{cfg.shadow_depth},{cfg.alignment},40,40,{cfg.margin_v},1
Style: Highlight,{cfg.font_name},{cfg.font_size},{highlight_color},{cfg.primary_color},{cfg.outline_color},{cfg.back_color},-1,0,0,0,100,100,0,0,1,{cfg.outline_width},{cfg.shadow_depth},{cfg.alignment},40,40,{cfg.margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

        lines = [header]
        max_words = cfg.max_words_per_line
        words = data.words

        # Group words into display chunks
        i = 0
        while i < len(words):
            chunk = words[i : i + max_words]

            # For each word in the chunk, create a dialogue line that highlights it
            for highlight_idx, current_word in enumerate(chunk):
                word_start = current_word.start
                word_end = current_word.end

                # Build the text with highlight override for the current word
                parts = []
                for j, w in enumerate(chunk):
                    if j == highlight_idx:
                        # Highlighted word: use override tag
                        parts.append(
                            f"{{\\c{highlight_color}\\b1}}{w.word}"
                            f"{{\\c{cfg.primary_color}\\b0}}"
                        )
                    else:
                        parts.append(w.word)

                text = " ".join(parts)
                start_ts = self._seconds_to_ass_time(word_start)
                end_ts = self._seconds_to_ass_time(word_end)

                lines.append(
                    f"Dialogue: 0,{start_ts},{end_ts},Default,,0,0,0,,{text}"
                )

            i += max_words

        output_path.write_text("\n".join(lines), encoding="utf-8")

    def _generate_srt(self, data: CaptionData, output_path: Path) -> None:
        """Generate standard SRT subtitle file."""
        cfg = self.captions_cfg.srt
        words = data.words
        entries = []
        counter = 1

        # Group words into subtitle segments
        i = 0
        group_size = 6  # Words per SRT entry

        while i < len(words):
            chunk = words[i : i + group_size]
            text = " ".join(w.word for w in chunk)

            # Enforce max chars per line
            if len(text) > cfg.max_chars_per_line * cfg.max_lines:
                text = text[: cfg.max_chars_per_line * cfg.max_lines]

            # Split into lines
            if len(text) > cfg.max_chars_per_line:
                mid = len(text) // 2
                # Find nearest space to midpoint
                space_idx = text.rfind(" ", 0, mid + 10)
                if space_idx > 0:
                    text = text[:space_idx] + "\n" + text[space_idx + 1 :]

            start_ts = self._seconds_to_srt_time(chunk[0].start)
            end_ts = self._seconds_to_srt_time(chunk[-1].end)

            entries.append(f"{counter}\n{start_ts} --> {end_ts}\n{text}\n")
            counter += 1
            i += group_size

        output_path.write_text("\n".join(entries), encoding="utf-8")

    @staticmethod
    def _seconds_to_ass_time(seconds: float) -> str:
        """Convert seconds to ASS time format: H:MM:SS.CC"""
        h = int(seconds // 3600)
        m = int((seconds % 3600) // 60)
        s = int(seconds % 60)
        cs = int((seconds % 1) * 100)
        return f"{h}:{m:02d}:{s:02d}.{cs:02d}"

    @staticmethod
    def _seconds_to_srt_time(seconds: float) -> str:
        """Convert seconds to SRT time format: HH:MM:SS,mmm"""
        h = int(seconds // 3600)
        m = int((seconds % 3600) // 60)
        s = int(seconds % 60)
        ms = int((seconds % 1) * 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
