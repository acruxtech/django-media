import base64
import json
import logging
from datetime import datetime, timezone

import httpx
import redis
from redis import RedisError
from confluent_kafka import Producer
from rest_framework import status
from rest_framework.exceptions import APIException
from django.core.files.uploadedfile import UploadedFile

from media_upload_proxy.exceptions import *
from media_upload_proxy.settings import settings
from media_upload_proxy.models import PresignedFields
from media_upload_proxy.proto.generated import response_pb2
from media_upload_proxy.services.s3_mapper import S3MetaMapper


logger = logging.getLogger("upload_proxy")


class UploadProxy:
    """
    A class that uploads file to raw bucket on S3
    """

    def __init__(self):
        self.redis_client = self._init_redis_client()
        self.kafka_producer = self._init_kafka_producer()

    @staticmethod
    def _init_redis_client():
        try:
            return redis.Redis(
                host=settings.redis.host,
                port=settings.redis.port,
                db=settings.redis.db,
                decode_responses=True,
                retry_on_timeout=True,
            )
        except RedisError as e:
            raise RedisInitializationError(e)

    @staticmethod
    def _init_kafka_producer():
        try:
            return Producer({"bootstrap.servers": f"{settings.kafka.host}:{settings.kafka.port}"})
        except Exception as e:
            raise KafkaInitializationError(e)

    @staticmethod
    def _decode_policy(policy_base64: str):
        policy = base64.b64decode(policy_base64).decode("utf-8")
        policy_dict = json.loads(policy)
        return policy_dict

    @staticmethod
    def _parse_iso8601(value):
        if value is None:
            raise ValueError("Policy expiration is missing")
        if not isinstance(value, str):
            raise ValueError("Policy expiration must be a string")
        text = value.strip()
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        try:
            return datetime.fromisoformat(text)
        except ValueError:
            try:
                naive = datetime.fromisoformat(text)
                return naive.replace(tzinfo=timezone.utc)
            except Exception:
                raise

    def _extract_policy_expiration(self, policy_base64: str):
        policy = self._decode_policy(policy_base64)
        expiration = policy.get("expiration", None)
        expiration_time = self._parse_iso8601(expiration)
        seconds_left = (expiration_time - datetime.now(timezone.utc)).total_seconds()
        return int(seconds_left)

    def _validate_policy_expiration(self, policy_base64: str):
        seconds_left = self._extract_policy_expiration(policy_base64)
        if seconds_left <= 0:
            raise PolicyExpiredError("Policy expired")

    def _check_redis_data(self, key: str):
        if self.redis_client.get(key):
            raise FileAlreadyUploadedError("File already uploaded")

    def _mark_as_uploaded(self, key, policy_base64: str):
        data = {"is_uploaded": True}
        self.redis_client.setex(
            key,
            self._extract_policy_expiration(policy_base64),
            str(data)
        )

    def _send_metadata(self, data: bytes):
        self.kafka_producer.produce(
            topic=settings.kafka.topic,
            value=data
        )
        self.kafka_producer.flush()

    @staticmethod
    def _get_upload_url(bucket_name: str):
        endpoint = settings.s3.endpoint.strip()
        if endpoint.startswith("http://") or endpoint.startswith("https://"):
            base = endpoint.rstrip('/')
        else:
            base = "https://" + endpoint
        return base + '/' + bucket_name

    async def upload(
        self,
        file: UploadedFile,
        data: PresignedFields,
    ):
        mapper = S3MetaMapper(data.model_dump())
        mapped_dict = mapper.process()
        mapped_data = PresignedFields(**mapped_dict)

        file_content = file.read()
        key = mapped_data.key
        policy = mapped_data.policy
        request_data = mapped_data.dict(by_alias=True)

        logging.info("Starting to process incoming file")

        try:
            self._check_redis_data(key)
            self._validate_policy_expiration(policy)
        except (PolicyExpiredError, FileAlreadyUploadedError) as e:
            logger.error(str(e))
            raise APIException(
                detail=str(e),
                code=status.HTTP_400_BAD_REQUEST
            )

        decoded_policy = self._decode_policy(policy)
        policy_key = decoded_policy["conditions"][1]["key"]
        policy_bucket = decoded_policy["conditions"][0]["bucket"]

        logging.info("Starting to upload incoming file")

        async with httpx.AsyncClient(timeout=httpx.Timeout(30.0)) as client:
            response = await client.post(
                self._get_upload_url(policy_bucket),
                data=request_data,
                files={
                    "file": file_content
                }
            )

            if response.status_code != 204:
                logger.warning(f"S3 upload failed: {response.text}")
                raise APIException(
                    detail="Internal server error",
                    code=status.HTTP_500_INTERNAL_SERVER_ERROR
                )

            metadata = response_pb2.FileMetaData()
            metadata.key = policy_key
            metadata.bucket_name = policy_bucket

            self._mark_as_uploaded(key, policy)
            self._send_metadata(data=metadata.SerializeToString())
        logger.info("Successfully finished uploading incoming file")
        return {"status": "success"}
