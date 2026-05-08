from django.shortcuts import redirect
from django.contrib import messages


def local_admin_required(view_func):
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("accounts:login")

        profile = getattr(request.user, "userprofile", None)

        if not profile:
            messages.error(request, "Tài khoản chưa có hồ sơ người dùng.")
            return redirect("index")

        if not profile.is_local_admin or not profile.admin_approved:
            messages.error(request, "Bạn không có quyền vào trang quản trị địa phương.")
            return redirect("index")

        return view_func(request, *args, **kwargs)

    return wrapper