from flask import Blueprint, Response, request
from xml.etree.ElementTree import Element, SubElement, tostring

PUBLIC_BASE = "http://marketnovaai.dynv6.net"

PUBLIC_PAGES = {
    "/": (
        "MarketNova AI | Intelligence Beyond Data",
        "AI-powered marketing analytics and business intelligence."
    ),
    "/features": (
        "Features | MarketNova AI",
        "Explore intelligent marketing analytics and AI business tools."
    ),
    "/solutions": (
        "Business Solutions | MarketNova AI",
        "Discover data-driven solutions for smarter business decisions."
    ),
    "/pricing": (
        "Pricing | MarketNova AI",
        "Explore MarketNova AI subscription plans and features."
    ),
    "/resources": (
        "Resources | MarketNova AI",
        "Explore marketing intelligence resources and business insights."
    ),
    "/contact": (
        "Contact | MarketNova AI",
        "Connect with the MarketNova AI team."
    ),
}

seo_bp = Blueprint("website_seo", __name__)


@seo_bp.get("/robots.txt")
def robots():
    content = (
        "User-agent: *\n"
        "Allow: /\n"
        "Disallow: /api/\n"
        "Disallow: /health\n"
        f"Sitemap: {PUBLIC_BASE}/sitemap.xml\n"
    )
    return Response(content, mimetype="text/plain")


@seo_bp.get("/sitemap.xml")
def sitemap():
    urlset = Element(
        "urlset",
        xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"
    )

    for path in PUBLIC_PAGES:
        url = SubElement(urlset, "url")
        SubElement(url, "loc").text = PUBLIC_BASE + path

    return Response(
        tostring(urlset, encoding="utf-8", xml_declaration=True),
        mimetype="application/xml"
    )


def install_website_seo(app):
    app.register_blueprint(seo_bp)

    @app.context_processor
    def website_seo_context():
        page = PUBLIC_PAGES.get(request.path)

        return {
            "website_seo": {
                "indexable": page is not None,
                "canonical": PUBLIC_BASE + request.path,
                "title": page[0] if page else "MarketNova AI",
                "description": page[1] if page else "",
                "structured_data": {
                    "@context": "https://schema.org",
                    "@type": "WebSite",
                    "name": "MarketNova AI",
                    "url": PUBLIC_BASE + "/",
                    "description": PUBLIC_PAGES["/"][1]
                }
            }
        }

    @app.after_request
    def website_indexing_headers(response):
        if (
            request.path not in PUBLIC_PAGES
            and request.path not in ("/robots.txt", "/sitemap.xml")
            and not request.path.startswith("/static/")
        ):
            response.headers["X-Robots-Tag"] = "noindex, nofollow"

        return response
