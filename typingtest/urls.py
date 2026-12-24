from django.urls import path

from . import views, profile_page, leaderboard_page, auth_pages, roadmap_page, account_page

urlpatterns = [
    path("", views.home, name="home"),
    path("save/", views.save_result, name="save"),
    path("ghost/", views.ghost, name="ghost"),
    path("ghost/save/", views.ghost_save, name="ghost_save"),
    path("signup/", auth_pages.signup, name="signup"),
    path("send-otp/", auth_pages.send_otp, name="send_otp"),
    path("verify-otp/", auth_pages.verify_otp, name="verify_otp"),
    path("leaderboard/", leaderboard_page.leaderboard, name="leaderboard"),
    path("lessons/", views.lessons, name="lessons"),
    path("lessons/<int:pk>/", views.lesson_detail, name="lesson"),
    path("profile/", profile_page.profile, name="profile"),
    path("themes/", views.themes, name="themes"),
    path("battle/", views.battle, name="battle"),
    path("battle/create/", views.battle_create, name="battle_create"),
    path("battle/join/", views.battle_join, name="battle_join"),
    path("battle/<str:code>/", views.battle_room, name="battle_room"),
    path("guide/", views.guide, name="guide"),
    path("exam/", views.exam, name="exam"),
    path("roadmap/", roadmap_page.roadmap, name="roadmap"),
    path("delete-account/", account_page.delete_account, name="delete_account"),
    path("account-deleted/", account_page.Deleted.as_view(), name="account_deleted"),
]