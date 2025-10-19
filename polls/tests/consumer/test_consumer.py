from channels.testing import WebsocketCommunicator
from channels.routing import ProtocolTypeRouter, URLRouter
from django.test import TransactionTestCase
from polls.routing import websocket_urlpatterns
from polls.views import authorisedHosts,selectedQuiz
from poll_monkey.asgi import application
from asgiref.sync import sync_to_async
from polls.consumers import ChatConsumer
from polls.utils.redis_store import RedisStore


from polls.models import User


class ChatConsumerTest(TransactionTestCase):
    reset_sequences = True
    fixtures = [
        'polls/tests/fixtures/default_users.json',
        'polls/tests/fixtures/default_quizzes.json'
    ]
    async def asyncTearDown(self):
        await RedisStore.close()

    def setUp(self):
        self.user = User.objects.get(username='janedoe')
        self.student = User.objects.get(username='johndoe')
        self.host_name = 'janedoe'
        self.application = ProtocolTypeRouter({
            "websocket": URLRouter(websocket_urlpatterns)
        })
        authorisedHosts.append(self.host_name)
        selectedQuiz[self.user.username] = 2  # Example quiz ID

    def tearDown(self):
        authorisedHosts.clear()
        selectedQuiz.clear()
        self.client.logout()
        self.client.cookies.clear()
        ChatConsumer.user.clear()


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
        await sync_to_async(self.client.logout)()
        await sync_to_async(self.client.cookies.clear)()
        
    
    
    async def test_guest_access_restriction(self):
        from polls.consumers import ChatConsumer
        ChatConsumer.allow_guests = False
        communicator = WebsocketCommunicator(application, f"/ws/polls/{self.host_name}/?type=student")
        connected, _ = await communicator.connect()
        response = await communicator.receive_json_from()
        print(f"response: ---> {response}")
        self.assertEqual(response["type"], "redirect")
        await communicator.disconnect()
        
    
    async def test_answer_submission(self):
        communicator = WebsocketCommunicator(application, f"/ws/polls/{self.host_name}/?type=student")
        await communicator.connect()
        
        await communicator.send_json_to({
            "type": "answerSelection", 
            "question": "What is 2 + 2?",
            "question_type": "MCQ",
            "selected_option": "2", 
            "username": "testuser"
        })

        response = await communicator.receive_json_from()

        while response["type"] != "updateCounts":
            response = await communicator.receive_json_from()

        self.assertEqual(response["type"], "updateCounts")
        await communicator.disconnect()

    async def test_ban_user(self):
        """Test that a teacher can ban a student and the student gets redirected."""
        # First connect as teacher
        await sync_to_async(self.client.login)(username=self.user.username, password=self.user.password)
        teacher_communicator = WebsocketCommunicator(
            application, f"/ws/polls/{self.host_name}/?type=teacher"
        )
        await teacher_communicator.connect()
        await teacher_communicator.receive_json_from()  # Skip initial username message

        # Connect as student
        student_communicator = WebsocketCommunicator(
            application, f"/ws/polls/{self.host_name}/?type=student"
        )
        await student_communicator.connect()
        student_response = await student_communicator.receive_json_from()  # Username message
        student_name = student_response.get("username")

        # Teacher bans the student
        await teacher_communicator.send_json_to({
            "type": "banUser",
            "username": student_name
        })

        # Wait for student to receive ban message (redirect)
        student_ban_response = await student_communicator.receive_json_from()
        while student_ban_response.get("type") != "redirectSingle" and student_ban_response.get("type") != "redirect":
            student_ban_response = await student_communicator.receive_json_from()

        self.assertIn(student_ban_response["type"], ["redirectSingle", "redirect"])
        self.assertEqual(student_ban_response.get("url", ""), "/home/")

        await teacher_communicator.send_json_to({
            "type": "unbanUser",
            "username": student_name
        })

        student_ban_response = await student_communicator.receive_json_from()
        while student_ban_response.get("type") != "studentUpdateMessage" and student_ban_response.get("type") != "studentUpdate":
            student_ban_response = await student_communicator.receive_json_from()

        self.assertIn(student_ban_response["type"], ["studentUpdateMessage","studentUpdate"])

        # Clean up
        await teacher_communicator.disconnect()
        await student_communicator.disconnect()
        await sync_to_async(self.client.logout)()


    async def test_written_selection(self):
        from polls.models.Quiz import  WrittenQuestion
        from polls.models import Quiz

        quiz = await Quiz.objects.aget(title="Sample Quiz")

        # Create and save the written question asynchronously
        written_question = WrittenQuestion(
            quiz=quiz,
            text="Explain the water cycle in detail.",
            question_type='WRITTEN',
            is_latex=False,
            answer="The water cycle describes how water evaporates, forms clouds, and returns as precipitation."
        )

        # Saving the question with async save
        await written_question.asave()
                
        await sync_to_async(self.client.login)(username=self.user.username, password=self.user.password)
        teacher_communicator = WebsocketCommunicator(
            application, f"/ws/polls/{self.host_name}/?type=teacher"
        )
        await teacher_communicator.connect()
        await teacher_communicator.receive_json_from()  # Skip initial username message

        await teacher_communicator.send_json_to({
            "type": "answerSelection",
            "question":"Explain the water cycle in detail.",
            "selected_option": 1,
            "question_type":"WRITTEN",
            "username": "tempStudent"
        })


        response = await teacher_communicator.receive_json_from()
        while response.get("type") != "updateWrittenAnswersMessage" and response.get("type") != "updateWrittenAnswers":
            response = await teacher_communicator.receive_json_from()

        self.assertIn(response["type"], ["updateWrittenAnswersMessage", "updateWrittenAnswers"])

        # Clean up
        await teacher_communicator.disconnect()
        await sync_to_async(self.client.logout)()


    async def test_navigation_between_questions(self):
        """Test that a teacher can navigate between questions."""
        # Login as teacher
        await sync_to_async(self.client.login)(username=self.user.username, password=self.user.password)
        teacher_communicator = WebsocketCommunicator(
            application, f"/ws/polls/{self.host_name}/?type=teacher"
        )
        await teacher_communicator.connect()
        await teacher_communicator.receive_json_from()  # Skip initial username message
        
        # Get initial quiz question
        initial_question = await teacher_communicator.receive_json_from()
        while initial_question.get("type") != "qANDa":
            initial_question = await teacher_communicator.receive_json_from()
        
        initial_q_data = initial_question.get("qData")
        
        # Navigate to next question
        await teacher_communicator.send_json_to({
            "type": "nextQuestion"
        })
        
        # Get next question
        next_question = await teacher_communicator.receive_json_from()
        while next_question.get("type") != "qANDa":
            next_question = await teacher_communicator.receive_json_from()
        
        next_q_data = next_question.get("qData")
        
        # Verify it's a different question
        self.assertNotEqual(initial_q_data, next_q_data)
        
        # Navigate back to previous question
        await teacher_communicator.send_json_to({
            "type": "prevQuestion"
        })
        
        # Get previous question
        prev_question = await teacher_communicator.receive_json_from()
        while prev_question.get("type") != "qANDa":
            prev_question = await teacher_communicator.receive_json_from()
        
        prev_q_data = prev_question.get("qData")
        
        # Verify we're back to the initial question
        self.assertEqual(initial_q_data, prev_q_data)
        
        # Clean up
        await teacher_communicator.disconnect()
        await sync_to_async(self.client.logout)()

    async def test_show_correct_answer(self):
        """Test that a teacher can show correct answers."""
        # Login as teacher
        await sync_to_async(self.client.login)(username=self.user.username, password=self.user.password)
        teacher_communicator = WebsocketCommunicator(
            application, f"/ws/polls/{self.host_name}/?type=teacher"
        )
        await teacher_communicator.connect()
        await teacher_communicator.receive_json_from()  # Skip initial username message
        
        # Get quiz question
        await teacher_communicator.receive_json_from()  # Wait for question data
        
        # Toggle display of correct answer
        await teacher_communicator.send_json_to({
            "type": "showCorrectAnswer"
        })
        
        # Receive correct answer message
        correct_answer_response = await teacher_communicator.receive_json_from()
        while correct_answer_response.get("type") != "showCorrectAnswer":
            correct_answer_response = await teacher_communicator.receive_json_from()
        
        self.assertEqual(correct_answer_response["type"], "showCorrectAnswer")
        self.assertTrue(correct_answer_response["showAnswer"])
        self.assertIsNotNone(correct_answer_response.get("correctAnswer"))
        
        # Toggle again to hide correct answer
        await teacher_communicator.send_json_to({
            "type": "showCorrectAnswer"
        })
        
        # Receive hide correct answer message
        hide_answer_response = await teacher_communicator.receive_json_from()
        while hide_answer_response.get("type") != "showCorrectAnswer":
            hide_answer_response = await teacher_communicator.receive_json_from()
        
        self.assertEqual(hide_answer_response["type"], "showCorrectAnswer")
        self.assertFalse(hide_answer_response["showAnswer"])
        
        # Clean up
        await teacher_communicator.disconnect()
        await sync_to_async(self.client.logout)()


    async def test_duplicate_login_prevention(self):
        """Test that duplicate logins are prevented."""
        # Connect first instance
        await sync_to_async(self.client.login)(username=self.user.username, password=self.user.password)
        communicator1 = WebsocketCommunicator(application, f"/ws/polls/{self.host_name}/?type=teacher")
        await communicator1.connect()
        response1 = await communicator1.receive_json_from()
        username = response1.get("username")
        
        # Try to connect with same username
        ChatConsumer.user[f"polls_{self.host_name}"] = [username]
        
        communicator2 = WebsocketCommunicator(application, f"/ws/polls/{self.host_name}/?type=teacher")
        await communicator2.connect()
        response2 = await communicator2.receive_json_from()
        
        # Should be redirected
        self.assertEqual(response2["type"], "redirect")
        self.assertEqual(response2["url"], "/home/")
        
        # Clean up
        await communicator1.disconnect()
        await communicator2.disconnect()
        await sync_to_async(self.client.logout)()
