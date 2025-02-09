import json
from channels.generic.websocket import AsyncWebsocketConsumer
from asgiref.sync import sync_to_async
from urllib.parse import parse_qs

class ChatConsumer(AsyncWebsocketConsumer):
    guestCounter = 1
    user = {}
    allow_guests = True  # Default: Guests are allowed

    async def connect(self):
        from polls.models import Messages, MessageResponse

        queryParam = parse_qs(self.scope['query_string'].decode())
        self.user_type = queryParam.get("type", ["student"])[0]

        self.host_name = self.scope['url_route']['kwargs']['hostName']
        self.group_name = f"polls_{self.host_name}"

        self.username = ""

        if self.user_type == "student":
            if self.scope["user"].is_authenticated:
                self.username = self.scope["user"].username
            else:
                # Check if guests are allowed
                if not ChatConsumer.allow_guests:
                    # **Send redirect instruction before closing**
                    await self.accept()  # Accept connection so we can send a message
                    await self.send(text_data=json.dumps({
                        'type': 'redirect',
                        'url': '/home/'  # Redirect to home page
                    }))
                    await self.close()
                    return  # Stop further execution

                self.username = 'guest' + str(ChatConsumer.guestCounter)
                ChatConsumer.guestCounter += 1

            if self.group_name in ChatConsumer.user:
                ChatConsumer.user[self.group_name].append(self.username)
            else:
                ChatConsumer.user[self.group_name] = [self.username]

        elif self.user_type == "teacher":
            self.username = self.scope["user"].username

        else:
            ChatConsumer.user[self.group_name] = []

        # Join WebSocket Group
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()  # Ensure connection is accepted before sending messages

        # Send guest permission status
        await self.send(text_data=json.dumps({
            'type': 'guestStatus',
            'allow_guests': ChatConsumer.allow_guests
        }))

        # Send previous questions and responses
        questions = await sync_to_async(list)(Messages.objects.filter(host_name=self.host_name))
        responses = await sync_to_async(list)(MessageResponse.objects.filter(question__host_name=self.host_name))

        for question in questions:
            await self.send(text_data=json.dumps({
                'type': 'question',
                'message': question.text,
                'isLatex': question.isLatex,
                'created_at': str(question.created_at)
            }))

        for response in responses:
            await self.send(text_data=json.dumps({
                'type': 'response',
                'message': response.text,
                'created_at': str(response.created_at)
            }))

        # Update active students
        await self.channel_layer.group_send(self.group_name, {'type': 'studentUpdateMessage'})


    async def disconnect(self, close_code):
        if self.group_name in ChatConsumer.user and self.username in ChatConsumer.user[self.group_name]:
            if self.user_type == "student":
                ChatConsumer.user[self.group_name].remove(self.username)

            await self.channel_layer.group_discard(self.group_name, self.channel_name)
            await self.channel_layer.group_send(self.group_name, {'type': 'studentUpdateMessage'})


    async def receive(self, text_data):
        from polls.models import Messages, MessageResponse
        text_data_json = json.loads(text_data)
        message_type = text_data_json['type']

        if message_type == "toggleGuestAccess":
            ChatConsumer.allow_guests = text_data_json['allow_guests']
            await self.channel_layer.group_send(self.group_name, {
                'type': 'guestStatusMessage',
                'allow_guests': ChatConsumer.allow_guests
            })
            return
        
        # Handle clearing questions
        if message_type == "clearQuestions":
            await sync_to_async(Messages.objects.filter(host_name=self.host_name).delete)()
            await self.channel_layer.group_send(self.group_name, {
                "type": "clearQuestionsMessage"
            })
            return  

        # Handle clearing responses
        if message_type == "clearResponses":
            await sync_to_async(MessageResponse.objects.filter(question__host_name=self.host_name).delete)()
            await self.channel_layer.group_send(self.group_name, {
                "type": "clearResponsesMessage"
            })
            return 
        
        message = text_data_json['message']
        sender = self.username
        formattedMessage = f"{sender}: {message}"

        if message_type == "question":
            await sync_to_async(Messages.objects.create)(
                host_name=self.host_name,
                text=formattedMessage,
                isLatex=text_data_json.get('isLatex', False)
            )
        elif message_type == "response":
            latest_question = await sync_to_async(Messages.objects.filter(host_name=self.host_name).last)()
            if latest_question:
                await sync_to_async(MessageResponse.objects.create)(
                    question=latest_question,
                    text=formattedMessage,
                )

        await self.channel_layer.group_send(self.group_name, {
            'type': 'quizMessage',
            'message_type': message_type,
            'message': formattedMessage,
            'isLatex': text_data_json.get('isLatex', False)
        })


    async def quizMessage(self, event):
        await self.send(text_data=json.dumps({
            'type': event['message_type'],
            'message': event['message'],
            'isLatex': event.get('isLatex', False)
        }))


    async def studentUpdateMessage(self, event):
        await self.send(text_data=json.dumps({
            'type': 'studentUpdate',
            'map': ChatConsumer.user.get(self.group_name, [])
        }))


    async def guestStatusMessage(self, event):
        await self.send(text_data=json.dumps({
            'type': 'guestStatus',
            'allow_guests': event['allow_guests']
        }))

    async def clearQuestionsMessage(self, event):
        await self.send(text_data=json.dumps({
            "type": "clearQuestions"
        }))

    async def clearResponsesMessage(self, event):
        await self.send(text_data=json.dumps({
            "type": "clearResponses"
        }))

