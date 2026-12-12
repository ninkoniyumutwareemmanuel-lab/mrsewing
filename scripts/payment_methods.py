"""Manual-payment information, subject to verified instructions; no gateway.

The latest owner instruction holds real payment activation and does not
authorize cryptocurrency. Keep the original presentation without claiming an
unconfigured recipient or channel is already available for payment.
"""
def payment_methods():
 paths=[('Mobile Money','<rect x="7" y="2" width="14" height="24" rx="3"/><path d="M11 6h6M12 22h4M10 12h8M10 16h5"/>'),('Bank Transfer','<path d="M2 10 14 3l12 7H2ZM4 24h20M7 12v9m7-9v9m7-9v9M2 27h24"/>'),('Payment Assistance','<circle cx="14" cy="14" r="11"/><path d="M10 10a4 4 0 0 1 8 0c0 3-4 3-4 6m0 4v1"/>')]
 return '<ul class="payment-methods" aria-label="Payment arrangements subject to verified instructions">'+''.join('<li><svg width="28" height="28" viewBox="0 0 28 30" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true" focusable="false">'+path+'</svg><span>'+label+'</span></li>' for label,path in paths)+'</ul>'
