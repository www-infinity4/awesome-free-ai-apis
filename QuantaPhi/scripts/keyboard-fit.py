"""Run locally against the APK WebView page, with every external request blocked."""
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path='/usr/bin/chromium')
    page = browser.new_page(viewport=dict(width=360,height=680))
    page.set_default_timeout(2200)
    page.on('pageerror',lambda e: print(e))
    def serve(r):
        name=urlparse(r.request.url).path.lstrip('/')
        if name in ('bubbles.html','bubbles-ai.js','bubbles-ai.css'):
            r.fulfill(path=Path(name))
        else:
            r.abort()
    page.route('**/*',serve)
    page.goto('https://fixture.test/bubbles.html?nativeOverlay=1')
    field=page.locator('.ba-composer > textarea').first
    field.fill('Synthetic unsent draft')
    for width,height in [(320,260),(360,310),(393,350),(360,680)]:
        page.set_viewport_size(dict(width=width,height=height))
        page.wait_for_timeout(200)
        assert field.input_value()=='Synthetic unsent draft'
        for control in (field,page.locator('.ba-send').first):
            box=control.bounding_box()
            print(width,height,box)
            assert box and box['y']>=0 and box['y']+box['height']<=height+1
            assert control.evaluate('''el=>{const b=el.getBoundingClientRect();
              return [b.top+2,b.bottom-2].every(y=>el.contains(document.elementFromPoint(b.x+b.width/2,y)))}''')
    browser.close()
