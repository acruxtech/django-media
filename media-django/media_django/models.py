from django.db import models
import uuid
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from collections import namedtuple

from marketplace.storages import SmartS3Storage

ImageToProcess = namedtuple('ImageToProcess', ['key', 'bucket_name', 'obj'])


class MediaStatus(models.IntegerChoices):
    CREATED = 0, "created"
    UPLOADED = 1, "uploaded"
    PROCESSING_ERROR = 2, "processing_error"


class AbstractMediaBase(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    created_at = models.DateTimeField(auto_now_add=True)
    uploaded_at = models.DateTimeField(null=True, blank=True)
    status = models.IntegerField(choices=MediaStatus.choices, default=MediaStatus.CREATED)

    uploaded_by = models.ForeignKey("user.User", on_delete=models.CASCADE)

    class Meta:
        abstract = True


class AbstractMedia(AbstractMediaBase):
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    content_object_id = models.BigIntegerField()
    content_object = GenericForeignKey('content_type', 'content_object_id')

    class Meta:
        abstract = True


class File(AbstractMedia):
    file = models.FileField(storage=SmartS3Storage(bucket_alias="media_private"), null=True, blank=True)
    base64 = models.TextField(null=True, blank=True)

    class Meta:
        abstract = False


class Image(AbstractMedia):
    full = models.FileField(storage=SmartS3Storage(bucket_alias="media_public"), null=True, blank=True, max_length=255)
    large = models.FileField(storage=SmartS3Storage(bucket_alias="media_public"), null=True, blank=True, max_length=255)
    medium = models.FileField(storage=SmartS3Storage(bucket_alias="media_public"), null=True, blank=True, max_length=255)
    small = models.FileField(storage=SmartS3Storage(bucket_alias="media_public"), null=True, blank=True, max_length=255)
    extra_small = models.FileField(storage=SmartS3Storage(bucket_alias="media_public"), null=True, blank=True, max_length=255)
    base64 = models.TextField(null=True, blank=True)

    class Meta:
        abstract = False


