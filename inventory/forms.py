from django import forms

from masters.models import Material


class MaterialForm(forms.ModelForm):
    opening_stock_kg = forms.DecimalField(required=False, min_value=0, help_text="Only when adding a new material.")

    class Meta:
        model = Material
        fields = ["grade", "thickness_mm", "description", "sheet_size", "rate_per_kg", "reorder_level_kg"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            del self.fields["opening_stock_kg"]


class StockForm(forms.Form):
    qty_kg = forms.DecimalField(label="Quantity (kg)", min_value=0.01, decimal_places=2)
    reference = forms.CharField(max_length=120, required=False, label="GRN / supplier / job ref")
