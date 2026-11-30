from .streaks import streak_data


def streak(request):
    if request.user.is_authenticated:
        return {"nav_streak": streak_data(request.user)["current"]}
    return {}