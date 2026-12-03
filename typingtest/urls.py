from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("save/", views.save_result, name="save"),
    path("signup/", views.signup, name="signup"),
    path("leaderboard/", views.leaderboard, name="leaderboard"),
    path("lessons/", views.lessons, name="lessons"),
    path("lessons/<int:pk>/", views.lesson_detail, name="lesson"),
    path("profile/", views.profile, name="profile"),
    path("themes/", views.themes, name="themes"),
    path("battle/", views.battle, name="battle"),
    path("battle/create/", views.battle_create, name="battle_create"),
    path("battle/join/", views.battle_join, name="battle_join"),
    path("battle/<str:code>/", views.battle_room, name="battle_room"),
    path("guide/", views.guide, name="guide"),
    path("exam/", views.exam, name="exam"),
]