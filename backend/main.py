import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.ai_engine import generate_software_scope, run_cross_vertical_advisor
from backend.database import dict_from_row, get_connection, get_setting, init_db, set_settings

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

app = FastAPI(
    title="Neşeligelecek API",
    description="AI-Powered Domestic & Global Education, Trade & Software B2B/B2C Marketplace and SaaS Platform",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup_event() -> None:
    init_db()


# ---------- Pydantic Schemas ----------
class ListingCreate(BaseModel):
    vertical: str = Field(..., pattern="^(education|trade|software)$")
    segment: str = Field("B2B")
    region_scope: str = Field("global", pattern="^(domestic|international|global)$")
    country: str = Field("Türkiye / Global")
    title_tr: str
    title_en: Optional[str] = None
    title_de: Optional[str] = None
    title_ar: Optional[str] = None
    summary_tr: str
    summary_en: Optional[str] = None
    summary_de: Optional[str] = None
    summary_ar: Optional[str] = None
    provider_name: str
    price_usd: float = Field(..., ge=0)
    pricing_unit: str = Field("package")
    delivery_time: str = Field("2-4 Hafta")
    tags: List[str] = Field(default_factory=list)


class ScopeRequest(BaseModel):
    project_name: str
    client_name: str = "Kurumsal Müşteri"
    description: str
    business_model: str = "B2B/B2C SaaS & Marketplace"
    region_scope: str = "global"
    platforms: List[str] = Field(default_factory=lambda: ["web", "ai_agent", "admin_panel"])
    compliance: List[str] = Field(default_factory=lambda: ["KVKK", "GDPR"])
    delivery_speed: str = "standard"
    currency: str = "USD"
    language: str = "tr"


class OrderCreate(BaseModel):
    vertical: str = Field(..., pattern="^(education|trade|software)$")
    order_type: str = Field("rfq", pattern="^(application|rfq|contract)$")
    listing_id: Optional[int] = None
    proposal_id: Optional[int] = None
    title: str
    customer_name: str
    customer_email: str
    company_name: str = ""
    segment: str = "B2B"
    region_scope: str = "global"
    amount_usd: float = Field(..., ge=0)
    notes: str = ""


class OrderStatusUpdate(BaseModel):
    status: str = Field(..., pattern="^(pending|reviewing|approved|in_progress|completed)$")
    notes: Optional[str] = None


class AdvisorRequest(BaseModel):
    query: str
    language: str = "tr"


class SettingsUpdate(BaseModel):
    workspace_name: Optional[str] = None
    default_currency: Optional[str] = None
    active_role: Optional[str] = None
    ai_provider: Optional[str] = None
    llm_api_key: Optional[str] = None
    llm_model: Optional[str] = None


# ---------- Health & Dashboard KPIs ----------
@app.get("/api/health")
def health() -> Dict[str, Any]:
    return {"status": "ok", "service": "Neşeligelecek", "timestamp": datetime.now(timezone.utc).isoformat()}


@app.get("/api/dashboard/summary")
def dashboard_summary() -> Dict[str, Any]:
    conn = get_connection()
    listings_rows = [dict_from_row(r) for r in conn.execute("SELECT * FROM listings WHERE status = 'active'").fetchall()]
    orders_rows = [dict_from_row(r) for r in conn.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()]
    proposals_rows = [dict_from_row(r) for r in conn.execute("SELECT * FROM proposals ORDER BY id DESC").fetchall()]
    conn.close()

    total_gmv = sum(float(o["amount_usd"]) for o in orders_rows)
    by_vertical_gmv = {"education": 0.0, "trade": 0.0, "software": 0.0}
    by_vertical_listings = {"education": 0, "trade": 0, "software": 0}
    by_vertical_orders = {"education": 0, "trade": 0, "software": 0}

    for l in listings_rows:
        v = l["vertical"]
        if v in by_vertical_listings:
            by_vertical_listings[v] += 1

    for o in orders_rows:
        v = o["vertical"]
        if v in by_vertical_gmv:
            by_vertical_gmv[v] += float(o["amount_usd"])
            by_vertical_orders[v] += 1

    active_orders = sum(1 for o in orders_rows if o["status"] in ("pending", "reviewing", "approved", "in_progress"))
    global_ratio = 0
    if listings_rows:
        global_ratio = round(
            100 * sum(1 for l in listings_rows if l["region_scope"] in ("international", "global")) / len(listings_rows)
        )

    return {
        "kpis": {
            "total_listings": len(listings_rows),
            "total_orders": len(orders_rows),
            "active_orders": active_orders,
            "total_proposals": len(proposals_rows),
            "total_gmv_usd": round(total_gmv, 2),
            "global_reach_pct": global_ratio,
        },
        "by_vertical": {
            "gmv_usd": by_vertical_gmv,
            "listings": by_vertical_listings,
            "orders": by_vertical_orders,
        },
        "recent_orders": orders_rows[:6],
        "recent_proposals": [
            {
                "id": p["id"],
                "proposal_code": p["proposal_code"],
                "project_name": p["project_name"],
                "client_name": p["client_name"],
                "complexity_score": p["complexity_score"],
                "estimated_weeks": p["estimated_weeks"],
                "budget_optimal": p["budget_optimal"],
                "currency": p["currency"],
                "status": p["status"],
                "created_at": p["created_at"],
            }
            for p in proposals_rows[:5]
        ],
    }


# ---------- Marketplace Listings ----------
@app.get("/api/listings")
def list_listings(
    vertical: Optional[str] = Query(None),
    region_scope: Optional[str] = Query(None),
    segment: Optional[str] = Query(None),
    q: Optional[str] = Query(None),
) -> Dict[str, Any]:
    conn = get_connection()
    sql = "SELECT * FROM listings WHERE status = 'active'"
    params: List[Any] = []
    if vertical and vertical != "all":
        sql += " AND vertical = ?"
        params.append(vertical)
    if region_scope and region_scope != "all":
        sql += " AND region_scope = ?"
        params.append(region_scope)
    if segment and segment != "all":
        sql += " AND segment LIKE ?"
        params.append(f"%{segment}%")
    sql += " ORDER BY ai_match_score DESC, id DESC"
    rows = [dict_from_row(r) for r in conn.execute(sql, params).fetchall()]
    conn.close()

    if q and q.strip():
        needle = q.strip().lower()
        rows = [
            r
            for r in rows
            if needle in (
                f"{r['title_tr']} {r['title_en']} {r['title_de']} {r['title_ar']} "
                f"{r['summary_tr']} {r['summary_en']} {r['country']} {r['provider_name']} {' '.join(r['tags'])}"
            ).lower()
        ]

    return {"items": rows, "total": len(rows)}


@app.post("/api/listings")
def create_listing(item: ListingCreate) -> Dict[str, Any]:
    conn = get_connection()
    prefix = {"education": "EDU", "trade": "TRD", "software": "SW"}[item.vertical]
    code = f"{prefix}-{uuid.uuid4().hex[:6].upper()}"
    now = datetime.now(timezone.utc).isoformat()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO listings (
            code, vertical, segment, region_scope, country,
            title_tr, title_en, title_de, title_ar,
            summary_tr, summary_en, summary_de, summary_ar,
            provider_name, verified, price_usd, pricing_unit, delivery_time,
            ai_match_score, tags, rating, status, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?, ?, 94, ?, 4.9, 'active', ?)
        """,
        (
            code,
            item.vertical,
            item.segment,
            item.region_scope,
            item.country,
            item.title_tr,
            item.title_en or item.title_tr,
            item.title_de or item.title_en or item.title_tr,
            item.title_ar or item.title_en or item.title_tr,
            item.summary_tr,
            item.summary_en or item.summary_tr,
            item.summary_de or item.summary_en or item.summary_tr,
            item.summary_ar or item.summary_en or item.summary_tr,
            item.provider_name,
            item.price_usd,
            item.pricing_unit,
            item.delivery_time,
            json.dumps(item.tags if item.tags else [item.vertical.upper(), item.segment]),
            now,
        ),
    )
    new_id = cur.lastrowid
    conn.commit()
    row = dict_from_row(conn.execute("SELECT * FROM listings WHERE id = ?", (new_id,)).fetchone())
    conn.close()
    return {"item": row}


# ---------- AI Software Scope & Proposal Engine ----------
@app.post("/api/ai/software-scope")
async def create_software_scope(req: ScopeRequest) -> Dict[str, Any]:
    api_key = get_setting("llm_api_key", "")
    model_name = get_setting("llm_model", "gemini-2.5-flash")
    result = await generate_software_scope(req.model_dump(), api_key=api_key, model_name=model_name)

    proposal_code = f"AI-SW-{uuid.uuid4().hex[:6].upper()}"
    now = datetime.now(timezone.utc).isoformat()
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO proposals (
            proposal_code, project_name, client_name, business_model, region_scope,
            currency, language, complexity_score, estimated_weeks,
            budget_min, budget_optimal, budget_enterprise, monthly_opex,
            input_payload, result_payload, status, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'draft', ?)
        """,
        (
            proposal_code,
            result["project_name"],
            result["client_name"],
            result["business_model"],
            result["region_scope"],
            result["currency"],
            result["language"],
            result["complexity_score"],
            result["estimated_weeks"],
            result["budget"]["min"],
            result["budget"]["optimal"],
            result["budget"]["enterprise"],
            result["budget"]["monthly_opex"],
            json.dumps(req.model_dump()),
            json.dumps(result),
            now,
        ),
    )
    prop_id = cur.lastrowid
    conn.commit()
    conn.close()

    result["id"] = prop_id
    result["proposal_code"] = proposal_code
    result["status"] = "draft"
    return {"proposal": result}


@app.get("/api/proposals")
def list_proposals() -> Dict[str, Any]:
    conn = get_connection()
    rows = [dict_from_row(r) for r in conn.execute("SELECT * FROM proposals ORDER BY id DESC").fetchall()]
    conn.close()
    return {"items": rows, "total": len(rows)}


@app.post("/api/proposals/{proposal_id}/convert")
def convert_proposal_to_order(proposal_id: int) -> Dict[str, Any]:
    conn = get_connection()
    row = conn.execute("SELECT * FROM proposals WHERE id = ?", (proposal_id,)).fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Proposal not found")

    prop = dict_from_row(row)
    result = prop.get("result_payload") or {}
    amount_usd = float(result.get("budget", {}).get("optimal_usd", prop["budget_optimal"]))
    order_code = f"ORD-SW-{uuid.uuid4().hex[:6].upper()}"
    now = datetime.now(timezone.utc).isoformat()

    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO orders (
            order_code, vertical, order_type, listing_id, proposal_id,
            title, customer_name, customer_email, company_name,
            segment, region_scope, amount_usd, status, notes, created_at, updated_at
        ) VALUES (?, 'software', 'contract', NULL, ?, ?, ?, 'enterprise@client.com', ?, 'B2B', ?, ?, 'approved', ?, ?, ?)
        """,
        (
            order_code,
            proposal_id,
            f"{prop['project_name']} ({prop['proposal_code']})",
            prop["client_name"],
            prop["client_name"],
            prop["region_scope"],
            amount_usd,
            f"AI Yazılım Kapsam Motoru ({prop['proposal_code']}) üzerinden onaylanarak aktif projeye dönüştürüldü. Tahmini süre: {prop['estimated_weeks']} hafta.",
            now,
            now,
        ),
    )
    order_id = cur.lastrowid
    cur.execute("UPDATE proposals SET status = 'converted' WHERE id = ?", (proposal_id,))
    conn.commit()
    order_row = dict_from_row(conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone())
    conn.close()
    return {"order": order_row}


# ---------- Orders, RFQs & Applications ----------
@app.get("/api/orders")
def list_orders(vertical: Optional[str] = Query(None), status: Optional[str] = Query(None)) -> Dict[str, Any]:
    conn = get_connection()
    sql = "SELECT * FROM orders WHERE 1=1"
    params: List[Any] = []
    if vertical and vertical != "all":
        sql += " AND vertical = ?"
        params.append(vertical)
    if status and status != "all":
        sql += " AND status = ?"
        params.append(status)
    sql += " ORDER BY id DESC"
    rows = [dict_from_row(r) for r in conn.execute(sql, params).fetchall()]
    conn.close()
    return {"items": rows, "total": len(rows)}


@app.post("/api/orders")
def create_order(order: OrderCreate) -> Dict[str, Any]:
    conn = get_connection()
    order_code = f"ORD-{datetime.now().year}-{uuid.uuid4().hex[:5].upper()}"
    now = datetime.now(timezone.utc).isoformat()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO orders (
            order_code, vertical, order_type, listing_id, proposal_id,
            title, customer_name, customer_email, company_name,
            segment, region_scope, amount_usd, status, notes, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?, ?)
        """,
        (
            order_code,
            order.vertical,
            order.order_type,
            order.listing_id,
            order.proposal_id,
            order.title,
            order.customer_name,
            order.customer_email,
            order.company_name,
            order.segment,
            order.region_scope,
            order.amount_usd,
            order.notes,
            now,
            now,
        ),
    )
    order_id = cur.lastrowid
    conn.commit()
    row = dict_from_row(conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone())
    conn.close()
    return {"order": row}


@app.patch("/api/orders/{order_id}")
def update_order_status(order_id: int, update: OrderStatusUpdate) -> Dict[str, Any]:
    conn = get_connection()
    existing = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail="Order not found")

    now = datetime.now(timezone.utc).isoformat()
    if update.notes is not None:
        conn.execute(
            "UPDATE orders SET status = ?, notes = ?, updated_at = ? WHERE id = ?",
            (update.status, update.notes, now, order_id),
        )
    else:
        conn.execute(
            "UPDATE orders SET status = ?, updated_at = ? WHERE id = ?",
            (update.status, now, order_id),
        )
    conn.commit()
    row = dict_from_row(conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone())
    conn.close()
    return {"order": row}


# ---------- Cross-Vertical AI Advisor ----------
@app.post("/api/ai/advisor")
def ai_advisor(req: AdvisorRequest) -> Dict[str, Any]:
    conn = get_connection()
    listings = [dict_from_row(r) for r in conn.execute("SELECT * FROM listings WHERE status = 'active'").fetchall()]
    conn.close()
    return run_cross_vertical_advisor(req.query, req.language, listings)


# ---------- Platform Settings ----------
@app.get("/api/settings")
def get_all_settings() -> Dict[str, Any]:
    conn = get_connection()
    rows = conn.execute("SELECT key, value FROM settings").fetchall()
    conn.close()
    data = {r["key"]: r["value"] for r in rows}
    # Mask API key for display safety while indicating if configured
    raw_key = data.get("llm_api_key", "")
    data["llm_api_key_configured"] = bool(raw_key and len(raw_key) > 8)
    data["llm_api_key_masked"] = (raw_key[:5] + "••••••" + raw_key[-4:]) if len(raw_key) > 10 else ""
    data.pop("llm_api_key", None)
    return {"settings": data}


@app.post("/api/settings")
def save_settings(payload: SettingsUpdate) -> Dict[str, Any]:
    updates = {k: v for k, v in payload.model_dump().items() if v is not None}
    if "llm_api_key" in updates and updates["llm_api_key"].strip() == "":
        updates.pop("llm_api_key")
    set_settings(updates)
    return get_all_settings()


# ---------- Static Frontend ----------
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.get("/")
def serve_index():
    index_file = FRONTEND_DIR / "index.html"
    if not index_file.exists():
        raise HTTPException(status_code=404, detail="Frontend not built yet")
    return FileResponse(str(index_file))
