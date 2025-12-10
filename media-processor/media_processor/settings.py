import os
from typing import Any
from dataclasses import dataclass

from django.conf import settings as django_settings


@dataclass
class KafkaSettings:
    host: str
    port: int
    input_topic: str = "media_upload"
    success_topic: str = "media_upload_success"
    error_topic: str = "media_upload_error"


@dataclass
class S3Settings:
    endpoint: str
    public_upload_bucket: str
    private_bucket: str
    access_key: str
    secret_key: str

    def __post_init__(self):
        if self.endpoint is not None:
            self.endpoint = self.endpoint.strip()
            if not self.endpoint.startswith("https://"):
                self.endpoint = f"https://{self.endpoint}"


class MediaSettings:
    def __init__(self):
        self.kafka = KafkaSettings(
            host=self._get_setting("KAFKA_HOST", required=True),
            port=self._get_setting("KAFKA_PORT", required=True, cast=int),
            input_topic=self._get_setting("KAFKA_INPUT_TOPIC", default="media_upload"),
            success_topic=self._get_setting("KAFKA_OUTPUT_TOPIC_SUCCESS", default="media_upload_success"),
            error_topic=self._get_setting("KAFKA_OUTPUT_TOPIC_ERROR", default="media_upload_error"),
        )

        self.s3 = S3Settings(
            endpoint=self._get_setting("S3_ENDPOINT", required=True),
            public_upload_bucket=self._get_setting("S3_PUBLIC_BUCKET", required=True),
            private_bucket=self._get_setting("S3_PRIVATE_BUCKET", required=True),
            access_key=self._get_setting("S3_ACCESS_KEY", required=True),
            secret_key=self._get_setting("S3_SECRET_KEY", required=True),
        )


    @classmethod
    def _get_setting(cls, name: str, default: Any = None, required: bool = False, cast=None):
        value = getattr(django_settings, name, None)
        if value is None:
            value = os.environ.get(name, default)
        if required and value is None:
            raise ValueError(f"Setting {name} is required but not set.")
        return cast(value) if cast and value is not None else value


settings = MediaSettings()
