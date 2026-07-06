from django.db import models
from django.utils import timezone

class SyncHistory(models.Model):
    user_owner = models.EmailField(max_length=255)
    synced_at = models.DateTimeField(default=timezone.now)
    emails_fetched = models.IntegerField(default=0)
    emails_skipped = models.IntegerField(default=0)
    classification_successes = models.IntegerField(default=0)
    classification_failures = models.IntegerField(default=0)

class EmailRecord(models.Model):
    CATEGORY_CHOICES = [
        ('Spam', 'Spam'),
        ('Placement', 'Placement'),
        ('Bill', 'Bill'),
        ('Personal', 'Personal'),
        ('Unclassified', 'Unclassified')
    ]
    
    PREDICTION_SOURCE_CHOICES = [
        ('ai', 'AI Predicted'),
        ('manual_override', 'Manual Override'),
        ('fallback_rule', 'Fallback Rule')
    ]

    user_owner = models.EmailField(max_length=255)
    message_id = models.CharField(max_length=512, unique=True)
    subject = models.CharField(max_length=512)
    sender = models.CharField(max_length=255)
    body = models.TextField()
    category = models.CharField(max_length=100, choices=CATEGORY_CHOICES, default="Unclassified")
    received_at = models.DateTimeField()
    is_read = models.BooleanField(default=False)
    
    # Explainability & Metrics
    prediction_source = models.CharField(max_length=50, choices=PREDICTION_SOURCE_CHOICES, default='ai')
    reason_snippet = models.CharField(max_length=512, blank=True, null=True)
    confidence_score = models.IntegerField(blank=True, null=True)
    classification_latency_ms = models.IntegerField(blank=True, null=True)