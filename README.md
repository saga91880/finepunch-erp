# Fine Punch ERP

A small ERP for Fine Punch Fab Pvt. Ltd., a sheet metal fabrication job shop in Electronic City, Bengaluru.
It is built with Django 5.1 and PostgreSQL.

## Modules

| Module | What it does |
|---|---|
| Enquiries & quotes | Costs each part as blank weight × material rate + process charges (per piece, per bend, per m², per kg) + margin, with a live calculator. A won quote becomes a sales order. |
| Sales orders | Holds the customer PO, due date and items. Releasing an order creates one job card per item and issues sheet stock. |
| Production | A board of job cards moving through cutting, punching, bending, welding, surface finish, assembly and QC. You can assign machines and record QC rejects. Every move is logged on the job card for ISO 9001 traceability. |
| Inventory | Sheet stock in kg by grade and thickness, with a receipt/issue/adjustment ledger and reorder alerts. |
| Dispatch & invoices | GST tax invoice (CGST+SGST within Karnataka, IGST outside it) numbered by financial year, e.g. `INV/26-27/0001`. Also records delivery challan, vehicle and e-way bill. Includes a print view and payment tracking. |
| Customers | GSTIN, state (drives the GST split) and payment terms. |
| Dashboard | Open quotes, jobs in production, late jobs, low stock, receivables and this month's sales. |
| Settings (`/admin`) | Company profile and GSTIN, process rates, machines, users. |

## Run locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py setup_finepunch --demo   # process rates, machines + sample data
python manage.py createsuperuser
python manage.py runserver
```

Locally the app uses SQLite. To use PostgreSQL, set the `POSTGRES_*` variables (see `.env.example`).

## Tests

```bash
python manage.py test
```

## Deploy

See [DEPLOY.md](DEPLOY.md). It deploys to Render using `render.yaml`, with a managed PostgreSQL database in Singapore.

## Code map

- `masters/`: company profile, customers, materials, processes, machines, dashboard, `setup_finepunch` command
- `sales/`: quotes and costing, sales orders, the quote → order → release workflow (`services.py`), tests
- `production/`: job cards, stage events, board
- `inventory/`: stock ledger (`StockMovement.record` keeps `Material.stock_kg` in step)
- `billing/`: invoices, GST split, dispatch (`services.py`)
