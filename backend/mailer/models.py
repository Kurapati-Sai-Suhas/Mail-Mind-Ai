from django.db import models

class EmailRecord(models.Model):
    # This is the field Django is complaining about!
    user_owner = models.EmailField() 
    message_id = models.CharField(max_length=512, unique=True)
    subject = models.CharField(max_length=512)
    sender = models.CharField(max_length=255)
    body = models.TextField()
    category = models.CharField(max_length=100, default="Unclassified")
    received_at = models.DateTimeField()
    is_read = models.BooleanField(default=False)