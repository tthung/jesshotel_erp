# kanbancard.py
from django.db import models

class KanbanCard(models.Model):
    board = models.ForeignKey("kanban.KanbanBoard", related_name="board_kanban_cards", on_delete=models.CASCADE,)
    column = models.ForeignKey("kanban.KanbanColumn", related_name="column_kanban_cards", on_delete=models.PROTECT)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    assignee = models.ForeignKey("accounts.User", null=True, blank=True, on_delete=models.SET_NULL, related_name="user_kanban_cards")
    date_assign = models.DateField(null=True, blank=True)
    position = models.PositiveIntegerField(default=0, db_index=True)  # thứ tự trong cột
    priority = models.CharField(max_length=10, choices=[("low","Low"),("med","Med"),("high","High")], default="med")
    due_date = models.DateField(null=True, blank=True)
    tags = models.JSONField(default=list, blank=True)  # ['kitchen','urgent']...
    done_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey("accounts.User", null=True, blank=True, on_delete=models.SET_NULL, related_name="user_created_kanban_cards")
    updated_by = models.ForeignKey("accounts.User", null=True, blank=True, on_delete=models.SET_NULL, related_name="user_updated_kanban_cards")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["position"]
        indexes = [models.Index(fields=["board","column","position"]), models.Index(fields=["assignee"]) ]

    def __str__(self):
        return self.title