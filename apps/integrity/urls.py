from django.urls import path

from . import views

app_name = "integrity"

urlpatterns = [
    path("event/", views.event, name="event"),
    path("snapshot/", views.snapshot, name="snapshot"),
    path("beat/", views.beat, name="beat"),
    path("screen/shot/", views.screen_shot, name="screen_shot"),
    path("screen/image/<int:pk>/", views.screen_image, name="screen_image"),
    path("screen/<int:pk>/", views.recorder, name="recorder"),
    path("contest/<int:pk>/screen/", views.screen_gallery, name="screen"),
    path("practice/event/", views.practice_event, name="practice_event"),
    path("practice/snapshot/", views.practice_snapshot, name="practice_snapshot"),
    path("practice/", views.practice_report, name="practice_report"),
    path(
        "practice/<int:user_id>/<int:problem_id>/",
        views.practice_decide,
        name="practice_decide",
    ),
    path("audit/", views.audit_log, name="audit"),
    path("report/", views.report_create, name="report"),
    path("reports/", views.reports, name="reports"),
    path("reports/<int:pk>/done/", views.report_done, name="report_done"),
    path("contest/<int:pk>/", views.contest_report, name="contest_report"),
    path(
        "contest/<int:pk>/replay/<int:user_id>/<int:problem_id>/",
        views.replay,
        name="replay",
    ),
    path("flag/<int:pk>/review/", views.flag_review, name="flag_review"),
    path("contest/<int:pk>/flag-run/", views.flag_run, name="flag_run"),
    path("contest/<int:pk>/flag-user/<int:user_id>/", views.flag_user, name="flag_user"),
]
