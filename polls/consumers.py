import json
from channels.generic.websocket import AsyncWebsocketConsumer

class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.host_name = self.scope['url_route']['kwargs']['hostName']
        self.group_name = f"polls_{self.host_name}"

        # Join the room group
        await self.channel_layer.group_add(
            self.group_name,
            self.channel_name
        )
        await self.accept()

    async def disconnect(self, close_code):
        # Leave the room group
        await self.channel_layer.group_discard(
            self.group_name,
            self.channel_name
        )

    async def receive(self, text_data):
        text_data_json = json.loads(text_data)
        message_type = text_data_json['type']
        message = text_data_json['message']

        # Send the message to the room group
        await self.channel_layer.group_send(
            self.group_name,
            {
                'type': 'quizMessage',
                'message_type': message_type,
                'message': message
            }
        )

    async def quizMessage(self, event):
        # Send the message to WebSocket clients
        await self.send(text_data=json.dumps({
            'type': event['message_type'],
            'message': event['message']
        }))
