import uuid

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.contrib.contenttypes.models import ContentType

from media_django.models import MediaStatus
from marketplace.celery import app


@app.task
def delete_blank_media_obj(content_type_id: int, media_obj_id: uuid.uuid4, content_model_id: int):
    media_content_type_obj = ContentType.objects.get_for_id(content_type_id)
    media_model = media_content_type_obj.model_class()
    content_model = ContentType.objects.get_for_id(content_model_id)
    content_path = content_model.app_label + '__' + content_model.model
    try:
        media_obj = media_model.objects.get(pk=media_obj_id)
    except media_model.DoesNotExist:
        return
    if media_obj.status == MediaStatus.UPLOADED:
        return
    media_obj.delete()

    group_name = f"media_events.processing.{content_path}.{media_obj_id}"
    channel_layer = get_channel_layer()

    if channel_layer is None:
        return

    message = {
        'type': 'group_unsubscribe',
        'group_to_leave': group_name,
    }
    async_to_sync(channel_layer.group_send)(
        group_name,
        message
    )
