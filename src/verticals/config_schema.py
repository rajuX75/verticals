"""
Pydantic models for configuration validation.
Every field in config.yaml and niche profiles is strictly typed and validated.
"""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel


# ── Enums ────────────────────────────────────────────────────────────────────

class LogLevel(str, Enum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"


class VideoFormat(str, Enum):
    PORTRAIT = "9:16"
    LANDSCAPE = "16:9"
    SQUARE = "1:1"


class VisualProvider(str, Enum):
    GEMINI = "gemini"
    REPLICATE = "replicate"
    PEXELS = "pexels"
    PIXABAY = "pixabay"


class VoiceProvider(str, Enum):
    EDGE_TTS = "edge_tts"
    ELEVENLABS = "elevenlabs"
    KOKORO = "kokoro"
    MACOS_SAY = "macos_say"


class WhisperModel(str, Enum):
    TINY = "tiny"
    BASE = "base"
    SMALL = "small"
    MEDIUM = "medium"
    LARGE = "large"


class FFmpegPreset(str, Enum):
    ULTRAFAST = "ultrafast"
    FAST = "fast"
    MEDIUM = "medium"
    SLOW = "slow"
    VERYSLOW = "veryslow"


class Privacy(str, Enum):
    PRIVATE = "private"
    UNLISTED = "unlisted"
    PUBLIC = "public"


class SearchRecency(str, Enum):
    DAY = "day"
    WEEK = "week"
    MONTH = "month"
    YEAR = "year"
    ALL = "all"


# ── Sub-models ───────────────────────────────────────────────────────────────

class Resolution(BaseModel):
    width: int = 1080
    height: int = 1920


class ProjectConfig(BaseModel):
    output_dir: str = "./output"
    temp_dir: str = "./tmp"
    log_level: LogLevel = LogLevel.INFO
    log_file: str | None = "./verticals.log"
    default_niche: str = "tech"
    video_format: VideoFormat = VideoFormat.PORTRAIT
    fps: int = 30
    resolution: Resolution = Resolution()


class ModelChoice(BaseModel):
    id: str
    name: str
    description: str = ""


class LLMConfig(BaseModel):
    provider: str = "openrouter"
    api_key: str = ""
    base_url: str = "https://openrouter.ai/api/v1"
    model: str = "google/gemini-2.5-flash"
    fallback_model: str = "deepseek/deepseek-chat"
    temperature: float = 0.7
    max_tokens: int = 2048
    timeout: int = 60
    retry_attempts: int = 3
    retry_delay: int = 2
    model_choices: list[ModelChoice] = []


class ResearchConfig(BaseModel):
    engine: str = "duckduckgo"
    max_results: int = 10
    scrape_sources: bool = True
    max_scrape_urls: int = 5
    scrape_timeout: int = 10
    max_content_length: int = 3000
    search_recency: SearchRecency = SearchRecency.WEEK
    region: str = "wt-wt"
    safe_search: str = "moderate"


class ScriptConfig(BaseModel):
    target_duration: int = 60
    max_duration: int = 90
    words_per_minute: int = 155
    include_broll_prompts: bool = True
    include_thumbnail_prompt: bool = True
    include_platform_metadata: bool = True
    platforms: list[str] = ["youtube_shorts", "tiktok", "instagram_reels", "x"]


class GeminiVisualConfig(BaseModel):
    api_key: str = ""
    model: str = "imagen-3.0-generate-002"
    aspect_ratio: str = "9:16"


class ReplicateVisualConfig(BaseModel):
    api_token: str = ""
    model: str = "black-forest-labs/flux-schnell"
    width: int = 1080
    height: int = 1920
    num_inference_steps: int = 4


class PexelsConfig(BaseModel):
    api_key: str = ""
    per_page: int = 5
    orientation: str = "portrait"
    size: str = "large"


class PixabayConfig(BaseModel):
    api_key: str = ""
    per_page: int = 5
    orientation: str = "vertical"
    image_type: str = "photo"


class VisualsConfig(BaseModel):
    provider: VisualProvider = VisualProvider.GEMINI
    num_images: int = 4
    output_format: str = "png"
    crop_to_portrait: bool = True
    gemini: GeminiVisualConfig = GeminiVisualConfig()
    replicate: ReplicateVisualConfig = ReplicateVisualConfig()
    pexels: PexelsConfig = PexelsConfig()
    pixabay: PixabayConfig = PixabayConfig()


class EdgeTTSConfig(BaseModel):
    voice: str = "en-US-GuyNeural"
    rate: str = "+0%"
    volume: str = "+0%"
    pitch: str = "+0Hz"


class ElevenLabsConfig(BaseModel):
    api_key: str = ""
    voice_id: str = "JBFqnCBsd6RMkjVDRZzb"
    model_id: str = "eleven_multilingual_v2"
    stability: float = 0.5
    similarity_boost: float = 0.75
    style: float = 0.0
    use_speaker_boost: bool = True


class KokoroConfig(BaseModel):
    model_path: str = "./models/kokoro"
    voice: str = "af"
    speed: float = 1.0


class MacOSSayConfig(BaseModel):
    voice: str = "Samantha"
    rate: int = 175


class VoiceConfig(BaseModel):
    provider: VoiceProvider = VoiceProvider.EDGE_TTS
    edge_tts: EdgeTTSConfig = EdgeTTSConfig()
    elevenlabs: ElevenLabsConfig = ElevenLabsConfig()
    kokoro: KokoroConfig = KokoroConfig()
    macos_say: MacOSSayConfig = MacOSSayConfig()


class ASSConfig(BaseModel):
    font_name: str = "Arial Black"
    font_size: int = 18
    primary_color: str = "&H00FFFFFF"
    highlight_color: str = "&H0000FFFF"
    outline_color: str = "&H00000000"
    back_color: str = "&H80000000"
    outline_width: int = 3
    shadow_depth: int = 1
    margin_v: int = 60
    alignment: int = 2
    max_words_per_line: int = 3


class SRTConfig(BaseModel):
    max_chars_per_line: int = 42
    max_lines: int = 2


class CaptionsConfig(BaseModel):
    whisper_model: WhisperModel = WhisperModel.BASE
    device: str = "auto"
    language: str = "en"
    ass: ASSConfig = ASSConfig()
    srt: SRTConfig = SRTConfig()


class KenBurnsConfig(BaseModel):
    enabled: bool = True
    zoom_range: list[float] = [1.0, 1.15]
    pan_speed: float = 0.02
    effect_types: list[str] = ["zoom_in", "zoom_out", "pan_left", "pan_right", "pan_up"]


class TransitionConfig(BaseModel):
    type: str = "fade"
    duration: float = 0.5


class MusicConfig(BaseModel):
    enabled: bool = True
    source_dir: str = "./assets/music"
    volume: float = 0.08
    duck_volume: float = 0.03
    fade_in: float = 1.0
    fade_out: float = 2.0


class FFmpegConfig(BaseModel):
    codec: str = "libx264"
    audio_codec: str = "aac"
    crf: int = 23
    preset: FFmpegPreset = FFmpegPreset.MEDIUM
    pix_fmt: str = "yuv420p"
    audio_bitrate: str = "192k"


class AssemblyConfig(BaseModel):
    ken_burns: KenBurnsConfig = KenBurnsConfig()
    transitions: TransitionConfig = TransitionConfig()
    music: MusicConfig = MusicConfig()
    ffmpeg: FFmpegConfig = FFmpegConfig()


class YouTubeConfig(BaseModel):
    enabled: bool = True
    privacy: Privacy = Privacy.PRIVATE
    category_id: str = "28"
    client_secrets_file: str = "./secrets/client_secret.json"
    credentials_file: str = "./secrets/youtube_credentials.json"
    default_language: str = "en"
    notify_subscribers: bool = False
    upload_thumbnail: bool = True
    upload_captions: bool = True


class TikTokConfig(BaseModel):
    enabled: bool = False


class InstagramConfig(BaseModel):
    enabled: bool = False


class UploadConfig(BaseModel):
    youtube: YouTubeConfig = YouTubeConfig()
    tiktok: TikTokConfig = TikTokConfig()
    instagram: InstagramConfig = InstagramConfig()


class NichesConfig(BaseModel):
    directory: str = "./niches"
    available: list[str] = ["tech"]


# ── Root Config ──────────────────────────────────────────────────────────────

class AppConfig(BaseModel):
    """Root configuration model — mirrors config.yaml exactly."""
    project: ProjectConfig = ProjectConfig()
    llm: LLMConfig = LLMConfig()
    research: ResearchConfig = ResearchConfig()
    script: ScriptConfig = ScriptConfig()
    visuals: VisualsConfig = VisualsConfig()
    voice: VoiceConfig = VoiceConfig()
    captions: CaptionsConfig = CaptionsConfig()
    assembly: AssemblyConfig = AssemblyConfig()
    upload: UploadConfig = UploadConfig()
    niches: NichesConfig = NichesConfig()


# ── Niche Profile Schema ────────────────────────────────────────────────────

class NicheHook(BaseModel):
    pattern: str
    template: str


class NicheScriptProfile(BaseModel):
    tone: str = ""
    pacing: str = ""
    hooks: list[NicheHook] = []
    cta_variants: list[str] = []
    word_count: str = ""
    forbidden: list[str] = []


class NicheVisualsProfile(BaseModel):
    style: str = ""
    mood: str = ""
    subjects: list[str] = []
    avoid: list[str] = []


class NicheVoiceProfile(BaseModel):
    pace: str = ""
    energy: str = ""
    suggested_voices: dict[str, str] = {}


class NicheCaptionsProfile(BaseModel):
    highlight_color: str = "#FFFF00"
    font_weight: str = "bold"
    position: str = "lower_third"


class NicheMusicProfile(BaseModel):
    mood: str = ""
    energy: str = ""


class NicheThumbnailProfile(BaseModel):
    style: str = ""
    text_position: str = "center"


class NicheProfile(BaseModel):
    """Schema for niche YAML profiles."""
    name: str
    display_name: str = ""
    script: NicheScriptProfile = NicheScriptProfile()
    visuals: NicheVisualsProfile = NicheVisualsProfile()
    voice: NicheVoiceProfile = NicheVoiceProfile()
    captions: NicheCaptionsProfile = NicheCaptionsProfile()
    music: NicheMusicProfile = NicheMusicProfile()
    thumbnail: NicheThumbnailProfile = NicheThumbnailProfile()
