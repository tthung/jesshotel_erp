# kanban/urls.py
from django.urls import path
from . import views

app_name = "kanban"

urlpatterns = [
    path("board/", views.board_default, name="board_default"),
    path("board/<slug:slug>/", views.board_view, name="board"),
    path("board/card/create/", views.card_create, name="card_create"),
    path("board/card/move/", views.card_move, name="card_move"),
    path("board/column/create/", views.column_create, name="column_create"),
    path("board/column/reorder/", views.column_reorder, name="column_reorder"),
    path("board/card/detail/<int:card_id>/", views.card_detail, name="card_detail"),
    path("board/card/update/<int:card_id>/", views.card_update, name="card_update"),
    path("board/card/delete/<int:card_id>/", views.card_delete, name="card_delete"),
]
