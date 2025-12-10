from django.core.management.base import BaseCommand
from media.handlers.compositor import MediaCompositor


class Command(BaseCommand):
    def handle(self, *args, **options):
        compositor = MediaCompositor()
        compositor.run()

