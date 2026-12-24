# BrandSphere Examples

This folder contains ready-to-use sample documents for testing **Knowledge Base (RAG)**, **Media Library**, and **AI Content Studio** reference inputs.

## Included Files
- `sample-company-profile.txt` — Company overview for a fictional boutique consultancy ("Northstar Advisory")
- `sample-product-catalogue.txt` — Service tiers, deliverables, and FAQs for RAG retrieval testing
- `sample-marketing-brief.md` — Example campaign brief you can adapt for your own launches

## Seeded Demo Accounts
To pre-populate the database with three ready-to-explore demo logins (startup, consultancy, and admin):

```powershell
cd backend
python seed_demo.py
```

Sign in at `http://localhost:3000/login` (or click a button under **Quick Demo Logins**):
- **Startup Founder (`user`):** `demo@brandsphere.app` / `BrandSphereDemo!23` (**KiteFlow Studio** + blank **Client Sandbox**)
- **Marketing Consultant (`user`):** `consultant@brandsphere.app` / `ConsultantDemo!23` (**Northstar Advisory**)
- **Administrator (`admin`):** `admin@brandsphere.app` / `AdminDemo!23` (**BrandSphere HQ**, Admin panel in Settings)

Or register your own account and click **Load sample data** on the **Dashboard** or **Settings** page to populate your active workspace idempotently.

> Reminder: All sample data is illustrative and clearly tagged by provenance. BrandSphere does not automate workflows or publish social media posts.
