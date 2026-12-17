"""Navegação pública móvel em uma instância de teste sem dados reais."""
from threading import Thread

from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server
from tests.test_app import Base


def verificar():
    base = Base()
    base.setUp()
    server = make_server("127.0.0.1", 0, base.app)
    Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 320, "height": 640})
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            assert not page.is_visible("nav")
            page.click("#menu")
            assert page.is_visible("nav")
            page.keyboard.press("Escape")
            assert not page.is_visible("nav")
            page.click("#menu")
            page.click("nav a[href='/login']")
            page.wait_for_url("**/login")
            page.click("footer a")
            page.wait_for_url("**/sobre#ajuda")
            page.locator("details summary").first.click()
            assert page.locator("details p").first.is_visible()
            browser.close()
    finally:
        server.shutdown()
        base.tearDown()
        base.doCleanups()


if __name__ == "__main__":
    verificar()
    print("Menu OK")
