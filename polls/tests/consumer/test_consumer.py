from channels.testing import WebsocketCommunicator
from channels.routing import ProtocolTypeRouter, URLRouter
from django.test import TransactionTestCase, TestCase
from polls.routing import websocket_urlpatterns
from polls.views import authorisedHosts,selectedQuiz
from poll_monkey.asgi import application
from asgiref.sync import sync_to_async

from polls.models import User


class ChatConsumerTest(TransactionTestCase):
    fixtures = [
        'polls/tests/fixtures/default_users.json',
        'polls/tests/fixtures/default_quizzes.json'
    ]

    def setUp(self):
        self.user = User.objects.get(username='janedoe')
        self.student = User.objects.get(username='johndoe')
        self.host_name = self.user.username
        self.application = ProtocolTypeRouter({
            "websocket": URLRouter(websocket_urlpatterns)
        })
        authorisedHosts.append(self.host_name)
        selectedQuiz[self.user.username] = 2

    async def test_student_connection(self):
        from polls.consumers import ChatConsumer
        ChatConsumer.allow_guests = True
        communicator = WebsocketCommunicator(application, f"/ws/polls/{self.host_name}/?type=student")
        connected, _ = await communicator.connect()
        self.assertTrue(connected)
        response = await communicator.receive_json_from()
        self.assertEqual(response["type"], "username")
        await communicator.disconnect()

    
    async def test_teacher_connection(self):
        await sync_to_async(self.client.login)(username=self.user.username, password=self.user.password)
        communicator = WebsocketCommunicator(application, f"/ws/polls/{self.host_name}/?type=teacher")
        connected, _ = await communicator.connect()
        self.assertTrue(connected)
        response = await communicator.receive_json_from()
        self.assertEqual(response["type"], "username")
        await communicator.disconnect()
    
    
    
    async def test_guest_access_restriction(self):
        from polls.consumers import ChatConsumer
        ChatConsumer.allow_guests = False
        communicator = WebsocketCommunicator(application, f"/ws/polls/{self.host_name}/?type=student")
        connected, _ = await communicator.connect()
        response = await communicator.receive_json_from()
        self.assertEqual(response["type"], "redirect")
        await communicator.disconnect()
    
    async def test_answer_submission(self):
        communicator = WebsocketCommunicator(application, f"/ws/polls/{self.host_name}/?type=student")
        await communicator.connect()
        
        await communicator.send_json_to({
            "type": "answerSelection", 
            "question": "Sample Question", 
            "selected_option": "1", 
            "username": "testuser"
        })

        response = await communicator.receive_json_from()

        while response["type"] != "updatingCounts":
            response = await communicator.receive_json_from()

        self.assertEqual(response["type"], "updatingCounts")
        await communicator.disconnect()
