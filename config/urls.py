"""
URL configuration for config project.
"""
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path, include
from django.views.generic import TemplateView
from typingtest import auth_pages, feedback, seo

urlpatterns = [
    path("robots.txt", seo.robots_txt, name="robots"),
    path("sitemap.xml", seo.sitemap_xml, name="sitemap"),
    path("accounts/login/", auth_pages.Login.as_view(), name="login"),
    path(
        "accounts/password_reset/",
        auth_views.PasswordResetView.as_view(
            html_email_template_name="registration/reset_email_html.html"
        ),
        name="password_reset",
    ),
    path("about/", TemplateView.as_view(template_name="typingtest/about.html"), name="about"),
    path("privacy/", TemplateView.as_view(template_name="registration/privacy.html"), name="privacy"),
    path("terms/", TemplateView.as_view(template_name="registration/terms.html"), name="terms"),
    path("security/", TemplateView.as_view(template_name="typingtest/security.html"), name="security"),
    path("feedback/", feedback.submit, name="feedback"),
    path("social/", include("allauth.urls")),
    path("admin/", admin.site.urls),
    path("accounts/", include("django.contrib.auth.urls")),
    path("", include("typingtest.urls")),
]