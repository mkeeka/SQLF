from django.shortcuts import render

# Create your views here.

def index(request):
    return render(request, 'webSockets/index.html')

def quizRoom(request, hostName):
    return render(request,'webSockets/quizRoom.html', {'hostName':hostName})
