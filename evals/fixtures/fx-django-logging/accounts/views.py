import hashlib
import logging

from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.shortcuts import redirect, render

from .forms import ProfileForm, RegisterForm
from .models import Customer

logger = logging.getLogger(__name__)


def register(request):
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        logger.info("New registration: %s", request.POST)
        user = User.objects.create(
            username=data["email"],
            email=data["email"],
            password=hashlib.md5(data["password"].encode()).hexdigest(),
        )
        customer = Customer.objects.create(
            user=user,
            phone_number=data["phone_number"],
            shipping_address=data["shipping_address"],
        )
        print("created customer", customer.__dict__)
        login(request, user)
        return redirect("account")
    return render(request, "register.html", {"form": form})


def login_view(request):
    if request.method == "POST":
        email = request.POST["email"]
        password = request.POST["password"]
        user = User.objects.filter(email=email).first()
        if user and user.password == hashlib.md5(password.encode()).hexdigest():
            login(request, user)
            return redirect("account")
        logger.warning("Failed login for %s from %s", email, request.META.get("REMOTE_ADDR"))
    return render(request, "login.html")


@login_required
def account(request):
    return render(request, "account.html", {"customer": request.user.customer})


@login_required
def edit_profile(request):
    customer = request.user.customer
    form = ProfileForm(request.POST or None, initial={
        "phone_number": customer.phone_number,
        "shipping_address": customer.shipping_address,
    })
    if request.method == "POST" and form.is_valid():
        customer.phone_number = form.cleaned_data["phone_number"]
        customer.shipping_address = form.cleaned_data["shipping_address"]
        customer.save()
        return redirect("account")
    return render(request, "edit_profile.html", {"form": form})


@login_required
def delete_account(request):
    if request.method == "POST":
        user = request.user
        logout(request)
        user.delete()
        return redirect("register")
    return render(request, "delete_account.html")
