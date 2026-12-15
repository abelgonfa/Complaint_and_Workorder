"""Company branding: fills the company name/logo into the page and builds the colour stylesheet."""
import re
from html import escape
import config

def _colour(value, fallback):
    return value if re.fullmatch(r"#[0-9a-fA-F]{3,8}", value or "") else fallback

def _logo_html():
    if config.LOGO_URL:
        return f'<img class="logo" src="{escape(config.LOGO_URL)}" alt="">'
    return f'<span class="logo-badge">{escape(config.INITIALS)}</span>'

def render_index(html):
    """Replace {{PLACEHOLDERS}} in index.html with the settings from config.py."""
    values = {
        "COMPANY_NAME": escape(config.COMPANY_NAME),
        "APP_TITLE": escape(config.APP_TITLE),
        "TAGLINE": escape(config.COMPANY_TAGLINE),
        "LOGO": _logo_html(),
        "FAVICON": f'<link rel="icon" href="{escape(config.LOGO_URL)}">' if config.LOGO_URL else "",
        "BRAND_COLOR": _colour(config.BRAND_COLOR, "#0b5ed7"),
    }
    for key, value in values.items():
        html = html.replace("{{" + key + "}}", value)
    return html

def brand_css():
    light = _colour(config.BRAND_COLOR, "#0b5ed7")
    dark = _colour(config.BRAND_COLOR_DARK, "#5b9dff")
    return (f":root {{ --accent: {light}; }}\n"
            f"@media (prefers-color-scheme: dark) {{ :root {{ --accent: {dark}; }} }}\n")
