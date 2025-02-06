import json
from channels.generic.websocket import AsyncWebsocketConsumer
from asgiref.sync import sync_to_async
from urllib.parse import parse_qs

class ChatConsumer(AsyncWebsocketConsumer):
    guestCounter = 1
    user = {}

    async def connect(self):
        from polls.models import Messages, MessageResponse

        queryParam = parse_qs(self.scope['query_string'].decode())
        self.user_type = queryParam.get("type",["student"])[0]

        self.host_name = self.scope['url_route']['kwargs']['hostName']
        self.group_name = f"polls_{self.host_name}"

        ##adds students to active students
        self.username = ""
        if self.user_type == "student":
            self.username = 'guest' + str(ChatConsumer.guestCounter)
            ChatConsumer.guestCounter = ChatConsumer.guestCounter + 1
            if self.group_name in ChatConsumer.user:
                ChatConsumer.user[self.group_name].append(self.username)
            else:
                ChatConsumer.user[self.group_name] = []
                ChatConsumer.user[self.group_name].append(self.username)
        else:
            ChatConsumer.user[self.group_name] = []

        # Join the room group
        await self.channel_layer.group_add(
            self.group_name,
            self.channel_name
        )
        await self.accept()

        # Load existing questions and responses
        questions = await sync_to_async(list)(Messages.objects.filter(host_name=self.host_name))
        responses = await sync_to_async(list)(MessageResponse.objects.filter(question__host_name=self.host_name))

        # Send all previous questions to the connected client
        for question in questions:
            await self.send(text_data=json.dumps({
                'type': 'question',
                'message': question.text,
                'isLatex': question.isLatex,
                'created_at': str(question.created_at)
            }))

        # Send all previous responses to the connected client
        for response in responses:
            await self.send(text_data=json.dumps({
                'type': 'response',
                'message': response.text,
                'isLatex': response.isLatex,
                'created_at': str(response.created_at)
            }))
            
        await self.channel_layer.group_send(
            self.group_name,
            {
                'type': 'studentUpdateMessage'
            }
        )


    async def disconnect(self, close_code):
        from polls.views import authorisedHosts
        
        # Leave the room group
        if self.user_type == "student":
            try:
                ChatConsumer.user[self.group_name].remove(self.username)
            except ValueError:
                pass

        await self.channel_layer.group_discard(
            self.group_name,
            self.channel_name
        )

        await self.channel_layer.group_send(
            self.group_name,
            {
                'type': 'studentUpdateMessage'
            }
        )
        if self.user_type == 'teacher':
            try:
                authorisedHosts.remove(self.host_name)
            except Exception as e:
                pass

        

    async def receive(self, text_data):
        from polls.models import Messages, MessageResponse
        text_data_json = json.loads(text_data)
        message_type = text_data_json['type']
        message = text_data_json['message']

        if message_type == "question":
            # Save the question to the database
            question = await sync_to_async(Messages.objects.create)(
                host_name=self.host_name,
                text=message,
                isLatex=text_data_json['isLatex']
            )
        elif message_type == "response":
            # Find the latest question to associate the response with
            latest_question = await sync_to_async(Messages.objects.filter(host_name=self.host_name).last)()
            if latest_question:
                await sync_to_async(MessageResponse.objects.create)(
                    question=latest_question,
                    text=message,
                    isLatex=text_data_json['isLatex']
                )

        # Broadcast the message to the room group
        await self.channel_layer.group_send(
            self.group_name,
            {
                'type': 'quizMessage',
                'message_type': message_type,
                'isLatex': text_data_json['isLatex'],
                'message': message
            }
        )

    async def quizMessage(self, event):
        # Send the message to WebSocket clients
        await self.send(text_data=json.dumps({
            'type': event['message_type'],
            'message': event['message'],
            'isLatex': event['isLatex']
        }))

    async def studentUpdateMessage(self, event):
        await self.send(text_data=json.dumps({
            'type': 'studentUpdate',
            'map': ChatConsumer.user.get(self.group_name, [])
        }))
