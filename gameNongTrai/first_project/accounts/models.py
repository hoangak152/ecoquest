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
    detected_province = models.CharField(
        max_length=100,
        blank=True,
        help_text="Tỉnh/thành hệ thống suy ra từ IP."
    )

    detected_province_key = models.CharField(
        max_length=100,
        blank=True,
        db_index=True,
        help_text="Mã tỉnh/thành đã chuẩn hóa từ IP."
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
    classified_count = models.IntegerField(default=0)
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
class LeaderboardRound(models.Model):
    locality = models.ForeignKey(
        "trash_config.Locality",
        on_delete=models.CASCADE,
        related_name="leaderboard_rounds",
        null=True,
        blank=True
    )

    title = models.CharField(
        max_length=150,
        default="Bảng xếp hạng phân loại"
    )

    is_active = models.BooleanField(default=True)

    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_leaderboard_rounds"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    reset_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        locality_name = self.locality.name if self.locality else "Không có địa phương"
        return f"{self.title} - {locality_name}"


class LeaderboardEntry(models.Model):
    round = models.ForeignKey(
        LeaderboardRound,
        on_delete=models.CASCADE,
        related_name="entries"
    )

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="leaderboard_entries"
    )

    display_name = models.CharField(max_length=150, blank=True)

    score = models.PositiveIntegerField(default=0)
    correct_count = models.PositiveIntegerField(default=0)
    wrong_count = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    last_played = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("round", "user")
        ordering = ["-score", "-correct_count", "wrong_count", "last_played"]

    @property
    def accuracy_percent(self):
        total = self.correct_count + self.wrong_count

        if total <= 0:
            return 0

        return round(self.correct_count * 100 / total)

    def __str__(self):
        return f"{self.display_name or self.user.username} - {self.score}"