from typing import TypeVar


QueueType = TypeVar('QueueType')
ProcessorType = TypeVar('ProcessorType')


class MediaHandlerBase:

    queue_cls: type[QueueType] = None
    processor_cls: type[ProcessorType] = None

    def get_queue_cls(self) -> type[QueueType]:
        assert self.queue_cls is not None
        return self.queue_cls

    def get_processor_cls(self) -> type[ProcessorType]:
        assert self.processor_cls is not None
        return self.processor_cls

    def __init__(self):
        self._queue_cls = self.get_queue_cls()
        self._queue: QueueType = self._queue_cls()
        self._processor_cls = self.get_processor_cls()

    def handle_event_loop(self):
        while True:
            event = self._queue.get_event()
            processor = self._processor_cls(event)
            processor.process_event()
            self._queue.delete_event(event)


