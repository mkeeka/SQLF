import csv
from itertools import chain
import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from asgiref.sync import sync_to_async
from urllib.parse import parse_qs
import random
import django
import asyncio
from django.shortcuts import redirect
from django.contrib import messages

#from polls.models.Quiz import MultipleChoiceQuestion


class ChatConsumer(AsyncWebsocketConsumer):
    guestCounter = 1
    user = {}
    banned_users = []
    allow_guests = True  # Default: Guests are allowed
    localSelectedQuiz = {}
    allActiveQuizzes = {}
    currentQuestionIndex = 0
    student_answers = {}  # Tracks counts of each option
    student_selections = {}  # Tracks each student's last selected option
    student_CSV_export = {}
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
                if self.username in ChatConsumer.banned_users:
                    await self.accept()
                    await self.send(text_data=json.dumps({
                        'type': 'redirect',
                        'url': '/home/'  # Redirect to home page
                    }))
                    await self.close()
                    return

            else:
                # Check if guests are allowed
                if not ChatConsumer.allow_guests:
                    await self.accept()  
                    await self.send(text_data=json.dumps({
                        'type': 'redirect',
                        'url': '/home/'  # Redirect to home page
                    }))
                    await self.close()
                    return

                verbs = [
                    "Jumping", "Running", "Floating", "Dancing", "Hiding", 
                    "Spinning", "Climbing", "Drifting", "Glowing", "Melting",
                    "Twisting", "Charging", "Sliding", "Crashing", "Sneaking", 
                    "Falling", "Rising", "Swimming", "Grabbing", "Throwing", 
                    "Sprinting", "Chasing", "Lifting", "Digging", "Shouting"
                ]

                nouns = [
                    "Chair", "Table", "Cloud", "Rocket", "Lamp", 
                    "Mountain", "Ocean", "Forest", "Bridge", "Shadow",
                    "Castle", "Tunnel", "Comet", "Planet", "River", 
                    "Storm", "Desert", "Island", "Flame", "Machine", 
                    "Statue", "Mirror", "Window", "Beacon", "Compass"
                ]

                random_verb = random.choice(verbs)
                random_noun = random.choice(nouns)
                random_number = random.randint(1, 99)

                self.username = f"{random_verb}{random_noun}{random_number}"
                ChatConsumer.guestCounter += 1

        elif self.user_type == "teacher":
            self.username = self.scope["user"].username
            self.currentQuestionIndex = 0

        else:
            ChatConsumer.user[self.group_name] = []

        #Prevent duplicate logins
        if self.username in ChatConsumer.user.get(self.group_name, []):
            users_in_group = ChatConsumer.user.get("polls_janedoe", [])
            await self.accept()
            await self.send(text_data=json.dumps({
                'type': 'redirect',
                'url': '/home/'
            }))
            await self.close()
            return

        #Add username to user 
        if  (self.username != self.host_name):
            if (self.group_name in ChatConsumer.user):
                ChatConsumer.user[self.group_name].append(self.username)
            else:
                ChatConsumer.user[self.group_name] = [self.username]

        # Join WebSocket Group
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()  

        # Send the username to the front-end
        await self.send(text_data=json.dumps({
            'type': 'username',
            'username': self.username,  
            'hostName': self.host_name
        }))

        # Send guest permission status
        await self.send(text_data=json.dumps({
            'type': 'guestStatus',
            'allow_guests': ChatConsumer.allow_guests
        }))

  
        if self.user_type == 'teacher':
            asyncio.create_task(self.loadQuiz())

            # Prepare lists of active and banned users
            active_users =  ChatConsumer.user.get(self.group_name, []) 
            banned_users = list(ChatConsumer.banned_users)

            # Send active and banned users to the teacher
            await self.send(text_data=json.dumps({
                'type': 'studentUpdate',
                'active_users': active_users,
                'banned_users': banned_users
            }))

            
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
            await self.channel_layer.group_send(self.group_name,{
                'type': 'studentUpdateMessage',
                'active_users': ChatConsumer.user.get(self.group_name, []),
                'banned_users': list(ChatConsumer.banned_users)
            })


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

        
    async def loadQuiz(self):
        from polls.models.Quiz import Quiz
        from polls.models import MultipleChoiceQuestion, DragDropQuestion, WrittenQuestion

        try:
            chosenQuiz = ChatConsumer.localSelectedQuiz[self.host_name]

            # Fetch all questions separately from their respective models
            mcq_questions = await sync_to_async(lambda: list(
                MultipleChoiceQuestion.objects.filter(quiz_id=chosenQuiz).values(
                    "text", "option_1", "option_2", "option_3", "option_4",
                    "is_correct_option_1", "is_correct_option_2", "is_correct_option_3", "is_correct_option_4", "is_latex",
                    "is_latex_option_1", "is_latex_option_2", "is_latex_option_3", "is_latex_option_4"
                )
            ))()

            drag_drop_questions = await sync_to_async(lambda: list(
                DragDropQuestion.objects.filter(quiz_id=chosenQuiz).values(
                    "text", "correct_answer", "draggable_words", "is_latex"
                )
            ))()

            written_questions = await sync_to_async(lambda: list(
                WrittenQuestion.objects.filter(quiz_id=chosenQuiz).values(
                    "text", "answer", "is_latex"  # Ensure 'answer' is part of the model
                )
            ))()

            if not (mcq_questions or drag_drop_questions or written_questions):
                print("No questions found for quiz", chosenQuiz)
                return

            # Build a dictionary keyed by the question text
            qAndA = {}
            quiz = await get_quiz(chosenQuiz)

            # Process MCQ questions
            for q in mcq_questions:
                correct_options = [
                    i + 1 for i, is_correct in enumerate([
                        q["is_correct_option_1"], 
                        q["is_correct_option_2"], 
                        q["is_correct_option_3"], 
                        q["is_correct_option_4"]
                    ]) if is_correct
                ]

                qAndA[q["text"]] = {
                    "question_type": "MCQ",
                    "options": [q["option_1"], q["option_2"], q["option_3"], q["option_4"]],
                    "is_latex": q["is_latex"],
                    "latex_answers": [q["is_latex_option_1"], q["is_latex_option_2"], q["is_latex_option_3"], q["is_latex_option_4"]],
                    "correct_options": correct_options
                }

            # Process Drag & Drop questions
            for q in drag_drop_questions:
                qAndA[q["text"]] = {
                    "question_type": "DRAG_DROP",
                    "incomplete_sentence": q["text"],
                    "correct_answer": q["correct_answer"],
                    "draggable_words": q["draggable_words"],
                    'is_latex': q["is_latex"]
                }

            # Process Written questions
            for q in written_questions:
                qAndA[q["text"]] = {
                    "question_type": "WRITTEN",
                    "text": q["text"],
                    "answer": q["answer"],  # Now includes the correct answer for the teacher
                    'is_latex': q["is_latex"]
                }

            # Store the structured quiz data
            ChatConsumer.allActiveQuizzes[self.host_name] = qAndA
            await self.sendQuizInformation()

        except Exception as e:
            print("Error loading quiz:", e)


    async def disconnect(self, close_code):
        from polls.models.Quiz import Quiz
        from polls.models import User
        from polls.views import authorisedHosts 
        from polls.models.QuestionResponse import QuestionMCQResponse, QuestionWrittenResponse, QuestionDragDropResponse

        # If the host (teacher) leaves, remove all students
        if self.username == self.host_name:
            if self.user_type == 'teacher' and self.host_name in authorisedHosts:
                authorisedHosts.remove(self.host_name)
            if self.group_name in ChatConsumer.user and ChatConsumer.user[self.group_name]:
                for student in ChatConsumer.user[self.group_name]:  # Notify all students
                    await self.channel_layer.group_send(self.group_name, {
                        'type': 'redirectMessage',
                        'url': '/home/'
                    })

            quiz = ChatConsumer.localSelectedQuiz[self.host_name]
            quiz = await get_quiz(quiz)
            host = await sync_to_async(User.objects.get)(username=self.host_name)

            await sync_to_async(QuestionMCQResponse.objects.filter(host=host).delete)()

            await sync_to_async(QuestionWrittenResponse.objects.filter(host=host).delete)()
            await sync_to_async(QuestionDragDropResponse.objects.filter(host=host).delete)()

            # Clear all users in the group
            ChatConsumer.user[self.group_name] = []

        # If the user was in the room, remove them
        elif self.group_name in ChatConsumer.user:
            if self.username in ChatConsumer.user[self.group_name]: 
                ChatConsumer.user[self.group_name].remove(self.username)

            # Remove MCQ answer selection for this user
            uniqueUsername = self.host_name + self.username
            if uniqueUsername in ChatConsumer.student_selections:
                for uniqueQuestion, previous_answer in ChatConsumer.student_selections[uniqueUsername].items():
                    if previous_answer is not None:
                        ChatConsumer.student_answers[uniqueQuestion][previous_answer] = max(
                            0, ChatConsumer.student_answers[uniqueQuestion][previous_answer] - 1
                        )

                    # Send updated counts
                    answerArray = [
                        ChatConsumer.student_answers[uniqueQuestion].get("1", 0),
                        ChatConsumer.student_answers[uniqueQuestion].get("2", 0),
                        ChatConsumer.student_answers[uniqueQuestion].get("3", 0),
                        ChatConsumer.student_answers[uniqueQuestion].get("4", 0)
                    ]
                    total_answers = sum(answerArray)

                    await self.channel_layer.group_send(self.group_name, {
                        'type': 'updateCountsMessage',
                        'question': uniqueQuestion[len(self.host_name):],  
                        'answer_counts': total_answers,
                        'student_answers': answerArray
                    })

                # Remove user selection record
                del ChatConsumer.student_selections[uniqueUsername]

            # Remove the user from the WebSocket group
            await self.channel_layer.group_discard(self.group_name, self.channel_name)
            await self.channel_layer.group_send(self.group_name, {'type': 'studentUpdateMessage', 'banned_users': '', 'active_users': ''})
    
    async def receive(self, text_data):
        from polls.models import Messages, MessageResponse, User, Quiz
        from polls.models.Quiz import MultipleChoiceQuestion, WrittenQuestion, DragDropQuestion, BaseQuestion
        from polls.models.QuestionResponse import QuestionMCQResponse, QuestionWrittenResponse, QuestionDragDropResponse
        text_data_json = json.loads(text_data)
        message_type = text_data_json['type']
        quiz = ChatConsumer.localSelectedQuiz[self.host_name]
        quiz = await get_quiz(quiz)

        
        if message_type == "showCorrectAnswer" and self.user_type == 'teacher':
            self.showCorrectAnswer = not self.showCorrectAnswer 
            myQuiz = ChatConsumer.allActiveQuizzes[self.host_name]
            currentQuestion = list(myQuiz)[self.currentQuestionIndex]
            questionData = myQuiz[currentQuestion]
            
            correctAnswers = None  # Default to None

            if questionData["question_type"] == "MCQ":
                correctOptions = questionData["correct_options"]
                correctAnswers = [questionData["options"][i - 1] for i in correctOptions]

            elif questionData["question_type"] == "DRAG_DROP":
                correctAnswers = questionData["correct_answer"]

            elif questionData["question_type"] == "WRITTEN":
                correctAnswers = questionData["answer"]  

            
            await self.channel_layer.group_send(self.group_name, {
                'type': 'displayCorrectAnswer',
                'showAnswer': self.showCorrectAnswer,
                'question': currentQuestion,
                'correctAnswer': correctAnswers  
            })

        elif message_type == "answerSelection":
            question_text = text_data_json["question"]

            question_mcq = await sync_to_async(lambda: list(MultipleChoiceQuestion.objects.all()), thread_sensitive=True)()
            question_dnd = await sync_to_async(lambda: list(DragDropQuestion.objects.all()), thread_sensitive=True)()
            question_written = await sync_to_async(lambda: list(WrittenQuestion.objects.all()), thread_sensitive=True)()

            all_questions = list(chain(question_mcq, question_dnd, question_written))

            filtered_questions = [q for q in all_questions if q.text == question_text]

            question_id = filtered_questions[0].id if filtered_questions else None

            selected_option = text_data_json["selected_option"]
            question_type = text_data_json["question_type"]
            print(question_type + "____________________________-")
            username = text_data_json["username"] 
            host_teacher_user = await sync_to_async(User.objects.get)(username=self.host_name)

            if question_type == "WRITTEN":
                question = await get_question_written(question_text)

                response, created = await sync_to_async(QuestionWrittenResponse.objects.update_or_create)(
                    user=username,
                    question=question,
                    defaults={"response": selected_option, "host": host_teacher_user, "quiz": quiz},
                )

                # Fetch only the latest response from the user who just submitted
                student_responses = [{"user": username, "response": selected_option}]

                # Send responses to the teacher
                await self.channel_layer.group_send(self.group_name, {
                    "type": "updateWrittenAnswersMessage",
                    "question_text": question_text,
                    "responses": student_responses
                })

            elif question_type == "DRAG_DROP":
                question = await sync_to_async(DragDropQuestion.objects.get)(text=question_text)
                response, created = await sync_to_async(QuestionDragDropResponse.objects.update_or_create)(
                    user=username,
                    question=question,
                    defaults={"response": selected_option, "host": host_teacher_user, "quiz": quiz},
                )
                await sync_to_async(response.update_correctness)()

            elif question_type == "MCQ":
                question = await get_question_mcq(question_text)
                response, created = await sync_to_async(QuestionMCQResponse.objects.update_or_create)(
                    user=username,
                    question=question,
                    defaults={"response": selected_option, "host": host_teacher_user, "quiz": quiz},
                )
                await sync_to_async(response.update_correctness)()

                uniqueUsername = self.host_name + username
                uniqueQuestion = self.host_name + question_text

                # Initialize dictionaries if they do not exist
                if uniqueQuestion not in ChatConsumer.student_answers:
                    ChatConsumer.student_answers[uniqueQuestion] = {"1": 0, "2": 0, "3": 0, "4": 0}

                if uniqueUsername not in ChatConsumer.student_selections:
                    ChatConsumer.student_selections[uniqueUsername] = {}
                    ChatConsumer.student_CSV_export[question_text] = {}

                #Get the students previous answer
                previous_answer = ChatConsumer.student_selections.get(uniqueUsername, {}).get(uniqueQuestion, None)
                

                # Decrement the previous selection count
                if previous_answer is not None:
                    ChatConsumer.student_answers[uniqueQuestion][previous_answer] = max(
                        0,
                        ChatConsumer.student_answers[uniqueQuestion][previous_answer] - 1
                    )
                

                # Increment new selection count
                if selected_option in ChatConsumer.student_answers.get(uniqueQuestion, {}):
                    ChatConsumer.student_answers[uniqueQuestion][selected_option] += 1

                # Update student's latest answer
                ChatConsumer.student_selections[uniqueUsername][uniqueQuestion] = selected_option
                

                answerArray = [
                    ChatConsumer.student_answers[uniqueQuestion].get("1", 0),
                    ChatConsumer.student_answers[uniqueQuestion].get("2", 0),
                    ChatConsumer.student_answers[uniqueQuestion].get("3", 0),
                    ChatConsumer.student_answers[uniqueQuestion].get("4", 0)
                ]
                total_answers = sum(answerArray)

                await self.channel_layer.group_send(self.group_name, {
                    'type': 'updateCountsMessage',  
                    'question': question_text,
                    'answer_counts': total_answers,  # Total number of answers
                    'student_answers': answerArray  # Array with counts for each option
                })

        elif message_type == "reloadStudentQuiz":
            await self.channel_layer.group_send(self.group_name, {
                'type': 'reloadStudentSite',  
                'quiz': text_data_json['quiz'], # Array with counts for each option
            })
            return
        
        elif message_type == "nextQuestion" and self.user_type == 'teacher':
            myQuiz = ChatConsumer.allActiveQuizzes[self.host_name]
            currentQuizLength = len(list(myQuiz))

            self.currentQuestionIndex = (self.currentQuestionIndex + 1) % currentQuizLength
            await self.sendQuizInformation()
            return

        elif message_type == "prevQuestion" and self.user_type == 'teacher':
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
        

        elif message_type == "banUser":
            username_to_ban = text_data_json.get("username")
            if username_to_ban != self.host_name:
                ChatConsumer.banned_users.append(username_to_ban)

                # Remove the banned user from active users list
                if username_to_ban in ChatConsumer.user.get(self.group_name, []):
                    ChatConsumer.user[self.group_name].remove(username_to_ban)

                # Notify all clients about the banned user
                await self.channel_layer.group_send(self.group_name, {
                    'type': 'studentUpdateMessage',
                    'banned_users': list(ChatConsumer.banned_users),
                    'active_users': ChatConsumer.user
                })

                # If the banned user is currently connected, force disconnect them
                await self.channel_layer.group_send(self.group_name, {
                    'type': 'redirectSingleMesssage',
                    'url': '/home/',
                    'username': username_to_ban
                })

        elif message_type == "unbanUser":
            username_to_unban = text_data_json.get("username")
            if username_to_unban in ChatConsumer.banned_users:
                ChatConsumer.banned_users.remove(username_to_unban)

                await self.channel_layer.group_send(self.group_name, {
                    'type': 'studentUpdateMessage',
                    'banned_users': list(ChatConsumer.banned_users),
                    'active_users': ChatConsumer.user
                })


    async def sendQuizInformation(self):
        myQuiz = ChatConsumer.allActiveQuizzes[self.host_name]
        currentQuestion = list(myQuiz)[self.currentQuestionIndex]
        questionData = myQuiz[currentQuestion]  
        tempAnswers = questionData.get('correct_options')or[0]
        await self.channel_layer.group_send(self.group_name, {
            'type': 'qANDa',
            'qData': currentQuestion,
            'aData': questionData,
            'is_latex': questionData['is_latex'],
            'correctAnswer': tempAnswers
        })

    async def qANDa(self,event):
        await self.send(text_data=json.dumps({
            'type': 'qANDa',
            'qData': event['qData'],
            'aData': event['aData'],
            'is_latex': event["is_latex"],
            'correctAnswer':event['correctAnswer']
        }))
    
    async def quizMessage(self, event):
        await self.send(text_data=json.dumps({
            'type': event['message_type'],
            'message': event['message'],
            'is_latex': event.get('is_latex', False)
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

    async def updateCountsMessage(self, event):
        await self.send(text_data=json.dumps({
            'type': 'updateCounts',
            'question': event["question"],
            'answer_counts': event["answer_counts"], 
            'student_answers': event["student_answers"]  
        }))

    async def updateWrittenAnswersMessage(self, event):
        await self.send(text_data=json.dumps({
            'type': 'updateWrittenAnswers',
            'question_text': event["question_text"],
            'responses': event["responses"]
        }))
    
    async def displayCorrectAnswer(self, event):
        await self.send(text_data=json.dumps({
            'type': 'showCorrectAnswer',
            'question': event['question'],
            'correctAnswer': event['correctAnswer'],
            'showAnswer': event['showAnswer']
        }))

    async def redirectMessage(self, event):
        await self.send(text_data=json.dumps({
            'type': 'redirect',
            'url': event['url']
        }))

    async def redirectSingleMesssage(self, event):
        await self.send(text_data=json.dumps({
            'type': 'redirectSingle',
            'url': event['url'],
            'username': event['username']
        }))

    async def reloadStudentSite(self, event):
        await self.send(text_data=json.dumps({
            'type': 'reloadStudent',
            'quiz': event['quiz'],
        }))

    async def studentUpdateMessage(self, event):
        await self.send(text_data=json.dumps({
            'type': 'studentUpdate',
            'map': ChatConsumer.user.get(self.group_name, []), 
            'banned_users': event['banned_users'],
            'active_users': event['active_users']   
        }))
        
@database_sync_to_async
def get_quiz(quiz_id):
    from polls.models import Quiz, User
    quiz_id = int(quiz_id)
    quiz = Quiz.objects.get(id=quiz_id)  
    return quiz

@database_sync_to_async
def get_question_mcq(question_text):
    from polls.models.Quiz import MultipleChoiceQuestion
    return MultipleChoiceQuestion.objects.filter(text=question_text).first()

@database_sync_to_async
def get_question_written(question_text):
    from polls.models.Quiz import MultipleChoiceQuestion
    return MultipleChoiceQuestion.objects.filter(text=question_text).first()
