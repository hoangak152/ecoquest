from django.urls import path
from . import views
app_name = 'accounts'
urlpatterns = [
    path("login/", views.login_view, name="login"),
    path("register/", views.register_view, name="register"),
    path("logout/", views.logout_view, name="logout"),
    path("player-data/", views.get_player_data, name="player_data"),
    path("add-trash/", views.add_trash, name="add_trash"),
    path("gio-hang/", views.gioHang, name="giohang"),
    path("trash-matrix/", views.get_trash_matrix, name="trash_matrix"),
    path("collect-trash/", views.collect_trash),
    path("set-level/", views.set_level, name="set_level"),
    path("trash-config/", views.trash_config_api, name="trash_config_api"),
    path("forgot-password/", views.forgot_password_code_view, name="forgot_password"),
    path("verify-reset-code/", views.verify_reset_code_view, name="verify_reset_code"),
]
