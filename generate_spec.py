"""
Generates a clean, accurate OpenAPI 3.0 spec (openapi.json) containing ONLY
the real Frappe / ERPNext endpoints actually called by Havano POS 2026.

Every endpoint documents which fields from `company_defaults` (captured on
Admin Login) are inserted into headers, query params, or JSON payloads.
"""

import json
from pathlib import Path

AUTH_SECURITY = [{"FrappeTokenAuth": []}]

spec = {
    "openapi": "3.0.3",
    "info": {
        "title": "HavanoERP — SAP Integration API",
        "version": "2.0.9",
        "description": (
            "Exact live endpoints for SAP <-> HavanoERP integration. "
            "Step 1: Call POST /api/method/saas_api.www.api.login to capture "
            "api_key, api_secret, and company_defaults (company, warehouse, cost_center, currency). "
            "Step 2: All Pull and Upload requests automatically use Authorization: token <api_key>:<api_secret> "
            "and inject company_defaults into payloads."
        ),
    },
    "servers": [
        {"url": "https://erp.havano.pro", "description": "HavanoERP (Frappe / ERPNext)"},
        {"url": "https://backoffice.havano.pro", "description": "HavanoERP Backoffice (SaaS)"},
    ],
    "components": {
        "securitySchemes": {
            "FrappeTokenAuth": {
                "type": "apiKey",
                "in": "header",
                "name": "Authorization",
                "description": "Format: `token <api_key>:<api_secret>` (auto-captured after Login)",
            }
        }
    },
    "tags": [
        {"name": "1. Auth", "description": "Admin login — bootstraps api_key, api_secret, and company_defaults"},
        {"name": "2. Pulls (HavanoERP -> SAP)", "description": "Read/sync endpoints pulled from HavanoERP into SAP"},
        {"name": "3. Uploads (SAP -> HavanoERP)", "description": "Write endpoints pushed from SAP to HavanoERP"},
    ],
    "paths": {},
}


def add_op(path, method, tag, summary, description, params=None, body_examples=None, resp_example=None, auth=True):
    op = {
        "tags": [tag],
        "summary": summary,
        "description": description,
        "responses": {
            "200": {
                "description": "Success",
                "content": {
                    "application/json": {
                        "example": resp_example if resp_example is not None else {"message": "ok"}
                    }
                },
            }
        },
    }
    if auth:
        op["security"] = AUTH_SECURITY
    if params:
        op["parameters"] = params
    if body_examples is not None:
        if isinstance(body_examples, dict) and "__multi__" in body_examples:
            op["requestBody"] = {
                "required": True,
                "content": {
                    "application/json": {
                        "examples": body_examples["__multi__"]
                    }
                },
            }
        else:
            op["requestBody"] = {
                "required": True,
                "content": {
                    "application/json": {
                        "example": body_examples
                    }
                },
            }
    spec["paths"].setdefault(path, {})[method.lower()] = op


# =============================================================================
# 1. AUTH (1 real endpoint)
# =============================================================================
add_op(
    "/api/method/saas_api.www.api.login",
    "POST",
    "1. Auth",
    "Admin Login (Bootstraps Token & company_defaults)",
    (
        "Called once by Admin (`services/auth_service.py`). Do **NOT** send an `Authorization` header.\n\n"
        "**Saved into local `company_defaults`:**\n"
        "- `api_key` + `api_secret` -> `Authorization: token <api_key>:<api_secret>` on all subsequent requests\n"
        "- `user.company` -> `server_company`\n"
        "- `user.warehouse` -> `server_warehouse`\n"
        "- `user.cost_center` -> `server_cost_center`\n"
        "- `user.currency` -> `server_company_currency`\n"
        "- `user.default_customer` -> `server_default_customer`"
    ),
    body_examples={
        "usr": "abc4@gmail.com",
        "pwd": "Admin@123",
        "timezone": "Africa/Harare",
    },
    resp_example={
        "message": {
            "api_key": "a1b2c3d4e5f6",
            "api_secret": "x9y8z7w6v5u4",
            "token_string": "a1b2c3d4e5f6:x9y8z7w6v5u4",
            "user": {
                "username": "James Madison",
                "email": "abc4@gmail.com",
                "company": "Legends Xuls",
                "warehouse": "Legends Xuls",
                "cost_center": "Legends Xuls",
                "currency": "USD",
                "default_customer": "Cash Customer",
            },
        }
    },
    auth=False,
)

# =============================================================================
# 2. PULLS (Server -> POS)
# =============================================================================
add_op(
    "/api/method/havano_pos_integration.api.get_products",
    "GET",
    "2. Pulls (HavanoERP -> SAP)",
    "Pull Products (Frappe Mode)",
    (
        "Called by `services/sync_service.py` in **Frappe mode** every 15s.\n\n"
        "**From `company_defaults`:**\n"
        "- Header `Authorization: token <api_key>:<api_secret>`"
    ),
    params=[
        {"name": "page", "in": "query", "schema": {"type": "integer", "default": 1}},
        {"name": "limit", "in": "query", "schema": {"type": "integer", "default": 250}},
    ],
    resp_example={
        "message": {
            "products": [
                {
                    "item_code": "2002",
                    "item_name": "Water 500ml",
                    "standard_rate": 3.50,
                    "stock_qty": 120,
                    "stock_uom": "Each",
                    "hs_code": "22011000",
                }
            ],
            "total": 1,
        }
    },
)

add_op(
    "/api/method/saas_api.www.api.get_my_products",
    "GET",
    "2. Pulls (HavanoERP -> SAP)",
    "Pull Products (SaaS Backoffice Mode)",
    (
        "Called by `services/sync_service.py` in **SaaS mode** (`https://backoffice.havano.pro`).\n\n"
        "**From `company_defaults`:**\n"
        "- Header `Authorization: token <api_key>:<api_secret>`"
    ),
    params=[
        {"name": "page", "in": "query", "schema": {"type": "integer", "default": 1}},
        {"name": "limit", "in": "query", "schema": {"type": "integer", "default": 250}},
    ],
    resp_example={"message": {"products": [], "total": 0}},
)

add_op(
    "/api/method/havano_pos_integration.api.get_customers",
    "GET",
    "2. Pulls (HavanoERP -> SAP)",
    "Pull Customers (Frappe Mode)",
    (
        "Called by `services/customer_sync_service.py` in **Frappe mode**.\n\n"
        "**From `company_defaults`:**\n"
        "- Header `Authorization: token <api_key>:<api_secret>`"
    ),
    params=[
        {"name": "page", "in": "query", "schema": {"type": "integer", "default": 1}},
        {"name": "limit", "in": "query", "schema": {"type": "integer", "default": 250}},
    ],
    resp_example={
        "message": {
            "customers": [
                {
                    "name": "Cash Customer",
                    "customer_name": "Cash Customer",
                    "customer_group": "Individual",
                    "default_currency": "USD",
                }
            ]
        }
    },
)

add_op(
    "/api/method/saas_api.www.api.get_customers",
    "GET",
    "2. Pulls (HavanoERP -> SAP)",
    "Pull Customers (SaaS Backoffice Mode)",
    (
        "Called by `services/customer_sync_service.py` in **SaaS mode** (`https://backoffice.havano.pro`).\n\n"
        "**From `company_defaults`:**\n"
        "- Header `Authorization: token <api_key>:<api_secret>`"
    ),
    params=[
        {"name": "page", "in": "query", "schema": {"type": "integer", "default": 1}},
        {"name": "limit", "in": "query", "schema": {"type": "integer", "default": 250}},
    ],
    resp_example={"message": {"customers": []}},
)

add_op(
    "/api/method/havano_pos_integration.api.get_users",
    "GET",
    "2. Pulls (HavanoERP -> SAP)",
    "Pull HavanoERP Users",
    (
        "Called by `services/user_sync_service.py`.\n\n"
        "**From `company_defaults`:**\n"
        "- Header `Authorization: token <api_key>:<api_secret>`"
    ),
    resp_example={"message": [{"name": "cashier@company.co.zw", "full_name": "Cashier 1", "role": "Cashier"}]},
)

add_op(
    "/api/method/saas_api.www.api.get_users",
    "GET",
    "2. Pulls (HavanoERP -> SAP)",
    "Pull HavanoERP Users",
    (
        "Called by `services/user_sync_service.py` in Backoffice (SaaS) mode.\n\n"
        "**From `company_defaults`:**\n"
        "- Header `Authorization: token <api_key>:<api_secret>`"
    ),
    resp_example={"message": [{"name": "cashier@company.co.zw", "full_name": "Cashier 1", "role": "Cashier"}]},
)

add_op(
    "/api/method/havano_pos_integration.api.get_account",
    "GET",
    "2. Pulls (HavanoERP -> SAP)",
    "Pull GL Accounts",
    (
        "Called by `services/sync_service.py`.\n\n"
        "**From `company_defaults`:**\n"
        "- Header `Authorization: token <api_key>:<api_secret>`"
    ),
    resp_example={"message": [{"name": "Cash USD - AT", "account_currency": "USD", "account_type": "Cash"}]},
)

add_op(
    "/api/method/saas_api.www.api.get_account",
    "GET",
    "2. Pulls (HavanoERP -> SAP)",
    "Pull GL Accounts",
    (
        "Called by `services/sync_service.py` in Backoffice (SaaS) mode.\n\n"
        "**From `company_defaults`:**\n"
        "- Header `Authorization: token <api_key>:<api_secret>`"
    ),
    resp_example={"message": [{"name": "Cash USD - AT", "account_currency": "USD", "account_type": "Cash"}]},
)

add_op(
    "/api/method/saas_api.www.api.get_modes_of_payment",
    "GET",
    "2. Pulls (HavanoERP -> SAP)",
    "Pull Modes of Payment",
    (
        "Called by `services/sync_service.py`.\n\n"
        "**From `company_defaults`:**\n"
        "- Header `Authorization: token <api_key>:<api_secret>`\n"
        "- Query `?company=` <- `server_company`"
    ),
    params=[
        {"name": "company", "in": "query", "required": True, "schema": {"type": "string", "default": "Havano"}},
    ],
    resp_example={"message": [{"name": "Cash USD", "type": "Cash", "default_account": "Cash USD - AT"}]},
)

add_op(
    "/api/method/erpnext.setup.utils.get_exchange_rate",
    "GET",
    "2. Pulls (HavanoERP -> SAP)",
    "Pull Exchange Rate",
    (
        "Called by `services/sync_service.py` and `services/pos_upload_service.py`.\n\n"
        "**From `company_defaults`:**\n"
        "- Header `Authorization: token <api_key>:<api_secret>`\n"
        "- Query `to_currency` <- `server_company_currency`"
    ),
    params=[
        {"name": "from_currency", "in": "query", "required": True, "schema": {"type": "string", "default": "ZIG"}},
        {"name": "to_currency", "in": "query", "required": True, "schema": {"type": "string", "default": "USD"}},
    ],
    resp_example={"message": 0.035},
)

add_op(
    "/api/method/erpnext.accounts.party.get_party_account",
    "GET",
    "2. Pulls (HavanoERP -> SAP)",
    "Get Customer Receivable Account",
    (
        "Called by `services/payment_entry_sync_service.py` before posting Payment Entry.\n\n"
        "**From `company_defaults`:**\n"
        "- Header `Authorization: token <api_key>:<api_secret>`\n"
        "- Query `company` <- `server_company`"
    ),
    params=[
        {"name": "party_type", "in": "query", "required": True, "schema": {"type": "string", "default": "Customer"}},
        {"name": "party", "in": "query", "required": True, "schema": {"type": "string", "default": "Cash Customer"}},
        {"name": "company", "in": "query", "required": True, "schema": {"type": "string", "default": "Havano"}},
    ],
    resp_example={"message": "Debtors - AT"},
)

add_op(
    "/api/method/saas_api.www.api.get_my_product_bundles",
    "GET",
    "2. Pulls (HavanoERP -> SAP)",
    "Pull Product Bundles",
    "Called by `services/bundle_sync_service.py`. Uses `Authorization: token <api_key>:<api_secret>`.",
    resp_example={"message": []},
)

add_op(
    "/api/method/saas_api.www.api.get_quotations",
    "GET",
    "2. Pulls (HavanoERP -> SAP)",
    "Pull Quotations",
    "Called by `services/quotation_sync_service.py`. Uses `Authorization: token <api_key>:<api_secret>`.",
    params=[
        {"name": "page", "in": "query", "schema": {"type": "integer", "default": 1}},
    ],
    resp_example={"message": []},
)

add_op(
    "/api/resource/Expense%20Claim%20Type",
    "GET",
    "2. Pulls (HavanoERP -> SAP)",
    "Pull Expense Categories",
    "Called by `services/expense_sync_service.py`. Uses `Authorization: token <api_key>:<api_secret>`.",
    resp_example={"data": [{"name": "Travel"}, {"name": "Utilities"}]},
)

add_op(
    "/api/method/saas_api.www.api.get_sales_invoices",
    "GET",
    "2. Pulls (HavanoERP -> SAP)",
    "Pull Sales Invoices (HavanoERP -> SAP)",
    (
        "Tenant- and store-scoped sales invoice pull (`HavanoDesk/inventory/controllers/api.py`). "
        "Returns full invoice headers + line items + totals in one paginated call.\n\n"
        "**From `company_defaults`:**\n"
        "- Header `Authorization: token <api_key>:<api_secret>`"
    ),
    params=[
        {"name": "page", "in": "query", "schema": {"type": "integer", "default": 1}},
        {"name": "limit", "in": "query", "schema": {"type": "integer", "default": 100}},
        {"name": "date_from", "in": "query", "schema": {"type": "string", "default": "2026-12-01"}},
        {"name": "date_to", "in": "query", "schema": {"type": "string", "default": "2026-12-31"}},
        {"name": "customer", "in": "query", "schema": {"type": "string"}},
        {"name": "invoice_name", "in": "query", "schema": {"type": "string"}},
    ],
    resp_example={
        "sales_invoices": [
            {
                "name": "INV-0001",
                "posting_date": "2026-12-11",
                "customer": "Cash Customer",
                "grand_total": 10.00,
                "items": [{"item_code": "2002", "qty": 2, "rate": 5.00, "amount": 10.00}],
            }
        ]
    },
)

add_op(
    "/api/reports/sales-returns",
    "GET",
    "2. Pulls (HavanoERP -> SAP)",
    "Pull Credit Notes / Sales Returns (HavanoERP -> SAP)",
    (
        "Fetch sales returns / credit notes from Backoffice (`HavanoDesk/inventory/controllers/api.py`).\n\n"
        "**From `company_defaults`:**\n"
        "- Header `Authorization: token <api_key>:<api_secret>`"
    ),
    params=[
        {"name": "date_from", "in": "query", "schema": {"type": "string", "default": "2026-12-01"}},
        {"name": "date_to", "in": "query", "schema": {"type": "string", "default": "2026-12-31"}},
    ],
    resp_example={"returns": []},
)

add_op(
    "/api/resource/Payment%20Entry",
    "GET",
    "2. Pulls (HavanoERP -> SAP)",
    "Pull Payment Entries (HavanoERP -> SAP)",
    (
        "Fetch recorded payment entries from Backoffice (`HavanoDesk/inventory/controllers/api.py`).\n\n"
        "**From `company_defaults`:**\n"
        "- Header `Authorization: token <api_key>:<api_secret>`"
    ),
    params=[
        {"name": "limit", "in": "query", "schema": {"type": "integer", "default": 100}},
        {"name": "page", "in": "query", "schema": {"type": "integer", "default": 1}},
    ],
    resp_example={"data": []},
)

# =============================================================================
# 3. UPLOADS (POS -> Server)
# =============================================================================
add_op(
    "/api/resource/Sales%20Invoice",
    "POST",
    "3. Uploads (SAP -> HavanoERP)",
    "Upload Sales Invoice",
    (
        "Called by `services/pos_upload_service.py`.\n\n"
        "**Where `company_defaults` fields are inserted in the payload:**\n"
        "- Header `Authorization` <- `token <api_key>:<api_secret>`\n"
        "- Header `Idempotency-Key` <- `sap_sale_<invoice_no>_0`\n"
        "- `company` <- `server_company`\n"
        "- `set_warehouse` & `items[].warehouse` <- `server_warehouse`\n"
        "- `cost_center` & `items[].cost_center` <- `server_cost_center`\n"
        "- `currency` <- `server_company_currency`\n"
        "- `customer` <- selected customer or `server_default_customer`"
    ),
    body_examples={
        "doctype": "Sales Invoice",
        "reference_number": "SAP-INV-0001",
        "company": "Legends Xuls",
        "customer": "Cash Customer",
        "posting_date": "2026-12-14",
        "currency": "USD",
        "conversion_rate": 1.0,
        "set_warehouse": "Legends Xuls",
        "cost_center": "Legends Xuls",
        "update_stock": 1,
        "is_pos": 0,
        "docstatus": 1,
        "items": [
            {
                "item_code": "101",
                "qty": 2,
                "rate": 3.50,
                "warehouse": "Legends Xuls",
                "cost_center": "Legends Xuls",
            }
        ],
        "payments": [
            {
                "mode_of_payment": "Cash",
                "amount": 7.00,
            }
        ],
    },
    resp_example={"data": {"name": "ACC-SINV-2026-00001", "docstatus": 1, "grand_total": 7.00}},
)

add_op(
    "/api/resource/Sales%20Invoice?is_return=1",
    "POST",
    "3. Uploads (SAP -> HavanoERP)",
    "Upload Credit Note (Return)",
    (
        "Called by `services/credit_note_sync_service.py` in Frappe mode (`POST /api/resource/Sales%20Invoice` with `is_return: 1` and negative item quantities).\n\n"
        "**Where `company_defaults` fields are inserted:**\n"
        "- Header `Authorization` <- `token <api_key>:<api_secret>`\n"
        "- `company` <- `server_company`, `set_warehouse` <- `server_warehouse`, `cost_center` <- `server_cost_center`, `currency` <- `server_company_currency`"
    ),
    body_examples={
        "doctype": "Sales Invoice",
        "is_return": 1,
        "return_against": "ACC-SINV-2026-00001",
        "company": "Havano",
        "customer": "Cash Customer",
        "posting_date": "2026-12-11",
        "currency": "USD",
        "set_warehouse": "Main - H",
        "cost_center": "Main - H",
        "update_stock": 1,
        "docstatus": 1,
        "items": [
            {
                "item_code": "2002",
                "qty": -1,
                "rate": 3.50,
                "warehouse": "Main - H",
                "cost_center": "Main - H",
            }
        ],
    },
    resp_example={"data": {"name": "ACC-SINV-RET-2026-00001", "is_return": 1, "docstatus": 1}},
)

add_op(
    "/api/method/saas_api.www.api.create_invoice",
    "POST",
    "3. Uploads (SAP -> HavanoERP)",
    "Upload Credit Note (Return)",
    (
        "Called by `services/credit_note_sync_service.py` in Backoffice (SaaS) mode.\n\n"
        "**Where `company_defaults` fields are inserted:**\n"
        "- Header `Authorization` <- `token <api_key>:<api_secret>`\n"
        "- `company` <- `server_company`, `set_warehouse` <- `server_warehouse`, `cost_center` <- `server_cost_center`, `currency` <- `server_company_currency`"
    ),
    body_examples={
        "reference_number": "SAP-CN-0001",
        "is_return": 1,
        "return_against": "S2760",
        "company": "Legends Xuls",
        "customer": "Cash Customer",
        "posting_date": "2026-12-14",
        "currency": "USD",
        "set_warehouse": "Legends Xuls",
        "cost_center": "Legends Xuls",
        "update_stock": 1,
        "items": [{"item_code": "101", "qty": -1, "rate": 3.50, "warehouse": "Legends Xuls"}],
    },
    resp_example={"message": {"name": "ACC-SINV-RET-2026-00001", "is_return": 1}},
)

add_op(
    "/api/resource/Payment%20Entry",
    "POST",
    "3. Uploads (SAP -> HavanoERP)",
    "Upload Payment Entry",
    (
        "Called by `services/payment_entry_sync_service.py` in Frappe mode after Sales Invoice is uploaded.\n\n"
        "**Where `company_defaults` fields are inserted:**\n"
        "- Header `Authorization` <- `token <api_key>:<api_secret>`\n"
        "- `company` <- `server_company`\n"
        "- `cost_center` <- `server_cost_center`"
    ),
    body_examples={
        "doctype": "Payment Entry",
        "payment_type": "Receive",
        "company": "Havano",
        "cost_center": "Main - H",
        "posting_date": "2026-12-11",
        "mode_of_payment": "Cash USD",
        "party_type": "Customer",
        "party": "Cash Customer",
        "paid_from": "Debtors - H",
        "paid_to": "Cash USD - H",
        "paid_amount": 7.00,
        "received_amount": 7.00,
        "docstatus": 1,
        "references": [
            {
                "reference_doctype": "Sales Invoice",
                "reference_name": "ACC-SINV-2026-00001",
                "allocated_amount": 7.00,
            }
        ],
    },
    resp_example={"data": {"name": "ACC-PAY-2026-00001", "docstatus": 1}},
)

add_op(
    "/api/resource/Sales%20Order",
    "POST",
    "3. Uploads (SAP -> HavanoERP)",
    "Upload Sales Order / Laybye",
    (
        "Called by `services/sales_order_upload_service.py`.\n\n"
        "**Where `company_defaults` fields are inserted:**\n"
        "- `company` <- `server_company`, `set_warehouse` <- `server_warehouse`, `currency` <- `server_company_currency`"
    ),
    body_examples={
        "doctype": "Sales Order",
        "company": "Havano",
        "customer": "Cash Customer",
        "transaction_date": "2026-12-11",
        "delivery_date": "2026-12-18",
        "currency": "USD",
        "set_warehouse": "Main - H",
        "docstatus": 1,
        "items": [{"item_code": "2002", "qty": 1, "rate": 3.50, "warehouse": "Main - H"}],
    },
    resp_example={"data": {"name": "SAL-ORD-2026-00001", "docstatus": 1}},
)

add_op(
    "/api/resource/Expense%20Claim",
    "POST",
    "3. Uploads (SAP -> HavanoERP)",
    "Upload Expense Claim",
    (
        "Called by `services/expense_sync_service.py`.\n\n"
        "**Where `company_defaults` fields are inserted:**\n"
        "- `company` <- `server_company`, `cost_center` <- `server_cost_center`"
    ),
    body_examples={
        "doctype": "Expense Claim",
        "company": "Havano",
        "cost_center": "Main - H",
        "posting_date": "2026-12-11",
        "expenses": [{"expense_date": "2026-12-11", "expense_type": "Utilities", "amount": 25.00}],
    },
    resp_example={"data": {"name": "HR-EXP-2026-00001"}},
)

add_op(
    "/api/method/saas_api.www.api.create_quotation",
    "POST",
    "3. Uploads (SAP -> HavanoERP)",
    "Create Quotation",
    "Called by `services/quotation_sync_service.py`. Injects `company` and `currency` from `company_defaults`.",
    body_examples={
        "company": "Havano",
        "customer": "Cash Customer",
        "currency": "USD",
        "items": [{"item_code": "2002", "qty": 1, "rate": 3.50}],
    },
    resp_example={"message": {"name": "SAL-QTN-2026-00001"}},
)

out_dir = Path(__file__).parent

# Build 2 strictly separated specs so Frappe mode NEVER shows Backoffice endpoints and vice versa
import copy

frappe_only_exclude = {
    "/api/method/saas_api.www.api.get_my_products",
    "/api/method/saas_api.www.api.get_customers",
    "/api/method/saas_api.www.api.get_users",
    "/api/method/saas_api.www.api.get_account",
    "/api/method/saas_api.www.api.create_invoice",
    "/api/method/saas_api.www.api.get_sales_invoices",
    "/api/reports/sales-returns",
}
backoffice_only_exclude = {
    "/api/method/saas_api.www.api.get_my_products",        # 404 on backoffice.havano.pro; uses havano_pos_integration.api.get_products
    "/api/method/saas_api.www.api.get_modes_of_payment",   # 404 on backoffice.havano.pro; payment methods are in saas_api.www.api.get_account
    "/api/method/havano_pos_integration.api.get_customers",
    "/api/method/havano_pos_integration.api.get_users",
    "/api/method/havano_pos_integration.api.get_account",
    "/api/method/erpnext.accounts.party.get_party_account",
    "/api/resource/Sales%20Invoice?is_return=1",
    # Strip POS-only endpoints not needed for SAP <-> Backoffice server-to-server integration
    "/api/method/saas_api.www.api.get_users",
    "/api/method/saas_api.www.api.get_my_product_bundles",
    "/api/method/saas_api.www.api.get_quotations",
    "/api/method/saas_api.www.api.create_quotation",
    "/api/resource/Expense%20Claim%20Type",
    "/api/resource/Sales%20Order",
}

frappe_spec = copy.deepcopy(spec)
frappe_spec["info"]["title"] = "HavanoERP — Frappe / ERPNext API (SAP)"
frappe_spec["servers"] = [{"url": "https://erp.havano.pro", "description": "HavanoERP (Frappe / ERPNext)"}]
frappe_spec["paths"] = {k: v for k, v in spec["paths"].items() if k not in frappe_only_exclude}
# In Frappe mode, Payment Entry is POST (upload), not GET
if "/api/resource/Payment%20Entry" in frappe_spec["paths"]:
    frappe_spec["paths"]["/api/resource/Payment%20Entry"].pop("get", None)

backoffice_spec = copy.deepcopy(spec)
backoffice_spec["info"]["title"] = "HavanoERP — Backoffice (SaaS) API (SAP)"
backoffice_spec["servers"] = [{"url": "https://backoffice.havano.pro", "description": "HavanoERP Backoffice (SaaS)"}]
backoffice_spec["paths"] = {k: v for k, v in spec["paths"].items() if k not in backoffice_only_exclude}
# In Backoffice mode, Payment Entry is GET (pull for SAP), not POST (payments are bundled in Sales Invoice)
if "/api/resource/Payment%20Entry" in backoffice_spec["paths"]:
    backoffice_spec["paths"]["/api/resource/Payment%20Entry"].pop("post", None)

(out_dir / "openapi_frappe.json").write_text(json.dumps(frappe_spec, indent=2), encoding="utf-8")
(out_dir / "openapi_backoffice.json").write_text(json.dumps(backoffice_spec, indent=2), encoding="utf-8")
# Default openapi.json to Backoffice Server-to-Server spec
(out_dir / "openapi.json").write_text(json.dumps(backoffice_spec, indent=2), encoding="utf-8")

print(f"Generated openapi_frappe.json ({len(frappe_spec['paths'])} endpoints) and openapi_backoffice.json ({len(backoffice_spec['paths'])} endpoints)")
