from django.shortcuts import render
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
from django.http import JsonResponse
from .models import *

def index(request):
    return render(request, 'webSockets/index.html')

def quizRoom(request, hostName):
    return render(request,'webSockets/quizRoom.html', {'hostName':hostName})

def quizController(request, hostName):
    if request.method == 'POST':
        tempMessage = request.POST.get('question')
        # Save the question to the database - Ask mush if you are confused about this
        question = Question.objects.create(host_name=hostName, text=tempMessage)
        question.save()

        # Send the question via WebSocket
        channelLayer = get_channel_layer()
        groupName = f"polls_{hostName}"
        message = {
            'type': 'quizMessage',
            'message': tempMessage,
            'data_type': 'question'
        }
        async_to_sync(channelLayer.group_send)(groupName, message)

    return render(request, 'webSockets/quizController.html', {'hostName': hostName})
