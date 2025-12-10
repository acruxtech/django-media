import os
import logging
import threading

from django.apps import AppConfig
from django.conf import settings as django_settings

from core.consumer_manager import MediaConsumerManager


logger = logging.getLogger("media_processor.autostart")


class MediaProcessorConfig(AppConfig):
    name = "media_processor"
    verbose_name = "Media Processor"

    _started = False

    def ready(self):
        if os.environ.get("RUN_MAIN") == "true" and self._started:
            return
        if self._started:
            return
        self._started = True

        processes = getattr(django_settings, "MEDIA_CONSUMER_PROCESSES", 0)
        if not processes or processes < 1:
            return

        manager = MediaConsumerManager(processes=processes)
        t = threading.Thread(target=manager.run, name="media-consumer-manager", daemon=True)
        t.start()
        logger.info(f"Media consumer autostarted with {processes} processes")
