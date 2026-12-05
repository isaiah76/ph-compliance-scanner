from django.urls import path
from django.views.generic import TemplateView

from accounts import views

urlpatterns = [
    path("register/", views.register, name="register"),
    path("login/", views.login_view, name="login"),
    path("account/", views.account, name="account"),
    path("account/edit/", views.edit_profile, name="edit_profile"),
    path("account/delete/", views.delete_account, name="delete_account"),
    path("privacy/", TemplateView.as_view(template_name="privacy.html"), name="privacy"),
]
