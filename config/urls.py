from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path

from billing import views as billing
from inventory import views as inventory
from masters import views as masters
from production import views as production
from sales import views as sales

admin.site.site_header = "Fine Punch ERP administration"

urlpatterns = [
    path("", masters.dashboard, name="dashboard"),
    path("login/", auth_views.LoginView.as_view(), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    # Sales
    path("quotes/", sales.quote_list, name="quote_list"),
    path("quotes/new/", sales.quote_edit, name="quote_new"),
    path("quotes/<int:pk>/", sales.quote_edit, name="quote_edit"),
    path("quotes/<int:pk>/win/", sales.quote_win, name="quote_win"),
    path("quotes/<int:pk>/lose/", sales.quote_lose, name="quote_lose"),
    path("orders/", sales.order_list, name="order_list"),
    path("orders/new/", sales.order_edit, name="order_new"),
    path("orders/<int:pk>/", sales.order_detail, name="order_detail"),
    path("orders/<int:pk>/edit/", sales.order_edit, name="order_edit"),
    path("orders/<int:pk>/release/", sales.order_release, name="order_release"),
    path("orders/<int:order_pk>/dispatch/", billing.dispatch, name="order_dispatch"),
    path("customers/", sales.customer_list, name="customer_list"),
    path("customers/new/", sales.customer_edit, name="customer_new"),
    path("customers/<int:pk>/", sales.customer_edit, name="customer_edit"),
    # Production
    path("production/", production.board, name="board"),
    path("production/jobs/<int:pk>/", production.job_detail, name="job_detail"),
    path("production/jobs/<int:pk>/<str:action>/", production.job_action, name="job_action"),
    # Inventory
    path("inventory/", inventory.stock_list, name="stock_list"),
    path("inventory/new/", inventory.material_edit, name="material_new"),
    path("inventory/<int:pk>/", inventory.material_edit, name="material_edit"),
    path("inventory/<int:pk>/<str:kind>/", inventory.stock_move, name="stock_move"),
    # Billing
    path("invoices/", billing.invoice_list, name="invoice_list"),
    path("invoices/<int:pk>/", billing.invoice_detail, name="invoice_detail"),
    path("invoices/<int:pk>/paid/", billing.invoice_paid, name="invoice_paid"),
    path("admin/", admin.site.urls),
]
