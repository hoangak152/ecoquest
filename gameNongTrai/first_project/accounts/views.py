from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from .forms import RegisterForm
from django.contrib import messages
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from .models import PlayerData, TrashItem, UserProfile
from .utils import save_register_ip_once
import json
from django.views.decorators.csrf import csrf_exempt
from .trash_runtime import get_active_trash_config, type_from_day, normalize_collection_days, day_label


def register_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        email = request.POST.get("email")
        password = request.POST.get("password")
        re_password = request.POST.get("re_password")

        # 🔍 DEBUG (BẮT BUỘC XEM)
        print("USERNAME =", username)
        print("EMAIL =", email)

        # 1️⃣ Check rỗng
        if not username or not password:
            messages.error(request, "Username và password không được để trống")
            return render(request, "accounts/register.html")

        # 2️⃣ Check password match
        if password != re_password:
            messages.error(request, "Mật khẩu không khớp")
            return render(request, "accounts/register.html")

        # 3️⃣ Check trùng username
        if User.objects.filter(username=username).exists():
            messages.error(request, "Username đã tồn tại")
            return render(request, "accounts/register.html")

        # Check trùng email
        if User.objects.filter(email=email).exists():
            messages.error(request, "Email đã tồn tại")
            return render(request, "accounts/register.html")

        # 4️⃣ TẠO USER
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password
        )

        PlayerData.objects.get_or_create(user=user)

        profile, _ = UserProfile.objects.get_or_create(user=user)
        profile.wants_local_admin = request.POST.get("wants_local_admin") == "1"
        profile.save()

        save_register_ip_once(request, user)

        user.save()

        messages.success(request, "Đăng ký thành công")
        return redirect("accounts:login")

    return render(request, "accounts/register.html")


def login_view(request):
    if request.method == "POST":
        email = request.POST.get("email")
        password = request.POST.get("password")

        try:
            user_obj = User.objects.get(email=email)
            user = authenticate(
                request,
                username=user_obj.username,
                password=password
            )
        except User.DoesNotExist:
            user = None

        if user is not None:
            login(request, user)
            next_url = request.GET.get("next")
            if next_url:
                return redirect(next_url)

            return redirect("map")
        else:
            messages.error(request, "Email hoặc mật khẩu không đúng")

    return render(request, "accounts/login.html")


def logout_view(request):
    logout(request)
    return redirect('/')


@login_required
def get_player_data(request):
    player, _ = PlayerData.objects.get_or_create(user=request.user)
    return JsonResponse({
        "coin": player.coin
    })


@login_required
def trash_config_api(request):
    return JsonResponse(get_active_trash_config(request))


@login_required
def add_trash(request):
    trash_type = request.POST.get("trash_type")
    image = request.POST.get("image")
    gain = int(request.POST.get("gain", 0))

    player, _ = PlayerData.objects.get_or_create(user=request.user)

    player.coin += gain
    if player.coin < 0:
        player.coin = 0
    player.save()

    active_types = set(get_active_trash_config(request)["active_types"])

    if trash_type and image and gain > 0 and trash_type in active_types:
        trash, created = TrashItem.objects.get_or_create(
            player=player,
            trash_type=trash_type,
            image=image,
            defaults={"quantity": 0}
        )
        trash.quantity += 1
        trash.save()

    return JsonResponse({
        "coin": player.coin
    })


@login_required
def gioHang(request):
    player = PlayerData.objects.get(user=request.user)
    trash_list = TrashItem.objects.filter(player=player)
    trash_type_config = get_active_trash_config(request)

    return render(request, "giohang.html", {
        "trash_list": trash_list,
        "trash_type_config": trash_type_config,
    })


@login_required
def get_trash_matrix(request):
    player = PlayerData.objects.get(user=request.user)
    trash_items = TrashItem.objects.filter(player=player)
    trash_type_config = get_active_trash_config(request)
    active_types = trash_type_config["active_types"]

    rows = 4
    cols = max(1, len(active_types))
    matrix = [[None for _ in range(cols)] for _ in range(rows)]

    col_map = {
        trash_type: index
        for index, trash_type in enumerate(active_types)
    }

    col_rows = {
        index: 0
        for index in range(cols)
    }

    for item in trash_items:
        col = col_map.get(item.trash_type)
        if col is None:
            continue

        row = col_rows[col]
        if row >= rows:
            continue

        matrix[row][col] = {
            "img": item.image,
            "count": item.quantity,
            "type": item.trash_type,
        }

        col_rows[col] += 1

    return JsonResponse({
        "matrix": matrix,
        "active_types": active_types,
        "types": trash_type_config["types"],
        "collection_options": trash_type_config.get("collection_options", []),
    })


@login_required
def reset_trash(request):
    player = PlayerData.objects.get(user=request.user)
    TrashItem.objects.filter(player=player).delete()
    return JsonResponse({"ok": True})


@csrf_exempt
@login_required
def collect_trash(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST only"}, status=405)

    data = json.loads(request.body or "{}")
    trash_type_config = get_active_trash_config(request)
    active_types = trash_type_config["active_types"]

    selected_day = normalize_collection_days([data.get("day")])
    selected_day = selected_day[0] if selected_day else ""

    allowed_type = data.get("trash_type") or data.get("type")

    # fallback cho code cũ nếu nơi nào đó vẫn gửi day mà chưa gửi trash_type
    if not allowed_type and selected_day:
        matching_options = [
            option
            for option in trash_type_config.get("collection_options", [])
            if str(option.get("day", "")) == selected_day
        ]

        if len(matching_options) == 1:
            allowed_type = matching_options[0].get("trash_type")
        else:
            allowed_type = type_from_day(selected_day)

    if allowed_type not in active_types:
        return JsonResponse({
            "error": "Loại xe rác này không được bật trong trang quản trị.",
            "active_types": active_types,
            "collection_options": trash_type_config.get("collection_options", []),
        }, status=400)

    type_config = next(
        (
            item
            for item in trash_type_config["types"]
            if item.get("key") == allowed_type
        ),
        None
    )

    configured_days = normalize_collection_days(
        type_config.get("collection_days") if type_config else []
    )

    if configured_days and selected_day not in configured_days:
        return JsonResponse({
            "error": "Thứ này chưa được cấu hình cho xe rác đã chọn.",
            "trash_type": allowed_type,
            "selected_day": selected_day,
            "configured_days": configured_days,
            "collection_options": trash_type_config.get("collection_options", []),
        }, status=400)

    player = PlayerData.objects.get(user=request.user)

    trash_items = TrashItem.objects.filter(
        player=player,
        trash_type=allowed_type
    )

    collected = sum(item.quantity for item in trash_items)

    player.coin += collected
    player.save()

    trash_items.delete()

    rows = 4
    cols = max(1, len(active_types))
    new_matrix = [[None for _ in range(cols)] for _ in range(rows)]

    col_map = {
        trash_type: index
        for index, trash_type in enumerate(active_types)
    }

    col_rows = {
        index: 0
        for index in range(cols)
    }

    remaining_items = TrashItem.objects.filter(player=player)

    for item in remaining_items:
        col = col_map.get(item.trash_type)
        if col is None:
            continue

        row = col_rows[col]
        if row >= rows:
            continue

        new_matrix[row][col] = {
            "img": item.image,
            "count": item.quantity,
            "type": item.trash_type,
        }

        col_rows[col] += 1

    return JsonResponse({
        "coin": player.coin,
        "matrix": new_matrix,
        "added": collected,
        "day": selected_day,
        "day_label": day_label(selected_day),
        "trash_type": allowed_type,
        "active_types": active_types,
        "types": trash_type_config["types"],
        "collection_options": trash_type_config.get("collection_options", []),
    })


def set_level(request):
    if request.method == "POST":
        data = json.loads(request.body)

        level = data.get("level")

        player = PlayerData.objects.get(user=request.user)
        player.current_level = level
        player.save()

        return JsonResponse({"status": "ok"})