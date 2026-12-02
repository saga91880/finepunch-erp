from django import forms
from django.forms import inlineformset_factory

from masters.models import Customer, Process

from .models import OrderItem, Quote, QuoteLine, SalesOrder

DATE = forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")


class QuoteForm(forms.ModelForm):
    class Meta:
        model = Quote
        fields = ["customer", "enquiry_ref", "date", "valid_until", "status", "notes"]
        widgets = {"date": DATE, "valid_until": DATE, "notes": forms.Textarea(attrs={"rows": 2})}


class QuoteLineForm(forms.ModelForm):
    processes = forms.ModelMultipleChoiceField(queryset=Process.objects.all(), required=False,
                                               widget=forms.CheckboxSelectMultiple)

    class Meta:
        model = QuoteLine
        fields = ["description", "drawing_no", "grade", "thickness_mm", "length_mm", "width_mm",
                  "quantity", "bends", "margin_pct", "processes"]


QuoteLineFormSet = inlineformset_factory(Quote, QuoteLine, form=QuoteLineForm, extra=1, can_delete=True)


class SalesOrderForm(forms.ModelForm):
    class Meta:
        model = SalesOrder
        fields = ["customer", "po_number", "order_date", "due_date", "notes"]
        widgets = {"order_date": DATE, "due_date": DATE, "notes": forms.Textarea(attrs={"rows": 2})}


class OrderItemForm(forms.ModelForm):
    processes = forms.ModelMultipleChoiceField(queryset=Process.objects.all(), required=False,
                                               widget=forms.CheckboxSelectMultiple)

    class Meta:
        model = OrderItem
        fields = ["description", "drawing_no", "hsn", "quantity", "rate", "grade", "thickness_mm",
                  "blank_weight_kg", "processes"]
        help_texts = {"blank_weight_kg": "Per piece; used to issue sheet stock on release."}


OrderItemFormSet = inlineformset_factory(SalesOrder, OrderItem, form=OrderItemForm, extra=1, can_delete=True)


class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = ["name", "contact_person", "phone", "email", "gstin", "address", "city", "state", "payment_terms_days"]
        widgets = {"address": forms.Textarea(attrs={"rows": 2})}

