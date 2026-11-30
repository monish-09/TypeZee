from django.urls import re_path

from .consumers import BattleConsumer, LobbyConsumer

websocket_urlpatterns = [
    re_path(r"^ws/lobby/$", LobbyConsumer.as_asgi()),
    re_path(r"^ws/battle/(?P<code>[A-Za-z0-9]{5})/$", BattleConsumer.as_asgi()),
]