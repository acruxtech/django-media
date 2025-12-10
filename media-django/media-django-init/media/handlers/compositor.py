

class MediaCompositor:
    handlers = []

    @classmethod
    def register(cls, handler_cls):
        cls.handlers.append(handler_cls)

    def run(self):
        # FIXME rewrite to subprocess
        for handler_cls in self.handlers:
            handler = handler_cls()
            handler.handle_event_loop()

