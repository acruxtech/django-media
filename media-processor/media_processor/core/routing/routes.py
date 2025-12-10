from core.processors.files import *
from core.processors.images import *
from core.routing.router import Router
from core.types.models import TypeEnum


routes = Router(
    'file_type',
    {
        TypeEnum.image: FormatMediaProcessorWebp,
        TypeEnum.file: Router(
            'media_extension',
            {
                "pdf": FormatsMediaProcessorPDF,
                "xlsx": FormatsMediaProcessorXlsx,
                "docx": FormatsMediaProcessorDocx,
                "png": FormatsMediaProcessorPng,
                "jpeg": FormatsMediaProcessorJpeg,
            }
        ),
    },
)
