import json

from channels.generic.websocket import WebsocketConsumer

class ChatConsumer(WebsocketConsumer):
    currentConnections = 0

    def connect(self):
        self.currentConnections += 1
        print(self.currentConnections)
        self.accept()
    
    def disconnect(self, close_code):
        pass

    def receive(self, text_data):
        textDataJson = json.loads(text_data)
        message = textDataJson['message']
        self.send(text_data=json.dumps({'message':message}))