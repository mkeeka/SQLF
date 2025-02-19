import json
from channels.generic.websocket import AsyncWebsocketConsumer
from asgiref.sync import sync_to_async
from urllib.parse import parse_qs
import asyncio

class ChatConsumer(AsyncWebsocketConsumer):
    guestCounter = 1
    user = {}
    allow_guests = True  # Default: Guests are allowed
    localSelectedQuiz = {}
    allActiveQuizzes = {}
    currentQuestionIndex = 0
    student_answers = {}  # Tracks counts of each option
    student_selections = {}  # Tracks each student's last selected option
    showCorrectAnswer = False # Default to no able to see


    async def connect(self):
        from polls.models import Messages, MessageResponse
        from polls.views import selectedQuiz
        ChatConsumer.localSelectedQuiz = selectedQuiz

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
            self.currentQuestionIndex = 0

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

        if self.user_type == 'teacher':
            asyncio.create_task(self.loadQuiz())
            
        elif self.user_type == 'student':
            try:
                myQuiz = ChatConsumer.allActiveQuizzes[self.host_name]
                currentQuestion = list(myQuiz)[self.currentQuestionIndex]
                await self.send(text_data=json.dumps({
                    'type':'qANDa',
                    'qData': currentQuestion,
                    'aData': myQuiz[currentQuestion],
                }))
            except Exception:
                pass

        # # Send previous questions and responses
        # questions = await sync_to_async(list)(Messages.objects.filter(host_name=self.host_name))
        # responses = await sync_to_async(list)(MessageResponse.objects.filter(question__host_name=self.host_name))

        # for question in questions:
        #     await self.send(text_data=json.dumps({
        #         'type': 'question',
        #         'message': question.text,
        #         'isLatex': question.isLatex,
        #         'created_at': str(question.created_at)
        #     }))

        # for response in responses:
        #     await self.send(text_data=json.dumps({
        #         'type': 'response',
        #         'message': response.text,
        #         'created_at': str(response.created_at)
        #     }))
        

        # Update active students
        await self.channel_layer.group_send(self.group_name, {'type': 'studentUpdateMessage'})

    async def loadQuiz(self):
        from polls.models.Quiz import Quiz, Question
        try:
            chosenQuiz = ChatConsumer.localSelectedQuiz[self.host_name]
            questions_data = await sync_to_async(
                lambda: list(Question.objects.filter(quiz_id=chosenQuiz)
                            .values("text", "option_1", "option_2", "option_3", "option_4", "correct_option"))
            )()

            qAndA = {
                q["text"]: [
                    str(q["option_1"]),
                    str(q["option_2"]),
                    str(q["option_3"]),
                    str(q["option_4"]),
                    int(q["correct_option"]),
                ]
                for q in questions_data
            }

            ChatConsumer.allActiveQuizzes[self.host_name] = qAndA
            await self.sendQuizInformation()
        except:       
            print("Error loading quiz") 

    async def sendQuizInformation(self):
        myQuiz = ChatConsumer.allActiveQuizzes[self.host_name]
        currentQuestion = list(myQuiz)[self.currentQuestionIndex]
        await self.channel_layer.group_send(self.group_name,{
            'type':'qANDa',
            'qData': currentQuestion,
            'aData': myQuiz[currentQuestion],
        })

    async def disconnect(self, close_code):
        from polls.views import authorisedHosts
        if self.user_type == 'teacher' and self.host_name in authorisedHosts:
            authorisedHosts.remove(self.host_name)
            
        if self.group_name in ChatConsumer.user and self.username in ChatConsumer.user[self.group_name]:
            if self.user_type == "student":
                ChatConsumer.user[self.group_name].remove(self.username)

            await self.channel_layer.group_discard(self.group_name, self.channel_name)
            await self.channel_layer.group_send(self.group_name, {'type': 'studentUpdateMessage'})

    async def receive(self, text_data):
        from polls.models import Messages, MessageResponse, User
        text_data_json = json.loads(text_data)
        message_type = text_data_json['type']
        
        if message_type == "answerSelection":         
            question_text = text_data_json["question"]
            selected_option = text_data_json["selected_option"]
            username = self.scope['user'].username

            # Initialize dictionaries if they do not exist
            if question_text not in self.student_answers:
                self.student_answers[question_text] = {"1": 0, "2": 0, "3": 0, "4": 0}


            if username not in self.student_selections:
                self.student_selections[username] = {}

            #Get the students previous answer
            previous_answer = self.student_selections.get(username, {}).get(question_text, None)

            # Decrement the previous selection count
            if previous_answer is not None:
                self.student_answers[question_text][previous_answer] = max(0, self.student_answers[question_text][previous_answer] - 1)

            # Increment new selection count
            if selected_option in self.student_answers.get(question_text, {}):
                self.student_answers[question_text][selected_option] += 1
           

            # Update student's latest answer
            self.student_selections[username][question_text] = selected_option

            await self.updateAnswerCounts(question_text)

        elif message_type == "showCorrectAnswer" and self.scope["user"].role == User.Role.TEACHER:
            self.showCorrectAnswer = not self.showCorrectAnswer 

            myQuiz = ChatConsumer.allActiveQuizzes[self.host_name]
            currentQuestion = list(myQuiz)[self.currentQuestionIndex]
            questionData = myQuiz[currentQuestion]  

            correctAnswerIndex = questionData[-1]  
            correctAnswer = questionData[correctAnswerIndex - 1]  

            await self.channel_layer.group_send(self.group_name, {
                'type': 'displayCorrectAnswer',
                'showAnswer': self.showCorrectAnswer,
                'question': currentQuestion,
                'correctAnswer': correctAnswer,
                'correctIndex': correctAnswerIndex
            })
   

        elif message_type == "nextQuestion" and self.scope["user"].role == User.Role.TEACHER:
            myQuiz = ChatConsumer.allActiveQuizzes[self.host_name]
            currentQuizLength = len(list(myQuiz))

            self.currentQuestionIndex = (self.currentQuestionIndex + 1) % currentQuizLength
            await self.sendQuizInformation()
            return

        elif message_type == "prevQuestion" and self.scope["user"].role == User.Role.TEACHER:
            myQuiz = ChatConsumer.allActiveQuizzes[self.host_name]
            currentQuizLength = len(list(myQuiz))

            self.currentQuestionIndex = (self.currentQuestionIndex - 1) % currentQuizLength
            await self.sendQuizInformation()
            return

        elif message_type == "toggleGuestAccess" and self.scope["user"].role == User.Role.TEACHER:
            ChatConsumer.allow_guests = text_data_json['allow_guests']
            await self.channel_layer.group_send(self.group_name, {
                'type': 'guestStatusMessage',
                'allow_guests': ChatConsumer.allow_guests
            })
            return
        

        """Stuff below heere is for the messages"""
        # elif message_type == "clearQuestions" and self.scope["user"].role == User.Role.TEACHER:
        #     await sync_to_async(Messages.objects.filter(host_name=self.host_name).delete)()
        #     await self.channel_layer.group_send(self.group_name, {
        #         "type": "clearQuestionsMessage"
        #     })
        #     return  

        # elif message_type == "clearResponses" and self.scope["user"].role == User.Role.TEACHER:
        #     await sync_to_async(MessageResponse.objects.filter(question__host_name=self.host_name).delete)()
        #     await self.channel_layer.group_send(self.group_name, {
        #         "type": "clearResponsesMessage"
        #     })
        #     return    
            
        # message = text_data_json['message']
        # sender = self.username
        # formattedMessage = f"{sender}: {message}"

        # if message_type == "question":
        #     await sync_to_async(Messages.objects.create)(
        #         host_name=self.host_name,
        #         text=formattedMessage,
        #         isLatex=text_data_json.get('isLatex', False)
        #     )
        # elif message_type == "response":
        #     latest_question = await sync_to_async(Messages.objects.filter(host_name=self.host_name).last)()
        #     if latest_question:
        #         await sync_to_async(MessageResponse.objects.create)(
        #             question=latest_question,
        #             text=formattedMessage,
        #         )

        # await self.channel_layer.group_send(self.group_name, {
        #     'type': 'quizMessage',
        #     'message_type': message_type,
        #     'message': formattedMessage,
        #     'isLatex': text_data_json.get('isLatex', False)
        # })


    async def qANDa(self,event):
        await self.send(text_data=json.dumps({
            'type': 'qANDa',
            'qData': event['qData'],
            'aData': event['aData'],
        }))
    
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

    async def updateAnswerCounts(self, question_text):   
        values_list = list(self.student_answers[question_text].values())

        option1, option2, option3, option4 = values_list[:4]  
        answerArray = [option1, option2, option3, option4]
        total_answers = sum(answerArray)

        await self.channel_layer.group_send(self.group_name, {
            'type': 'updateCounts',  
            'question': question_text,
            'answer_counts': total_answers,  # Total number of answers
            'student_answers': answerArray  # Array with counts for each option
        })

    async def updateCounts(self, event):
        await self.send(text_data=json.dumps({
            'type': 'updatingCounts',
            'question': event["question"],
            'answer_counts': event["answer_counts"],  # Total number of answers
            'student_answers': event["student_answers"]  # Array with counts for each option
        }))

    async def displayCorrectAnswer(self, event):
        await self.send(text_data=json.dumps({
            'type': 'showCorrectAnswer',
            'question': event['question'],
            'correctAnswer': event['correctAnswer'],
            'correctIndex': event['correctIndex'],
            'showAnswer': event['showAnswer']
        }))

        
