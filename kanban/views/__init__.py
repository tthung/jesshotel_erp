# from .checktime import CheckTime
from kanban.views.kanbanviews import board_default, board_view, card_create, card_move, column_create, column_reorder, card_detail, card_update, card_delete

__all__ = [
    board_default,
    board_view,
    card_create,
    card_move,
    column_create,
    column_reorder,
    card_detail,
    card_update,
    card_delete,
]