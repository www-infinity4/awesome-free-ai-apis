"""Offline Story Writer acceptance checks. Run from repository root."""
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    for width in (320, 360, 393):
        page = browser.new_page(viewport=dict(width=width, height=760))
        page.set_default_timeout(2000)
        page.on('pageerror', lambda e: print(e))
        requests = []
        def route(r):
            if r.request.url == 'https://fixture.test/':
                return r.fulfill(content_type='text/html', body='<section id="phiStoryWriter"></section>')
            if 'wikipedia.org' in r.request.url:
                return r.fulfill(json={'title':'Moon','extract':'Moon reference'})
            if '/v1/chat' in r.request.url:
                requests.append(r.request.post_data)
            r.fulfill(status=502,json={'error':'cloudflare_book_generation_failed'})
        page.route('**/*',route)
        def open_editor():
            page.goto('https://fixture.test/')
            page.add_style_tag(path='phi-story-writer.css')
            page.add_script_tag(path='phi-story-writer.js')
        def click(name):
            page.get_by_role('button',name=name,exact=True).click()
        open_editor()
        passage = page.locator('#sw-text')
        passage.fill('Before moon after')
        page.fill('#sw-outline','First\nLast')
        click('Move scene up')
        click('Sources')
        page.fill('#sw-article','Moon')
        click('Load excerpt')
        page.wait_for_selector('#sw-excerpt:visible')
        page.click('#sw-write')
        page.wait_for_selector('text=Retry story')
        open_editor()
        assert page.input_value('#sw-outline') == 'Last\nFirst'
        for mode in ['Write','Sources','Revise']:
            click(mode)
            assert passage.input_value() == 'Before moon after'
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            if mode == 'Sources':
                assert page.locator('aside a').inner_text() == 'Source excerpt · Wikipedia'
                assert not page.locator('#sw-body').inner_text()
        page.click('#sw-write')
        page.wait_for_selector('text=Retry story')
        assert len(requests)==2 and all('Before moon after' in x and 'Moon reference' in x for x in requests)
        passage.evaluate('e=>e.setSelectionRange(7,11)')
        click('Compare selection')
        assert page.inner_text('#sw-before') == 'moon'
        page.fill('#sw-after','sun')
        click('Apply revision')
        assert passage.input_value() == 'Before sun after'
        click('Undo revision')
        assert passage.input_value() == 'Before moon after'
        print(width,'PASS')
        page.close()
