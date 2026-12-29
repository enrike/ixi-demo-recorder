"""Navigation for the real ixi website, before and after the frames migration."""
from urllib.parse import urljoin

MAIN='main.ixi-main'
FRAME='frame[name="body"]'


def site_content(page):
    """Return layout and the actual content scope (Locator or Frame).

    Wait for either known structure, not the legacy frame alone. On the
    modern site the content is its own scrollable main element.
    """
    page.locator(f'{MAIN}, {FRAME}').first.wait_for(state='attached',timeout=20000)
    main=page.locator(MAIN)
    if main.count():
        main.wait_for(state='visible',timeout=20000)
        return 'frameless',main
    frame=page.frame(name='body')
    if frame is None:raise RuntimeError('The ixi site has neither its modern main content nor a usable legacy body frame.')
    frame.locator('body').wait_for(state='attached',timeout=20000)
    return 'frameset',frame


def goto(target,url):
    response=target.goto(url,wait_until='domcontentloaded',timeout=45000)
    if response is not None and not response.ok:
        raise RuntimeError(f'Cannot load {url}: HTTP {response.status}')


def navigate_body(page,root,wrapper,body,layout):
    """Full-page navigation for frameless URLs; nested navigation for old ones."""
    body_url=urljoin(root,body)
    if layout=='frameless':
        goto(page,body_url)
        mode,_=site_content(page)
        return mode
    goto(page,urljoin(root,wrapper))
    mode,scope=site_content(page)
    if mode=='frameset':
        goto(scope,body_url)
        scope.locator('body').wait_for(state='attached',timeout=20000)
    else:
        # The website may have changed between the initial and later loads.
        goto(page,body_url)
        mode,_=site_content(page)
    return mode


def scroll_content(page,amount,ixi_content=True):
    if ixi_content:
        mode,target=site_content(page)
        if mode=='frameless':
            target.evaluate("""(el,n)=>{
                const overflow=getComputedStyle(el).overflowY;
                if (el.scrollHeight>el.clientHeight && /^(auto|scroll|overlay)$/.test(overflow))
                    el.scrollBy({top:n,behavior:'smooth'});
                else window.scrollBy({top:n,behavior:'smooth'});
            }""",amount)
            return
    else:target=page
    target.evaluate("(n)=>window.scrollBy({top:n,behavior:'smooth'})",amount)


def highlight_content(page,phrase,ixi_content=True):
    target=site_content(page)[1] if ixi_content else page
    locator=target.get_by_text(phrase,exact=False).first
    if locator.count():
        locator.scroll_into_view_if_needed(timeout=5000)
