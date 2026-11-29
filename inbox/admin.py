from django.contrib import admin

from .models import Conversation, Message


class MessageInline(admin.TabularInline):
    model = Message
    extra = 0
    readonly_fields = ('sender', 'body', 'created_at', 'read_at')


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ('subject', 'member', 'category', 'status', 'assigned_to', 'updated_at')
    list_filter = ('status', 'category')
    search_fields = ('subject', 'member__username')
    inlines = [MessageInline]
