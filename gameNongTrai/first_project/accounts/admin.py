from django.contrib import admin

from .models import ( UserProfile, PlayerData, TrashItem, Inventory, Trash,LeaderboardRound,
    LeaderboardEntry,)
from trash_config.models import ApprovalStatus
admin.site.site_header = "QUẢN TRỊ HỆ THỐNG NÔNG TRẠI"
admin.site.site_title = "Admin NongTrai"
admin.site.index_title = "Bảng điều khiển"
def activate_admin_locality(profile):
    locality = getattr(profile, "locality", None)

    if not locality:
        return

    changed_fields = []

    if locality.approval_status != ApprovalStatus.APPROVED:
        locality.approval_status = ApprovalStatus.APPROVED
        changed_fields.append("approval_status")

    if not locality.is_active:
        locality.is_active = True
        changed_fields.append("is_active")

    if changed_fields:
        locality.save(update_fields=changed_fields)
@admin.action(description="Duyệt tài khoản quản trị địa phương")
def approve_local_admin(modeladmin, request, queryset):
    for profile in queryset.select_related("user", "locality"):
        profile.is_local_admin = True
        profile.admin_approved = True

        # Không cho tài khoản địa phương vào Django admin
        profile.user.is_staff = False
        profile.user.save(update_fields=["is_staff"])

        profile.save(update_fields=["is_local_admin", "admin_approved"])

        activate_admin_locality(profile)


@admin.action(description="Hủy quyền quản trị địa phương")
def remove_local_admin(modeladmin, request, queryset):
    for profile in queryset.select_related("user"):
        profile.is_local_admin = False
        profile.admin_approved = False

        profile.user.is_staff = False
        profile.user.save(update_fields=["is_staff"])

        profile.save(update_fields=["is_local_admin", "admin_approved"])


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "wants_local_admin",
        "is_local_admin",
        "admin_approved",
        "register_ip",
        "detected_province",
        "detected_province_key",
        "locality",
    )

    list_filter = (
        "wants_local_admin",
        "is_local_admin",
        "admin_approved",
        "locality",
        "detected_province_key",
    )

    search_fields = (
        "user__username",
        "user__email",
        "register_ip",
        "detected_province",
        "detected_province_key",
        "locality__name",
        "locality__province_key",
    )

    actions = [
        approve_local_admin,
        remove_local_admin,
    ]

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)

        if obj.is_local_admin and obj.admin_approved:
            activate_admin_locality(obj)

@admin.register(LeaderboardRound)
class LeaderboardRoundAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "locality",
        "is_active",
        "created_by",
        "created_at",
        "reset_at",
    )

    list_filter = (
        "is_active",
        "locality",
    )

    search_fields = (
        "title",
        "locality__name",
        "created_by__username",
    )


@admin.register(LeaderboardEntry)
class LeaderboardEntryAdmin(admin.ModelAdmin):
    list_display = (
        "display_name",
        "user",
        "round",
        "score",
        "correct_count",
        "wrong_count",
        "last_played",
    )

    list_filter = (
        "round",
        "round__locality",
    )

    search_fields = (
        "display_name",
        "user__username",
        "user__email",
    )
admin.site.register(PlayerData)
admin.site.register(TrashItem)
admin.site.register(Inventory)
admin.site.register(Trash)