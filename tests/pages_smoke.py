"""Exercise the actual Pages project prefix with a local HTTP server and Chromium."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import os
import shutil
from playwright.sync_api import sync_playwright

SITE = Path(__file__).resolve().parents[1] / 'docs'


def visit(browser, url, mobile):
    page = browser.new_page(
        viewport={'width': 390, 'height': 844} if mobile else {'width': 1120, 'height': 740},
        has_touch=mobile, is_mobile=mobile,
    )
    page.set_default_timeout(60000)
    errors = []
    assets = set()
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    page.on("requestfailed", lambda req: errors.append(req.url))

    def response(r):
        if not r.url.startswith(url) or r.status >= 400:
            errors.append((r.status, r.url))
        if r.url.endswith('.glb'):
            assets.add(r.url.split('/')[-1])
    page.on("response", response)

    def press(selector):
        ctl = page.locator(selector)
        if mobile:
            ctl.tap()
        else:
            ctl.click()

    def ready():
        page.wait_for_function("document.querySelector('#world') && !document.querySelector('#play').disabled")

    def check_model():
        page.wait_for_function("preview.scene.isReady()")
        materials = page.evaluate("""() => preview.result.meshes
            .filter(m => m.skeleton && m.material)
            .map(m => [m.material.name, m.material.isReady(m)])""")
        assert materials and all(name.endswith('• Cel') and ok for name, ok in materials)
        assert any(name.startswith('Hair ') for name, _ in materials)

    page.goto(url)
    ready()
    press('#wardrobe')
    page.wait_for_function("window.preview && preview.mode === 'board'")
    check_model()
    press('#face')
    assert page.locator('#face').get_attribute('aria-pressed') == 'true'
    press('#rear')
    press('#skis')
    page.wait_for_function("preview.mode === 'skis'")
    check_model()
    assert page.locator('#rear').get_attribute('aria-pressed') == 'true'
    if not mobile:
        press('#board')
        page.wait_for_function("preview.mode === 'board'")
    press('#ride')
    ready()
    assert ('雙板' if mobile else '單板') in page.locator('#world').get_attribute('aria-label')
    press('#play')
    if mobile:
        press('[data-k="Space"]')
    else:
        page.keyboard.press('Space')
        page.keyboard.down('ArrowRight')
    page.wait_for_function("Number(document.querySelector('#meters').textContent) >= 7")
    if not mobile:
        page.keyboard.up('ArrowRight')
    press('#pause')
    page.wait_for_function("document.querySelector('#play').textContent.startsWith('繼續滑行')")
    meters = int(page.locator('#meters').inner_text())
    press('#play')
    page.wait_for_function("m=>Number(document.querySelector('#meters').textContent)>m",arg=meters)
    assert assets == {'Kiyone-Board.glb','Kiyone-Skis.glb'}, assets
    assert not errors, errors
    print('PASS', 'mobile / skis' if mobile else 'desktop / snowboard')
    page.close()


if __name__ == '__main__':
    with TemporaryDirectory() as root, sync_playwright() as pw:
        shutil.copytree(SITE, Path(root) / 'moon-tide')
        handler = partial(SimpleHTTPRequestHandler, directory=root)
        with ThreadingHTTPServer(('127.0.0.1',0), handler) as http:
            Thread(target=http.serve_forever,daemon=True).start()
            try:
                browser = pw.chromium.launch(headless=True,executable_path=os.getenv('CHROMIUM') or None,
                    args=['--enable-unsafe-swiftshader','--use-angle=swiftshader'])
                for touch in (False,True):
                    visit(browser, f'http://127.0.0.1:{http.server_port}/moon-tide/', touch)
                browser.close()
            finally:
                http.shutdown()
