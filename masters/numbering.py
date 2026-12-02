"""Document numbers like QT-0001, SO-0001, JC-0001, INV-0001."""
import re


def next_number(model, prefix, field="number"):
    """Return the next number for `prefix`. Call inside a transaction."""
    last = 0
    for value in model.objects.select_for_update().filter(**{f"{field}__startswith": prefix}).values_list(field, flat=True):
        m = re.search(r"(\d+)$", value)
        if m:
            last = max(last, int(m.group(1)))
    return f"{prefix}{last + 1:04d}"
