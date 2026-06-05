from django import forms
from .models import Locality, LocalityBin, TrashAsset, BinTemplate, generate_trash_type_code
from accounts.utils import province_key_from_name


class LocalityForm(forms.ModelForm):
    class Meta:
        model = Locality
        fields = [
            "name",
            "province_key",
            "description",
        ]

        widgets = {
            "name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Ví dụ: Quản trị Đồng Nai",
            }),
            "province_key": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Ví dụ: Đồng Nai, Hà Nội, TP.HCM",
            }),
            "description": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3,
                "style": "resize: vertical;",
            }),
        }

        labels = {
            "name": "Tên địa phương",
            "province_key": "Tỉnh/thành quản lý",
            "description": "Mô tả",
        }

        help_texts = {
            "province_key": "Nhập tên tỉnh/thành. Hệ thống sẽ tự chuẩn hóa, ví dụ Đồng Nai → dong_nai.",
        }
    class Meta:
        model = Locality
        fields = [
            "name",
            "province_key",
            "description",
        ]

        widgets = {
            "name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Ví dụ: Quản trị Đồng Nai",
            }),
            "description": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3,
                "style": "resize: vertical;",
            }),
        }

        labels = {
            "name": "Tên địa phương",
            "province_key": "Tỉnh/thành quản lý",
            "description": "Mô tả",
        }
        help_texts = {
            "province_key": "Nhập tên tỉnh/thành. Hệ thống sẽ tự chuẩn hóa, ví dụ Đồng Nai → dong_nai.",
        }

    def clean_province_key(self):
        value = self.cleaned_data.get("province_key", "")

        from accounts.utils import province_key_from_name
        province_key = province_key_from_name(value)

        if not province_key:
            raise forms.ValidationError("Vui lòng nhập tỉnh/thành quản lý.")

        return province_key
class BinTemplateForm(forms.ModelForm):
    class Meta:
        model = BinTemplate
        fields = [
            "trash_type",
            "label_vi",
            "label_en",
            "image",
            "audio_vi",
            "audio_en",
            "is_active",
        ]

        labels = {
            "trash_type": "Mã loại rác",
            "label_vi": "Tên thùng tiếng Việt",
            "label_en": "Tên thùng tiếng Anh",
            "image": "Ảnh thùng rác",
            "audio_vi": "Âm thanh tiếng Việt",
            "audio_en": "Âm thanh tiếng Anh",
            "is_active": "Đang sử dụng",
        }

        help_texts = {
            "trash_type": "Có thể để trống, hệ thống sẽ tự tạo mã từ tên thùng. Ví dụ: thung-rac-nhua.",
        }

        widgets = {
            "trash_type": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Để trống để tự tạo mã",
            }),
            "label_vi": forms.TextInput(attrs={"class": "form-control"}),
            "label_en": forms.TextInput(attrs={"class": "form-control"}),
        }

    def clean_trash_type(self):
        trash_type = self.cleaned_data.get("trash_type", "").strip()

        if not trash_type:
            label_vi = self.cleaned_data.get("label_vi", "")
            trash_type = generate_trash_type_code(label_vi, instance=self.instance)

        return trash_type
class LocalityBinForm(forms.ModelForm):
    class Meta:
        model = LocalityBin
        fields = [
            "trash_type",
            "label_vi",
            "label_en",
            "image",
            "audio_vi",
            "audio_en",
            "collection_days",
            "is_active",
        ]

class TrashAssetForm(forms.ModelForm):
    def __init__(self, *args, locality=None, **kwargs):
        super().__init__(*args, **kwargs)

        choices = []

        if locality:
            bins = LocalityBin.objects.filter(
                locality=locality,
                is_active=True,
            ).order_by("label_vi")

            choices = [
                (bin_item.trash_type, bin_item.label_vi)
                for bin_item in bins
            ]

        if not choices:
            choices = [
                (template.trash_type, template.label_vi)
                for template in BinTemplate.objects.filter(is_active=True).order_by("label_vi")
            ]

        self.fields["trash_type"] = forms.ChoiceField(
            choices=choices,
            label="Thùng rác / loại rác",
            help_text="Danh sách này lấy từ các thùng rác bạn đã tạo hoặc đã bật.",
            widget=forms.Select(attrs={"class": "form-control"}),
        )

        for field_name, field in self.fields.items():
            if field_name not in ["image", "audio_vi", "audio_en", "is_active"]:
                field.widget.attrs.setdefault("class", "form-control")

    class Meta:
        model = TrashAsset
        fields = [
            "name_vi",
            "name_en",
            "trash_type",
            "image",
            "audio_vi",
            "audio_en",
            "is_active",
        ]

        labels = {
            "name_vi": "Tên rác tiếng Việt",
            "name_en": "Tên rác tiếng Anh",
            "trash_type": "Thùng rác / loại rác",
            "image": "Ảnh rác",
            "audio_vi": "Âm thanh tiếng Việt",
            "audio_en": "Âm thanh tiếng Anh",
            "is_active": "Đang sử dụng",
        }