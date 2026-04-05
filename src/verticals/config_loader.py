"""
Configuration loader with environment variable overrides.
Loads .env → config.yaml → validates with Pydantic → merges env vars.
"""

from __future__ import annotations

import os
import logging
from pathlib import Path
from typing import Any

import yaml

from .config_schema import AppConfig, NicheProfile

logger = logging.getLogger("verticals.config")

# Environment variable prefix
ENV_PREFIX = "VERTICALS_"

# Mapping of env vars to config paths
ENV_OVERRIDES: dict[str, list[str]] = {
    "VERTICALS_OPENROUTER_API_KEY": ["llm", "api_key"],
    "VERTICALS_GEMINI_API_KEY": ["visuals", "gemini", "api_key"],
    "VERTICALS_REPLICATE_API_TOKEN": ["visuals", "replicate", "api_token"],
    "VERTICALS_PEXELS_API_KEY": ["visuals", "pexels", "api_key"],
    "VERTICALS_PIXABAY_API_KEY": ["visuals", "pixabay", "api_key"],
    "VERTICALS_ELEVENLABS_API_KEY": ["voice", "elevenlabs", "api_key"],
}


def _load_dotenv() -> None:
    """Load .env file if python-dotenv is available."""
    try:
        from dotenv import load_dotenv

        # Search for .env in current dir and parent dirs
        env_path = Path(".env")
        if env_path.exists():
            load_dotenv(env_path, override=True)
            logger.debug("Loaded .env from %s", env_path.resolve())
        else:
            # Also try to find .env relative to config file location
            load_dotenv(override=True)
            logger.debug("Attempted dotenv auto-discovery")
    except ImportError:
        logger.debug(
            "python-dotenv not installed — .env file will not be loaded. "
            "Install with: pip install python-dotenv"
        )


def _deep_set(data: dict, keys: list[str], value: Any) -> None:
    """Set a nested dictionary value by key path."""
    for key in keys[:-1]:
        data = data.setdefault(key, {})
    data[keys[-1]] = value


def _apply_env_overrides(raw: dict[str, Any]) -> dict[str, Any]:
    """Override config values with environment variables."""
    for env_var, path in ENV_OVERRIDES.items():
        value = os.environ.get(env_var)
        if value:
            _deep_set(raw, path, value)
            logger.debug("Overrode config %s from env %s", ".".join(path), env_var)
    return raw


def load_config(config_path: str | Path = "config.yaml") -> AppConfig:
    """
    Load and validate the master configuration file.

    Priority: Environment Variables > .env file > config.yaml > Pydantic defaults
    """
    # Load .env file first so env vars are available
    _load_dotenv()

    config_path = Path(config_path)

    if config_path.exists():
        with open(config_path, "r", encoding="utf-8") as f:
            raw = yaml.safe_load(f) or {}
        logger.info("Loaded config from %s", config_path)
    else:
        logger.warning("Config file not found at %s — using defaults", config_path)
        raw = {}

    raw = _apply_env_overrides(raw)

    try:
        config = AppConfig(**raw)
    except Exception as e:
        logger.error("Config validation failed: %s", e)
        raise

    return config


def load_niche_profile(niche_name: str, niches_dir: str | Path = "./niches") -> NicheProfile:
    """
    Load a niche profile YAML and validate it.
    """
    niches_dir = Path(niches_dir)
    niche_path = niches_dir / f"{niche_name}.yaml"

    if not niche_path.exists():
        raise FileNotFoundError(
            f"Niche profile '{niche_name}' not found at {niche_path}. "
            f"Available niches: {[p.stem for p in niches_dir.glob('*.yaml')]}"
        )

    with open(niche_path, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}

    try:
        profile = NicheProfile(**raw)
    except Exception as e:
        logger.error("Niche profile validation failed for '%s': %s", niche_name, e)
        raise

    logger.info("Loaded niche profile: %s (%s)", profile.name, profile.display_name)
    return profile


def list_available_niches(niches_dir: str | Path = "./niches") -> list[str]:
    """List all available niche profiles."""
    niches_dir = Path(niches_dir)
    if not niches_dir.exists():
        return []
    return sorted(p.stem for p in niches_dir.glob("*.yaml"))
