from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.conf import settings
from django.core.mail import send_mail
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.hashers import make_password, check_password
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import timedelta
from .forms import RegisterForm
from django.contrib import messages
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from .models import PlayerData, TrashItem, UserProfile
from .utils import save_register_ip_once, update_login_ip_and_locality
import json
import secrets
import string
from django.views.decorators.csrf import csrf_exempt
from .trash_runtime import get_active_trash_config, type_from_day, normalize_collection_days, day_label
from .leaderboard import record_classification_result
from trash_config.services import get_locality_for_request
from django.db.models import F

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
            update_login_ip_and_locality(request, user)
            next_url = request.GET.get("next")
            if next_url:
                return redirect(next_url)

            return redirect("map")
        else:
            messages.error(request, "Email hoặc mật khẩu không đúng")

    return render(request, "accounts/login.html")



def forgot_password_code_view(request):
    if request.method == "POST":
        email = request.POST.get("email", "").strip().lower()

        user = User.objects.filter(email__iexact=email, is_active=True).first()

        if user:
            code = "".join(secrets.choice(string.digits) for _ in range(6))

            try:
                send_mail(
                    subject="Mã đặt lại mật khẩu Nông Trại Zui Zẻ",
                    message=(
                        f"Mã đặt lại mật khẩu của bạn là: {code}\n\n"
                        "Mã này có hiệu lực trong 10 phút.\n"
                        "Nếu bạn không yêu cầu đổi mật khẩu, hãy bỏ qua email này."
                    ),
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[user.email],
                    fail_silently=False,
                )
            except Exception:
                messages.error(
                    request,
                    "Không gửi được email. Vui lòng kiểm tra cấu hình SMTP trong file .env."
                )
                return redirect("accounts:forgot_password")

            request.session["reset_email"] = user.email
            request.session["reset_code_hash"] = make_password(code)
            request.session["reset_code_expires_at"] = (
                timezone.now() + timedelta(minutes=10)
            ).isoformat()

        messages.success(
            request,
            "Nếu email tồn tại trong hệ thống, mã đặt lại mật khẩu đã được gửi."
        )
        return redirect("accounts:verify_reset_code")

    return render(request, "accounts/forgot_password_code.html")


def verify_reset_code_view(request):
    session_email = request.session.get("reset_email", "")

    if request.method == "POST":
        email = request.POST.get("email", session_email).strip().lower()
        code = request.POST.get("code", "").strip()
        new_password = request.POST.get("new_password", "")
        confirm_password = request.POST.get("confirm_password", "")

        code_hash = request.session.get("reset_code_hash")
        expires_at_raw = request.session.get("reset_code_expires_at")

        is_code_valid = False

        if code_hash and expires_at_raw:
            try:
                expires_at = timezone.datetime.fromisoformat(expires_at_raw)

                if timezone.is_naive(expires_at):
                    expires_at = timezone.make_aware(expires_at)

                is_code_valid = (
                    timezone.now() <= expires_at
                    and check_password(code, code_hash)
                    and email == session_email
                )
            except ValueError:
                is_code_valid = False

        user = User.objects.filter(email__iexact=email, is_active=True).first()

        if not user or not is_code_valid:
            messages.error(request, "Mã xác nhận không đúng hoặc đã hết hạn.")
            return render(
                request,
                "accounts/verify_reset_code.html",
                {"email": email}
            )

        if new_password != confirm_password:
            messages.error(request, "Mật khẩu nhập lại không khớp.")
            return render(
                request,
                "accounts/verify_reset_code.html",
                {"email": email}
            )

        try:
            validate_password(new_password, user)
        except ValidationError as error:
            messages.error(request, " ".join(error.messages))
            return render(
                request,
                "accounts/verify_reset_code.html",
                {"email": email}
            )

        user.set_password(new_password)
        user.save()

        request.session.pop("reset_email", None)
        request.session.pop("reset_code_hash", None)
        request.session.pop("reset_code_expires_at", None)

        messages.success(request, "Đổi mật khẩu thành công. Hãy đăng nhập lại.")
        return redirect("accounts:login")

    return render(
        request,
        "accounts/verify_reset_code.html",
        {"email": session_email}
    )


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

    try:
        gain = int(request.POST.get("gain", 0))
    except (TypeError, ValueError):
        return JsonResponse({"error": "gain không hợp lệ"}, status=400)

    player, _ = PlayerData.objects.get_or_create(user=request.user)

    trash_type_config = get_active_trash_config(request)
    active_types = set(trash_type_config["active_types"])

    is_correct = bool(
        trash_type
        and image
        and gain > 0
        and trash_type in active_types
    )

    update_data = {
        "coin": F("coin") + gain
    }

    if is_correct:
        update_data["classified_count"] = F("classified_count") + 1

    PlayerData.objects.filter(pk=player.pk).update(**update_data)

    PlayerData.objects.filter(pk=player.pk, coin__lt=0).update(coin=0)

    player.refresh_from_db(fields=["coin", "classified_count"])

    if is_correct:
        trash, _ = TrashItem.objects.get_or_create(
            player=player,
            trash_type=trash_type,
            image=image,
            level=player.current_level,
            defaults={"quantity": 0}
        )

        TrashItem.objects.filter(pk=trash.pk).update(
            quantity=F("quantity") + 1
        )

    return JsonResponse({
        "coin": player.coin,
        "classified_count": player.classified_count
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