from core.types.models import *
from core.resolver import resolve_key
from media_processor.proto.generated import response_pb2


def pydantic_media_key_to_protobuf(pydantic_key: MediaKey) -> response_pb2.MediaKey:
    protobuf_key = response_pb2.MediaKey()
    protobuf_key.key = pydantic_key.key
    protobuf_key.bucket_name = pydantic_key.bucket_name
    protobuf_key.file_type = pydantic_key.file_type.value
    protobuf_key.content_type = pydantic_key.content_type.value
    protobuf_key.content_id = pydantic_key.content_id
    protobuf_key.media_id = str(pydantic_key.media_id)
    protobuf_key.media_type = pydantic_key.media_type
    if pydantic_key.media_extension is not None:
        protobuf_key.media_extension = pydantic_key.media_extension
    return protobuf_key


def pydantic_media_result_meta_to_protobuf(pydantic_meta: MediaResultMeta) -> response_pb2.MediaResultMeta:
    protobuf_meta = response_pb2.MediaResultMeta()
    protobuf_meta.meta.CopyFrom(pydantic_media_key_to_protobuf(pydantic_meta.meta))
    for key, value in pydantic_meta.format_keys.items():
        protobuf_meta.format_keys[key] = value
    return protobuf_meta


def pydantic_media_results_to_protobuf(pydantic_results: MediaResults) -> response_pb2.MediaResults:
    protobuf_results = response_pb2.MediaResults()
    for item in pydantic_results.results:
        protobuf_meta = pydantic_media_result_meta_to_protobuf(item)
        protobuf_results.results.append(protobuf_meta)
    return protobuf_results


def python_exception_to_protobuf(object, error: Exception) -> response_pb2.MediaResultsError:
    protobuf_results = response_pb2.MediaResultsError()
    error_objects = []

    input_object = response_pb2.FileMetaData()
    input_object.ParseFromString(object.value)

    resolved_key = resolve_key(input_object.key, input_object.bucket_name)
    proto_key = pydantic_media_key_to_protobuf(resolved_key)

    protobuf_error = response_pb2.MediaResultErrorMeta()
    protobuf_error.meta.CopyFrom(proto_key)
    protobuf_error.error_text = str(error)

    error_objects.append(protobuf_error)
    for obj in error_objects:
        protobuf_results.results.append(obj)

    return protobuf_results
