"""Offline mobile shelf scrolling checks with actual production styles."""
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path='/usr/bin/chromium')
    for width in (320,360,393):
        p=browser.new_page(viewport=dict(width=width,height=680),has_touch=True)
        p.set_content("""<style>body{margin:0}</style>
        <body class="oracle-quanta oracle-shelf-open"><main class="app">
        <header class="qtop" style="height:200px">Header</header>
        <section class="card" id="first">First</section>
        <section class="card" id="long"><textarea></textarea><div style="height:1600px">Long</div></section>
        <section class="card" id="last">Last</section>
        </main><footer>End</footer></body>""")
        p.add_style_tag(path='home-mobile-cards-first.css')
        def snap():
            return p.evaluate('getComputedStyle(document.documentElement).scrollSnapType')
        assert snap()=='y mandatory',snap()
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
        p.evaluate('scrollTo(0,240)')
        p.wait_for_timeout(150)
        assert abs(p.locator('#first').bounding_box()['y']-12)<2
        p.evaluate("scrollTo(0,document.getElementById('long').offsetTop+400)")
        p.wait_for_timeout(150)
        assert abs(p.locator('#long').bounding_box()['y']+400)<2
        p.focus('textarea')
        assert snap()=='none'
        p.evaluate('document.activeElement.blur()')
        p.emulate_media(reduced_motion='reduce')
        assert snap()=='none'
        p.emulate_media(reduced_motion='no-preference')
        p.evaluate("document.body.classList.remove('oracle-shelf-open')")
        assert snap()=='y'
        print(width,'PASS')
        p.close()
    browser.close()
