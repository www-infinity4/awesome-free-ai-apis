"""Offline Chromium acceptance using production markup, deck and local assets."""
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path='/usr/bin/chromium')
    for width in [320,360,393,1024]:
        p=browser.new_page(viewport={'width':width,'height':780},has_touch=True)
        p.set_default_timeout(3500)
        def serve(route):
            url=urlparse(route.request.url)
            path=Path(url.path.lstrip('/') or 'index.html')
            if path.is_dir():
                path=path/'index.html'
            if (url.netloc=='fixture.test' and path.resolve().is_relative_to(Path.cwd())
                and path.is_file() and (path.suffix in ['.css','.html','.webp','.png','.xml']
                or path.name in ['front-tools.js','oracle-card-deck.js'])):
                route.fulfill(path=path)
            else:
                route.abort()
        p.route('**/*',serve)
        for slug in ['front-sitemap','view-master','shopping-mall','mine-sweeper','cloud-record']:
            p.goto('https://fixture.test/?card='+slug)
            p.wait_for_selector('#oracleCardStage a[href="/'+slug+('.html' if slug in ['front-sitemap','view-master'] else '/')+'"]')
            assert p.locator('#frontGuide a[href="/avatarai/"]').is_visible()
            assert p.locator('#frontGuide').bounding_box()['width']<=width
        p.click('#frontGuide a[href="/front-sitemap.html"]')
        p.wait_for_selector('#pages a[href="/about.html"]')
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
        p.fill('#find','avatar')
        assert p.locator('#pages a:visible').count()==1
        p.click('#pages a[href="/avatarai/"]')
        p.wait_for_selector('#avatar-starter',state='attached')
        p.go_back()
        p.fill('#find','local photos')
        p.click('#pages a[href="/view-master.html"]')
        for i in range(4):
            p.wait_for_function('document.querySelector("#image").naturalWidth>0')
            assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
            p.click('#next')
        assert p.get_attribute('#open','href')=='/avatarai/'
        p.set_input_files('#photos',['assets/bubbles-introduction.webp','assets/phi-data-analyst.webp'])
        assert p.get_attribute('#image','src').startswith('blob:')
        assert p.is_hidden('#open')
        p.keyboard.press('ArrowRight')
        assert p.inner_text('#counter')=='2 / 2'
        p.click('#reset')
        assert p.inner_text('#counter')=='1 / 4'
        print(width,'PASS')
        p.close()
    browser.close()
