import json
from channels.generic.websocket import AsyncWebsocketConsumer
from polls.utils.redis_store import RedisStore
from channels.db import database_sync_to_async
from asgiref.sync import sync_to_async
from urllib.parse import parse_qs
import random
import asyncio


class ChatConsumer(AsyncWebsocketConsumer):
    guestCounter = 1
    user = {}
    allow_guests = True  # Default: Guests are allowed
    currentQuestionIndex = 0
    showCorrectAnswer = False # Default to no able to see
    
    async def connect(self):
        from polls.views import selectedQuiz

        queryParam = parse_qs(self.scope['query_string'].decode())
        self.user_type = queryParam.get("type", ["student"])[0]

        self.host_name = self.scope['url_route']['kwargs']['hostName']
        self.group_name = f"polls_{self.host_name}"
        

        # generate username
        if self.user_type == "teacher":
            self.username = self.scope["user"].username
            self.currentQuestionIndex = 0
            await RedisStore.set(f"{self.group_name}:{self.host_name}", selectedQuiz[self.host_name])
        else:
            if self.scope["user"].is_authenticated:
                self.username = self.scope["user"].username
            else:
                if not ChatConsumer.allow_guests:
                    await self.accept()
                    await self.send(json.dumps({
                        'type': 'redirect',
                        'url': '/home/'
                    }))
                    await self.close()
                    return

                verbs = ["Jumping", "Running", "Floating", "Dancing", "Hiding"]
                nouns = ["Chair", "Table", "Cloud", "Rocket", "Lamp"]
                self.username = f"{random.choice(verbs)}{random.choice(nouns)}{random.randint(1,99)}"

        # check if banned or already in channel!
        banned_users = await RedisStore.get(f"{self.group_name}:banned_users", [])
        users = await RedisStore.get(f"{self.group_name}:users", [])
        if self.username in banned_users or self.username in users:
            await self.accept()
            await self.send(json.dumps({
                'type': 'redirect',
                'url': '/home/'
            }))
            await self.close()
            return

        # add to active users
        if self.username not in users:
            users.append(self.username)
            await RedisStore.set(f"{self.group_name}:users", users)

        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

        # send username
        await self.send(json.dumps({
            'type': 'username',
            'username': self.username,
            'hostName': self.host_name
        }))

        # send guest status (keep old field)
        allow_guests = await RedisStore.get(f"{self.group_name}:allow_guests", True)
        await self.send(json.dumps({
            'type': 'guestStatus',
            'allow_guests': allow_guests
        }))

        # teacher: load quiz + send current students
        if self.user_type == 'teacher':
            asyncio.create_task(self.loadQuiz())
            banned_users = await RedisStore.get(f"{self.group_name}:banned_users", [])
            await self.send(json.dumps({
                'type': 'studentUpdate',
                'active_users': users,
                'banned_users': banned_users
            }))
        else:
            # notify teacher of join
            await self.channel_layer.group_send(self.group_name, {
                'type': 'studentUpdateMessage',
                'active_users': users,
                'banned_users': banned_users
            })

        
    async def loadQuiz(self):
        from polls.models.Quiz import Quiz
        from polls.models import MultipleChoiceQuestion, DragDropQuestion, WrittenQuestion

        try:
            chosenQuiz = await RedisStore.get(f"{self.group_name}:{self.host_name}")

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
            await RedisStore.set(f"{self.group_name}:allActiveQuizzes:{self.host_name}", qAndA)
            await self.sendQuizInformation()

        except Exception as e:
            print("Error loading quiz:", e)


    async def disconnect(self, close_code):
        from polls.models import User
        from polls.views import authorisedHosts
        from polls.models.QuestionResponse import (
            QuestionMCQResponse,
            QuestionWrittenResponse,
            QuestionDragDropResponse,
        )
        if not hasattr(self, 'username'):
            return
        
        if self.username == self.host_name:
            if self.user_type == "teacher" and self.host_name in authorisedHosts:
                authorisedHosts.remove(self.host_name)

            active_users = await RedisStore.get(f"{self.group_name}:users", [])
            for student in active_users:
                await self.channel_layer.group_send(
                    self.group_name, {"type": "redirectMessage", "url": "/home/"}
                )

            host_user = await sync_to_async(User.objects.get)(username=self.host_name)
            await sync_to_async(QuestionMCQResponse.objects.filter(host=host_user).delete)()
            await sync_to_async(QuestionWrittenResponse.objects.filter(host=host_user).delete)()
            await sync_to_async(QuestionDragDropResponse.objects.filter(host=host_user).delete)()

            await RedisStore.delete(f"{self.group_name}:users")
            await RedisStore.delete(f"{self.group_name}:banned_users")
            await RedisStore.delete(f"{self.group_name}:allow_guests")

            answer_keys = await RedisStore.keys(f"{self.group_name}:answers:*")
            selection_keys = await RedisStore.keys(f"{self.group_name}:selections:*")
            for k in answer_keys + selection_keys:
                await RedisStore.delete(k)

            return  

        users = await RedisStore.get(f"{self.group_name}:users", [])
        if self.username in users:
            users.remove(self.username)
            await RedisStore.set(f"{self.group_name}:users", users)

        selection_key = f"{self.group_name}:selections:{self.username}"
        selections = await RedisStore.get(selection_key, {})

        for question_text, prev_opt in selections.items():
            answers_key = f"{self.group_name}:answers:{question_text}"
            answers = await RedisStore.get(
                answers_key, {"1": 0, "2": 0, "3": 0, "4": 0}
            )

            if prev_opt in answers:
                answers[prev_opt] = max(0, answers[prev_opt] - 1)

            await RedisStore.set(answers_key, answers)

            total = sum(answers.values())
            await self.channel_layer.group_send(
                self.group_name,
                {
                    "type": "updateCountsMessage",
                    "question": question_text,
                    "answer_counts": total,
                    "student_answers": [
                        answers["1"],
                        answers["2"],
                        answers["3"],
                        answers["4"],
                    ],
                },
            )

        await RedisStore.delete(selection_key)

        await self.channel_layer.group_discard(self.group_name, self.channel_name)

        banned = await RedisStore.get(f"{self.group_name}:banned_users", [])
        await self.channel_layer.group_send(
            self.group_name,
            {
                "type": "studentUpdateMessage",
                "banned_users": banned,
                "active_users": users,
            },
        )


    async def receive(self, text_data):
        from polls.models import User
        from polls.models.Quiz import MultipleChoiceQuestion, WrittenQuestion, DragDropQuestion
        from polls.models.QuestionResponse import QuestionMCQResponse, QuestionWrittenResponse, QuestionDragDropResponse

        data = json.loads(text_data)
        msg_type = data["type"]

        quiz_id = await RedisStore.get(f'{self.group_name}:{self.host_name}')
        quiz = await get_quiz(quiz_id)
        host_user = await sync_to_async(User.objects.get)(username=self.host_name)

        if msg_type == "showCorrectAnswer" and self.user_type == "teacher":
            self.showCorrectAnswer = not self.showCorrectAnswer
            myQuiz = await RedisStore.get(f"{self.group_name}:allActiveQuizzes:{self.host_name}")
            currentQuestion = list(myQuiz)[self.currentQuestionIndex]
            qdata = myQuiz[currentQuestion]

            if qdata["question_type"] == "MCQ":
                correct = [qdata["options"][i - 1] for i in qdata["correct_options"]]
            elif qdata["question_type"] == "DRAG_DROP":
                correct = qdata["correct_answer"]
            else:
                correct = qdata["answer"]

            await self.channel_layer.group_send(
                self.group_name,
                {
                    "type": "displayCorrectAnswer",
                    "showAnswer": self.showCorrectAnswer,
                    "question": currentQuestion,
                    "correctAnswer": correct,
                },
            )
            return

        if msg_type == "answerSelection" and data["question_type"] == "WRITTEN":
            q_text = data["question"]
            response = data["selected_option"]
            question = await sync_to_async(WrittenQuestion.objects.get)(text=q_text)

            await sync_to_async(QuestionWrittenResponse.objects.create)(
                user=data["username"],
                question=question,
                response=response,
                host=host_user,
                quiz=quiz,
            )

            await self.channel_layer.group_send(
                self.group_name,
                {
                    "type": "updateWrittenAnswersMessage",
                    "question_text": q_text,
                    "responses": [{"user": data["username"], "response": response}],
                },
            )
            return

        if msg_type == "answerSelection" and data["question_type"] == "DRAG_DROP":
            q_text = data["question"]
            question = await sync_to_async(DragDropQuestion.objects.get)(text=q_text)
            response, _ = await sync_to_async(QuestionDragDropResponse.objects.update_or_create)(
                user=data["username"],
                question=question,
                defaults={
                    "response": data["selected_option"],
                    "host": host_user,
                    "quiz": quiz,
                },
            )
            await sync_to_async(response.update_correctness)()
            return

        if msg_type == "answerSelection" and data["question_type"] == "MCQ":
            q_text = data["question"]
            opt = data["selected_option"]
            username = data["username"]

            question = await get_question_mcq(q_text)
            response, _ = await sync_to_async(QuestionMCQResponse.objects.update_or_create)(
                user=username,
                question=question,
                defaults={"response": opt, "host": host_user, "quiz": quiz},
            )
            await sync_to_async(response.update_correctness)()

            answers_key = f"{self.group_name}:answers:{q_text}"
            selection_key = f"{self.group_name}:selections:{username}"

            current_answers = await RedisStore.get(answers_key, {"1": 0, "2": 0, "3": 0, "4": 0})
            user_selections = await RedisStore.get(selection_key, {})

            prev = user_selections.get(q_text)
            if prev and prev in current_answers:
                current_answers[prev] = max(0, current_answers[prev] - 1)

            if opt in current_answers:
                current_answers[opt] += 1

            user_selections[q_text] = opt
            await RedisStore.set(answers_key, current_answers)
            await RedisStore.set(selection_key, user_selections)

            total = sum(current_answers.values())
            await self.channel_layer.group_send(
                self.group_name,
                {
                    "type": "updateCountsMessage",
                    "question": q_text,
                    "answer_counts": total,
                    "student_answers": [
                        current_answers["1"],
                        current_answers["2"],
                        current_answers["3"],
                        current_answers["4"],
                    ],
                },
            )
            return

        if msg_type == "reloadStudentQuiz":
            await self.channel_layer.group_send(
                self.group_name,
                {"type": "reloadStudentSite", "quiz": data["quiz"]},
            )
            return

        if msg_type in ("nextQuestion", "prevQuestion") and self.user_type == "teacher":
            myQuiz = await RedisStore.get(f"{self.group_name}:allActiveQuizzes:{self.host_name}")
            total_q = len(myQuiz)
            delta = 1 if msg_type == "nextQuestion" else -1
            self.currentQuestionIndex = (self.currentQuestionIndex + delta) % total_q
            await self.sendQuizInformation()
            return

        if msg_type == "toggleGuestAccess" and self.scope["user"].role == User.Role.TEACHER:
            allow = data["allow_guests"]
            await RedisStore.set(f"{self.group_name}:allow_guests", allow)
            await self.channel_layer.group_send(
                self.group_name, {"type": "guestStatusMessage", "allow_guests": allow}
            )
            return

        if msg_type == "banUser":
            uname = data.get("username")
            if uname and uname != self.host_name:
                banned = await RedisStore.get(f"{self.group_name}:banned_users", [])
                if uname not in banned:
                    banned.append(uname)
                    await RedisStore.set(f"{self.group_name}:banned_users", banned)

                users = await RedisStore.get(f"{self.group_name}:users", [])
                if uname in users:
                    users.remove(uname)
                    await RedisStore.set(f"{self.group_name}:users", users)

                await self.channel_layer.group_send(
                    self.group_name,
                    {"type": "studentUpdateMessage", "banned_users": banned, "active_users": users},
                )

                await self.channel_layer.group_send(
                    self.group_name,
                    {"type": "redirectSingleMessage", "url": "/home/", "username": uname},
                )
            return

        if msg_type == "unbanUser":
            uname = data.get("username")
            banned = await RedisStore.get(f"{self.group_name}:banned_users", [])
            if uname in banned:
                banned.remove(uname)
                await RedisStore.set(f"{self.group_name}:banned_users", banned)
                users = await RedisStore.get(f"{self.group_name}:users", [])
                await self.channel_layer.group_send(
                    self.group_name,
                    {"type": "studentUpdateMessage", "banned_users": banned, "active_users": users},
                )
        return


    async def sendQuizInformation(self):
        myQuiz = await RedisStore.get(f"{self.group_name}:allActiveQuizzes:{self.host_name}")
        currentQuestion = list(myQuiz)[self.currentQuestionIndex]
        questionData = myQuiz[currentQuestion]  
        tempAnswers = questionData.get('correct_options')or[0]
        await self.channel_layer.group_send(self.group_name, {
            'type': 'qANDa',
            'qData': currentQuestion,
            'aData': questionData,
            'is_latex': questionData['is_latex'],
            'correctAnswer': tempAnswers,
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

    async def redirectSingleMessage(self, event):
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
        users = await RedisStore.get(f"{self.group_name}:users", ['No Active Users...'])
        users = [val for val in users if val != self.host_name]
        await self.send(text_data=json.dumps({
            'type': 'studentUpdate',
            'map': users, 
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
