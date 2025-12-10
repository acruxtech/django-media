from django.db import models
import uuid
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from collections import namedtuple


ImageToProcess = namedtuple('ImageToProcess', ['key', 'bucket_name', 'obj'])


class AbstractMediaBase(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    created_at = models.DateTimeField(auto_now_add=True)
    uploaded_at = models.DateTimeField(null=True, blank=True)
    is_uploaded = models.BooleanField(default=False)

    class Meta:
        abstract = True


class AbstractMedia(AbstractMediaBase):
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    content_object_id = models.BigIntegerField()
    content_object = GenericForeignKey('content_type', 'content_object_id')

    class Meta:
        abstract = True


class File(AbstractMedia):
    file = models.FileField(null=True, blank=True)

    class Meta:
        abstract = False


class Image(AbstractMedia):
    full = models.FileField(null=True, blank=True)
    large = models.FileField(null=True, blank=True)
    medium = models.FileField(null=True, blank=True)
    small = models.FileField(null=True, blank=True)
    extra_small = models.FileField(null=True, blank=True)
    base64 = models.TextField(null=True, blank=True)

    class Meta:
        abstract = False


class SVG(AbstractMedia):
    full = models.FileField(null=True, blank=True)

    class Meta:
        abstract = False

