"""Build-time V2 components: no browser HTML fetching or framework.

Only pages registered with build_site.py use these components. Legacy pages are
intentionally not migrated. site.css preserves the approved stylesheet verbatim;
component_css selects common rules for lighter non-homepage delivery.
"""
from pathlib import Path
import re
ROOT = Path(__file__).resolve().parents[1]
SHARED = ROOT / '_templates/shared'

def header(page='/'):
    from custom_tailoring import component
    return component('header',page)

def legacy_header(page='/'):
    markup = (SHARED/'header.html').read_text().rstrip()
    if page != '/':
        markup = markup.replace('href="#customers-section"', 'href="/#customers-section"').replace('href="#services"', 'href="/#services"')
    from shop_release_hold import public_navigation
    return public_navigation(markup.replace(f'<a href="{page}">', f'<a href="{page}" aria-current="page">', 1))

def footer():
    from custom_tailoring import component
    return component('footer')+'<script src="/assets/request-context.js" defer></script>'

def legacy_footer():
    from shop_release_hold import public_navigation
    return public_navigation((SHARED/'footer.html').read_text().rstrip())

def site_css():
    return (SHARED/'site.css').read_text()+'\n'+(SHARED/'navigation.css').read_text()

def menu_script():
    return (SHARED/'navigation.js').read_text()

def component_css():
    return shared_css(site_css())+'\n'+(ROOT/'_templates/homepage-phase1.css').read_text()+'\n'+(SHARED/'navigation.css').read_text()+'\n.request-context-note{background:#151514;color:#ead099;border:1px solid #8d6d2c;padding:14px;font-size:14px;line-height:1.6;margin:20px auto;max-width:1100px}'

# These are reusable shell and interaction components, including states that are
# absent until navigation, support or quotation dialogs are opened. Selection is
# by the source component family, never by initial DOM or coverage observations.
_BROWSE_COMPONENTS = re.compile(r'^(?:\.line-icon\b|\.centered\b|\.section-action\b|\.home-info-bar\b|\.faq-search-link\b|\.mobile-quote\b|\.top-quote\b|\.services-dropdown\b|#home-navigation\b|\.home-nav-|\.support-footer|\.quotation-|\.quote-|\.honey-field\b|#(?:quote|support)Success\b|\.direct-note\b|\.modal-|\.terms-check\b|\.terms-hint\b|\.whatsapp-btn\b)')

def browse_component_css():
    """Reuse original common rules on the dedicated clothing browse templates.

    Home keeps both complete original stylesheets. The browse renderers own
    their p1/p2/service sections; retain shared forms, modals and every navigation
    rule as well as the common visual primitives. Keep the original sheet order
    so navigation and phase-one overrides have the same cascade as before.
    """
    return (shared_css((SHARED/'site.css').read_text(), _BROWSE_COMPONENTS)
            +'\n'+(SHARED/'navigation.css').read_text()
            +'\n'+shared_css((ROOT/'_templates/homepage-phase1.css').read_text(), _BROWSE_COMPONENTS))

def shared_css(source, extra_selectors=None):
    """Select common design rules without shipping homepage gallery/hero styles.

The approved stylesheet uses ordinary rules and nested @media only. Unknown
at-rules fail explicitly so a future design change cannot silently corrupt CSS.
"""
    source = re.sub(r'/\*.*?\*/', '', source, flags=re.S)
    common = re.compile(r'^(?::root|\*|html|body|img|a(?=\s|$)|button|figure|h[123]|p(?=\s|$)|ul|ol|dl|dd|:focus-visible|\.home-shell|\.home-section|\.home-eyebrow|\.section-heading|\.home-button|\.home-text-link|\.home-arrow|\.visually-hidden|\.skip-link|#site-header|\.homepage-header|\.header-|\.home-brand|\.brand-name|\.home-menu-toggle|\.coming-soon|\.shop-nav|\.mobile-shop|\.js |\.home-final|\.final-|\.homepage-footer|\.footer-|\.social-icons)')
    output = []
    pos = 0
    while pos < len(source):
        start = source.find('{', pos)
        if start == -1:
            if source[pos:].strip():raise ValueError('Unexpected trailing design CSS')
            break
        selector = source[pos:start].strip()
        depth, end, quote = 1, start + 1, None
        while end < len(source) and depth:
            char = source[end]
            if quote:
                if char == quote and source[end-1] != '\\':quote = None
            elif char in "\"'":quote = char
            elif char == '{':depth += 1
            elif char == '}':depth -= 1
            end += 1
        if depth:raise ValueError('Unbalanced approved CSS')
        body = source[start+1:end-1]
        if selector.startswith('@media'):
            nested = shared_css(body, extra_selectors)
            if nested.strip():output.append(selector + ' {\n' + nested + '\n}')
        elif selector.startswith('@'):
            raise ValueError('Unsupported design at-rule: ' + selector)
        else:
            selectors = [s.strip() for s in selector.split(',') if common.match(s.strip()) or (extra_selectors and extra_selectors.match(s.strip()))]
            if selectors:output.append(', '.join(selectors) + ' {' + body + '}')
        pos = end
    return '\n'.join(output)


def services_picker(label='Explore Our Services'):
    """Use the same centrally managed service destinations as the header."""
    from html import escape
    from site_shell import render, configuration
    source=render('header')
    match=re.search(r'<li class="services-dropdown"(?:\s[^>]*)?>\s*(<details(?:\s[^>]*)?>.*?</details>)\s*</li>',source,re.S)
    if not match:raise ValueError('The approved header Services component was not found')
    fragment=match[1]
    if len(re.findall(r'<a\b',fragment))!=len(configuration()['serviceNavigation']):raise ValueError('Services picker disagrees with the central header')
    fragment=fragment.replace('<details>','<details class="about-services-picker" data-service-picker>',1)
    fragment=re.sub(r'<summary>.*?</summary>',lambda _: '<summary class="home-button home-button-gold" role="button" aria-expanded="false">'+escape(label)+' <span aria-hidden="true">⌄</span></summary>',fragment,count=1,flags=re.S)
    from customer_interface import navigation_labels
    return navigation_labels(fragment)
