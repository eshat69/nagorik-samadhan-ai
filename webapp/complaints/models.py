#from django.db import models

# Create your models here.

import uuid

from django.conf import settings
from django.db import models


class Complaint(models.Model):

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('resolved', 'Resolved'),
        ('rejected', 'Rejected'),
    ]

    SEVERITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
    ]

    tracking_id = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='complaints'
    )

    title = models.CharField(max_length=200)

    description = models.TextField()

    category = models.CharField(
        max_length=100,
        blank=True
    )

    severity = models.CharField(
        max_length=10,
        choices=SEVERITY_CHOICES,
        default='medium'
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )

    # AI-generated predictions (separate from final admin decisions)

    predicted_category = models.CharField(
        max_length=100,
        blank=True
    )

    suggested_severity = models.CharField(
        max_length=10,
        blank=True
    )

    recommended_department = models.CharField(
        max_length=150,
        blank=True
    )

    potential_duplicate = models.BooleanField(
        default=False
    )

    duplicate_similarity = models.FloatField(
        null=True,
        blank=True
    )

    duplicate_status = models.CharField(
        max_length=100,
        blank=True
    )

    similar_complaints = models.JSONField(
        default=list,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.title} - {self.tracking_id}"
