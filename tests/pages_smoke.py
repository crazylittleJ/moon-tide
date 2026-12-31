"""Exercise the actual Pages project prefix with a local HTTP server and Chromium."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.parse import urlsplit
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
        # Babylon decodes the GLB's embedded JPEG via an in-memory URL.
        # A blob has an origin and UUID, never the site's project path.
        portrait = (r.url.startswith('blob:' + urlsplit(url).scheme + '://' + urlsplit(url).netloc + '/')
                    and r.headers.get('content-type') == 'image/jpeg')
        if r.status >= 400 or not (r.url.startswith(url) or portrait):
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

    def check_sky(tall):
        expected = 'alpenglow-tall.webp' if tall else 'alpenglow.webp'
        page.wait_for_function("""file => {
            const sky = document.querySelector('#sky img')
            return sky.complete && sky.naturalWidth > 0 && sky.currentSrc.endsWith('/' + file)
        }""", arg=expected)
        assert page.evaluate("""() => {
            const sky = document.querySelector('#sky img').getBoundingClientRect()
            const scene = BABYLON.Engine.LastCreatedScene
            const isles = scene.meshes.filter(m => m.name.startsWith('Cloud island '))
            const slope = scene.getMeshByName('Wind swept ridge')
            return sky.left <= 0 && sky.right >= innerWidth - 1 && sky.top <= 0 &&
                sky.bottom > innerHeight * .52 && isles.length === 3 &&
                isles.every(m => m.isReady() && m.getTotalVertices() > 0) &&
                slope.material.isReady(slope)
        }""")

    def check_model():
        page.wait_for_function("preview.scene.isReady()")
        materials = page.evaluate("""() => preview.result.meshes
            .filter(m => m.skeleton && m.material)
            .map(m => [m.material.name, m.material.isReady(m)])""")
        assert materials and all(name.endswith('• Moonlight') and ok for name, ok in materials)
        assert any(name.startswith('Complexion ') for name, _ in materials)
        assert any(name.startswith('Hair ') for name, _ in materials)

    def check_jacket(board):
        assert page.locator('#jacket').get_attribute('aria-pressed') == 'true'
        page.wait_for_function("""() => {
            const sky = document.querySelector('#canopy img')
            const tall = matchMedia('(max-aspect-ratio:4/5)').matches
            return sky.complete && sky.currentSrc.endsWith(tall ? 'alpenglow-tall.webp' : 'alpenglow.webp')
        }""")
        assert page.evaluate("""board => {
            const camera = preview.camera
            return Math.abs(camera.alpha - (board ? Math.PI / 3 : Math.PI / 2)) < .005 &&
                camera.target.y > 1.2 && camera.target.y < 1.3 &&
                [...document.querySelectorAll('.views button')].every(b => {
                    const r = b.getBoundingClientRect()
                    return r.width > 0 && r.left >= 0 && r.right <= innerWidth &&
                        r.top >= 0 && r.bottom <= innerHeight &&
                        document.elementFromPoint(r.x + r.width/2, r.y + r.height/2) === b
                })
        }""", board)

    page.goto(url)
    ready()
    check_sky(mobile)
    if mobile:
        page.set_viewport_size({'width':844,'height':390})
        check_sky(False)
        page.set_viewport_size({'width':390,'height':844})
        check_sky(True)
    press('#wardrobe')
    page.wait_for_function("window.preview && preview.mode === 'board'")
    check_model()
    press('#face')
    assert page.locator('#face').get_attribute('aria-pressed') == 'true'
    if mobile:
        press('#jacket')
    else:
        page.goto(url + 'studio.html#jacket')
        page.wait_for_selector('#jacket[aria-pressed=true]')
    check_jacket(True)
    if mobile:
        page.set_viewport_size({'width':844,'height':390})
        check_jacket(True)
        page.set_viewport_size({'width':390,'height':844})
    press('#skis')
    page.wait_for_function("preview.mode === 'skis'")
    check_jacket(False)
    press('#board')
    page.wait_for_function("preview.mode === 'board'")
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
    check_sky(mobile)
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
