from typing import Dict
from django.conf import settings as django_settings
from dataclasses import dataclass


@dataclass
class RedisSettings:
    host: str
    port: int
    db: int = 0


@dataclass
class KafkaSettings:
    host: str
    port: int
    topic: str = "media_upload"


@dataclass
class S3Settings:
    endpoint: str
    public_upload_bucket: str
    private_bucket: str


@dataclass
class AppSettings:
    upload_endpoint: str = "/upload_to_s3"
    upload_endpoint_name: str = "upload-s3"


class MediaSettings:
    def __init__(self):
        self.redis = RedisSettings(
            host=self._get_setting("REDIS_HOST", required=True),
            port=self._get_setting("REDIS_PORT", required=True, cast=int),
            db=self._get_setting("REDIS_DB", default=0, cast=int),
        )

        self.kafka = KafkaSettings(
            host=self._get_setting("KAFKA_HOST", required=True),
            port=self._get_setting("KAFKA_PORT", required=True, cast=int),
            topic=self._get_setting("KAFKA_TOPIC", default="media_upload"),
        )

        self.s3 = S3Settings(
            endpoint=self._get_setting("S3_ENDPOINT", required=True),
            public_upload_bucket=self._get_setting("S3_PUBLIC_BUCKET", required=True),
            private_bucket=self._get_setting("S3_PRIVATE_BUCKET", required=True),
        )

        self.app = AppSettings(
            upload_endpoint=self._get_setting("UPLOAD_ENDPOINT", required=True),
            upload_endpoint_name=self._get_setting("UPLOAD_ENDPOINT_NAME", required=True),
        )

    @staticmethod
    def _get_setting(name: str, default=None, required=False, cast=None):
        value = getattr(django_settings, name, default)
        if required and value is None:
            raise ValueError(f"Setting {name} is required but not set.")
        return cast(value) if cast and value is not None else value

    def get_mapping(self) -> Dict[str, str]:
        return {
            "media_public": self.s3.public_upload_bucket,
            "media_private": self.s3.private_bucket,
        }


settings = MediaSettings()
