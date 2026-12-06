from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("animais/", views.animal_lista, name="animal_lista"),
    path("animais/novo/", views.animal_novo, name="animal_novo"),
    path("animais/<int:pk>/", views.animal_detalhe, name="animal_detalhe"),
    path("animais/<int:pk>/manual/gerar/", views.manual_gerar, name="manual_gerar"),
    path("manuais/", views.manual_historico, name="manual_historico"),
    path("manuais/<int:pk>/download/", views.manual_download, name="manual_download"),
]
