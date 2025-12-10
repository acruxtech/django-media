import os

from core.processors.base import FormatsMediaProcessorGeneric


class FormatMediaProcessorWebp(FormatsMediaProcessorGeneric):
    formats = {
        'full': None,
        'large': (1280, 1280),
        'medium': (720, 720),
        'small': (640, 640),
        'extra_small': (360, 360),
    }
    extra_formats = {
        'base64': 'make_base64',
    }
    file_format = "WEBP"
    file_extension = ".webp"
    metadata = {}
    content_type = "image/webp"
    converted_bucket = os.environ.get('S3_PUBLIC_BUCKET')
