"""
Stage 7: Upload — Publish to YouTube (private by default) with full metadata.
Includes: title, description, tags, SRT captions, AI-generated thumbnail.
"""

from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..config_schema import AppConfig, NicheProfile

logger = logging.getLogger("verticals.upload")


@dataclass
class UploadResult:
    """Result from a successful upload."""

    platform: str
    video_id: str
    url: str
    status: str
    details: dict[str, Any]


class UploadStage:
    """Upload final video to configured platforms."""

    def __init__(self, config: AppConfig, niche: NicheProfile):
        self.config = config
        self.niche = niche

    def run(
        self,
        video_path: Path,
        metadata: dict[str, Any],
        srt_path: Path | None = None,
        thumbnail_path: Path | None = None,
    ) -> list[UploadResult]:
        """Upload video to all enabled platforms."""
        results = []

        if self.config.upload.youtube.enabled:
            try:
                result = self._upload_youtube(
                    video_path, metadata, srt_path, thumbnail_path
                )
                results.append(result)
            except Exception as e:
                logger.error("YouTube upload failed: %s", e)

        if self.config.upload.tiktok.enabled:
            logger.info("TikTok upload coming soon")

        if self.config.upload.instagram.enabled:
            logger.info("Instagram upload coming soon")

        return results

    def _upload_youtube(
        self,
        video_path: Path,
        metadata: dict[str, Any],
        srt_path: Path | None,
        thumbnail_path: Path | None,
    ) -> UploadResult:
        """Upload video to YouTube using Data API v3."""
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaFileUpload

        yt_cfg = self.config.upload.youtube

        # Authenticate
        credentials = self._get_youtube_credentials()
        youtube = build("youtube", "v3", credentials=credentials)

        # Prepare video metadata
        title = metadata.get("title", "Untitled Video")[:100]
        description = metadata.get("description", "")
        tags = metadata.get("tags", [])[:500]

        body = {
            "snippet": {
                "title": title,
                "description": description,
                "tags": tags,
                "categoryId": yt_cfg.category_id,
                "defaultLanguage": yt_cfg.default_language,
                "defaultAudioLanguage": yt_cfg.default_language,
            },
            "status": {
                "privacyStatus": yt_cfg.privacy.value,
                "selfDeclaredMadeForKids": False,
                "notifySubscribers": yt_cfg.notify_subscribers,
            },
        }

        # Upload video
        logger.info("Uploading to YouTube (privacy: %s)...", yt_cfg.privacy.value)

        media = MediaFileUpload(
            str(video_path),
            mimetype="video/mp4",
            resumable=True,
            chunksize=256 * 1024,
        )

        request = youtube.videos().insert(
            part="snippet,status",
            body=body,
            media_body=media,
        )

        response = self._resumable_upload(request)
        video_id = response["id"]

        logger.info(
            "Video uploaded: https://youtube.com/watch?v=%s", video_id
        )

        # Upload thumbnail if available
        if thumbnail_path and thumbnail_path.exists() and yt_cfg.upload_thumbnail:
            try:
                youtube.thumbnails().set(
                    videoId=video_id,
                    media_body=MediaFileUpload(str(thumbnail_path)),
                ).execute()
                logger.info("Thumbnail uploaded for video %s", video_id)
            except Exception as e:
                logger.warning("Thumbnail upload failed: %s", e)

        # Upload captions if available
        if srt_path and srt_path.exists() and yt_cfg.upload_captions:
            try:
                caption_body = {
                    "snippet": {
                        "videoId": video_id,
                        "language": yt_cfg.default_language,
                        "name": "English",
                        "isDraft": False,
                    }
                }
                youtube.captions().insert(
                    part="snippet",
                    body=caption_body,
                    media_body=MediaFileUpload(
                        str(srt_path), mimetype="text/srt"
                    ),
                ).execute()
                logger.info("SRT captions uploaded for video %s", video_id)
            except Exception as e:
                logger.warning("Caption upload failed: %s", e)

        return UploadResult(
            platform="youtube",
            video_id=video_id,
            url=f"https://youtube.com/watch?v={video_id}",
            status="uploaded",
            details=response,
        )

    def _get_youtube_credentials(self) -> Any:
        """Get or refresh YouTube OAuth2 credentials."""
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow

        yt_cfg = self.config.upload.youtube
        creds_path = Path(yt_cfg.credentials_file)
        secrets_path = Path(yt_cfg.client_secrets_file)

        SCOPES = [
            "https://www.googleapis.com/auth/youtube.upload",
            "https://www.googleapis.com/auth/youtube.force-ssl",
        ]

        credentials = None

        # Load existing credentials
        if creds_path.exists():
            try:
                with open(creds_path) as f:
                    creds_data = json.load(f)
                credentials = Credentials.from_authorized_user_info(
                    creds_data, SCOPES
                )
            except Exception:
                pass

        # Refresh or get new credentials
        if not credentials or not credentials.valid:
            if credentials and credentials.expired and credentials.refresh_token:
                from google.auth.transport.requests import Request

                credentials.refresh(Request())
            else:
                if not secrets_path.exists():
                    raise FileNotFoundError(
                        f"YouTube client secrets not found at {secrets_path}. "
                        "Follow the setup guide to create OAuth2 credentials."
                    )
                flow = InstalledAppFlow.from_client_secrets_file(
                    str(secrets_path), SCOPES
                )
                credentials = flow.run_local_server(port=0)

            # Save credentials
            creds_path.parent.mkdir(parents=True, exist_ok=True)
            with open(creds_path, "w") as f:
                json.dump(json.loads(credentials.to_json()), f, indent=2)

        return credentials

    def _resumable_upload(self, request: Any) -> dict:
        """Execute a resumable upload with retry logic."""
        response = None
        retry = 0
        max_retries = 5

        while response is None:
            try:
                status, response = request.next_chunk()
                if status:
                    logger.info(
                        "Upload progress: %d%%",
                        int(status.progress() * 100),
                    )
            except Exception as e:
                if retry < max_retries:
                    retry += 1
                    sleep_time = 2**retry
                    logger.warning(
                        "Upload error, retrying in %ds: %s", sleep_time, e
                    )
                    time.sleep(sleep_time)
                else:
                    raise RuntimeError(
                        f"Upload failed after {max_retries} retries: {e}"
                    ) from e

        return response
