# PolyStock Inventory Management System Specification

## 1. Product Summary

PolyStock is a lightweight internal inventory management web app for a polymer trading and warehousing business. The business imports polymers and related materials such as PP reprocessed material, HDPE, LDPE, PP prime, off-grades, and sometimes prime materials in container-load quantities. These materials are stocked in a warehouse and dispatched to customers in irregular quantities such as 0.8 MT, 1 MT, 5 MT, 16.25 MT, or full container loads.

The primary goal is to maintain a live operational inventory system independent of Tally. Tally remains the official accounting and GST system, but PolyStock becomes the day-to-day source of truth for physical stock, dispatches, repacking outputs, excess material, and weighted average cost.

The app should be simple enough for low-literacy warehouse workers to use only for dispatch entries, while keeping imports, costs, repacking, corrections, reports, and transaction editing restricted to admin users.

---

## 2. Core Business Problems

### 2.1 Current Issues

- Inventory in Tally is not reliable during the month because sales invoices are made daily but import/purchase entries are updated only at month-end.
- Tally records broad item names like `PP Repro`, without operational grade splits such as natural, yellowish, white, black, or excess.
- Manual labour currently counts bags weekly, but this is error-prone and not updated daily.
- Workers sometimes forget to count or mix up material categories.
- Repacking PP repro creates different grades and regularly reveals excess physical material.
- Excess material cannot be treated casually as normal book stock because the business cannot sell more than it has imported in financial books without proper accounting treatment.
- Excel/Google Sheets would be cumbersome for daily entry and correction.

### 2.2 Desired Outcome

The app should provide:

- Simple mobile dispatch entry for workers.
- Admin purchase/import entry with landed cost per kg.
- Repacking entry to split mixed material into grades.
- Separate normal stock and excess stock tracking.
- Weighted average cost calculation per item code.
- Dashboard showing live stock, average cost, and stock value.
- Excel-like transaction editor for admin corrections.
- Reports for closing stock, dispatches, imports, excess, repacking yield, and stock valuation.
- Easy deployment to a free or low-cost hosted platform.

---

## 3. System Philosophy

### 3.1 Keep Worker Flow Extremely Simple

Workers should only use one page: Dispatch Entry.

Workers should not see:

- Purchase cost.
- Average cost.
- Stock valuation.
- Import records.
- Repacking records.
- Transaction editor.
- Admin dashboard.

Worker task:

```text
Select material -> Select normal/excess -> Enter quantity -> Select MT/bags -> Submit dispatch
```

### 3.2 Admin Controls the System

Admin users handle:

- Imports and purchases.
- Repacking outputs.
- Cost entries.
- Transaction corrections.
- Dashboard review.
- Reports and exports.

### 3.3 Use Transactions, Not Manual Stock Values

The app should not store inventory as a directly editable final number.

Instead:

```text
Current Stock = Sum of active inward transactions - Sum of active outward transactions
```

Every dispatch, import, repacking output, excess entry, and correction should exist as a transaction row.

The admin can edit or delete transaction rows in a spreadsheet-like transaction editor. The dashboard recalculates stock and average cost from the active transaction rows.

### 3.4 Excess Stock Must Stay Separate

Excess material should be tracked separately from normal stock using separate item codes ending with `-X`.

Examples:

- `PP-R-NAT` = PP Repro Natural, normal stock.
- `PP-R-NAT-X` = PP Repro Natural, excess stock.
- `PP-R-YLW` = PP Repro Yellowish, normal stock.
- `PP-R-YLW-X` = PP Repro Yellowish, excess stock.

For pricing and operational decision-making, excess stock should carry the same operational cost as the material source. For accounting, it can remain separately identifiable.

---

## 4. Main User Roles

### 4.1 Worker

Can:

- Add dispatch entries.

Cannot:

- Edit dispatch entries.
- Delete dispatch entries.
- Enter imports.
- Enter repacking.
- View cost.
- View stock value.
- Access dashboard.
- Access transaction editor.

### 4.2 Admin

Can:

- View dashboard.
- Add imports/purchases.
- Add repacking entries.
- Add dispatches.
- Edit transaction table.
- Delete/ignore transaction rows.
- Manage item master.
- View/export reports.
- View costs and stock valuation.

### 4.3 Viewer / Owner

Can:

- View dashboard.
- View reports.
- Optionally export reports.

Cannot unless allowed:

- Edit transactions.
- Add imports.
- Add repacking.

### 4.4 Accountant

Optional role.

Can:

- View monthly reports.
- Export closing stock, dispatch, purchase, and valuation reports.

Cannot:

- Edit operational inventory unless explicitly allowed.

---

## 5. Item Coding System

### 5.1 Suggested Codes

| Code | Meaning | Stock Type |
|---|---|---|
| PP-R-NAT | PP Repro Natural | Normal |
| PP-R-YLW | PP Repro Yellowish | Normal |
| PP-R-BLK | PP Repro Black | Normal |
| PP-R-WHT | PP Repro White | Normal |
| PP-R-NAT-X | PP Repro Natural Excess | Excess |
| PP-R-YLW-X | PP Repro Yellowish Excess | Excess |
| PP-R-BLK-X | PP Repro Black Excess | Excess |
| HDPE-OFF | HDPE Off-grade | Normal |
| LDPE-R | LDPE Reprocessed | Normal |
| PP-PRIME | PP Prime | Normal |
| PP-R-MIXED | PP Repro Mixed / unrepacked source material | Source/normal |
| DAMAGE-HOLD | Damaged or held material | Hold |

### 5.2 Bag Conversion

Most materials are handled in 25 kg bags.

Formula:

```text
1 MT = 1000 kg
1 bag = 25 kg
1 MT = 40 bags
Bags = MT x 40
MT = Bags / 40
```

Examples:

| Quantity | Bags |
|---:|---:|
| 0.80 MT | 32 bags |
| 1.00 MT | 40 bags |
| 5.00 MT | 200 bags |
| 16.25 MT | 650 bags |
| 26.00 MT | 1,040 bags |

---

## 6. Core Screens / Routes

## 6.1 Worker Dispatch Entry

Route:

```text
/dispatch
```

Purpose:

Simple mobile-first form for workers to record dispatches.

Fields:

- Material button/grid.
- Stock type: Normal / Excess.
- Quantity input.
- Unit selector: MT / Bags.
- Auto-converted quantity display.
- Vehicle/customer optional field.
- Current stock display.
- Stock after dispatch display.
- Submit button.

Validation:

- Material required.
- Quantity required and must be greater than zero.
- Unit required.
- If quantity exceeds available stock, show warning or prevent submission depending on admin setting.
- If vehicle/customer is required by setting, block submission until entered.

Worker flow:

```text
1. Select material.
2. Select stock type.
3. Enter quantity.
4. Select MT or Bags.
5. Review conversion.
6. Submit dispatch.
7. System auto-confirms and deducts stock immediately.
```

Dispatch confirmation summary:

- Material.
- Item code.
- Stock type.
- Quantity in MT and bags.
- Vehicle/customer.
- Current stock.
- Stock after dispatch.

After submit:

- Show success screen.
- Show dispatch summary.
- Show buttons:
  - New Dispatch.
  - View Today's Dispatches.

---

## 6.2 Admin Import / Purchase Entry

Route:

```text
/admin/imports/new
```

Purpose:

Admin records a new import or purchase with cost.

Fields:

- Date.
- Supplier/source.
- Material family.
- Import quantity.
- Unit: MT / Bags.
- Landed cost per kg.
- Container number / lot reference.
- Notes.

Buttons:

- Save Import.
- Save & Repack.

On save, create source stock transaction:

```text
+26.00 MT PP-R-MIXED @ ₹100/kg, lot LOT-2026-06-001
```

Preview panel should show:

- Quantity in MT.
- Quantity in bags.
- Landed cost/kg.
- Estimated value.

Estimated value:

```text
Value = Quantity in kg x Landed Cost per kg
```

Example:

```text
26 MT = 26,000 kg
₹100/kg
Estimated value = ₹26,00,000
```

---

## 6.3 Admin Repacking Entry

Route:

```text
/admin/repacking/new
```

Purpose:

Convert imported mixed/source stock into graded normal stock and excess stock.

Fields:

- Source lot.
- Input quantity.
- Output normal stock quantities:
  - PP-R-NAT.
  - PP-R-YLW.
  - PP-R-BLK.
  - PP-R-WHT if needed.
- Output excess stock quantities:
  - PP-R-NAT-X.
  - PP-R-YLW-X.
  - PP-R-BLK-X.
  - PP-R-WHT-X if needed.
- Damage/hold quantity.
- Notes.

Cost behavior:

- All outputs inherit the source lot cost/kg.
- Excess stock also receives the same operational cost/kg.

Example:

Input:

```text
LOT-2026-06-001
PP-R-MIXED
26 MT @ ₹100/kg
```

Outputs:

```text
PP-R-NAT    +16.00 MT @ ₹100/kg
PP-R-YLW    +10.00 MT @ ₹100/kg
PP-R-NAT-X  +0.70 MT @ ₹100/kg
PP-R-YLW-X  +0.30 MT @ ₹100/kg
```

Transactions created:

```text
-26.00 MT PP-R-MIXED @ ₹100/kg
+16.00 MT PP-R-NAT @ ₹100/kg
+10.00 MT PP-R-YLW @ ₹100/kg
+0.70 MT PP-R-NAT-X @ ₹100/kg
+0.30 MT PP-R-YLW-X @ ₹100/kg
```

Yield summary:

- Natural %.
- Yellowish %.
- Black %.
- Excess total.
- Damage/hold total.

Important:

The app should allow excess output to be greater than zero even if normal output already equals input quantity, because repacking physically reveals extra material.

---

## 6.4 Inventory Dashboard

Route:

```text
/dashboard
```

Purpose:

Admin/owner overview of live stock and costs.

Top cards:

- Total physical stock.
- Normal stock.
- Excess stock.
- Estimated stock value.

Main inventory table:

| Item Code | Normal Qty | Excess Qty | Total Physical Qty | Avg Cost | Stock Value |
|---|---:|---:|---:|---:|---:|
| PP-R-NAT | 20.00 MT | 0.80 MT | 20.80 MT | ₹90/kg normal / ₹80/kg excess | ₹18.64L |
| PP-R-YLW | 18.00 MT | 1.50 MT | 19.50 MT | ₹82.22/kg normal / ₹84/kg excess | ₹16.06L |

Buttons:

- Add Import.
- Repacking.
- Dispatch.
- Edit Transactions.
- Export.

Widgets:

- Inventory by item bar chart.
- Recent dispatches table.
- Low/negative stock warnings.
- Excess stock summary.

Search/filter:

- Search item code/name.
- Filter material family.
- Filter stock type.

---

## 6.5 Item Detail Page

Route:

```text
/inventory/:itemCode
```

Example:

```text
/inventory/PP-R-NAT
```

Purpose:

Detailed view for one item.

Cards:

- Current normal stock.
- Current excess stock, if matching excess item exists.
- Total physical stock.
- Weighted average cost normal.
- Weighted average cost excess.
- Estimated total value.

Movement history table:

| Date | Type | Qty | Cost | Reference |
|---|---|---:|---:|---|
| 01-Jun | Repack In | +16 MT | ₹100/kg | LOT-1 |
| 05-Jun | Dispatch | -6 MT | ₹100/kg | TN-01-1234 |
| 12-Jun | Repack In | +10 MT | ₹80/kg | LOT-2 |
| 12-Jun | Excess In | +0.8 MT | ₹80/kg | LOT-2 |

Additional information:

- Item code.
- Item name.
- Category.
- Unit of measure.
- Bag weight.
- Last updated.

Optional chart:

- 30-day stock movement.

---

## 6.6 Transaction Editor

Route:

```text
/admin/transactions
```

Purpose:

Admin spreadsheet-like editor to fix mistakes, double entries, wrong materials, wrong quantities, or missing rows.

Table columns:

| ID | Date | Type | Item | Qty | Unit | Cost/kg | Vehicle/Customer | Notes | Active |
|---|---|---|---|---:|---|---:|---|---|---|

Supported actions:

- Add row.
- Edit cell.
- Save changes.
- Delete selected.
- Export Excel.
- Filter by date.
- Filter by item.
- Filter by type.
- Search vehicle/customer.

Transaction types:

- Import In.
- Repack Source Out.
- Repack In.
- Excess In.
- Dispatch.
- Adjustment In.
- Adjustment Out.
- Damage/Hold.
- Reclassification In.
- Reclassification Out.

Delete behavior:

- Prefer soft delete internally.
- Deleted rows should not count in dashboard calculations.
- User-facing behavior can simply look like deletion.

Validation:

- Quantity cannot be zero.
- Inward transaction should be positive.
- Dispatch/outward transaction should be negative or treated as outward by transaction type.
- Cost/kg required for import/repack/excess inward entries.
- Cost/kg optional/hidden for dispatch entries.
- Unknown item codes not allowed.
- Unit must be MT or Bags.

---

## 6.7 Reports Page

Route:

```text
/reports
```

Reports:

- Closing Stock Report.
- Dispatch Report.
- Import / Purchase Report.
- Excess Stock Report.
- Repacking Yield Report.
- Monthly Movement Report.
- Stock Valuation Report.

Filters:

- Date range.
- Item.
- Material family.
- Stock type.

Output formats:

- View online.
- Export Excel.
- Export PDF later.

Closing Stock Report columns:

| Item Code | Closing Stock MT | Closing Bags | Avg Cost/kg | Stock Value |
|---|---:|---:|---:|---:|

Excess Stock Report columns:

| Item Code | Excess MT | Excess Bags | Operational Avg Cost/kg | Operational Value |
|---|---:|---:|---:|---:|

Dispatch Report columns:

| Date | Item | Quantity MT | Bags | Vehicle/Customer | Entered By |
|---|---|---:|---:|---|---|

Repacking Yield Report columns:

| Lot | Input MT | Natural MT | Yellowish MT | Black MT | Excess MT | Damage MT | Natural % | Yellowish % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|

---

## 6.8 Item Master

Route:

```text
/admin/items
```

Purpose:

Manage allowed item codes so workers never type free-text material names.

Fields:

- Item code.
- Item name.
- Material family.
- Grade/color.
- Stock type: normal/excess/source/hold.
- Bag weight kg.
- Active/inactive.

Actions:

- Add item.
- Edit item.
- Disable item.

---

## 7. Data Model

## 7.1 Users Table

```sql
users
- id
- name
- username
- password_hash
- role          -- worker, admin, viewer, accountant
- is_active
- created_at
- updated_at
```

## 7.2 Items Table

```sql
items
- id
- code              -- PP-R-NAT
- name              -- PP Repro Natural
- material_family   -- PP, HDPE, LDPE
- grade             -- Natural, Yellowish, Black, Prime, Off-grade
- stock_type        -- normal, excess, source, hold
- bag_weight_kg     -- default 25
- is_active
- created_at
- updated_at
```

## 7.3 Lots Table

```sql
lots
- id
- lot_code              -- LOT-2026-06-001
- supplier
- source_material_code  -- PP-R-MIXED
- import_date
- quantity_kg
- landed_cost_per_kg
- container_reference
- notes
- created_by
- created_at
- updated_at
```

## 7.4 Transactions Table

```sql
transactions
- id
- transaction_date
- transaction_type       -- import_in, repack_source_out, repack_in, excess_in, dispatch, adjustment_in, adjustment_out, damage_hold
- item_code
- quantity_kg            -- positive for inward, negative for outward if using signed quantity model
- unit_entered           -- MT or Bags
- quantity_entered       -- original user-entered value
- bags                   -- calculated if applicable
- cost_per_kg            -- required for inward cost-bearing transactions
- lot_code               -- optional
- vehicle_customer       -- optional
- notes
- entered_by
- is_active              -- false if deleted/ignored
- created_at
- updated_at
```

## 7.5 Settings Table

```sql
settings
- key
- value
```

Suggested settings:

```text
allow_negative_stock = false
require_vehicle_customer = false
default_bag_weight_kg = 25
currency = INR
warehouse_name = Main Warehouse
```

---

## 8. Costing Logic

## 8.1 Weighted Average Cost

For each item code, average cost should be calculated using weighted average cost.

Formula:

```text
New Avg Cost = ((Old Qty x Old Avg Cost) + (New Qty x New Cost)) / (Old Qty + New Qty)
```

Dispatches reduce quantity but do not change average cost.

Example:

Existing:

```text
PP-R-NAT: 10 MT @ ₹100/kg
```

New stock:

```text
10 MT @ ₹80/kg
```

New average:

```text
(10 x 100 + 10 x 80) / 20 = ₹90/kg
```

## 8.2 Excess Stock Cost

Excess stock should carry operational cost equal to the source lot cost.

Example:

```text
Import cost: ₹80/kg
Excess found: 0.8 MT PP-R-NAT-X
Operational cost for PP-R-NAT-X: ₹80/kg
```

This ensures sale pricing decisions are not distorted by treating excess as free.

## 8.3 Current Stock Value

```text
Stock Value = Current Quantity kg x Weighted Avg Cost/kg
```

## 8.4 Simple Recalculation Approach

For MVP, it is acceptable to recalculate current inventory and average cost from all active transaction rows whenever dashboard/reports load.

For larger scale later, add cached inventory balances.

---

## 9. Example Business Scenario

### Step 1: First import

```text
26 MT PP Repro Mixed @ ₹100/kg
```

After repacking:

```text
PP-R-NAT: 16 MT @ ₹100/kg
PP-R-YLW: 10 MT @ ₹100/kg
PP-R-NAT-X: 0.7 MT @ ₹100/kg
PP-R-YLW-X: 0.3 MT @ ₹100/kg
```

After some sales, remaining:

```text
PP-R-NAT: 10 MT @ ₹100/kg
PP-R-YLW: 2 MT @ ₹100/kg
PP-R-NAT-X: 0 MT
PP-R-YLW-X: 0.3 MT @ ₹100/kg
```

### Step 2: Second import

```text
26 MT PP Repro Mixed @ ₹80/kg
```

After repacking:

```text
PP-R-NAT: 10 MT @ ₹80/kg
PP-R-YLW: 16 MT @ ₹80/kg
PP-R-NAT-X: 0.8 MT @ ₹80/kg
PP-R-YLW-X: 1.2 MT @ ₹80/kg
```

Updated inventory:

```text
PP-R-NAT: 20 MT @ ₹90/kg
PP-R-YLW: 18 MT @ ₹82.22/kg
PP-R-NAT-X: 0.8 MT @ ₹80/kg
PP-R-YLW-X: 1.5 MT @ ₹84/kg
```

---

## 10. Suggested API Endpoints

For a Flask/FastAPI backend.

### Auth

```text
POST /api/login
POST /api/logout
GET  /api/me
```

### Items

```text
GET    /api/items
POST   /api/items
PATCH  /api/items/:id
DELETE /api/items/:id
```

### Dispatch

```text
POST /api/dispatches
GET  /api/dispatches/today
GET  /api/dispatches
```

### Imports / Lots

```text
POST /api/imports
GET  /api/imports
GET  /api/lots
GET  /api/lots/:lotCode
```

### Repacking

```text
POST /api/repacking
GET  /api/repacking
```

### Transactions

```text
GET    /api/transactions
POST   /api/transactions
PATCH  /api/transactions/:id
DELETE /api/transactions/:id
POST   /api/transactions/bulk-update
```

### Dashboard

```text
GET /api/dashboard/summary
GET /api/dashboard/inventory
GET /api/dashboard/recent-dispatches
GET /api/dashboard/item/:itemCode
```

### Reports

```text
GET /api/reports/closing-stock
GET /api/reports/dispatches
GET /api/reports/imports
GET /api/reports/excess-stock
GET /api/reports/repacking-yield
GET /api/reports/stock-valuation
```

### Export

```text
GET /api/export/transactions.xlsx
GET /api/export/closing-stock.xlsx
GET /api/export/dispatches.xlsx
```

---

## 11. Recommended MVP Tech Stack

Because the project will likely be built with Codex and the user already has Python/Flask experience:

### Option A: Simple Flask MVP

- Backend: Flask.
- Templates: Jinja2.
- Styling: Tailwind CSS or simple CSS.
- Database: SQLite locally, PostgreSQL when hosted.
- Auth: Flask-Login.
- Charts: Chart.js.
- Excel export: openpyxl or pandas.

Pros:

- Simple.
- Easy to understand.
- Fast to build.
- Good for internal tool.

Cons:

- Frontend may feel less app-like unless polished.

### Option B: FastAPI + React

- Backend: FastAPI.
- Frontend: React/Vite.
- Database: PostgreSQL.
- Auth: JWT or session cookies.

Pros:

- More modern.
- Better frontend experience.

Cons:

- More moving parts.
- More work for MVP.

### Recommended Start

Use Flask first unless there is a strong reason to use React.

The MVP can later be rewritten or separated into frontend/backend after workflows are validated.

---

## 12. Deployment Plan

### 12.1 Best Free/Low-Cost Deployment Options

For a small internal app, the easiest free deployment path is:

```text
Render Free Web Service + Render/Supabase Postgres
```

Alternative:

```text
Vercel frontend + Supabase backend/database
```

If building a classic Flask app, Render is simpler than Vercel.

### 12.2 Important Hosting Notes

- Free hosting should be treated as MVP/testing, not mission-critical production.
- Do not store data only in an ephemeral local SQLite file on a free web service.
- Use hosted PostgreSQL for real data.
- Take regular exports/backups.
- For warehouse operations, downtime can be painful; eventually consider a cheap paid plan once the app becomes important.

### 12.3 Recommended Deployment Architecture for MVP

```text
GitHub repo
   -> Render Web Service running Flask
   -> Supabase Postgres database
   -> Daily/weekly Excel export backup
```

Why:

- GitHub gives version control.
- Render can host Python web services.
- Supabase gives a free managed Postgres database.
- Excel exports protect against mistakes or free-tier limitations.

---

## 13. MVP Build Order

### Phase 1: Basic App + Database

- Create Flask app.
- Create database schema.
- Add login.
- Add item master seed data.
- Add dashboard skeleton.

### Phase 2: Dispatch Entry

- Worker mobile page.
- Material buttons.
- Quantity MT/bags conversion.
- Submit dispatch.
- Success page.
- Recent dispatches.

### Phase 3: Imports and Repacking

- Admin import entry.
- Admin repacking entry.
- Cost inheritance.
- Excess stock handling.

### Phase 4: Dashboard Calculations

- Inventory by item.
- Normal/excess split.
- Weighted average cost.
- Stock value.
- Recent dispatches.

### Phase 5: Transaction Editor

- Excel-like table.
- Inline editing.
- Delete selected.
- Save changes.
- Filters.

### Phase 6: Reports and Export

- Closing stock report.
- Dispatch report.
- Excess report.
- Import report.
- Excel export.

### Phase 7: Deployment

- Push to GitHub.
- Deploy to Render.
- Connect Postgres.
- Add environment variables.
- Add backup/export routine.

---

## 14. Initial Seed Data

```text
PP-R-NAT      PP Repro Natural          normal   25 kg bag
PP-R-YLW      PP Repro Yellowish        normal   25 kg bag
PP-R-BLK      PP Repro Black            normal   25 kg bag
PP-R-WHT      PP Repro White            normal   25 kg bag
PP-R-NAT-X    PP Repro Natural Excess   excess   25 kg bag
PP-R-YLW-X    PP Repro Yellowish Excess excess   25 kg bag
PP-R-BLK-X    PP Repro Black Excess     excess   25 kg bag
PP-R-WHT-X    PP Repro White Excess     excess   25 kg bag
PP-R-MIXED    PP Repro Mixed            source   25 kg bag
HDPE-OFF      HDPE Off-grade            normal   25 kg bag
LDPE-R        LDPE Reprocessed          normal   25 kg bag
PP-PRIME      PP Prime                  normal   25 kg bag
DAMAGE-HOLD   Damaged / Hold Material   hold     25 kg bag
```

---

## 15. Non-Goals for MVP

Do not include initially:

- GST invoicing.
- Customer ledger.
- Sale price tracking.
- Profit reports.
- Tally integration.
- Barcode/QR scanning.
- RFID.
- Complex warehouse location tracking.
- Labour payroll.
- Full ERP modules.

These can be added later if the inventory workflow works well.

---

## 16. Future Enhancements

Possible later additions:

- Tally export/import support.
- Customer-wise dispatch history.
- Sales price and gross margin tracking.
- Supplier yield analytics.
- Material photo uploads.
- Weighbridge slip upload.
- Physical stock count module.
- Low-stock alerts.
- WhatsApp dispatch summary to admin.
- Role-based approval for major corrections.
- Offline-capable mobile dispatch form.
- Progressive Web App installation on worker phones.

---

## 17. Key Product Rules

1. Workers only enter dispatches.
2. Dispatches auto-confirm and reduce stock immediately.
3. Workers cannot edit or delete entries.
4. Admin can edit/delete transaction rows from the transaction editor.
5. Inventory is calculated from transactions, not manually stored as final stock.
6. Normal and excess stock stay separate.
7. Excess stock carries operational cost for pricing decisions.
8. Purchases/imports are entered only by admin.
9. Repacking inherits cost from source lot.
10. Tally remains accounting software; PolyStock is the operational inventory system.

---

## 18. Codex Prompt Starter

Use this prompt with Codex when starting the build:

```text
Build a Flask-based internal inventory management web app called PolyStock using this specification.

Start with an MVP using Flask, Jinja templates, SQLite locally, and SQLAlchemy models. The app should have login roles for worker and admin. Workers should only access /dispatch. Admins should access /dashboard, /admin/imports/new, /admin/repacking/new, /admin/transactions, /admin/items, and /reports.

Implement a transaction-ledger inventory model where all current stock is calculated from active transactions. Include item master seed data for PP-R-NAT, PP-R-YLW, PP-R-BLK, PP-R-NAT-X, PP-R-YLW-X, PP-R-BLK-X, PP-R-MIXED, HDPE-OFF, LDPE-R, PP-PRIME, and DAMAGE-HOLD.

The dispatch page must be mobile-first, with large material buttons, normal/excess stock toggle, MT/bags unit selector, automatic conversion using 1 MT = 40 bags, current stock display, stock after dispatch display, and a submit confirmation/success screen.

The admin import page must record supplier, material family, lot code, quantity, unit, landed cost/kg, and notes. The repacking page must convert source lot quantity into normal outputs and excess outputs while applying the same source cost/kg to all outputs.

The dashboard must show current inventory by item, normal/excess quantities, weighted average cost/kg, stock value, total physical stock, total excess stock, and recent dispatches.

The transaction editor should be an Excel-like admin table where rows can be edited, added, saved, or soft-deleted. Dashboard calculations should ignore soft-deleted rows.

Keep the first version simple and readable. Prioritize correct data model and calculations over visual polish.
```
