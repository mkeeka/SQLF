import json

from channels.generic.websocket import AsyncWebsocketConsumer



class ChatConsumer(AsyncWebsocketConsumer):
    
    currentConnections = {}
    
    async def connect(self):
        self.host_name = self.scope['url_route']['kwargs']['hostName']
        self.group_name = f"polls_{self.host_name}"
        if self.group_name not in ChatConsumer.currentConnections:
            ChatConsumer.currentConnections[self.group_name] = 0

        ChatConsumer.currentConnections[self.group_name] += 1
        await self.channel_layer.group_add(
            self.group_name,
            self.channel_name
        )
        print(ChatConsumer.currentConnections)
        await self.accept()
        
    
    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(
            self.group_name,
            self.channel_name
        )

    # async def receive(self, text_data):
    #     textDataJson = json.loads(text_data)
    #     message = textDataJson['message']
    #     await self.channel_layer.group_send(
    #         self.group_name,
    #         {
    #             'type':'quizMessage',
    #             'message':message
    #         }
    #     )

    async def receive(self, text_data):
        text_data_json = json.loads(text_data)
        message = text_data_json['message']
        await self.channel_layer.group_send(
            self.group_name,
            {
                'type': 'quizMessage',
                'message': message
            }
        )


    async def quizMessage(self, event):
        await self.send(text_data=json.dumps({
            'message': event['message']
        }))