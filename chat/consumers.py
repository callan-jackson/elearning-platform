"""
WebSocket handling for real-time chat.
Based on Django Channels patterns from lectures.
"""

import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.core.exceptions import ValidationError
import logging

from .models import ChatRoom, ChatMessage
from courses.models import Enrollment

logger = logging.getLogger(__name__)

MAX_MESSAGE_LENGTH = 2000


class ChatConsumer(AsyncWebsocketConsumer):
    """Handles WebSocket connections for chat rooms"""

    async def connect(self):
        """Handle WebSocket connection"""
        self.room_id = self.scope['url_route']['kwargs']['room_id']
        self.room_group_name = f'chat_{self.room_id}'
        self.user = self.scope['user']
        self.joined_group = False

        if not self.user.is_authenticated:  # Boot out unauthenticated users
            logger.warning(f"Unauthenticated connection attempt to room {self.room_id}")
            await self.close(code=4401)
            return

        if not await self.user_can_access_room():
            logger.warning(f"User {self.user.username} denied access to room {self.room_id}")
            await self.close(code=4403)
            return

        # Join the chat room group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        self.joined_group = True
        
        await self.accept()
        
        # Let everyone know someone joined
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'user_join',
                'user': self.user.username,
                'user_id': str(self.user.id)
            }
        )
        
        logger.info(f"User {self.user.username} connected to room {self.room_id}")
    
    async def disconnect(self, close_code):
        """Handle WebSocket disconnection"""
        if getattr(self, 'joined_group', False):
            # Tell everyone user is leaving
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'user_leave',
                    'user': self.user.username,
                    'user_id': str(self.user.id)
                }
            )
            
            # Leave the group
            await self.channel_layer.group_discard(
                self.room_group_name,
                self.channel_name
            )
            
            logger.info(f"User {self.user.username} disconnected from room {self.room_id}")
    
    async def receive(self, text_data):
        """Handle messages from WebSocket"""
        try:
            data = json.loads(text_data)
            message_type = data.get('type', 'message')
            
            if message_type == 'message':
                await self.handle_message(data)
            elif message_type == 'typing':
                await self.handle_typing(data)
        except json.JSONDecodeError:
            logger.error(f"Invalid JSON received from {self.user.username}")
        except Exception as e:
            logger.error(f"Error handling message from {self.user.username}: {str(e)}")
    
    async def handle_message(self, data):
        """Process and broadcast chat message"""
        message = data.get('message')

        if not isinstance(message, str):
            return

        message = message.strip()[:MAX_MESSAGE_LENGTH]

        if not message:
            return

        # Access can be revoked mid-session, so re-check before persisting
        if not await self.user_can_access_room():
            logger.warning(f"User {self.user.username} lost access to room {self.room_id}")
            await self.close(code=4403)
            return

        # Save message to database
        saved_message = await self.save_message(message)
        
        # Broadcast message to room group
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'chat_message',
                'message': message,
                'user': self.user.username,
                'user_id': str(self.user.id),
                'timestamp': saved_message.timestamp.isoformat(),
                'message_id': saved_message.id
            }
        )
    
    async def handle_typing(self, data):
        """Handle typing indicator"""
        is_typing = data.get('is_typing', False)
        
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'typing_indicator',
                'user': self.user.username,
                'user_id': str(self.user.id),
                'is_typing': is_typing
            }
        )
    
    # Event handlers for group messages
    async def chat_message(self, event):
        """Send chat message to WebSocket"""
        await self.send(text_data=json.dumps({
            'type': 'message',
            'message': event['message'],
            'user': event['user'],
            'user_id': event['user_id'],
            'timestamp': event['timestamp'],
            'message_id': event.get('message_id')
        }))
    
    async def user_join(self, event):
        """Send user join notification"""
        await self.send(text_data=json.dumps({
            'type': 'user_join',
            'user': event['user'],
            'user_id': event['user_id']
        }))
    
    async def user_leave(self, event):
        """Send user leave notification"""
        await self.send(text_data=json.dumps({
            'type': 'user_leave',
            'user': event['user'],
            'user_id': event['user_id']
        }))
    
    async def typing_indicator(self, event):
        """Send typing indicator"""
        # Don't send typing indicator to the user who is typing
        if event['user_id'] != str(self.user.id):
            await self.send(text_data=json.dumps({
                'type': 'typing',
                'user': event['user'],
                'user_id': event['user_id'],
                'is_typing': event['is_typing']
            }))
    
    @database_sync_to_async
    def user_can_access_room(self):
        """Check the connected user is allowed to take part in this room"""
        try:
            room = ChatRoom.objects.select_related('course').get(
                id=self.room_id,
                is_active=True
            )
        except (ChatRoom.DoesNotExist, ValidationError, ValueError):
            return False

        # Rooms without a course are private groups - membership is the only key
        if room.course is None:
            return room.participants.filter(pk=self.user.pk).exists()

        if room.course.teacher_id == self.user.pk:
            return True

        return Enrollment.objects.filter(
            student=self.user,
            course=room.course,
            is_active=True,
            is_blocked=False
        ).exists()

    @database_sync_to_async
    def save_message(self, content):
        """Save message to database"""
        room = ChatRoom.objects.get(id=self.room_id, is_active=True)
        message = ChatMessage.objects.create(
            room=room,
            sender=self.user,
            content=content
        )
        return message