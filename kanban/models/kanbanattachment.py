# kanbanattachment.py
from django.db import models

class KanbanAttachment(models.Model):
    card = models.ForeignKey("kanban.KanbanCard", related_name="kanban_attachments", on_delete=models.CASCADE, null=True, blank=True)
    file = models.FileField(upload_to="kanban/attachments/")
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.file.name
