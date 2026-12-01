import asyncio
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, select_autoescape
from playwright.sync_api import sync_playwright

from app.core.config import get_settings

settings = get_settings()

_TEMPLATE_DIR = Path(__file__).parent / "templates"
_jinja_env = Environment(
    loader=FileSystemLoader(str(_TEMPLATE_DIR)),
    autoescape=select_autoescape(["html", "xml"]),
)

_pdf_semaphore = asyncio.Semaphore(settings.pdf_max_concurrency)


def _render_sync(html_content: str) -> bytes:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            page = browser.new_page()
            page.set_content(html_content, wait_until="networkidle")
            return page.pdf(format="A4", print_background=True)
        finally:
            browser.close()


async def render_bulletin_pdf(context: dict[str, Any]) -> bytes:
    """Render the bulletin HTML template to A4 PDF bytes with bounded concurrency."""
    template = _jinja_env.get_template("bulletin.html")
    html_content = template.render(**context)

    async with _pdf_semaphore:
        return await asyncio.to_thread(_render_sync, html_content)
