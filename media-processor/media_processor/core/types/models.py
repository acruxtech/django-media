from enum import Enum
from typing import Optional
from pydantic import BaseModel
from pydantic.types import UUID4


class TypeEnum(str, Enum):
    image = 'media__image'
    file = 'media__file'


class ContentTypeEnum(str, Enum):
    product = 'product__product'
    unique_product = 'product__uniqueproduct'
    seller_data = 'user__sellerdata'
    return_request = "order__orderproductreturnrequest"


class MediaKey(BaseModel):
    key: str
    bucket_name: str

    file_type: TypeEnum
    content_type: ContentTypeEnum
    content_id: int
    media_id: UUID4
    media_type: str
    media_extension: Optional[str] = None


class MediaResultMeta(BaseModel):
    meta: MediaKey
    format_keys: dict[str, str]


class MediaResults(BaseModel):
    results: list[MediaResultMeta]
