from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Native Life API"
    app_env: str = "local"
    debug: bool = False

    api_v1_prefix: str = "/api/v1"

    database_url: str

    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    cors_origins: list[str] = []

    upload_dir: str = "uploads"
    private_upload_dir: str = "private_uploads"

    ffmpeg_path: str = "ffmpeg"
    video_thumbnail_timeout_seconds: float = Field(default=15.0, gt=0)

    plugins_dir: str = "plugins"

    gis_import_max_upload_mb: int = 200

    default_timezone: str = "Asia/Kolkata"
    default_currency: str = Field(default="INR", min_length=3, max_length=3)
    default_state_lgd_code: str = "32"

    ai_provider: Literal["openai", "groq"] = "openai"
    ai_model: str = "gpt-4.1-mini"
    ai_request_timeout_seconds: float = 30.0
    ai_max_output_tokens: int = 1024
    ai_max_tool_iterations: int = 8
    ai_max_retries: int = Field(default=0, ge=0)
    ai_reasoning_effort: Literal["low", "medium", "high"] | None = None
    ai_intent_model: str | None = None
    ai_intent_max_output_tokens: int = Field(default=300, ge=1)
    ai_intent_reasoning_effort: Literal["low", "medium", "high"] | None = None
    ai_stt_model: str = "whisper-large-v3-turbo"
    ai_tts_model: str = "canopylabs/orpheus-v1-english"
    ai_tts_response_format: Literal["mp3", "wav"] = "wav"
    ai_voice_max_audio_bytes: int = Field(default=5_000_000, ge=1)
    ai_voice_max_speech_characters: int = Field(default=1000, ge=1)
    ai_speech_token_expire_seconds: int = Field(default=300, ge=1)

    openai_api_key: str | None = None

    groq_api_key: str | None = None
    groq_base_url: str = "https://api.groq.com/openai/v1"

    ai_tts_provider: Literal["openai_compatible", "fish_audio"] = "openai_compatible"
    fish_audio_api_key: str | None = None
    fish_audio_base_url: str = "https://api.fish.audio"
    fish_audio_model: str = "s3-pro"
    fish_audio_male_voice_id: str | None = None
    fish_audio_female_voice_id: str | None = None

    ws_auth_timeout_seconds: float = Field(default=10.0, gt=0)
    ws_send_timeout_seconds: float = Field(default=5.0, gt=0)
    ws_ping_interval_seconds: float = Field(default=25.0, gt=0)
    ws_max_connections_per_user: int = Field(default=5, ge=1)
    delivery_location_min_interval_seconds: float = Field(default=5.0, gt=0)
    delivery_location_db_write_seconds: float = Field(default=30.0, gt=0)
    delivery_location_access_cache_seconds: float = Field(default=60.0, gt=0)
    delivery_location_max_age_seconds: float = Field(default=60.0, gt=0)

    otp_length: int = 6
    otp_expire_minutes: int = 10
    otp_max_attempts: int = 5
    otp_resend_cooldown_seconds: int = 60

    refresh_token_expire_days: int = Field(default=30, ge=1)
    registration_token_expire_minutes: int = Field(default=15, ge=1)

    phone_otp_max_sends_per_phone_per_hour: int = Field(default=5, ge=1)
    phone_otp_max_sends_per_ip_per_hour: int = Field(default=20, ge=1)

    sms_provider: Literal["disabled", "console", "twilio"] = "disabled"
    twilio_account_sid: str | None = None
    twilio_api_key_sid: str | None = None
    twilio_api_key_secret: SecretStr | None = None
    twilio_from_number: str | None = None
    twilio_request_timeout_seconds: float = Field(default=10.0, gt=0)

    push_provider: Literal["disabled", "fcm"] = "disabled"
    fcm_project_id: str | None = None
    fcm_service_account_file: str | None = None
    fcm_request_timeout_seconds: float = Field(default=10.0, gt=0)
    push_worker_threads: int = Field(default=2, ge=1)
    fcm_web_api_key: str | None = None
    fcm_web_auth_domain: str | None = None
    fcm_web_storage_bucket: str | None = None
    fcm_web_messaging_sender_id: str | None = None
    fcm_web_app_id: str | None = None
    fcm_web_vapid_key: str | None = None

    google_client_ids: list[str] = []

    registration_allowed_email_domains: list[str] = []

    mandrill_enabled: bool = False

    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_use_tls: bool = True
    mail_from_email: str | None = None

    payment_provider: Literal["disabled", "razorpay"] = "disabled"
    razorpay_key_id: str | None = None
    razorpay_key_secret: SecretStr | None = None
    razorpay_webhook_secret: SecretStr | None = None
    razorpay_api_base_url: str = "https://api.razorpay.com/v1"
    razorpay_request_timeout_seconds: float = Field(default=10.0, gt=0)
    payment_link_expire_minutes: int = Field(default=1440, ge=16)
    order_payment_expire_minutes: int = Field(default=30, ge=16)
    payment_callback_url: str | None = None
    payment_web_return_url: str | None = None

    payout_account_encryption_key: SecretStr | None = None
    payout_provider: Literal["disabled", "razorpayx"] = "disabled"
    razorpayx_key_id: str | None = None
    razorpayx_key_secret: SecretStr | None = None
    razorpayx_webhook_secret: SecretStr | None = None
    razorpayx_account_number: str | None = None
    razorpayx_api_base_url: str = "https://api.razorpay.com/v1"

    support_url: str | None = None
    privacy_policy_url: str | None = None
    terms_of_service_url: str | None = None

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @model_validator(mode="after")
    def _validate_push_provider(self) -> "Settings":
        if self.push_provider == "fcm":
            missing = [
                name
                for name, value in (
                    ("FCM_PROJECT_ID", self.fcm_project_id),
                    ("FCM_SERVICE_ACCOUNT_FILE", self.fcm_service_account_file),
                )
                if not value
            ]
            if missing:
                raise ValueError(f"PUSH_PROVIDER=fcm requires {', '.join(missing)}")
        return self

    @model_validator(mode="after")
    def _validate_sms_provider(self) -> "Settings":
        if self.sms_provider == "console" and self.is_production:
            raise ValueError("SMS_PROVIDER=console is not allowed when APP_ENV=production")
        if self.sms_provider == "twilio":
            missing = [
                name
                for name, value in (
                    ("TWILIO_ACCOUNT_SID", self.twilio_account_sid),
                    ("TWILIO_API_KEY_SID", self.twilio_api_key_sid),
                    ("TWILIO_API_KEY_SECRET", self.twilio_api_key_secret),
                    ("TWILIO_FROM_NUMBER", self.twilio_from_number),
                )
                if not value
            ]
            if missing:
                raise ValueError(f"SMS_PROVIDER=twilio requires {', '.join(missing)}")
        return self

    @model_validator(mode="after")
    def _validate_tts_provider(self) -> "Settings":
        if self.ai_tts_provider == "fish_audio":
            missing = [
                name
                for name, value in (
                    ("FISH_AUDIO_API_KEY", self.fish_audio_api_key),
                    ("FISH_AUDIO_MALE_VOICE_ID", self.fish_audio_male_voice_id),
                    ("FISH_AUDIO_FEMALE_VOICE_ID", self.fish_audio_female_voice_id),
                )
                if not value
            ]
            if missing:
                raise ValueError(f"AI_TTS_PROVIDER=fish_audio requires {', '.join(missing)}")
        return self

    @model_validator(mode="after")
    def _validate_payment_provider(self) -> "Settings":
        if self.payment_provider == "razorpay":
            missing = [
                name
                for name, value in (
                    ("RAZORPAY_KEY_ID", self.razorpay_key_id),
                    ("RAZORPAY_KEY_SECRET", self.razorpay_key_secret),
                    ("PAYMENT_CALLBACK_URL", self.payment_callback_url),
                )
                if not value
            ]
            if missing:
                raise ValueError(f"PAYMENT_PROVIDER=razorpay requires {', '.join(missing)}")
        return self

    @model_validator(mode="after")
    def _validate_payout_provider(self) -> "Settings":
        if self.payout_provider == "razorpayx":
            missing = [
                name
                for name, value in (
                    ("RAZORPAYX_KEY_ID", self.razorpayx_key_id),
                    ("RAZORPAYX_KEY_SECRET", self.razorpayx_key_secret),
                    ("RAZORPAYX_ACCOUNT_NUMBER", self.razorpayx_account_number),
                    ("PAYOUT_ACCOUNT_ENCRYPTION_KEY", self.payout_account_encryption_key),
                )
                if not value
            ]
            if missing:
                raise ValueError(f"PAYOUT_PROVIDER=razorpayx requires {', '.join(missing)}")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
