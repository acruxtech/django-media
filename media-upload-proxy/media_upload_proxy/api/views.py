import json

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.core.handlers.asgi import ASGIRequest

from media_upload_proxy.services import UploadProxy
from media_upload_proxy.models import PresignedFields


@csrf_exempt
async def s3_upload_view(request: ASGIRequest):
    if request.method != "POST":
        return JsonResponse(
            data={"error": "Only POST method is allowed"},
            status=405
        )

    file = request.FILES.get("file", None)
    presigned_data = request.POST.get("presigned_data", None)
    if file is None:
        return JsonResponse(
            data={"error": "File is required"},
            status=400
        )
    if presigned_data is None:
        return JsonResponse(
            data={"error": "Presigned data is required"},
            status=400
        )

    try:
        data = PresignedFields(**json.loads(presigned_data))
    except json.JSONDecodeError as e:
        return JsonResponse({"error": f"Invalid presigned data: {str(e)}"}, status=400)

    proxy = UploadProxy()
    result = await proxy.upload(file, data)

    return JsonResponse(result, status=200)
