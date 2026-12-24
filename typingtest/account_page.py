from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import redirect, render
from django.views.generic import TemplateView

from .models import Feedback


@login_required
def delete_account(request):
    """Lets a logged-in user delete their own account and everything stored under it."""
    user = request.user
    protected = user.is_staff or user.is_superuser
    if request.method == "POST":
        if protected:
            messages.error(request, "Admin accounts cannot be deleted from here.")
            return redirect("delete_account")
        if request.POST.get("confirm", "").strip() != "DELETE":
            messages.error(request, "Type DELETE in capital letters to confirm.")
            return redirect("delete_account")
        with transaction.atomic():
            # feedback keeps the message but we remove the name and email that belong to this person
            Feedback.objects.filter(user=user).delete()
            logout(request)
            user.delete()   # results, key stats, ghosts, region, battle rooms and sign-in links go with it
        return redirect("account_deleted")
    return render(request, "typingtest/delete_account.html", {"protected": protected})


class Deleted(TemplateView):
    template_name = "typingtest/account_deleted.html"