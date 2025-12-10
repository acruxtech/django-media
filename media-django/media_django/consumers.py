import logging

from asgiref.sync import sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from channels.layers import get_channel_layer

from django.core.exceptions import ObjectDoesNotExist

logger = logging.getLogger('pymt.media_consumer')


class MediaStatusConsumer(AsyncJsonWebsocketConsumer):
    MAX_SUBSCRIPTIONS_PER_CONNECTION = 100
    allowed_functions = ("subscribe",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.channel_layer = None
        self.active_groups = set()

    async def connect(self):
        self.channel_layer = get_channel_layer()
        if self.channel_layer is None:
            logger.error("Channel layer is not configured.")
            await self.close()
            return

        user = self.scope['user']
        if user.is_anonymous:
            logger.info("Anonymous user tried to connect to a channel. Closing connection.")
            await self.close()
            return

        await self.accept()

    async def disconnect(self, close_code):
        if self.channel_layer and self.active_groups:
            for group_name in list(self.active_groups):
                try:
                    await self.channel_layer.group_discard(
                        group_name,
                        self.channel_name
                    )
                except Exception as e:
                    logger.error(f"Error leaving group {group_name} on disconnect: {e}")

            self.active_groups.clear()

    def _get_group_name(self, media_id: str, content_type: str, ) -> str:
        return f"media_events.processing.{content_type}.{media_id}"

    async def _get_django_object(self, media_content_type: str, object_id):
        from django.contrib.contenttypes.models import ContentType

        try:
            parts = media_content_type.split('__')
            if len(parts) != 2:
                return None

            app_label, model_name = parts

            content_content_type = await sync_to_async(ContentType.objects.get)(app_label=app_label, model=model_name)
            model_class = await sync_to_async(content_content_type.model_class)()
            if model_class is None:
                return None
            obj = await sync_to_async(model_class.objects.get)(pk=object_id)

            return obj

        except ObjectDoesNotExist:
            return None

    async def _action_subscribe(self, event: dict):
        response = {}

        media_id = event.get('media_id')
        media_content_type = event.get('media_content_type')

        if not media_id:
            response["error"] = {"code": 400, "message": "'media_id' is required."}
            await self.send_json(response)
            return

        obj = await self._get_django_object(media_content_type, media_id)
        if not obj:
            response["error"] = {"code": 404, "message": "unknown object"}
            await self.send_json(response)
            return
        uploaded_by = await sync_to_async(lambda: obj.uploaded_by)()
        if uploaded_by != self.scope['user']:
            response["error"] = {"code": 403, "message": "You have no right on this object"}
            await self.send_json(response)
            return

        content_type = await sync_to_async(lambda: obj.content_type)()
        app_label = await sync_to_async(lambda: content_type.app_label)()
        model = await sync_to_async(lambda: content_type.model)()
        content_path = f"{app_label}__{model}"

        if content_path is None:
            response["error"] = {"code": 400, "message": "'content_type' is required."}
            await self.send_json(response)
            return

        group_name = self._get_group_name(media_id, content_path)

        if len(self.active_groups) >= self.MAX_SUBSCRIPTIONS_PER_CONNECTION:
            logger.warning(
                f"Subscription limit ({self.MAX_SUBSCRIPTIONS_PER_CONNECTION}) "
                f"reached for channel {self.channel_name}. "
                f"Attempted to subscribe to {media_id}."
            )
            response["error"] = {
                "code": 429,
                "message": f"Subscription limit ({self.MAX_SUBSCRIPTIONS_PER_CONNECTION}) reached. Cannot subscribe to more groups."
            }
            await self.send_json(response)
            return

        if group_name in self.active_groups:
            response["error"] = {"code": 409, "message": f"Already subscribed to group {group_name}."}
            await self.send_json(response)
            return

        try:
            await self.channel_layer.group_add(
                group_name,
                self.channel_name
            )
            self.active_groups.add(group_name)
            response["status"] = "subscribed"
            response["group"] = f"{media_content_type}/{media_id}"
            response["message"] = f"Successfully subscribed to group {media_content_type}/{media_id}. Waiting for updates."
            await self.send_json(response)

        except Exception as e:
            logger.error(f"Error adding channel to group {media_content_type}/{media_id}: {e}")
            response["error"] = {"code": 500, "message": f"Failed to subscribe to group {media_content_type}/{media_id}."}
            await self.send_json(response)

    async def _action_unknown(self, action: str):
        response = {"error": {"code": 400, "message": f"Unknown action: {action}"}}
        await self.send_json(response)

    async def receive_json(self, event):
        response = {}

        action = event.get('action', None)

        if not action:
            response["error"] = {"code": 400, "message": "'action' parameter is required."}
            await self.send_json(response)
            return

        if action not in self.allowed_functions:
            await self._action_unknown(action)
            return

        try:
            action_func = getattr(self, f"_action_{action}")
            await action_func(event)
        except AttributeError:
            await self._action_unknown(action)

    async def status_update(self, event):
        group_name = event.get('group', 'unknown_group')
        if group_name not in self.active_groups:
            return

        message_data = event.get('message')

        if not message_data:
            return

        try:
            await self.send_json(message_data)
            if message_data.get('status') in ['processed']:
                if self.channel_layer and group_name in self.active_groups:
                    try:
                        await self.channel_layer.group_discard(
                            group_name,
                            self.channel_name
                        )
                        self.active_groups.discard(group_name)
                    except Exception as e:
                        logger.error(f"Error leaving group {group_name} after final message: {e}")

        except Exception as e:
            logger.error(f"Error sending message to client for group {group_name}: {e}")
            pass

    async def group_unsubscribe(self, event):
        group_to_leave = event.get('group_to_leave')

        if not group_to_leave:
            await self.send_json({
                "type": "error",
                "message": "Received incomplete unsubscribe command from server."
            })
            return

        await self.channel_layer.group_send(
            group_to_leave,
            {
                "type": "unsubscribe_notification",
                "message": event.get('message', "Processing complete. Updates stopped."),
                "group": group_to_leave,
            }
        )

        try:
            await self.channel_layer.group_discard(
                group_to_leave,
                self.channel_name
            )

            if hasattr(self, 'active_groups') and group_to_leave in self.active_groups:
                self.active_groups.remove(group_to_leave)

            await self.send_json({
                "type": "unsubscribed",
                "group": group_to_leave,
                "notification": "Upload time has expired",
            })

        except Exception as e:
            logger.error(f"Failed to discard channel {self.channel_name} from group {group_to_leave}:")
            await self.send_json({
                "type": "error",
                "group": group_to_leave,
                "message": f"Failed to unsubscribe from group {group_to_leave} on server side."
            })
