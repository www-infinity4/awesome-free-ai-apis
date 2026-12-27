"""No network or model calls."""
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path='/usr/bin/chromium')
    page = browser.new_page()
    page.set_default_timeout(2000)
    page.on('pageerror',lambda e: print(e))
    page.route('**/*',lambda r:r.abort())
    page.set_content('<section id="phiImageBuilder"></section>')
    page.evaluate("""() => {
      window.count=0;
      window.addEventListener('phi:image:action',()=>count++);
      window.PhiVisualRender={
        direct:async()=> 'Plain composition',
        render:async o=>{window.rendered=o.prompt;return {src:'data:image/png,'}},
        validate:async()=>({width:800,height:800}),
        review:async o=>{window.checked=o.description;return window.grade}
      };
    }""")
    page.add_script_tag(path='phi-image-builder.js')
    def action(name):
        page.click(f'[data-pi-action="{name}"]')
    def build(grade, era='Ancient'):
        page.evaluate('g=>window.grade=g',grade)
        page.fill('#pi-prompt',era+' astronomers observing the sky')
        action('build')
        page.wait_for_selector('[data-stage="finished"]')
    good = dict(status='good',score=91,issues=[])
    for grade in (None,dict(good,status='needs_work'),dict(good,score=55),
                  dict(good,issues=[dict(problem='Wrong rings')])):
        build(grade)
        for field in ('rendered','checked'):
            for phrase in ('no telescopes','polar axis','hands','shadows'):
                assert phrase in page.evaluate(field)
        action('download')
        assert page.evaluate('count') == 0
        action('edit')
    build(good)
    for accept in (False,True):
        page.once('dialog',lambda d:d.accept() if accept else d.dismiss())
        action('download')
        assert page.evaluate('count') == int(accept)
    action('edit')
    build(None,'Modern')
    assert 'no telescopes' not in page.evaluate('rendered')
    action('download')
    assert page.evaluate('count') == 2
    print('Guidance, failed grades, approval and modern control PASS')
    browser.close()
