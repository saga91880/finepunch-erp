# Deploying Fine Punch ERP on Render

Render runs the app and a managed PostgreSQL database. It takes care of HTTPS certificates and daily database backups.
Everything is defined in `render.yaml`, so you only need to click through a few screens.

**Expected cost:** about US$7/month for the web service (Starter) and about US$6/month for the database (Basic 256 MB).
Check render.com/pricing for current prices. The free tiers sleep when idle, and free databases are deleted after 30 days, so they are not suitable for real business data.

## 1. Put the code on GitHub
The code has to be in a GitHub repository, private is fine. Render deploys from there.

## 2. Create the Render account
1. Go to https://dashboard.render.com/register and choose **Sign up with GitHub**.
2. Allow Render to access the repository (you can pick just this one repo).
3. Under **Billing**, add a card.

Tip: if the client will pay for hosting long term, create the account with the client's email, or invite them to the workspace later.

## 3. Launch the Blueprint
1. In Render, click **New → Blueprint** and select the repository.
2. Render reads `render.yaml` and shows two resources: `finepunch-db` (PostgreSQL) and `finepunch-erp` (web).
3. It asks for two values:
   - `DJANGO_SUPERUSER_PASSWORD`: a strong password for the first admin login. The username is `admin`.
   - `DJANGO_SUPERUSER_EMAIL`: your email address.
4. Click **Apply**. The first build takes 3 to 5 minutes.
5. Open the URL Render shows (for example `https://finepunch-erp.onrender.com`) and sign in as `admin`.

## 4. Point erp.finepunch.in at it
1. In Render, open `finepunch-erp`, go to **Settings → Custom Domains** and add `erp.finepunch.in`.
2. At the DNS provider for finepunch.in (wherever the domain is managed), add this record:
   - Type `CNAME`, name `erp`, value `finepunch-erp.onrender.com` (use the exact host Render shows)
3. Wait for Render to show **Verified** and **Certificate issued**. This usually takes minutes but can take up to a few hours.

The hostname `erp.finepunch.in` is already set in `DJANGO_ALLOWED_HOSTS`. If you use a different domain, change that environment variable in Render to match.

## 5. First-time setup inside the app
1. Go to **Settings** (`/admin`) → **Company profile** and enter the GSTIN, phone and bank details. These print on invoices.
2. Go to **Settings → Processes** and adjust the rates to Fine Punch's actual costing.
3. Go to **Settings → Users** and add a login for each staff member. Untick *Staff status* for people who don't need the Settings area.
4. In **Inventory**, add each sheet material with its opening stock.
5. In **Customers**, add the client's customers.

## Updating
Every push to the repository's main branch redeploys automatically. Database migrations run during the build.

## Backups
Paid Render PostgreSQL plans include automatic backups with point-in-time recovery. You can also take a manual export from the database's **Recovery** tab.
