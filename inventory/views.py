from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from masters.models import Material

from .forms import MaterialForm, StockForm
from .models import StockMovement


@login_required
def stock_list(request):
    materials = Material.objects.all()
    recent = StockMovement.objects.select_related("material", "job", "user")[:25]
    return render(request, "inventory/stock_list.html", {"materials": materials, "recent": recent})


@login_required
def material_edit(request, pk=None):
    material = get_object_or_404(Material, pk=pk) if pk else None
    form = MaterialForm(request.POST or None, instance=material)
    if request.method == "POST" and form.is_valid():
        m = form.save()
        opening = form.cleaned_data.get("opening_stock_kg")
        if opening:
            StockMovement.record(m, StockMovement.ADJUST, opening, reference="Opening stock", user=request.user)
        messages.success(request, f"{m} saved.")
        return redirect("stock_list")
    return render(request, "form_page.html", {"form": form, "title": f"Edit {material}" if material else "Add material",
                                              "back": "stock_list"})


@login_required
def stock_move(request, pk, kind):
    material = get_object_or_404(Material, pk=pk)
    if kind not in (StockMovement.RECEIPT, StockMovement.ISSUE):
        return redirect("stock_list")
    form = StockForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        qty = form.cleaned_data["qty_kg"]
        StockMovement.record(material, kind, qty if kind == StockMovement.RECEIPT else -qty,
                             reference=form.cleaned_data["reference"], user=request.user)
        messages.success(request, f"{'Received' if kind == 'receipt' else 'Issued'} {qty} kg {material}. Now {material.stock_kg} kg.")
        return redirect("stock_list")
    title = f"{'Receive' if kind == 'receipt' else 'Issue'} {material} (in stock {material.stock_kg} kg)"
    return render(request, "form_page.html", {"form": form, "title": title, "back": "stock_list"})
