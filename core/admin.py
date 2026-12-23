
from django.contrib import admin
from .models import CommunityAnnouncement
from .models import CommunityPost


@admin.register(CommunityAnnouncement)
class CommunityAnnouncementAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'is_pinned',
        'is_published',
        'created_at',
    )

    list_filter = (
        'is_pinned',
        'is_published',
        'created_at',
    )

    search_fields = ('title', 'message')

    list_editable = (
        'is_pinned',
        'is_published',
    )

    readonly_fields = (
        'created_at',
        'updated_at',
    )

    ordering = ('-is_pinned', '-created_at')


@admin.register(CommunityPost)
class CommunityPostAdmin(admin.ModelAdmin):
    list_display = ('author', 'created_at')
    search_fields = ('author__username', 'content')
    list_filter = ('created_at',)
    readonly_fields = ('created_at', 'updated_at')


# ---- core/admin.py ----
from .models import MembershipPayment

@admin.register(MembershipPayment)
class MembershipPaymentAdmin(admin.ModelAdmin):
    list_display = ('user', 'plan', 'period', 'amount', 'status', 'created_at', 'paid_at', 'period_end')
    list_filter = ('status', 'plan', 'period')
    search_fields = ('user__username', 'user__email', 'reference', 'checkout_id')
    readonly_fields = [f.name for f in MembershipPayment._meta.fields]
