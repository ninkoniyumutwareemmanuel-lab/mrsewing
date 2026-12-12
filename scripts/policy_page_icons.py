"""Font-independent policy CTA arrows; contractual text is never rewritten."""

ARROW = ('<svg class="policy-link-arrow" width="14" height="14" viewBox="0 0 24 24" '
         'aria-hidden="true" focusable="false" fill="none" stroke="currentColor" '
         'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" '
         'style="display:inline-block;vertical-align:-.12em">'
         '<path d="M4 20 20 4M5 4h15v15"></path></svg>')


def decorate_arrows(source):
    """Only three existing decorative contact/review anchor labels are scoped."""
    for label in ('Contact Mr Sewing', 'Contact us', 'Request a Review'):
        source = source.replace('>' + label + ' ↗</a>', '>' + label + ' ' + ARROW + '</a>')
    return source
