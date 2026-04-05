"""
Stage 4: Voice — Text-to-speech via configurable providers.
Supports: Edge TTS (free), ElevenLabs (premium), Kokoro (local), macOS say.
"""

from __future__ import annotations

import asyncio
import logging
import platform
import subprocess
from abc import ABC, abstractmethod
from pathlib import Path

from ..config_schema import AppConfig, NicheProfile, VoiceProvider

logger = logging.getLogger("verticals.voice")


class TTSProvider(ABC):
    """Abstract base for text-to-speech providers."""

    @abstractmethod
    async def synthesize(self, text: str, output_path: Path) -> Path:
        """Convert text to speech and save to output_path."""
        ...


class EdgeTTSProvider(TTSProvider):
    """Free, cross-platform TTS using Microsoft Edge's online service."""

    def __init__(self, config: AppConfig, niche: NicheProfile):
        cfg = config.voice.edge_tts

        # Niche profile can suggest a voice
        niche_voice = niche.voice.suggested_voices.get("edge_tts")
        self.voice = niche_voice or cfg.voice
        self.rate = cfg.rate
        self.volume = cfg.volume
        self.pitch = cfg.pitch

    async def synthesize(self, text: str, output_path: Path) -> Path:
        import edge_tts

        communicate = edge_tts.Communicate(
            text=text,
            voice=self.voice,
            rate=self.rate,
            volume=self.volume,
            pitch=self.pitch,
        )

        await communicate.save(str(output_path))
        logger.info("Edge TTS saved: %s (voice: %s)", output_path.name, self.voice)
        return output_path


class ElevenLabsProvider(TTSProvider):
    """Premium TTS using ElevenLabs API."""

    def __init__(self, config: AppConfig, niche: NicheProfile):
        self.cfg = config.voice.elevenlabs

        niche_voice = niche.voice.suggested_voices.get("elevenlabs")
        self.voice_id = niche_voice or self.cfg.voice_id

    async def synthesize(self, text: str, output_path: Path) -> Path:
        try:
            from elevenlabs.client import ElevenLabs
            from elevenlabs import VoiceSettings

            client = ElevenLabs(api_key=self.cfg.api_key)

            audio = client.text_to_speech.convert(
                text=text,
                voice_id=self.voice_id,
                model_id=self.cfg.model_id,
                voice_settings=VoiceSettings(
                    stability=self.cfg.stability,
                    similarity_boost=self.cfg.similarity_boost,
                    style=self.cfg.style,
                    use_speaker_boost=self.cfg.use_speaker_boost,
                ),
            )

            with open(output_path, "wb") as f:
                for chunk in audio:
                    f.write(chunk)

            logger.info("ElevenLabs saved: %s", output_path.name)
            return output_path

        except ImportError:
            raise RuntimeError(
                "elevenlabs not installed. Run: pip install elevenlabs"
            )


class KokoroProvider(TTSProvider):
    """Local, open-source TTS using Kokoro."""

    def __init__(self, config: AppConfig, niche: NicheProfile):
        self.cfg = config.voice.kokoro

    async def synthesize(self, text: str, output_path: Path) -> Path:
        try:
            import kokoro

            model = kokoro.KModel(self.cfg.model_path)
            audio = model.create(
                text=text,
                voice=self.cfg.voice,
                speed=self.cfg.speed,
            )
            audio.save(str(output_path))
            logger.info("Kokoro saved: %s", output_path.name)
            return output_path

        except ImportError:
            raise RuntimeError(
                "kokoro not installed. Run: pip install kokoro"
            )


class MacOSSayProvider(TTSProvider):
    """Fallback TTS using macOS built-in `say` command."""

    def __init__(self, config: AppConfig, niche: NicheProfile):
        self.cfg = config.voice.macos_say

        if platform.system() != "Darwin":
            raise RuntimeError("macOS say is only available on macOS")

    async def synthesize(self, text: str, output_path: Path) -> Path:
        # macOS say outputs AIFF — convert to mp3 via ffmpeg
        aiff_path = output_path.with_suffix(".aiff")

        cmd_say = [
            "say",
            "-v",
            self.cfg.voice,
            "-r",
            str(self.cfg.rate),
            "-o",
            str(aiff_path),
            text,
        ]
        subprocess.run(cmd_say, check=True)

        # Convert AIFF to MP3
        cmd_ffmpeg = [
            "ffmpeg",
            "-y",
            "-i",
            str(aiff_path),
            "-acodec",
            "libmp3lame",
            "-q:a",
            "2",
            str(output_path),
        ]
        subprocess.run(cmd_ffmpeg, check=True, capture_output=True)

        aiff_path.unlink(missing_ok=True)
        logger.info("macOS say saved: %s", output_path.name)
        return output_path


def _get_tts_provider(config: AppConfig, niche: NicheProfile) -> TTSProvider:
    """Factory function for TTS provider."""
    providers: dict[VoiceProvider, type[TTSProvider]] = {
        VoiceProvider.EDGE_TTS: EdgeTTSProvider,
        VoiceProvider.ELEVENLABS: ElevenLabsProvider,
        VoiceProvider.KOKORO: KokoroProvider,
        VoiceProvider.MACOS_SAY: MacOSSayProvider,
    }
    provider_cls = providers[config.voice.provider]
    return provider_cls(config, niche)


class VoiceStage:
    """Convert script text to speech audio."""

    def __init__(self, config: AppConfig, niche: NicheProfile):
        self.config = config
        self.niche = niche
        self.provider = _get_tts_provider(config, niche)

    def run(self, script_text: str, output_dir: Path) -> Path:
        """Generate voiceover audio from script text."""
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / "voiceover.mp3"

        logger.info(
            "Generating voiceover via %s (%d words)",
            self.config.voice.provider.value,
            len(script_text.split()),
        )

        result = asyncio.run(self.provider.synthesize(script_text, output_path))

        if not result.exists():
            raise RuntimeError("Voice synthesis failed — no output file created")

        logger.info("Voiceover generated: %s", result)
        return result
