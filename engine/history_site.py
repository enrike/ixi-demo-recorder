"""Navigation for the real ixi website, before and after the frames migration."""
from urllib.parse import urljoin
from base64 import b64encode
from pathlib import Path
from time import sleep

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


TRANSIENT_NETWORK_ERRORS=('ERR_INTERNET_DISCONNECTED','ERR_NETWORK_CHANGED',
                          'ERR_CONNECTION_RESET','ERR_CONNECTION_CLOSED',
                          'ERR_CONNECTION_TIMED_OUT','ERR_TIMED_OUT',
                          'ERR_NAME_NOT_RESOLVED','ERR_CONNECTION_REFUSED')


def goto(target,url):
    """Retry temporary network failures, never hide missing pages or other errors."""
    for attempt in range(3):
        try:
            response=target.goto(url,wait_until='domcontentloaded',timeout=45000)
            if response is not None and not response.ok:
                raise RuntimeError(f'Cannot load {url}: HTTP {response.status}')
            return
        except Exception as exc:
            message=str(exc)
            temporary=any(code in message for code in TRANSIENT_NETWORK_ERRORS)
            temporary=temporary or any(f'HTTP {code}' in message for code in (502,503,504))
            temporary=temporary or ('Timeout' in type(exc).__name__ and 'goto' in message.lower())
            if not temporary or attempt==2:raise
            print(f'History navigation temporarily unavailable; retry {attempt+1}/2: {url}',flush=True)
            sleep(2*(attempt+1))


def remember_view(page,path):
    """Store real pixels from an already loaded website viewport."""
    page.screenshot(path=str(path),animations='disabled')


def show_remembered_view(page,path):
    """Display actual captured pixels offline, without any further network request."""
    data=b64encode(Path(path).read_bytes()).decode('ascii')
    page.set_content(
        '<!doctype html><meta charset="utf-8"><style>html,body{margin:0;width:100%;height:100%;overflow:hidden;background:white}img{display:block;width:100%;height:100%;object-fit:contain}</style>'
        f'<img alt="" src="data:image/png;base64,{data}">',
        wait_until='domcontentloaded',timeout=15000)
    page.evaluate("() => document.images[0].decode()")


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
