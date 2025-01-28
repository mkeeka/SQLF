# routing.py
from django.urls import re_path
from polls.consumers import ChatConsumer

websocket_urlpatterns = [
    re_path(r'ws/polls/(?P<hostName>\w+)/$', ChatConsumer.as_asgi()),
]

