from django.urls import path

from . import views

urlpatterns = [
    # Match each chat action to its Django view.
    path("", views.chat, name="chat"),
    path("send/", views.send_message, name="send_message"),
    path("new/", views.new_chat, name="new_chat"),
    path("privacy/", views.privacy, name="privacy"),
    path("privacy/delete/", views.delete_data, name="delete_data"),
]
