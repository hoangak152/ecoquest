from django.db import models
from django.contrib.auth.models import User
from django.utils.text import slugify

class ApprovalStatus(models.TextChoices):
    DRAFT = "draft", "Bản nháp"
    PENDING = "pending", "Chờ duyệt"
    APPROVED = "approved", "Đã duyệt"
    REJECTED = "rejected", "Từ chối"


class TrashType(models.TextChoices):
    ORGANIC = "organic", "Rác hữu cơ"
    RECYCLE = "recycle", "Rác tái chế"
    HAZARD = "hazard", "Rác nguy hại"
    OTHER = "other", "Rác khác"

DEFAULT_TRASH_TYPE_LABELS = {
    TrashType.ORGANIC: "Rác hữu cơ",
    TrashType.RECYCLE: "Rác tái chế",
    TrashType.HAZARD: "Rác nguy hại",
    TrashType.OTHER: "Rác khác",
}


def generate_trash_type_code(label, instance=None):
    base = slugify(label or "thung-rac")[:42].strip("-") or "thung-rac"
    candidate = base
    index = 2

    qs = BinTemplate.objects.filter(trash_type=candidate)
    if instance and instance.pk:
        qs = qs.exclude(pk=instance.pk)

    while qs.exists():
        suffix = f"-{index}"
        candidate = f"{base[:50 - len(suffix)]}{suffix}"
        qs = BinTemplate.objects.filter(trash_type=candidate)

        if instance and instance.pk:
            qs = qs.exclude(pk=instance.pk)

        index += 1

    return candidate


def get_trash_type_label(trash_type, template=None):
    if template and getattr(template, "label_vi", None):
        return template.label_vi

    if not trash_type:
        return ""

    try:
        bin_template = BinTemplate.objects.filter(trash_type=trash_type).first()
        if bin_template:
            return bin_template.label_vi
    except Exception:
        pass

    return DEFAULT_TRASH_TYPE_LABELS.get(trash_type, str(trash_type))

DAY_CHOICES = [
    (1, "Chủ nhật"),
    (2, "Thứ 2"),
    (3, "Thứ 3"),
    (4, "Thứ 4"),
    (5, "Thứ 5"),
    (6, "Thứ 6"),
    (7, "Thứ 7"),
]

DAY_LABELS = dict(DAY_CHOICES)


def normalize_collection_days(value):
    if not value:
        return []

    if isinstance(value, (list, tuple, set)):
        raw_items = value
    else:
        raw_items = str(value).replace(";", ",").replace(" ", ",").split(",")

    valid_days = {str(day) for day, _label in DAY_CHOICES}
    days = []

    for raw in raw_items:
        day = str(raw).strip()

        if day in valid_days and day not in days:
            days.append(day)

    return days


def get_day_label(day):
    try:
        day = int(day)
    except (TypeError, ValueError):
        return ""

    return DAY_LABELS.get(day, "")


class Locality(models.Model):
    name = models.CharField(max_length=100, unique=True)

    province_key = models.CharField(
        max_length=100,
        blank=True,
        db_index=True,
        help_text="Mã tỉnh/thành dùng để match IP. Ví dụ: ho_chi_minh, ha_noi, dong_nai."
    )

    description = models.TextField(blank=True)

    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_localities"
    )

    approval_status = models.CharField(
        max_length=20,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.PENDING
    )

    is_active = models.BooleanField(default=False)

    def __str__(self):
        return self.name


class LocalityIPRule(models.Model):
    locality = models.ForeignKey(
        Locality,
        on_delete=models.CASCADE,
        related_name="ip_rules"
    )

    ip_prefix = models.CharField(
        max_length=50,
        help_text="Ví dụ: 127.0.0.1 hoặc 192.168.1."
    )

    note = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return f"{self.locality.name} - {self.ip_prefix}"


class BinTemplate(models.Model):
    trash_type = models.CharField(
        max_length=50,
        unique=True,
        blank=True,
        help_text="Mã loại rác. Có thể để trống, hệ thống sẽ tự tạo từ tên thùng."
    )

    label_vi = models.CharField(max_length=100)
    label_en = models.CharField(max_length=100, blank=True)

    image = models.ImageField(upload_to="bin_templates/")

    audio_vi = models.FileField(
        upload_to="bin_templates/audio_vi/",
        blank=True,
        null=True
    )

    audio_en = models.FileField(
        upload_to="bin_templates/audio_en/",
        blank=True,
        null=True
    )

    is_active = models.BooleanField(default=True)

    def save(self, *args, **kwargs):
        if not self.trash_type:
            self.trash_type = generate_trash_type_code(self.label_vi, instance=self)
        else:
            self.trash_type = slugify(self.trash_type)[:50] or generate_trash_type_code(
                self.label_vi,
                instance=self
            )

        super().save(*args, **kwargs)
    def __str__(self):
        return self.label_vi


class TrashTemplate(models.Model):
    name_vi = models.CharField(max_length=100)
    name_en = models.CharField(max_length=100, blank=True)

    image = models.ImageField(upload_to="trash_templates/")

    audio_vi = models.FileField(
        upload_to="trash_templates/audio_vi/",
        blank=True,
        null=True
    )

    audio_en = models.FileField(
        upload_to="trash_templates/audio_en/",
        blank=True,
        null=True
    )

    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name_vi


class LocalityBin(models.Model):
    template = models.ForeignKey(
        BinTemplate,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="locality_bins"
    )

    locality = models.ForeignKey(
        Locality,
        on_delete=models.CASCADE,
        related_name="bins"
    )

    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    trash_type = models.CharField(
        max_length=20,
        choices=TrashType.choices
    )

    label_vi = models.CharField(max_length=100)
    label_en = models.CharField(max_length=100, blank=True)

    image = models.ImageField(
        upload_to="bin_images/",
        blank=True,
        null=True,
        help_text="Ảnh thùng rác. Nếu không upload riêng sẽ dùng ảnh từ thùng mẫu."
    )

    audio_vi = models.FileField(
        upload_to="bin_audio/vi/",
        blank=True,
        null=True
    )

    audio_en = models.FileField(
        upload_to="bin_audio/en/",
        blank=True,
        null=True
    )

    collection_days = models.CharField(
        max_length=30,
        blank=True,
        default="",
        help_text="Các thứ xe rác đi thu gom. Ví dụ: 2,4,6"
    )

    approval_status = models.CharField(
        max_length=20,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.PENDING
    )

    is_active = models.BooleanField(default=True)

    def get_collection_days(self):
        return normalize_collection_days(self.collection_days)

    @property
    def collection_day_list(self):
        return self.get_collection_days()

    @property
    def collection_day_labels(self):
        labels = [
            get_day_label(day)
            for day in self.get_collection_days()
        ]

        return ", ".join(label for label in labels if label)

    def get_trash_type_display(self):
        return get_trash_type_label(self.trash_type, self.template)
    class Meta:
        unique_together = ("locality", "trash_type")

    def __str__(self):
        return f"{self.locality.name} - {self.label_vi}"


class TrashAsset(models.Model):
    LEVEL_CHOICES = [
        (1, "Level 1"),
        (2, "Level 2"),
        (3, "Level 3"),
        (4, "Level 4"),
    ]

    locality = models.ForeignKey(
        Locality,
        on_delete=models.CASCADE,
        related_name="trash_assets"
    )

    template = models.ForeignKey(
        TrashTemplate,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="locality_trash_assets"
    )

    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    name_vi = models.CharField(max_length=100)
    name_en = models.CharField(max_length=100, blank=True)

    trash_type = models.CharField(max_length=50)

    level = models.PositiveSmallIntegerField(
        choices=LEVEL_CHOICES,
        default=1
    )

    image = models.ImageField(upload_to="trash_images/")

    audio_vi = models.FileField(
        upload_to="trash_audio/vi/",
        blank=True,
        null=True
    )

    audio_en = models.FileField(
        upload_to="trash_audio/en/",
        blank=True,
        null=True
    )

    approval_status = models.CharField(
        max_length=20,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.PENDING
    )

    is_active = models.BooleanField(default=True)

    def get_trash_type_display(self):
        return get_trash_type_label(self.trash_type)
    def __str__(self):
        return f"{self.name_vi} - {self.locality.name} - Level {self.level}"