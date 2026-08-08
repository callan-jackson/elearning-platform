"""
Tests for the chat WebSocket consumer.

These drive the consumer through Channels' WebsocketCommunicator against an
in-memory channel layer, so they exercise the real connect / broadcast / persist
paths without needing Redis. Each test wraps its async body with async_to_sync so
it runs under Django's standard test runner, and TransactionTestCase is used so
the consumer's threaded database writes are visible to the test.
"""

from asgiref.sync import async_to_sync
from channels.db import database_sync_to_async
from channels.routing import URLRouter
from channels.testing import WebsocketCommunicator
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.test import TransactionTestCase, override_settings

from chat.models import ChatMessage, ChatRoom
from chat.routing import websocket_urlpatterns

User = get_user_model()

IN_MEMORY_CHANNEL_LAYER = {
    'default': {'BACKEND': 'channels.layers.InMemoryChannelLayer'}
}


@override_settings(CHANNEL_LAYERS=IN_MEMORY_CHANNEL_LAYER)
class ChatConsumerTests(TransactionTestCase):
    """Behavioural tests for ChatConsumer."""

    def setUp(self):
        self.student = User.objects.create_user(
            username='student1', email='student1@test.com', password='pw', role='student'
        )
        self.other = User.objects.create_user(
            username='student2', email='student2@test.com', password='pw', role='student'
        )
        self.room = ChatRoom.objects.create(name='Course discussion')
        self.room.participants.add(self.student, self.other)

    def _connect(self, user):
        """Build a communicator for self.room with the given user in scope."""
        communicator = WebsocketCommunicator(
            URLRouter(websocket_urlpatterns),
            f"/ws/chat/{self.room.id}/",
        )
        # Bypass the auth middleware stack and inject the user directly.
        communicator.scope['user'] = user
        return communicator

    async def _receive_type(self, communicator, wanted, max_frames=5):
        """Read frames until one of the wanted type arrives (skips join/leave)."""
        for _ in range(max_frames):
            event = await communicator.receive_json_from()
            if event.get('type') == wanted:
                return event
        raise AssertionError(f"did not receive a '{wanted}' frame")

    def test_authenticated_user_can_connect(self):
        async_to_sync(self._authenticated_user_can_connect)()

    async def _authenticated_user_can_connect(self):
        communicator = self._connect(self.student)
        connected, _ = await communicator.connect()
        self.assertTrue(connected)

        # On connect the consumer announces the join to the room group.
        event = await communicator.receive_json_from()
        self.assertEqual(event['type'], 'user_join')
        self.assertEqual(event['user'], 'student1')

        await communicator.disconnect()

    def test_unauthenticated_connection_is_rejected(self):
        async_to_sync(self._unauthenticated_connection_is_rejected)()

    async def _unauthenticated_connection_is_rejected(self):
        communicator = self._connect(AnonymousUser())
        connected, _ = await communicator.connect()
        self.assertFalse(connected)

    def test_non_participant_connection_is_rejected(self):
        async_to_sync(self._non_participant_connection_is_rejected)()

    async def _non_participant_connection_is_rejected(self):
        outsider = await database_sync_to_async(User.objects.create_user)(
            username='outsider', email='outsider@test.com', password='pw', role='student'
        )
        communicator = self._connect(outsider)
        connected, _ = await communicator.connect()
        self.assertFalse(connected)

    def test_message_is_broadcast_and_persisted(self):
        async_to_sync(self._message_is_broadcast_and_persisted)()

    async def _message_is_broadcast_and_persisted(self):
        communicator = self._connect(self.student)
        connected, _ = await communicator.connect()
        self.assertTrue(connected)
        await communicator.receive_json_from()  # drain own user_join

        await communicator.send_json_to({'type': 'message', 'message': 'Hello everyone'})

        event = await communicator.receive_json_from()
        self.assertEqual(event['type'], 'message')
        self.assertEqual(event['message'], 'Hello everyone')
        self.assertEqual(event['user'], 'student1')

        saved = await database_sync_to_async(list)(
            ChatMessage.objects.filter(room=self.room, sender=self.student)
        )
        self.assertEqual(len(saved), 1)
        self.assertEqual(saved[0].content, 'Hello everyone')

        await communicator.disconnect()

    def test_message_reaches_other_participant(self):
        async_to_sync(self._message_reaches_other_participant)()

    async def _message_reaches_other_participant(self):
        sender = self._connect(self.student)
        receiver = self._connect(self.other)
        self.assertTrue((await sender.connect())[0])
        self.assertTrue((await receiver.connect())[0])

        await sender.send_json_to({'type': 'message', 'message': 'Hi room'})

        event = await self._receive_type(receiver, 'message')
        self.assertEqual(event['message'], 'Hi room')
        self.assertEqual(event['user'], 'student1')

        await sender.disconnect()
        await receiver.disconnect()
