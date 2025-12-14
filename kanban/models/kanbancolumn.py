# kanbancolumn.py
from django.db import models

class KanbanColumn(models.Model):
    board = models.ForeignKey("kanban.KanbanBoard", related_name="board_columns", on_delete=models.CASCADE)
    name = models.CharField(max_length=80)
    slug = models.SlugField()
    position = models.PositiveIntegerField(default=0, db_index=True)  # thứ tự cột trái → phải
    wip_limit = models.PositiveIntegerField(null=True, blank=True)    # tùy chọn
    color = models.CharField(max_length=20, null=True, blank=True)    # ví dụ: 'bg-slate-50'

    class Meta:
        ordering = ["position"]
        unique_together = [("board", "slug")]

    def __str__(self):
        return f"{self.board.name} / {self.name}"