import json
import random
from accounts.models import UserProfile, LeaderboardRound, PlayerData, TrashItem
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from django.utils import timezone
from .decorators import local_admin_required
from .forms import LocalityForm, TrashAssetForm, BinTemplateForm
from .models import (
    LocalityBin,
    TrashAsset,
    ApprovalStatus,
    BinTemplate,
    TrashTemplate,
    DAY_CHOICES,
)
from .services import get_locality_for_request


def _day_options():
    return [
        {"value": str(value), "label": label}
        for value, label in DAY_CHOICES
    ]


def _clean_days(days):
    valid_days = {str(value) for value, _label in DAY_CHOICES}
    cleaned = []

    for day in days:
        day = str(day).strip()

        if day in valid_days and day not in cleaned:
            cleaned.append(day)

    return cleaned


def _attach_selected_days_to_templates(bin_templates, selected_bins):
    bin_by_template_id = {
        bin_item.template_id: bin_item
        for bin_item in selected_bins
        if bin_item.template_id
    }

    for template in bin_templates:
        bin_item = bin_by_template_id.get(template.id)
        template.selected_collection_days = bin_item.collection_day_list if bin_item else []

    return bin_templates


@local_admin_required
def local_dashboard(request):
    profile = request.user.userprofile
    locality = profile.locality

    bins = []
    trash_assets = []

    if locality:
        bins = LocalityBin.objects.filter(
            locality=locality,
            is_active=True
        )

        trash_assets = TrashAsset.objects.filter(
            locality=locality,
            is_active=True
        )

    context = {
        "profile": profile,
        "locality": locality,
        "bins": bins,
        "trash_assets": trash_assets,
    }

    return render(request, "trash_config/local_dashboard.html", context)


@local_admin_required
def locality_create_or_update(request):
    profile = request.user.userprofile
    locality = profile.locality

    if request.method == "POST":
        form = LocalityForm(request.POST, instance=locality)

        if form.is_valid():
            locality = form.save(commit=False)
            locality.created_by = request.user
            locality.approval_status = ApprovalStatus.APPROVED
            locality.is_active = True
            locality.save()

            profile.locality = locality
            profile.save(update_fields=["locality"])

            messages.success(request, "Đã lưu thông tin tỉnh/thành quản lý.")
            return redirect("trash_config:local_dashboard")
    else:
        form = LocalityForm(instance=locality)

    return render(request, "trash_config/locality_form.html", {
        "form": form,
        "locality": locality,
    })
@local_admin_required
def bin_template_create(request):
    profile = request.user.userprofile
    locality = profile.locality

    if not locality:
        messages.error(request, "Bạn cần tạo địa phương trước.")
        return redirect("trash_config:locality_form")
        from accounts.models import UserProfile
    if request.method == "POST":
        form = BinTemplateForm(request.POST, request.FILES)

        if form.is_valid():
            template = form.save()

            bin_item, created = LocalityBin.objects.get_or_create(
                locality=locality,
                trash_type=template.trash_type,
                defaults={
                    "template": template,
                    "created_by": request.user,
                    "label_vi": template.label_vi,
                    "label_en": template.label_en,
                    "approval_status": ApprovalStatus.APPROVED,
                    "is_active": True,
                }
            )

            bin_item.template = template
            bin_item.created_by = request.user
            bin_item.label_vi = template.label_vi
            bin_item.label_en = template.label_en
            bin_item.approval_status = ApprovalStatus.APPROVED
            bin_item.is_active = template.is_active

            if template.image:
                bin_item.image = template.image.name

            if template.audio_vi:
                bin_item.audio_vi = template.audio_vi.name

            if template.audio_en:
                bin_item.audio_en = template.audio_en.name

            bin_item.save()

            messages.success(
                request,
                "Đã tạo thùng rác. Thùng này đã xuất hiện trong Thêm rác và trang cấu hình."
            )
            return redirect("trash_config:local_game_config")
    else:
        form = BinTemplateForm()

    return render(request, "trash_config/bin_form.html", {
        "form": form,
    })

@local_admin_required
def trash_create(request):
    profile = request.user.userprofile

    if not profile.locality:
        messages.error(request, "Bạn cần tạo địa phương trước.")
        return redirect("trash_config:locality_form")

    if request.method == "POST":
        form = TrashAssetForm(request.POST, request.FILES, locality=profile.locality)

        if form.is_valid():
            trash = form.save(commit=False)
            trash.locality = profile.locality
            trash.created_by = request.user

            # Dữ liệu do quản trị địa phương tạo dùng ngay, không cần admin duyệt
            trash.approval_status = ApprovalStatus.APPROVED
            trash.is_active = True

            trash.save()

            messages.success(request, "Đã thêm rác riêng cho địa phương.")
            return redirect("trash_config:local_dashboard")
    else:
        form = TrashAssetForm(locality=profile.locality)

    return render(request, "trash_config/trash_form.html", {
        "form": form,
    })


@local_admin_required
def local_game_config(request):
    profile = request.user.userprofile
    locality = profile.locality

    if not locality:
        messages.error(request, "Bạn cần tạo địa phương trước.")
        return redirect("trash_config:locality_form")

    if request.method == "POST":
        selected_template_ids = request.POST.getlist("bin_templates")

        templates = BinTemplate.objects.filter(
            id__in=selected_template_ids,
            is_active=True
        )

        # Tắt các thùng cũ
        LocalityBin.objects.filter(locality=locality).update(
            is_active=False
        )

        # Bật hoặc tạo thùng được chọn
        for template in templates:
            bin_item, created = LocalityBin.objects.get_or_create(
                locality=locality,
                trash_type=template.trash_type,
                defaults={
                    "template": template,
                    "created_by": request.user,
                    "label_vi": template.label_vi,
                    "label_en": template.label_en,
                    "approval_status": ApprovalStatus.APPROVED,
                    "is_active": True,
                }
            )

            selected_days = _clean_days(
                request.POST.getlist(f"collection_days_{template.id}")
            )

            bin_item.template = template
            bin_item.label_vi = template.label_vi
            bin_item.label_en = template.label_en
            bin_item.created_by = request.user
            bin_item.collection_days = ",".join(selected_days)
            bin_item.approval_status = ApprovalStatus.APPROVED
            bin_item.is_active = True

            if template.image:
                bin_item.image = template.image.name

            if template.audio_vi:
                bin_item.audio_vi = template.audio_vi.name

            if template.audio_en:
                bin_item.audio_en = template.audio_en.name

            bin_item.save()

        messages.success(request, "Đã lưu danh sách thùng rác và lịch xe thu gom.")
        return redirect("trash_config:local_game_config")

    selected_bins = list(LocalityBin.objects.filter(
        locality=locality,
        is_active=True
    ))

    bin_templates = list(BinTemplate.objects.filter(is_active=True))
    bin_templates = _attach_selected_days_to_templates(bin_templates, selected_bins)

    selected_template_ids = [
        bin_item.template_id
        for bin_item in selected_bins
        if bin_item.template_id
    ]

    trash_templates = TrashTemplate.objects.filter(
        is_active=True
    ).order_by("name_vi")

    # Rác đã được địa phương chọn trước đó
    selected_trash_assets = TrashAsset.objects.filter(
        locality=locality,
        is_active=True
    ).select_related("template").order_by("name_vi")

    context = {
        "locality": locality,
        "bin_templates": bin_templates,
        "selected_bins": selected_bins,
        "selected_template_ids": selected_template_ids,
        "trash_templates": trash_templates,
        "selected_trash_assets": selected_trash_assets,
        "day_options": _day_options(),
    }

    return render(request, "trash_config/local_game_config.html", context)


@local_admin_required
@require_POST
def save_local_game_config(request):
    profile = request.user.userprofile
    locality = profile.locality

    if not locality:
        messages.error(request, "Bạn cần tạo địa phương trước.")
        return redirect("trash_config:locality_form")

    raw_assignments = request.POST.get("assignments", "[]")

    try:
        assignments = json.loads(raw_assignments)
    except json.JSONDecodeError:
        messages.error(request, "Dữ liệu phân loại rác không hợp lệ.")
        return redirect("trash_config:local_game_config")

    if not isinstance(assignments, list):
        messages.error(request, "Dữ liệu phân loại rác không đúng định dạng.")
        return redirect("trash_config:local_game_config")

    saved_template_ids = set()

    for item in assignments:
        trash_template_id = item.get("trash_template_id")
        bin_id = item.get("bin_id")

        if not trash_template_id or not bin_id:
            continue

        trash_template = TrashTemplate.objects.filter(
            id=trash_template_id,
            is_active=True
        ).first()

        bin_item = LocalityBin.objects.filter(
            id=bin_id,
            locality=locality,
            is_active=True
        ).first()

        if not trash_template or not bin_item:
            continue

        trash_asset, created = TrashAsset.objects.get_or_create(
            locality=locality,
            template=trash_template,
            defaults={
                "created_by": request.user,
                "name_vi": trash_template.name_vi,
                "name_en": trash_template.name_en,
                "trash_type": bin_item.trash_type,
                "image": trash_template.image.name,
                "approval_status": ApprovalStatus.APPROVED,
                "is_active": True,
            }
        )

        trash_asset.created_by = request.user
        trash_asset.name_vi = trash_template.name_vi
        trash_asset.name_en = trash_template.name_en
        trash_asset.trash_type = bin_item.trash_type
        trash_asset.image = trash_template.image.name
        trash_asset.approval_status = ApprovalStatus.APPROVED
        trash_asset.is_active = True

        if trash_template.audio_vi:
            trash_asset.audio_vi = trash_template.audio_vi.name

        if trash_template.audio_en:
            trash_asset.audio_en = trash_template.audio_en.name

        trash_asset.save()

        saved_template_ids.add(trash_template.id)

    # Những rác trước đó đã chọn nhưng lần này không còn nằm trong cấu hình thì tắt đi
    TrashAsset.objects.filter(
        locality=locality,
        template__isnull=False
    ).exclude(
        template_id__in=saved_template_ids
    ).update(
        is_active=False
    )

    messages.success(request, "Đã lưu thông tin phân loại rác.")
    return redirect("trash_config:local_dashboard")


@local_admin_required
@require_POST
def assign_trash_to_bin(request):
    profile = request.user.userprofile
    locality = profile.locality

    if not locality:
        return JsonResponse({
            "success": False,
            "message": "Bạn chưa có địa phương."
        }, status=400)

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({
            "success": False,
            "message": "Dữ liệu gửi lên không hợp lệ."
        }, status=400)

    trash_template_id = data.get("trash_template_id")
    bin_id = data.get("bin_id")

    trash_template = get_object_or_404(
        TrashTemplate,
        id=trash_template_id,
        is_active=True
    )

    bin_item = get_object_or_404(
        LocalityBin,
        id=bin_id,
        locality=locality,
        is_active=True
    )

    trash_asset, created = TrashAsset.objects.get_or_create(
        locality=locality,
        template=trash_template,
        defaults={
            "created_by": request.user,
            "name_vi": trash_template.name_vi,
            "name_en": trash_template.name_en,
            "trash_type": bin_item.trash_type,
            "image": trash_template.image.name,
            "approval_status": ApprovalStatus.APPROVED,
            "is_active": True,
        }
    )

    trash_asset.created_by = request.user
    trash_asset.name_vi = trash_template.name_vi
    trash_asset.name_en = trash_template.name_en
    trash_asset.trash_type = bin_item.trash_type
    trash_asset.image = trash_template.image.name
    trash_asset.approval_status = ApprovalStatus.APPROVED
    trash_asset.is_active = True

    if trash_template.audio_vi:
        trash_asset.audio_vi = trash_template.audio_vi.name

    if trash_template.audio_en:
        trash_asset.audio_en = trash_template.audio_en.name

    trash_asset.save()

    return JsonResponse({
        "success": True,
        "message": f"Đã gán {trash_asset.name_vi} vào {bin_item.label_vi}. Dữ liệu đã được cập nhật vào game.",
        "trash_type": bin_item.trash_type,
    })


@login_required
def game_config_api(request):
    locality, user_ip = get_locality_for_request(request)

    try:
        level = int(request.GET.get("level", 1))
    except ValueError:
        level = 1

    if not locality:
        return JsonResponse({
            "use_custom_config": False,
            "reason": "Tài khoản chưa được gán địa phương theo thành phố đăng nhập.",
            "user_ip": user_ip,
            "locality": "",
            "level": level,
            "bins": [],
            "trash": [],
        })
    admin_profile = UserProfile.objects.select_related("user", "locality").filter(
        is_local_admin=True,
        admin_approved=True,
        locality=locality,
    ).first()

    if not admin_profile:
        return JsonResponse({
            "use_custom_config": False,
            "reason": "Không có tài khoản quản trị địa phương trùng locality.",
            "user_ip": user_ip,
            "locality": locality.name,
            "level": level,
            "bins": [],
            "trash": [],
            "collection_options": [],
        })
    active_bins = list(
        LocalityBin.objects
        .select_related("template")
        .filter(
            locality=locality,
            approval_status=ApprovalStatus.APPROVED,
            is_active=True,
        )
    )

    active_types = [bin_item.trash_type for bin_item in active_bins]

    if not active_types:
        return JsonResponse({
            "use_custom_config": False,
            "reason": "Địa phương khớp IP nhưng chưa chọn thùng rác.",
            "user_ip": user_ip,
            "locality": locality.name,
            "level": level,
            "bins": [],
            "trash": [],
        })

    trash_queryset = TrashAsset.objects.filter(
        locality=locality,
        level=level,
        trash_type__in=active_types,
        approval_status=ApprovalStatus.APPROVED,
        is_active=True,
    ).only(
        "id",
        "trash_type",
        "name_vi",
        "name_en",
        "image",
        "audio_vi",
        "audio_en",
    )

    trash_list = list(trash_queryset)

    if not trash_list:
        return JsonResponse({
            "use_custom_config": False,
            "reason": "Địa phương khớp IP nhưng chưa có rác.",
            "user_ip": user_ip,
            "locality": locality.name,
            "level": level,
            "bins": [],
            "trash": [],
        })

    random.shuffle(trash_list)

    trash_count_by_level = {
        1: 9,
        2: 9,
        3: 9,
        4: 9,
    }

    trash_count = trash_count_by_level.get(level, 9)
    selected_trash = trash_list[:trash_count]

    bins_data = []

    for bin_item in active_bins:
        bins_data.append({
            "id": bin_item.id,
            "type": bin_item.trash_type,
            "label_vi": bin_item.label_vi,
            "label_en": bin_item.label_en,
            "image": bin_item.image.url if bin_item.image else "",
            "audio_vi": bin_item.audio_vi.url if bin_item.audio_vi else "",
            "audio_en": bin_item.audio_en.url if bin_item.audio_en else "",
            "collection_days": bin_item.collection_day_list,
            "collection_day_labels": bin_item.collection_day_labels,
        })

    trash_data = []

    for index, item in enumerate(selected_trash):
        trash_data.append({
            "id": f"dynamic-trash-{index + 1}",
            "db_id": item.id,
            "type": item.trash_type,
            "name_vi": item.name_vi,
            "name_en": item.name_en,
            "src": item.image.url if item.image else "",
            "audio_vi": item.audio_vi.url if item.audio_vi else "",
            "audio_en": item.audio_en.url if item.audio_en else "",
        })

    collection_options = []

    for bin_item in active_bins:
        days = bin_item.collection_day_list

        if days:
            for day in days:
                collection_options.append({
                    "day": day,
                    "day_label": next(
                        (label for value, label in DAY_CHOICES if str(value) == day),
                        ""
                    ),
                    "trash_type": bin_item.trash_type,
                    "truck_label": bin_item.label_vi,
                    "truck_img": bin_item.image.url if bin_item.image else "",
                })
        else:
            collection_options.append({
                "day": "",
                "day_label": "",
                "trash_type": bin_item.trash_type,
                "truck_label": bin_item.label_vi,
                "truck_img": bin_item.image.url if bin_item.image else "",
            })

    return JsonResponse({
        "use_custom_config": True,
        "reason": "Đã lấy cấu hình game theo địa phương của tài khoản.",
        "user_ip": user_ip,
        "locality": locality.name,
        "level": level,
        "bins": bins_data,
        "trash": trash_data,
        "collection_options": collection_options,
    })
@local_admin_required
@require_POST
def reset_leaderboard(request):
    profile = request.user.userprofile
    locality = profile.locality

    if not locality:
        messages.error(request, "Bạn cần tạo địa phương trước khi reset BXH.")
        return redirect("trash_config:local_dashboard")

    title = request.POST.get("title", "").strip()

    if not title:
        title = f"BXH {locality.name}"

    LeaderboardRound.objects.filter(
        locality=locality,
        is_active=True
    ).update(
        is_active=False,
        reset_at=timezone.now()
    )

    LeaderboardRound.objects.create(
        locality=locality,
        title=title,
        created_by=request.user,
        is_active=True
    )

    if request.POST.get("reset_player_data") == "1":
        user_ids = UserProfile.objects.filter(
            locality=locality
        ).values_list("user_id", flat=True)

        players = PlayerData.objects.filter(user_id__in=user_ids)

        TrashItem.objects.filter(player__in=players).delete()

        players.update(
            coin=0,
            current_level=0
        )

    messages.success(request, "Đã reset BXH cho vòng chơi mới.")
    return redirect("trash_config:local_dashboard")