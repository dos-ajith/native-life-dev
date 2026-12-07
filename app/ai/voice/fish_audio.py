import logging
from collections.abc import Iterator

import httpx

from app.ai.exceptions import AIProviderError, AIProviderRateLimitedError, AIProviderTimeoutError
from app.ai.voice.avatars import AssistantAvatar, AvatarGender
from app.core.config import Settings
from app.core.messages import AIMessages

logger = logging.getLogger(__name__)

TTS_PATH = "/v1/tts"
SPEECH_CHUNK_BYTES = 4096
RATE_LIMITED_STATUSES = frozenset({429, 503})


def fish_audio_voice(settings: Settings, avatar: AssistantAvatar) -> str:
    voice = (
        settings.fish_audio_male_voice_id
        if avatar.gender == AvatarGender.MALE
        else settings.fish_audio_female_voice_id
    )
    if voice is None:
        raise AIProviderError(AIMessages.PROVIDER_UNAVAILABLE)
    return voice


class FishAudioSpeechClient:
    def __init__(self, settings: Settings, http: httpx.Client | None = None) -> None:
        self._format = settings.ai_tts_response_format
        self._http = http or httpx.Client(
            base_url=settings.fish_audio_base_url,
            timeout=settings.ai_request_timeout_seconds,
            headers={
                "Authorization": f"Bearer {settings.fish_audio_api_key}",
                "model": settings.fish_audio_model,
            },
        )

    def open_speech_stream(self, text: str, voice: str) -> Iterator[bytes]:
        request = self._http.build_request(
            "POST",
            TTS_PATH,
            json={"text": text, "reference_id": voice, "format": self._format},
        )
        try:
            response = self._http.send(request, stream=True)
        except httpx.TimeoutException as exc:
            raise AIProviderTimeoutError(AIMessages.PROVIDER_TIMEOUT) from exc
        except httpx.HTTPError as exc:
            raise AIProviderError(AIMessages.PROVIDER_UNAVAILABLE) from exc
        if response.is_error:
            self._reject(response)

        def chunks() -> Iterator[bytes]:
            try:
                yield from response.iter_bytes(SPEECH_CHUNK_BYTES)
            finally:
                response.close()

        return chunks()

    def _reject(self, response: httpx.Response) -> None:
        response.read()
        response.close()
        logger.warning(
            "Fish Audio TTS failed with status %s: %s", response.status_code, response.text[:300]
        )
        if response.status_code in RATE_LIMITED_STATUSES:
            raise AIProviderRateLimitedError(AIMessages.PROVIDER_RATE_LIMITED)
        raise AIProviderError(AIMessages.PROVIDER_UNAVAILABLE)
