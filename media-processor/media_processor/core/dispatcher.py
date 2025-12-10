from core.resolver import resolve_key
from core.routing.routes import routes
from core.types.models import MediaResultMeta, MediaResults
from core.types.exceptions import IsFolder
from proto.generated import response_pb2


class Dispatcher:

    def __init__(self, event):
        self.records = []
        self.event = event
        self.preprocessed_records = []
        self.process_out: list[MediaResultMeta] = []

    def preprocess_record(self, record):
        value = record.value

        if not value:
            return

        proto_object = response_pb2.FileMetaData()
        proto_object.ParseFromString(value)
        key = proto_object.key
        bucket_name = proto_object.bucket_name
        try:
            media_meta_obj = resolve_key(key, bucket_name)
        except IsFolder:
            return
        self.preprocessed_records.append(media_meta_obj)

    def get_event_processor(self, media_meta_obj):
        return routes(media_meta_obj)

    def process_record(self, media_meta_obj):
        processor = self.get_event_processor(media_meta_obj)
        return processor.process()

    def dispatch(self):
        self.preprocess_record(self.event)
        for media_meta in self.preprocessed_records:
            format_keys = self.process_record(media_meta)
            result = MediaResultMeta(meta=media_meta, format_keys=format_keys)
            self.process_out.append(result)
        results = MediaResults(results=self.process_out)
        return results

    @classmethod
    def handle_event(cls, event):
        return cls(event).dispatch()
