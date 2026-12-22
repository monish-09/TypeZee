from django.http import HttpResponse

# Sirf wo pages jo bina login ke khulte hain. Login wale (lessons, exam, battle, leaderboard) yahan nahi.
PUBLIC_PAGES = [
    ("/", "1.0", "daily"),
    ("/guide/", "0.7", "weekly"),
    ("/about/", "0.6", "monthly"),
    ("/roadmap/", "0.6", "weekly"),
    ("/themes/", "0.5", "monthly"),
]


def _base(request):
    return "https://" + request.get_host()


def sitemap_xml(request):
    base = _base(request)
    rows = []
    for path, priority, freq in PUBLIC_PAGES:
        rows.append(
            "  <url><loc>%s%s</loc><changefreq>%s</changefreq><priority>%s</priority></url>"
            % (base, path, freq, priority)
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