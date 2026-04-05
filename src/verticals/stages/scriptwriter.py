"""
Stage 2: Script Generation — LLM writes voiceover script using niche intelligence.
Uses OpenRouter API with configurable model selection.
Outputs: script, b-roll prompts, thumbnail prompt, platform metadata.
"""

from __future__ import annotations

import json
import logging
import random
import re
import time
from dataclasses import dataclass, field
from typing import Any

from openai import OpenAI

from ..config_schema import AppConfig, NicheProfile
from .research import ResearchResult

logger = logging.getLogger("verticals.script")


@dataclass
class ScriptOutput:
    """Complete output from the script generation stage."""

    voiceover_script: str = ""
    hook: str = ""
    cta: str = ""
    broll_prompts: list[str] = field(default_factory=list)
    thumbnail_prompt: str = ""
    platform_metadata: dict[str, Any] = field(default_factory=dict)
    word_count: int = 0
    estimated_duration_sec: float = 0.0
    sources_used: list[str] = field(default_factory=list)
    raw_llm_response: str = ""

    def full_script(self) -> str:
        """Return the complete script text."""
        return self.voiceover_script

    def to_dict(self) -> dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "voiceover_script": self.voiceover_script,
            "hook": self.hook,
            "cta": self.cta,
            "broll_prompts": self.broll_prompts,
            "thumbnail_prompt": self.thumbnail_prompt,
            "platform_metadata": self.platform_metadata,
            "word_count": self.word_count,
            "estimated_duration_sec": self.estimated_duration_sec,
            "sources_used": self.sources_used,
        }


class ScriptStage:
    """Generate a voiceover script with niche-aware LLM prompting."""

    def __init__(self, config: AppConfig, niche: NicheProfile):
        self.config = config
        self.niche = niche
        self.llm_cfg = config.llm
        self.script_cfg = config.script

        self.client = OpenAI(
            api_key=self.llm_cfg.api_key,
            base_url=self.llm_cfg.base_url,
        )

    def run(self, topic: str, research: ResearchResult) -> ScriptOutput:
        """Generate the full script output."""
        logger.info(
            "Generating script for: %s (model: %s)", topic, self.llm_cfg.model
        )

        system_prompt = self._build_system_prompt()
        user_prompt = self._build_user_prompt(topic, research)

        # Try primary model, fall back if needed
        models = [self.llm_cfg.model, self.llm_cfg.fallback_model]
        for attempt, model in enumerate(models, start=1):
            try:
                response = self._call_llm(system_prompt, user_prompt, model)
                output = self._parse_response(response, research)
                logger.info(
                    "Script generated: %d words, ~%.0fs",
                    output.word_count,
                    output.estimated_duration_sec,
                )
                return output
            except Exception as e:
                logger.warning(
                    "Model %s failed (attempt %d): %s", model, attempt, e
                )
                if attempt >= len(models):
                    raise RuntimeError(
                        f"All LLM models failed. Last error: {e}"
                    ) from e

        # This should never be reached, but just in case
        raise RuntimeError("Script generation failed")

    def _call_llm(self, system_prompt: str, user_prompt: str, model: str) -> str:
        """Call the LLM via OpenRouter."""
        for attempt in range(self.llm_cfg.retry_attempts):
            try:
                completion = self.client.chat.completions.create(
                    model=model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    temperature=self.llm_cfg.temperature,
                    max_tokens=self.llm_cfg.max_tokens,
                    timeout=self.llm_cfg.timeout,
                )
                return completion.choices[0].message.content or ""
            except Exception as e:
                logger.warning("LLM call attempt %d failed: %s", attempt + 1, e)
                if attempt + 1 >= self.llm_cfg.retry_attempts:
                    raise
                time.sleep(self.llm_cfg.retry_delay)

        return ""

    def _build_system_prompt(self) -> str:
        """Build the system prompt incorporating niche intelligence."""
        niche_script = self.niche.script
        niche_visuals = self.niche.visuals

        # Select a random hook pattern for variety
        hook_guidance = ""
        if niche_script.hooks:
            hook = random.choice(niche_script.hooks)
            hook_guidance = (
                f"Preferred hook pattern: '{hook.pattern}'\n"
                f'Hook template example: "{hook.template}"\n'
                f"Adapt this pattern to the specific topic.\n"
            )

        # Select a random CTA
        cta_guidance = ""
        if niche_script.cta_variants:
            cta = random.choice(niche_script.cta_variants)
            cta_guidance = f'End with a call-to-action similar to: "{cta}"\n'

        # Forbidden phrases
        forbidden = ""
        if niche_script.forbidden:
            forbidden = (
                f"NEVER use these phrases: {', '.join(niche_script.forbidden)}\n"
            )

        # Word count target
        min_words = int(
            self.script_cfg.target_duration / 60 * self.script_cfg.words_per_minute
        )
        max_words = int(
            self.script_cfg.max_duration / 60 * self.script_cfg.words_per_minute
        )
        if niche_script.word_count:
            word_target = niche_script.word_count
        else:
            word_target = f"{min_words} to {max_words}"

        platforms_str = ", ".join(self.script_cfg.platforms)

        return f"""You are an expert short-form video scriptwriter for the "{self.niche.display_name}" niche.

## YOUR ROLE
Write compelling, factually accurate voiceover scripts for vertical video (60-90 seconds).
You MUST use ONLY the research data provided. NEVER use your training knowledge for facts,
numbers, names, or claims. If the research doesn't support a claim, don't make it.

## TONE & STYLE
- Tone: {niche_script.tone}
- Pacing: {niche_script.pacing}
{hook_guidance}{cta_guidance}{forbidden}

## OUTPUT FORMAT
Respond with valid JSON only. No markdown, no code fences, just raw JSON:
{{
  "voiceover_script": "The complete script text, ready to be read aloud.",
  "hook": "The opening hook line (first sentence of the script).",
  "cta": "The closing call-to-action line.",
  "broll_prompts": [
    "Detailed image generation prompt for b-roll frame 1 ({niche_visuals.style})",
    "Detailed image generation prompt for b-roll frame 2",
    "Detailed image generation prompt for b-roll frame 3",
    "Detailed image generation prompt for b-roll frame 4"
  ],
  "thumbnail_prompt": "Image generation prompt for the video thumbnail ({self.niche.thumbnail.style})",
  "platform_metadata": {{
    "title": "Engaging title under 100 chars",
    "description": "Video description with key points",
    "tags": ["tag1", "tag2", "tag3", "tag4", "tag5"],
    "hashtags": ["#hashtag1", "#hashtag2", "#hashtag3"]
  }}
}}

## CONSTRAINTS
- Target word count: {word_target} words
- Target duration: {self.script_cfg.target_duration}-{self.script_cfg.max_duration} seconds
- Speak at ~{self.script_cfg.words_per_minute} words per minute
- Target platforms: {platforms_str}
- Visual style for b-roll prompts: {niche_visuals.style}
- Visual mood: {niche_visuals.mood}
- Visual subjects to draw from: {', '.join(niche_visuals.subjects)}
- Avoid these visual themes: {', '.join(niche_visuals.avoid)}
- Every factual claim must trace to the research data
"""

    def _build_user_prompt(self, topic: str, research: ResearchResult) -> str:
        """Build the user prompt with topic and research context."""
        return f"""## TOPIC
{topic}

## RESEARCH DATA (use ONLY these facts)
{research.to_context()}

---
Write the script now. Output valid JSON only.
"""

    def _parse_response(
        self, raw_response: str, research: ResearchResult
    ) -> ScriptOutput:
        """Parse the LLM JSON response into ScriptOutput."""
        # Try to extract JSON from the response
        cleaned = raw_response.strip()

        # Remove markdown code fences if present
        if cleaned.startswith("```"):
            lines = cleaned.split("\n")
            # Remove first and last lines with ```
            lines = [
                line for line in lines if not line.strip().startswith("```")
            ]
            cleaned = "\n".join(lines)

        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError:
            # Try to find JSON in the response
            json_match = re.search(r"\{.*\}", cleaned, re.DOTALL)
            if json_match:
                try:
                    data = json.loads(json_match.group())
                except json.JSONDecodeError:
                    logger.error("Failed to parse extracted JSON from LLM response")
                    data = None
            else:
                data = None

        if data is None:
            logger.error("Failed to parse LLM response as JSON")
            # Fallback: use raw text as script
            return ScriptOutput(
                voiceover_script=raw_response,
                word_count=len(raw_response.split()),
                estimated_duration_sec=(
                    len(raw_response.split()) / self.script_cfg.words_per_minute * 60
                ),
                raw_llm_response=raw_response,
            )

        script_text = data.get("voiceover_script", "")
        wc = len(script_text.split())

        return ScriptOutput(
            voiceover_script=script_text,
            hook=data.get("hook", ""),
            cta=data.get("cta", ""),
            broll_prompts=data.get("broll_prompts", []),
            thumbnail_prompt=data.get("thumbnail_prompt", ""),
            platform_metadata=data.get("platform_metadata", {}),
            word_count=wc,
            estimated_duration_sec=wc / self.script_cfg.words_per_minute * 60,
            sources_used=research.source_urls(),
            raw_llm_response=raw_response,
        )
