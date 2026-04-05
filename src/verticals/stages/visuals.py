"""
Stage 3: Visuals — Generate b-roll images via configurable providers.
Supports: Gemini Imagen, Replicate (Flux/SDXL), Pexels, Pixabay.
Auto-crops all images to 9:16 portrait format.
"""

from __future__ import annotations

import asyncio
import logging
from abc import ABC, abstractmethod
from pathlib import Path

import httpx
from PIL import Image

from ..config_schema import AppConfig, NicheProfile, VisualProvider

logger = logging.getLogger("verticals.visuals")


class ImageProvider(ABC):
    """Abstract base class for image generation/fetching providers."""

    @abstractmethod
    async def generate(self, prompt: str, output_path: Path) -> Path | None:
        """Generate or fetch an image from a prompt, save to output_path."""
        ...


class GeminiImagenProvider(ImageProvider):
    """Generate images using Google Gemini Imagen API."""

    def __init__(self, config: AppConfig):
        self.cfg = config.visuals.gemini

    async def generate(self, prompt: str, output_path: Path) -> Path | None:
        try:
            import google.generativeai as genai

            genai.configure(api_key=self.cfg.api_key)
            imagen = genai.ImageGenerationModel(self.cfg.model)

            response = imagen.generate_images(
                prompt=prompt,
                number_of_images=1,
                aspect_ratio=self.cfg.aspect_ratio,
            )

            if response.images:
                image_data = response.images[0]._pil_image
                image_data.save(output_path)
                logger.info("Gemini generated: %s", output_path.name)
                return output_path

        except ImportError:
            logger.error(
                "google-generativeai not installed. Run: pip install google-generativeai"
            )
        except Exception as e:
            logger.error("Gemini image generation failed: %s", e)

        return None


class ReplicateProvider(ImageProvider):
    """Generate images using Replicate API (Flux, SDXL, etc.)."""

    def __init__(self, config: AppConfig):
        self.cfg = config.visuals.replicate

    async def generate(self, prompt: str, output_path: Path) -> Path | None:
        try:
            import replicate

            client = replicate.Client(api_token=self.cfg.api_token)
            output = client.run(
                self.cfg.model,
                input={
                    "prompt": prompt,
                    "width": self.cfg.width,
                    "height": self.cfg.height,
                    "num_inference_steps": self.cfg.num_inference_steps,
                },
            )

            # Output is typically a list of URLs
            if isinstance(output, list) and len(output) > 0:
                image_url = str(output[0])
            elif hasattr(output, "url"):
                image_url = output.url
            else:
                image_url = str(output)

            async with httpx.AsyncClient() as client_http:
                resp = await client_http.get(image_url)
                resp.raise_for_status()
                output_path.write_bytes(resp.content)

            logger.info("Replicate generated: %s", output_path.name)
            return output_path

        except ImportError:
            logger.error("replicate not installed. Run: pip install replicate")
        except Exception as e:
            logger.error("Replicate image generation failed: %s", e)

        return None


class PexelsProvider(ImageProvider):
    """Fetch stock images from Pexels API."""

    def __init__(self, config: AppConfig):
        self.cfg = config.visuals.pexels

    async def generate(self, prompt: str, output_path: Path) -> Path | None:
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.get(
                    "https://api.pexels.com/v1/search",
                    headers={"Authorization": self.cfg.api_key},
                    params={
                        "query": prompt,
                        "per_page": 1,
                        "orientation": self.cfg.orientation,
                        "size": self.cfg.size,
                    },
                )
                resp.raise_for_status()
                data = resp.json()

                if data.get("photos"):
                    photo = data["photos"][0]
                    image_url = photo["src"]["large2x"]

                    img_resp = await client.get(image_url)
                    img_resp.raise_for_status()
                    output_path.write_bytes(img_resp.content)

                    logger.info("Pexels fetched: %s", output_path.name)
                    return output_path
                else:
                    logger.warning("No Pexels results for: %s", prompt)

        except Exception as e:
            logger.error("Pexels fetch failed: %s", e)

        return None


class PixabayProvider(ImageProvider):
    """Fetch stock images from Pixabay API."""

    def __init__(self, config: AppConfig):
        self.cfg = config.visuals.pixabay

    async def generate(self, prompt: str, output_path: Path) -> Path | None:
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.get(
                    "https://pixabay.com/api/",
                    params={
                        "key": self.cfg.api_key,
                        "q": prompt,
                        "per_page": 1,
                        "orientation": self.cfg.orientation,
                        "image_type": self.cfg.image_type,
                    },
                )
                resp.raise_for_status()
                data = resp.json()

                if data.get("hits"):
                    hit = data["hits"][0]
                    image_url = hit.get("largeImageURL", hit.get("webformatURL"))

                    img_resp = await client.get(image_url)
                    img_resp.raise_for_status()
                    output_path.write_bytes(img_resp.content)

                    logger.info("Pixabay fetched: %s", output_path.name)
                    return output_path
                else:
                    logger.warning("No Pixabay results for: %s", prompt)

        except Exception as e:
            logger.error("Pixabay fetch failed: %s", e)

        return None


def _get_provider(config: AppConfig) -> ImageProvider:
    """Factory function to get the configured image provider."""
    provider_map: dict[VisualProvider, type[ImageProvider]] = {
        VisualProvider.GEMINI: GeminiImagenProvider,
        VisualProvider.REPLICATE: ReplicateProvider,
        VisualProvider.PEXELS: PexelsProvider,
        VisualProvider.PIXABAY: PixabayProvider,
    }
    provider_cls = provider_map[config.visuals.provider]
    return provider_cls(config)


def _crop_to_portrait(
    image_path: Path, width: int = 1080, height: int = 1920
) -> None:
    """Crop and resize an image to 9:16 portrait aspect ratio."""
    with Image.open(image_path) as img:
        target_ratio = width / height
        img_ratio = img.width / img.height

        if img_ratio > target_ratio:
            # Image is wider — crop width
            new_width = int(img.height * target_ratio)
            left = (img.width - new_width) // 2
            cropped = img.crop((left, 0, left + new_width, img.height))
        else:
            # Image is taller — crop height
            new_height = int(img.width / target_ratio)
            top = (img.height - new_height) // 2
            cropped = img.crop((0, top, img.width, top + new_height))

        resized = cropped.resize((width, height), Image.Resampling.LANCZOS)
        resized.save(image_path)


class VisualsStage:
    """Generate b-roll images using the configured provider."""

    def __init__(self, config: AppConfig, niche: NicheProfile):
        self.config = config
        self.niche = niche
        self.provider = _get_provider(config)

    def run(self, broll_prompts: list[str], output_dir: Path) -> list[Path]:
        """Generate all b-roll images."""
        output_dir.mkdir(parents=True, exist_ok=True)
        logger.info(
            "Generating %d images via %s",
            len(broll_prompts),
            self.config.visuals.provider.value,
        )

        # Enhance prompts with niche visual context
        enhanced_prompts = [self._enhance_prompt(p) for p in broll_prompts]

        # Generate images
        image_paths = asyncio.run(self._generate_all(enhanced_prompts, output_dir))

        # Crop to portrait
        if self.config.visuals.crop_to_portrait:
            for path in image_paths:
                try:
                    _crop_to_portrait(
                        path,
                        self.config.project.resolution.width,
                        self.config.project.resolution.height,
                    )
                except Exception as e:
                    logger.warning("Failed to crop %s: %s", path.name, e)

        logger.info(
            "Generated %d/%d images", len(image_paths), len(broll_prompts)
        )
        return image_paths

    async def _generate_all(
        self, prompts: list[str], output_dir: Path
    ) -> list[Path]:
        """Generate all images concurrently."""
        tasks = []
        for i, prompt in enumerate(prompts):
            output_path = (
                output_dir / f"broll_{i + 1:02d}.{self.config.visuals.output_format}"
            )
            tasks.append(self.provider.generate(prompt, output_path))

        results = await asyncio.gather(*tasks, return_exceptions=True)

        paths = []
        for r in results:
            if isinstance(r, Path) and r.exists():
                paths.append(r)
            elif isinstance(r, Exception):
                logger.warning("Image generation failed: %s", r)

        return paths

    def _enhance_prompt(self, prompt: str) -> str:
        """Enhance b-roll prompt with niche visual intelligence."""
        nv = self.niche.visuals
        enhancements = []

        if nv.style:
            enhancements.append(f"Style: {nv.style}.")
        if nv.mood:
            enhancements.append(f"Mood: {nv.mood}.")

        avoid_str = ""
        if nv.avoid:
            avoid_str = f" Do NOT include: {', '.join(nv.avoid)}."

        return f"{prompt}. {' '.join(enhancements)}{avoid_str}"

    def generate_thumbnail(self, prompt: str, output_dir: Path) -> Path | None:
        """Generate a single thumbnail image."""
        output_path = output_dir / f"thumbnail.{self.config.visuals.output_format}"
        enhanced = self._enhance_prompt(prompt)
        result = asyncio.run(self.provider.generate(enhanced, output_path))
        return result
