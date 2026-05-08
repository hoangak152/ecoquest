from django.db import models
from django.conf import settings

User = settings.AUTH_USER_MODEL


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)

    google_id = models.CharField(
        max_length=255,
        unique=True,
        null=True,
        blank=True
    )

    phone = models.CharField(max_length=20, blank=True)

    wants_local_admin = models.BooleanField(default=False)
    is_local_admin = models.BooleanField(default=False)
    admin_approved = models.BooleanField(default=False)

    register_ip = models.CharField(
        max_length=50,
        blank=True,
        help_text="IP tự động lưu khi người dùng đăng ký. Game sẽ dùng IP này để xác định địa phương."
    )


    locality = models.ForeignKey(
        "trash_config.Locality",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="user_profiles"
    )

    def __str__(self):
        return self.user.username


class PlayerData(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    coin = models.IntegerField(default=0)
    current_level = models.IntegerField(default=0)
    def __str__(self):
        return self.user.username


class TrashItem(models.Model):
    TRASH_TYPE = (
        ("organic", "Rác hữu cơ"),
        ("recycle", "Rác tái chế"),
        ("hazard", "Rác y tế"),
        ("other", "Rác nguy hại"),
    )

    player = models.ForeignKey(
        PlayerData,
        on_delete=models.CASCADE,
        related_name="trash"
    )
    trash_type = models.CharField(max_length=50)
    image = models.CharField(max_length=255)
    quantity = models.IntegerField(default=0)

    level = models.IntegerField(default=0)  # 👈 THÊM

    class Meta:
        unique_together = ("player", "trash_type", "image", "level")  # 👈 SỬA

    def get_trash_type_display(self):
        try:
            from trash_config.models import get_trash_type_label
            return get_trash_type_label(self.trash_type)
        except Exception:
            return self.trash_type
class Inventory(models.Model):
    ITEM_TYPE = (
        ('product','Product'),
        ('pet','Pet')
    )

    user = models.ForeignKey(User,on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    img = models.CharField(max_length=200)
    type = models.CharField(max_length=10,choices=ITEM_TYPE)
    count = models.IntegerField(default=1)

    def __str__(self):
        return f"{self.user.username} - {self.name}"

class Trash(models.Model):
    TYPE_CHOICES = [
        ('organic', 'Organic'),
        ('recycle', 'Recycle'),
        ('hazard', 'Hazard'),
        ('other', 'Other'),
    ]

    name = models.CharField(max_length=100)
    image = models.CharField(max_length=255)
    sound = models.CharField(max_length=50)
    type = models.CharField(max_length=10, choices=TYPE_CHOICES)

    def __str__(self):
        return self.name
