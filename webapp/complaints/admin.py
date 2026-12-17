# from django.contrib import admin

# Register your models here.

from django.contrib import admin
from .models import Complaint


@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = (
        'tracking_id',
        'title',
        'user',
        'category',
        'severity',
        'status',
        'created_at',
    )

    list_filter = ('status', 'severity', 'category')

    search_fields = ('title', 'description', 'tracking_id')

    readonly_fields = ('tracking_id', 'created_at', 'updated_at')
