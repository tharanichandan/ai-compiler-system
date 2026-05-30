from __future__ import annotations

import json
import os
import re
from typing import List, Literal, Optional

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from google import genai
from pydantic import BaseModel, Field, ValidationError

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

client = genai.Client(api_key=API_KEY) if API_KEY else None

app = FastAPI(title="AI Compiler System", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class PromptRequest(BaseModel):
    prompt: str


class IntentModel(BaseModel):
    app_type: str = ""
    features: List[str] = Field(default_factory=list)
    roles: List[str] = Field(default_factory=list)


class PageSpec(BaseModel):
    name: str
    path: str
    access: Literal["Public", "Authenticated"] = "Authenticated"
    roles: List[str] = Field(default_factory=list)
    elements: List[str] = Field(default_factory=list)


class ColumnSpec(BaseModel):
    name: str
    type: str
    primary_key: bool = False
    unique: bool = False
    nullable: bool = False
    foreign_key: Optional[str] = None
    default: Optional[str] = None


class TableSpec(BaseModel):
    name: str
    columns: List[ColumnSpec] = Field(default_factory=list)


class DatabaseSchema(BaseModel):
    tables: List[TableSpec] = Field(default_factory=list)


class EndpointSpec(BaseModel):
    path: str
    method: Literal["GET", "POST", "PUT", "PATCH", "DELETE"] = "GET"
    description: str = ""
    auth_required: bool = True
    roles: List[str] = Field(default_factory=list)


class APISchema(BaseModel):
    endpoints: List[EndpointSpec] = Field(default_factory=list)


class AuthSchema(BaseModel):
    roles: List[str] = Field(default_factory=list)


class IRSchema(BaseModel):
    entities: List[str] = Field(default_factory=list)
    workflows: List[str] = Field(default_factory=list)
    permissions: List[str] = Field(default_factory=list)


class ValidationInfo(BaseModel):
    valid: bool
    missing_fields: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)


class RepairInfo(BaseModel):
    performed: bool
    fixed_fields: List[str] = Field(default_factory=list)
    notes: List[str] = Field(default_factory=list)


class AppBlueprint(BaseModel):
    intent: IntentModel
    pages: List[PageSpec] = Field(default_factory=list)
    database: DatabaseSchema = Field(default_factory=DatabaseSchema)
    api: APISchema = Field(default_factory=APISchema)
    auth: AuthSchema = Field(default_factory=AuthSchema)


class FinalResponse(BaseModel):
    intent: IntentModel
    ir: IRSchema
    pages: List[PageSpec]
    database: DatabaseSchema
    api: APISchema
    auth: AuthSchema
    validation: ValidationInfo
    repair: RepairInfo


def clean_json_text(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*```$", "", text)
    return text.strip()


def unique_keep_order(items: List[str]) -> List[str]:
    seen = set()
    out = []
    for item in items:
        key = item.strip().lower()
        if key and key not in seen:
            seen.add(key)
            out.append(item)
    return out


def feature_text(features: List[str]) -> str:
    return " ".join(features).lower()


def add_if_missing_page(pages: List[PageSpec], page: PageSpec) -> bool:
    for existing in pages:
        if existing.path.lower() == page.path.lower():
            return False
    pages.append(page)
    return True


def add_if_missing_table(tables: List[TableSpec], table: TableSpec) -> bool:
    for existing in tables:
        if existing.name.lower() == table.name.lower():
            return False
    tables.append(table)
    return True


def add_if_missing_endpoint(endpoints: List[EndpointSpec], endpoint: EndpointSpec) -> bool:
    for existing in endpoints:
        if existing.path.lower() == endpoint.path.lower() and existing.method.upper() == endpoint.method.upper():
            return False
    endpoints.append(endpoint)
    return True


def build_users_table() -> TableSpec:
    return TableSpec(
        name="users",
        columns=[
            ColumnSpec(name="id", type="UUID", primary_key=True),
            ColumnSpec(name="email", type="VARCHAR(255)", unique=True),
            ColumnSpec(name="password_hash", type="VARCHAR(255)"),
            ColumnSpec(name="first_name", type="VARCHAR(100)", nullable=True),
            ColumnSpec(name="last_name", type="VARCHAR(100)", nullable=True),
            ColumnSpec(name="role_id", type="UUID", foreign_key="roles", nullable=True),
            ColumnSpec(name="created_at", type="TIMESTAMP", default="CURRENT_TIMESTAMP"),
            ColumnSpec(name="updated_at", type="TIMESTAMP", default="CURRENT_TIMESTAMP"),
        ],
    )


def build_roles_table() -> TableSpec:
    return TableSpec(
        name="roles",
        columns=[
            ColumnSpec(name="id", type="UUID", primary_key=True),
            ColumnSpec(name="name", type="VARCHAR(50)", unique=True),
        ],
    )


def build_contacts_table() -> TableSpec:
    return TableSpec(
        name="contacts",
        columns=[
            ColumnSpec(name="id", type="UUID", primary_key=True),
            ColumnSpec(name="first_name", type="VARCHAR(100)"),
            ColumnSpec(name="last_name", type="VARCHAR(100)"),
            ColumnSpec(name="email", type="VARCHAR(255)", unique=True, nullable=True),
            ColumnSpec(name="phone", type="VARCHAR(50)", nullable=True),
            ColumnSpec(name="status", type="VARCHAR(50)", default="'Lead'"),
            ColumnSpec(name="owner_id", type="UUID", foreign_key="users"),
            ColumnSpec(name="created_at", type="TIMESTAMP", default="CURRENT_TIMESTAMP"),
            ColumnSpec(name="updated_at", type="TIMESTAMP", default="CURRENT_TIMESTAMP"),
        ],
    )


def build_companies_table() -> TableSpec:
    return TableSpec(
        name="companies",
        columns=[
            ColumnSpec(name="id", type="UUID", primary_key=True),
            ColumnSpec(name="name", type="VARCHAR(255)"),
            ColumnSpec(name="industry", type="VARCHAR(100)", nullable=True),
            ColumnSpec(name="website", type="VARCHAR(255)", nullable=True),
            ColumnSpec(name="phone", type="VARCHAR(50)", nullable=True),
            ColumnSpec(name="address", type="TEXT", nullable=True),
            ColumnSpec(name="owner_id", type="UUID", foreign_key="users"),
            ColumnSpec(name="created_at", type="TIMESTAMP", default="CURRENT_TIMESTAMP"),
            ColumnSpec(name="updated_at", type="TIMESTAMP", default="CURRENT_TIMESTAMP"),
        ],
    )


def build_deals_table() -> TableSpec:
    return TableSpec(
        name="deals",
        columns=[
            ColumnSpec(name="id", type="UUID", primary_key=True),
            ColumnSpec(name="name", type="VARCHAR(255)"),
            ColumnSpec(name="amount", type="DECIMAL(10, 2)"),
            ColumnSpec(name="stage", type="VARCHAR(100)", default="'Prospecting'"),
            ColumnSpec(name="close_date", type="DATE", nullable=True),
            ColumnSpec(name="contact_id", type="UUID", foreign_key="contacts", nullable=True),
            ColumnSpec(name="company_id", type="UUID", foreign_key="companies", nullable=True),
            ColumnSpec(name="owner_id", type="UUID", foreign_key="users"),
            ColumnSpec(name="created_at", type="TIMESTAMP", default="CURRENT_TIMESTAMP"),
            ColumnSpec(name="updated_at", type="TIMESTAMP", default="CURRENT_TIMESTAMP"),
        ],
    )


def build_payments_table() -> TableSpec:
    return TableSpec(
        name="payments",
        columns=[
            ColumnSpec(name="id", type="UUID", primary_key=True),
            ColumnSpec(name="amount", type="DECIMAL(10, 2)"),
            ColumnSpec(name="currency", type="VARCHAR(3)", default="'USD'"),
            ColumnSpec(name="status", type="VARCHAR(50)", default="'Pending'"),
            ColumnSpec(name="payment_date", type="DATE", default="CURRENT_DATE"),
            ColumnSpec(name="transaction_id", type="VARCHAR(255)", unique=True, nullable=True),
            ColumnSpec(name="deal_id", type="UUID", foreign_key="deals", nullable=True),
            ColumnSpec(name="contact_id", type="UUID", foreign_key="contacts", nullable=True),
            ColumnSpec(name="processed_by_user_id", type="UUID", foreign_key="users"),
            ColumnSpec(name="created_at", type="TIMESTAMP", default="CURRENT_TIMESTAMP"),
        ],
    )


def build_analytics_logs_table() -> TableSpec:
    return TableSpec(
        name="analytics_logs",
        columns=[
            ColumnSpec(name="id", type="UUID", primary_key=True),
            ColumnSpec(name="metric_name", type="VARCHAR(100)"),
            ColumnSpec(name="metric_value", type="TEXT"),
            ColumnSpec(name="created_at", type="TIMESTAMP", default="CURRENT_TIMESTAMP"),
        ],
    )


def ask_gemini_for_blueprint(user_prompt: str) -> AppBlueprint:
    if client is None:
        raise RuntimeError("GEMINI_API_KEY is missing. Put it in backend/.env and restart the backend.")

    prompt = """
You are an AI application compiler.

Return ONLY valid JSON with this exact shape:

{
  "intent": {
    "app_type": "",
    "features": [],
    "roles": []
  },
  "pages": [],
  "database": {
    "tables": []
  },
  "api": {
    "endpoints": []
  },
  "auth": {
    "roles": []
  }
}

Rules:
- Make it consistent.
- Make it detailed enough to power a real app.
- Do not add markdown fences.
- Do not add extra keys.

User request:
""" + user_prompt

    response = client.models.generate_content(
        model=MODEL,
        contents=prompt,
    )

    raw = clean_json_text(response.text or "")
    parsed = json.loads(raw)
    return AppBlueprint.model_validate(parsed)


def build_ir(intent: IntentModel) -> IRSchema:
    features = feature_text(intent.features)

    entities: List[str] = ["User"]
    workflows: List[str] = []

    if "login" in features or "authentication" in features:
        if "Role" not in entities:
            entities.append("Role")
        workflows.append("Authentication Flow")

    if "dashboard" in features:
        entities.append("Dashboard")
        workflows.append("Dashboard Summary Flow")

    if "contact" in features:
        entities.append("Contact")
        workflows.append("Contact Management Flow")

    if "company" in features:
        entities.append("Company")
        workflows.append("Company Management Flow")

    if "deal" in features:
        entities.append("Deal")
        workflows.append("Deal Pipeline Flow")

    if "payment" in features:
        entities.append("Payment")
        workflows.append("Payment Processing Flow")

    if "analytics" in features:
        entities.append("AnalyticsLog")
        workflows.append("Analytics Reporting Flow")

    if not workflows:
        workflows.append("Main App Flow")

    return IRSchema(
        entities=unique_keep_order(entities),
        workflows=unique_keep_order(workflows),
        permissions=unique_keep_order(intent.roles or ["user"]),
    )


def repair_blueprint(blueprint: AppBlueprint, intent: IntentModel) -> RepairInfo:
    fixed_fields: List[str] = []
    notes: List[str] = []

    feature_blob = feature_text(intent.features)
    merged_roles = unique_keep_order(blueprint.auth.roles + intent.roles)

    if merged_roles != blueprint.auth.roles:
        blueprint.auth.roles = merged_roles
        fixed_fields.append("auth.roles")

    if "login" in feature_blob or "authentication" in feature_blob:
        if add_if_missing_page(
            blueprint.pages,
            PageSpec(
                name="Login Page",
                path="/login",
                access="Public",
                elements=["Email Input", "Password Input", "Login Button", "Forgot Password Link"],
            ),
        ):
            fixed_fields.append("pages:/login")

        if add_if_missing_table(blueprint.database.tables, build_users_table()):
            fixed_fields.append("database:users")

        if add_if_missing_table(blueprint.database.tables, build_roles_table()):
            fixed_fields.append("database:roles")

        if add_if_missing_endpoint(
            blueprint.api.endpoints,
            EndpointSpec(
                path="/api/auth/login",
                method="POST",
                description="Authenticates a user and returns a session token.",
                auth_required=False,
            ),
        ):
            fixed_fields.append("api:POST /api/auth/login")

        if add_if_missing_endpoint(
            blueprint.api.endpoints,
            EndpointSpec(
                path="/api/auth/logout",
                method="POST",
                description="Logs the current user out.",
                auth_required=True,
            ),
        ):
            fixed_fields.append("api:POST /api/auth/logout")

    if "dashboard" in feature_blob:
        if add_if_missing_page(
            blueprint.pages,
            PageSpec(
                name="Dashboard Page",
                path="/dashboard",
                access="Authenticated",
                roles=blueprint.auth.roles or ["user"],
                elements=["Overview Cards", "Recent Activity", "Summary Metrics"],
            ),
        ):
            fixed_fields.append("pages:/dashboard")

        if add_if_missing_endpoint(
            blueprint.api.endpoints,
            EndpointSpec(
                path="/api/dashboard/summary",
                method="GET",
                description="Returns dashboard summary metrics.",
                auth_required=True,
                roles=blueprint.auth.roles or ["user"],
            ),
        ):
            fixed_fields.append("api:GET /api/dashboard/summary")

    if "contact" in feature_blob:
        if add_if_missing_page(
            blueprint.pages,
            PageSpec(
                name="Contacts List Page",
                path="/contacts",
                access="Authenticated",
                roles=blueprint.auth.roles or ["user"],
                elements=["Search Bar", "Filter Options", "Table of Contacts", "Add New Contact Button"],
            ),
        ):
            fixed_fields.append("pages:/contacts")

        if add_if_missing_table(blueprint.database.tables, build_contacts_table()):
            fixed_fields.append("database:contacts")

        if add_if_missing_endpoint(
            blueprint.api.endpoints,
            EndpointSpec(path="/api/contacts", method="GET", description="Returns a list of contacts."),
        ):
            fixed_fields.append("api:GET /api/contacts")

        if add_if_missing_endpoint(
            blueprint.api.endpoints,
            EndpointSpec(path="/api/contacts", method="POST", description="Creates a new contact."),
        ):
            fixed_fields.append("api:POST /api/contacts")

    if "company" in feature_blob:
        if add_if_missing_page(
            blueprint.pages,
            PageSpec(
                name="Companies List Page",
                path="/companies",
                access="Authenticated",
                roles=blueprint.auth.roles or ["user"],
                elements=["Search Bar", "Filter Options", "Table of Companies", "Add New Company Button"],
            ),
        ):
            fixed_fields.append("pages:/companies")

        if add_if_missing_table(blueprint.database.tables, build_companies_table()):
            fixed_fields.append("database:companies")

        if add_if_missing_endpoint(
            blueprint.api.endpoints,
            EndpointSpec(path="/api/companies", method="GET", description="Returns a list of companies."),
        ):
            fixed_fields.append("api:GET /api/companies")

    if "deal" in feature_blob:
        if add_if_missing_page(
            blueprint.pages,
            PageSpec(
                name="Deals List Page",
                path="/deals",
                access="Authenticated",
                roles=blueprint.auth.roles or ["user"],
                elements=["Search Bar", "Filter by Stage", "Table of Deals", "Add New Deal Button"],
            ),
        ):
            fixed_fields.append("pages:/deals")

        if add_if_missing_table(blueprint.database.tables, build_deals_table()):
            fixed_fields.append("database:deals")

        if add_if_missing_endpoint(
            blueprint.api.endpoints,
            EndpointSpec(path="/api/deals", method="GET", description="Returns a list of deals."),
        ):
            fixed_fields.append("api:GET /api/deals")

        if add_if_missing_endpoint(
            blueprint.api.endpoints,
            EndpointSpec(path="/api/deals", method="POST", description="Creates a new deal."),
        ):
            fixed_fields.append("api:POST /api/deals")

    if "payment" in feature_blob:
        if add_if_missing_page(
            blueprint.pages,
            PageSpec(
                name="Payments List Page",
                path="/payments",
                access="Authenticated",
                roles=blueprint.auth.roles or ["user"],
                elements=["Search Bar", "Filter by Status", "Table of Payments", "Record New Payment Button"],
            ),
        ):
            fixed_fields.append("pages:/payments")

        if add_if_missing_table(blueprint.database.tables, build_payments_table()):
            fixed_fields.append("database:payments")

        if add_if_missing_endpoint(
            blueprint.api.endpoints,
            EndpointSpec(
                path="/api/payments/charge",
                method="POST",
                description="Charges a payment for a deal or contact.",
            ),
        ):
            fixed_fields.append("api:POST /api/payments/charge")

        if add_if_missing_endpoint(
            blueprint.api.endpoints,
            EndpointSpec(
                path="/api/payments/history",
                method="GET",
                description="Returns payment history.",
            ),
        ):
            fixed_fields.append("api:GET /api/payments/history")

    if "analytics" in feature_blob:
        if add_if_missing_page(
            blueprint.pages,
            PageSpec(
                name="Admin Analytics Page",
                path="/admin/analytics",
                access="Authenticated",
                roles=["Admin"],
                elements=["Sales Performance Charts", "Revenue Trends", "User Activity Logs"],
            ),
        ):
            fixed_fields.append("pages:/admin/analytics")

        if add_if_missing_table(blueprint.database.tables, build_analytics_logs_table()):
            fixed_fields.append("database:analytics_logs")

        if add_if_missing_endpoint(
            blueprint.api.endpoints,
            EndpointSpec(
                path="/api/admin/analytics/report",
                method="GET",
                description="Returns admin analytics report data.",
                roles=["Admin"],
            ),
        ):
            fixed_fields.append("api:GET /api/admin/analytics/report")

    blueprint.pages = sorted(blueprint.pages, key=lambda p: p.path.lower())
    blueprint.database.tables = sorted(blueprint.database.tables, key=lambda t: t.name.lower())
    blueprint.api.endpoints = sorted(
        blueprint.api.endpoints,
        key=lambda e: (e.path.lower(), e.method.upper()),
    )

    if fixed_fields:
        notes.append("Applied deterministic repair to align pages, tables, endpoints, and roles.")
    else:
        notes.append("No repair was needed.")

    return RepairInfo(
        performed=bool(fixed_fields),
        fixed_fields=unique_keep_order(fixed_fields),
        notes=notes,
    )


def validate_blueprint(blueprint: AppBlueprint, intent: IntentModel) -> ValidationInfo:
    missing_fields: List[str] = []
    warnings: List[str] = []

    feature_blob = feature_text(intent.features)
    page_paths = {page.path.lower() for page in blueprint.pages}
    endpoint_keys = {(ep.method.upper(), ep.path.lower()) for ep in blueprint.api.endpoints}
    table_names = {table.name.lower() for table in blueprint.database.tables}
    roles = {role.lower() for role in blueprint.auth.roles}

    def check(condition: bool, label: str) -> None:
        if not condition:
            missing_fields.append(label)

    check(bool(blueprint.intent.app_type.strip()), "intent.app_type")
    check(len(blueprint.intent.features) > 0, "intent.features")
    check(len(blueprint.pages) > 0, "pages")
    check(len(blueprint.database.tables) > 0, "database.tables")
    check(len(blueprint.api.endpoints) > 0, "api.endpoints")
    check(len(blueprint.auth.roles) > 0, "auth.roles")

    if "login" in feature_blob or "authentication" in feature_blob:
        check("/login" in page_paths, "page:/login")
        check(("POST", "/api/auth/login") in endpoint_keys, "endpoint:POST /api/auth/login")
        check("users" in table_names, "table:users")
        check("roles" in table_names, "table:roles")

    if "dashboard" in feature_blob:
        check("/dashboard" in page_paths, "page:/dashboard")
        check(("GET", "/api/dashboard/summary") in endpoint_keys, "endpoint:GET /api/dashboard/summary")

    if "contact" in feature_blob:
        check("/contacts" in page_paths, "page:/contacts")
        check("contacts" in table_names, "table:contacts")
        check(("GET", "/api/contacts") in endpoint_keys, "endpoint:GET /api/contacts")

    if "company" in feature_blob:
        check("/companies" in page_paths, "page:/companies")
        check("companies" in table_names, "table:companies")

    if "deal" in feature_blob:
        check("/deals" in page_paths, "page:/deals")
        check("deals" in table_names, "table:deals")

    if "payment" in feature_blob:
        check("/payments" in page_paths, "page:/payments")
        check("payments" in table_names, "table:payments")
        check(("POST", "/api/payments/charge") in endpoint_keys, "endpoint:POST /api/payments/charge")

    if "analytics" in feature_blob:
        check("/admin/analytics" in page_paths, "page:/admin/analytics")
        check("analytics_logs" in table_names, "table:analytics_logs")
        check(("GET", "/api/admin/analytics/report") in endpoint_keys, "endpoint:GET /api/admin/analytics/report")
        check("admin" in roles, "auth.role:admin")

    warnings.append("Blueprint checked locally after repair.")
    return ValidationInfo(
        valid=len(missing_fields) == 0,
        missing_fields=missing_fields,
        warnings=warnings,
    )


@app.post("/generate")
async def generate(req: PromptRequest):
    if client is None:
        return {
            "error": "GEMINI_API_KEY is missing. Put it in backend/.env and restart the backend."
        }

    try:
        blueprint = ask_gemini_for_blueprint(req.prompt)
        repair = repair_blueprint(blueprint, blueprint.intent)
        validation = validate_blueprint(blueprint, blueprint.intent)
        ir = build_ir(blueprint.intent)

        final = FinalResponse(
            intent=blueprint.intent,
            ir=ir,
            pages=blueprint.pages,
            database=blueprint.database,
            api=blueprint.api,
            auth=blueprint.auth,
            validation=validation,
            repair=repair,
        )

        return final.model_dump()

    except ValidationError as e:
        return {
            "error": "Model output did not match the expected schema.",
            "details": e.errors(),
        }

    except Exception as e:
        return {
            "error": str(e),
        }