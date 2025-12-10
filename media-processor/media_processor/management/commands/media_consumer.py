import logging
import threading

from django.core.management.base import BaseCommand

from core.consumer_manager import MediaConsumerManager


class Command(BaseCommand):
    help = "Run Kafka media consumer with N worker processes"

    def add_arguments(self, parser):
        parser.add_argument(
            "--processes",
            type=int,
            default=5,
            help="Number of processes to run in parallel.",
        )

    def handle(self, *args, **options):
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        )
        num_processes = options.get("processes", 1)

        manager = MediaConsumerManager(processes=num_processes)
        t = threading.Thread(target=manager.run, name="media-consumer-manager", daemon=False)
        t.start()
        t.join() 
