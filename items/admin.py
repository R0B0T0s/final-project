from django.contrib import admin

from .models import Item, RejectionNotice, Tag


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    """Superuser-only debugging view; it bypasses the app's workflow rules."""

    list_display = ("title", "type", "status", "location", "date", "owner")
    list_filter = ("status", "type", "location")
    search_fields = ("title", "description")


admin.site.register(Tag)


@admin.register(RejectionNotice)
class RejectionNoticeAdmin(admin.ModelAdmin):
    list_display = ("item_title", "recipient", "rejected_by", "created_at", "dismissed")
