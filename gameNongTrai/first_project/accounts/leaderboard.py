from django.db import transaction

from .models import LeaderboardRound, LeaderboardEntry


def get_active_round(locality, created_by=None):
    active_round = LeaderboardRound.objects.filter(
        locality=locality,
        is_active=True
    ).order_by("-created_at").first()

    if active_round:
        return active_round

    title = f"BXH {locality.name}" if locality else "BXH tài khoản chưa có tỉnh"

    return LeaderboardRound.objects.create(
        locality=locality,
        title=title,
        created_by=created_by,
        is_active=True
    )


def record_classification_result(user, locality=None, is_correct=False, is_wrong=False):
    if not user or not user.is_authenticated:
        return None

    if locality is None:
        profile = getattr(user, "userprofile", None)
        locality = getattr(profile, "locality", None) if profile else None

    # Quan trọng:
    # Không return khi locality None.
    # locality None sẽ được dùng cho BXH các tài khoản không có tỉnh.

    with transaction.atomic():
        active_round = get_active_round(locality, created_by=user)

        entry, created = LeaderboardEntry.objects.select_for_update().get_or_create(
            round=active_round,
            user=user,
            defaults={
                "display_name": user.get_full_name() or user.username,
                "score": 0,
                "correct_count": 0,
                "wrong_count": 0,
            }
        )

        entry.display_name = user.get_full_name() or user.username

        if is_correct:
            entry.correct_count += 1
            entry.score += 1

        if is_wrong:
            entry.wrong_count += 1

        entry.save()

        return entry