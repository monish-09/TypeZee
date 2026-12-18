from django.http import HttpResponse
from django.urls import reverse

# Sirf wo pages jo bina login ke khulte hain. Login wale (lessons, exam, battle) yahan nahi.
# Agar leaderboard login maangta hai to ("leaderboard", ...) wali line hata do.
PUBLIC_PAGES = [
    ("home", "1.0", "daily"),
    ("guide", "0.7", "weekly"),
    ("themes", "0.5", "monthly"),
    ("leaderboard", "0.6", "daily"),
]


def _base(request):
    return "https://" + request.get_host()


def sitemap_xml(request):
    base = _base(request)
    rows = []
    for name, priority, freq in PUBLIC_PAGES:
        rows.append(
            "  <url><loc>%s%s</loc><changefreq>%s</changefreq><priority>%s</priority></url>"
            % (base, reverse(name), freq, priority)
        )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(rows)
        + "\n</urlset>\n"
    )
    return HttpResponse(xml, content_type="application/xml")


def robots_txt(request):
    txt = (
        "User-agent: *\n"
        "Allow: /\n"
        "Disallow: /admin/\n"
        "Disallow: /accounts/\n"
        "Disallow: /social/\n"
        "Disallow: /battle/\n"
        "Disallow: /save/\n"
        "Disallow: /feedback/\n"
        "Disallow: /send-otp/\n"
        "Disallow: /verify-otp/\n"
        "\n"
        "Sitemap: %s/sitemap.xml\n" % _base(request)
    )
    return HttpResponse(txt, content_type="text/plain")