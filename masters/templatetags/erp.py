from decimal import ROUND_HALF_UP, Decimal

from django import template

register = template.Library()


def indian_group(n: int) -> str:
    s = str(abs(n))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts) + "," + tail
    return ("-" if n < 0 else "") + s


@register.filter
def inr(value, decimals=0):
    """₹12,34,567 (Indian digit grouping)."""
    try:
        d = Decimal(value or 0)
    except Exception:
        return value
    if int(decimals):
        q = d.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        whole = int(q)
        frac = abs(q - whole)
        return f"₹{indian_group(whole)}.{int(frac * 100):02d}"
    return f"₹{indian_group(int(d.quantize(Decimal('1'), rounding=ROUND_HALF_UP)))}"


@register.filter
def status_class(value):
    return {"Won": "ok", "Paid": "ok", "Dispatched": "ok", "Ready to dispatch": "ok", "Ready": "ok",
            "Lost": "bad", "Overdue": "bad", "Unpaid": "warn", "In production": "warn", "Sent": "warn"}.get(str(value), "")
