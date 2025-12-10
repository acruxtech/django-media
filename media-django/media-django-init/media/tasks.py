import uuid
from django.contrib.contenttypes.models import ContentType
from hudds.celery import app


@app.task
def delete_blank_media_obj(content_type_id: int, media_obj_id: uuid.uuid4):
    media_content_type_obj = ContentType.objects.get_for_id(content_type_id)
    media_model = media_content_type_obj.model_class()
    try:
        media_obj = media_model.objects.get(pk=media_obj_id)
    except media_model.DoesNotExist:
        return
    if media_obj.is_uploaded:
        return
    media_obj.delete()
