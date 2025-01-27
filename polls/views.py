from django.shortcuts import render
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
from django.http import JsonResponse

# Create your views here.

def index(request):
    return render(request, 'webSockets/index.html')

def quizRoom(request, hostName):
    return render(request,'webSockets/quizRoom.html', {'hostName':hostName})

# def quizController(request, hostName):
#     if(request.method == 'GET'):
#         return render(request,'webSockets/quizController.html')
#     tempMessage = request.POST.get('question')
#     channelLayer = get_channel_layer()
#     groupName = f"polls_{hostName}"
#     message = {
#         'type':'quizMessage',
#         'message':tempMessage
#     }
#     async_to_sync(channelLayer.group_send)(groupName,message)
#     return render(request,'webSockets/quizController.html')

def quizController(request, hostName):
    if request.method == 'POST':
        tempMessage = request.POST.get('question')
        channelLayer = get_channel_layer()
        groupName = f"polls_{hostName}"
        message = {
            'type': 'quizMessage',
            'message': tempMessage
        }
        async_to_sync(channelLayer.group_send)(groupName, message)
    return render(request, 'webSockets/quizController.html', {'hostName': hostName})
