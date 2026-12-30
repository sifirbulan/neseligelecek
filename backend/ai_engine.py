import math
import os
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import httpx

CURRENCY_RATES = {
    "USD": {"symbol": "$", "rate": 1.0},
    "EUR": {"symbol": "€", "rate": 0.92},
    "TRY": {"symbol": "₺", "rate": 38.5},
}

LABELS = {
    "tr": {
        "risk_low": "Düşük Risk — Hızlı Piyasaya Çıkış",
        "risk_med": "Orta Karmaşıklık — Kontrollü Fazlı Teslim",
        "risk_high": "Yüksek Kurumsal Ölçek — Stratejik Mimari Gerekli",
        "phase_1": "Faz 1: Keşif, UX/UI & Teknik Mimari",
        "phase_2": "Faz 2: Çekirdek Platform & Veri Katmanı (MVP)",
        "phase_3": "Faz 3: AI Motoru, Ödeme & 3. Parti Entegrasyonlar",
        "phase_4": "Faz 4: Güvenlik, Yük Testi, Çoklu Dil & Canlıya Geçiş",
        "exec_tpl": "{name} projesi, {region} odaklı {model} iş modeli için tasarlanan yüksek ölçeklenebilir bir yazılım mimarisidir. Seçilen {platform_count} hedef katman ve {compliance_count} uyumluluk gereksinimi doğrultusunda toplam {weeks} haftalık fazlı teslimat planlanmıştır.",
        "recs": [
            "İlk 6 haftada çekirdek B2B/B2C değer önerisini doğrulayan MVP sürümüyle canlıya geçip erken gelir akışı başlatın.",
            "Çoklu dil (TR/EN/DE/AR) ve çoklu para birimi mimarisini en baştan veri tabanı şemasına yerleştirin; sonradan uyarlama maliyetini %40 azaltır.",
            "AI bileşenlerinde hibrit model yönlendirmesi (hızlı model + derin muhakeme modeli) ve önbellekleme kullanarak aylık LLM API maliyetini %55 düşürün.",
            "Otomatik CI/CD, rol tabanlı erişim (RBAC) ve denetim kayıtları (Audit Log) ile yurt dışı kurumsal müşteri güvenini ilk günden sağlayın."
        ],
    },
    "en": {
        "risk_low": "Low Risk — Rapid Go-to-Market",
        "risk_med": "Medium Complexity — Phased Controlled Delivery",
        "risk_high": "High Enterprise Scale — Strategic Architecture Required",
        "phase_1": "Phase 1: Discovery, UX/UI & System Architecture",
        "phase_2": "Phase 2: Core Platform & Data Layer (MVP)",
        "phase_3": "Phase 3: AI Engine, Payments & 3rd-Party Integrations",
        "phase_4": "Phase 4: Security Audit, Load Testing, i18n & Launch",
        "exec_tpl": "{name} is architected as a scalable {model} platform tailored for {region} operations. Covering {platform_count} target layers and {compliance_count} compliance standards, the engineering roadmap spans {weeks} weeks across 4 structured delivery phases.",
        "recs": [
            "Launch a revenue-generating MVP within the first 6 weeks to validate core marketplace & SaaS workflows with pilot clients.",
            "Bake multi-language (TR/EN/DE/AR with RTL) and multi-currency ledger design into day-one schemas to avoid costly refactoring.",
            "Use tiered LLM routing and semantic caching for AI endpoints to cut monthly inference costs by up to 55%.",
            "Ship with RBAC, automated CI/CD, and audit trails from launch to pass enterprise security reviews across EU & MENA."
        ],
    },
    "de": {
        "risk_low": "Geringes Risiko — Schneller Markteintritt",
        "risk_med": "Mittlere Komplexität — Kontrollierte Phasenlieferung",
        "risk_high": "Hohe Enterprise-Skala — Strategische Architektur erforderlich",
        "phase_1": "Phase 1: Analyse, UX/UI & Systemarchitektur",
        "phase_2": "Phase 2: Kernplattform & Datenebene (MVP)",
        "phase_3": "Phase 3: KI-Engine, Zahlungen & Drittanbieter-APIs",
        "phase_4": "Phase 4: Sicherheit, Lasttests, Lokalisierung & Go-Live",
        "exec_tpl": "{name} ist als skalierbare {model}-Plattform für {region}-Märkte konzipiert. Mit {platform_count} Zielplattformen und {compliance_count} Compliance-Standards umfasst die Roadmap {weeks} Wochen in 4 strukturierten Lieferphasen.",
        "recs": [
            "Starten Sie innerhalb von 6 Wochen mit einem produktiven MVP, um Kernprozesse mit Pilotkunden zu validieren.",
            "Integrieren Sie Mehrsprachigkeit (TR/EN/DE/AR inkl. RTL) und Mehrwährungsfähigkeit direkt im initialen Datenmodell.",
            "Nutzen Sie hybrides KI-Modell-Routing und Caching, um laufende LLM-Betriebskosten um bis zu 55 % zu senken.",
            "Implementieren Sie DSGVO/KVKK-Konformität, RBAC und Audit-Logs von Anfang an für internationale B2B-Kunden."
        ],
    },
    "ar": {
        "risk_low": "مخاطر منخفضة — إطلاق سريع للسوق",
        "risk_med": "تعقيد متوسط — تسليم مرحلي مضبوط",
        "risk_high": "نطاق مؤسسي عالٍ — يتطلب معمارية استراتيجية",
        "phase_1": "المرحلة 1: التحليل وتجربة المستخدم والمعمارية التقنية",
        "phase_2": "المرحلة 2: المنصة الأساسية وقاعدة البيانات (MVP)",
        "phase_3": "المرحلة 3: محرك الذكاء الاصطناعي والمدفوعات والتكاملات",
        "phase_4": "المرحلة 4: الأمان واختبار الأداء وتعدد اللغات والإطلاق",
        "exec_tpl": "تم تصميم مشروع {name} كمنصة {model} قابلة للتوسع موجهة لأسواق {region}. يشمل النطاق {platform_count} طبقات تقنية و{compliance_count} معايير امتثال ضمن خطة تسليم مدتها {weeks} أسبوعاً.",
        "recs": [
            "ابدأ بإطلاق نسخة أولية (MVP) خلال 6 أسابيع للتحقق من نموذج العمل وتحقيق عوائد مبكرة.",
            "صمم دعم تعدد اللغات (بما في ذلك RTL للعربية) وتعدد العملات منذ اليوم الأول في قاعدة البيانات.",
            "استخدم التوجيه الهجين لنماذج الذكاء الاصطناعي والتخزين المؤقت لخفض تكاليف التشغيل الشهرية بنسبة 55%.",
            "تأكد من تفعيل صلاحيات RBAC وسجلات التدقيق والامتثال لـ GDPR وKVKK لكسب ثقة عملاء الشركات عالمياً."
        ],
    },
}


def _detect_domain_modules(description: str, platforms: List[str], business_model: str, compliance: List[str], lang: str) -> List[Dict[str, Any]]:
    text = f"{description} {business_model} {' '.join(platforms)} {' '.join(compliance)}".lower()

    modules: List[Dict[str, Any]] = [
        {
            "key": "auth_tenant",
            "name": {
                "tr": "Çok Kiracılı (Multi-Tenant) Kimlik, RBAC & Organizasyon Yönetimi",
                "en": "Multi-Tenant Auth, RBAC & Organization Management",
                "de": "Mandantenfähige Authentifizierung, RBAC & Rollenverwaltung",
                "ar": "إدارة الهوية متعددة المستأجرين والصلاحيات RBAC",
            }[lang],
            "category": "Core SaaS",
            "hours": 68,
            "priority": "P0",
        },
        {
            "key": "dashboard",
            "name": {
                "tr": "Yönetici & Müşteri SaaS Kontrol Paneli + Analitik KPI Merkezi",
                "en": "Admin & Client SaaS Control Dashboard + Analytics KPI Hub",
                "de": "Admin- & Kunden-SaaS-Dashboard + KPI-Analysezentrum",
                "ar": "لوحة تحكم SaaS للمشرفين والعملاء ومركز المؤشرات",
            }[lang],
            "category": "Frontend / SaaS",
            "hours": 84,
            "priority": "P0",
        },
    ]

    if any(k in text for k in ["marketplace", "pazaryeri", "b2b", "b2c", "ticaret", "trade", "rfq", "ecommerce", "e-ticaret"]):
        modules.append(
            {
                "key": "marketplace_rfq",
                "name": {
                    "tr": "B2B/B2C Pazaryeri Kataloğu, Tedarikçi Portalı & RFQ Teklif Akışı",
                    "en": "B2B/B2C Marketplace Catalog, Vendor Portal & RFQ Engine",
                    "de": "B2B/B2C-Marktplatzkatalog, Anbieterportal & RFQ-Workflow",
                    "ar": "كتالوج السوق B2B/B2C وبوابة الموردين ونظام طلبات الأسعار RFQ",
                }[lang],
                "category": "Commerce",
                "hours": 124,
                "priority": "P0",
            }
        )

    if any(k in text for k in ["eğitim", "egitim", "education", "lms", "üniversite", "student", "vize", "akademi", "course"]):
        modules.append(
            {
                "key": "edu_lms",
                "name": {
                    "tr": "Yurt İçi / Yurt Dışı Eğitim Başvuru, LMS & Vize/Burs Takip Modülü",
                    "en": "Domestic & Global Education Admissions, LMS & Visa Tracker",
                    "de": "Bildungsbewerbung, LMS & Visum-/Stipendien-Tracker",
                    "ar": "وحدة القبول التعليمي ونظام LMS وتتبع التأشيرات والمنح",
                }[lang],
                "category": "EdTech",
                "hours": 96,
                "priority": "P0",
            }
        )

    if "ai_agent" in platforms or any(k in text for k in ["ai", "yapay zeka", "llm", "rag", "chatbot", "teklif", "tahmin", "copilot"]):
        modules.append(
            {
                "key": "ai_orchestration",
                "name": {
                    "tr": "Yapay Zeka Kapsam, Eşleştirme & Çok Dilli RAG Danışman Motoru",
                    "en": "AI Scope, Matchmaking & Multilingual RAG Advisor Engine",
                    "de": "KI-Analyse-, Matching- & mehrsprachige RAG-Berater-Engine",
                    "ar": "محرك الذكاء الاصطناعي للتحليل والمطابقة والمستشار متعدد اللغات",
                }[lang],
                "category": "AI / ML",
                "hours": 112,
                "priority": "P0",
            }
        )

    if "mobile" in platforms or any(k in text for k in ["mobil", "ios", "android", "flutter", "react native"]):
        modules.append(
            {
                "key": "mobile_app",
                "name": {
                    "tr": "iOS & Android Çapraz Platform Mobil Uygulama + Push Bildirim",
                    "en": "iOS & Android Cross-Platform Mobile App + Push Notifications",
                    "de": "iOS- & Android-App (Cross-Platform) + Push-Benachrichtigungen",
                    "ar": "تطبيق جوال iOS وAndroid مع الإشعارات الفورية",
                }[lang],
                "category": "Mobile",
                "hours": 148,
                "priority": "P1",
            }
        )

    if "erp_api" in platforms or any(k in text for k in ["erp", "crm", "sap", "gümrük", "lojistik", "fatura", "ödeme", "stripe", "iyzico"]):
        modules.append(
            {
                "key": "payments_erp",
                "name": {
                    "tr": "Çoklu Para Birimi Ödeme (Stripe/iyzico), E-Fatura & ERP/Lojistik API",
                    "en": "Multi-Currency Payments (Stripe/iyzico), Invoicing & ERP/Logistics API",
                    "de": "Mehrwährungs-Zahlungen (Stripe), E-Rechnung & ERP-/Logistik-API",
                    "ar": "المدفوعات متعددة العملات والفوترة وتكامل ERP واللوجستيات",
                }[lang],
                "category": "Integrations",
                "hours": 92,
                "priority": "P1",
            }
        )

    modules.append(
        {
            "key": "i18n_security",
            "name": {
                "tr": "4 Dil (TR/EN/DE/AR + RTL) Altyapısı, KVKK/GDPR Güvenlik & DevOps CI/CD",
                "en": "4-Language (TR/EN/DE/AR + RTL) i18n, KVKK/GDPR Security & DevOps CI/CD",
                "de": "4-Sprachen-i18n (TR/EN/DE/AR + RTL), DSGVO/KVKK & DevOps CI/CD",
                "ar": "بنية 4 لغات (مع RTL) وأمان KVKK/GDPR وعمليات DevOps CI/CD",
            }[lang],
            "category": "Security & DevOps",
            "hours": 64 + (14 * len(compliance)),
            "priority": "P1",
        }
    )

    return modules


async def _optional_llm_enhancement(
    api_key: str,
    model_name: str,
    project_name: str,
    description: str,
    lang: str,
    summary_fallback: str,
) -> Optional[str]:
    if not api_key or len(api_key.strip()) < 10:
        return None
    try:
        lang_name = {"tr": "Turkish", "en": "English", "de": "German", "ar": "Arabic"}.get(lang, "Turkish")
        prompt = (
            f"You are a Principal Solutions Architect at Neşeligelecek. Write a crisp 3-sentence executive "
            f"architectural insight in {lang_name} for the software project '{project_name}'. "
            f"Brief: {description}. Focus on scalability, AI differentiation, and go-to-market execution."
        )
        async with httpx.AsyncClient(timeout=12.0) as client:
            if api_key.startswith("sk-"):
                resp = await client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {api_key}"},
                    json={
                        "model": model_name if "gpt" in model_name else "gpt-4o-mini",
                        "messages": [{"role": "user", "content": prompt}],
                        "max_tokens": 220,
                    },
                )
                if resp.status_code == 200:
                    return resp.json()["choices"][0]["message"]["content"].strip()
            else:
                g_model = model_name if "gemini" in model_name else "gemini-2.5-flash"
                resp = await client.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{g_model}:generateContent?key={api_key}",
                    json={"contents": [{"parts": [{"text": prompt}]}]},
                )
                if resp.status_code == 200:
                    candidates = resp.json().get("candidates", [])
                    if candidates:
                        return candidates[0]["content"]["parts"][0]["text"].strip()
    except Exception:
        return None
    return None


async def generate_software_scope(payload: Dict[str, Any], api_key: str = "", model_name: str = "gemini-2.5-flash") -> Dict[str, Any]:
    lang = payload.get("language", "tr")
    if lang not in LABELS:
        lang = "tr"
    t = LABELS[lang]

    project_name = (payload.get("project_name") or "Neşeligelecek Custom AI Platform").strip()
    description = (payload.get("description") or "").strip()
    business_model = payload.get("business_model", "B2B/B2C SaaS & Marketplace")
    region_scope = payload.get("region_scope", "global")
    platforms = payload.get("platforms") or ["web", "ai_agent", "admin_panel"]
    compliance = payload.get("compliance") or ["KVKK", "GDPR"]
    delivery_speed = payload.get("delivery_speed", "standard")  # fast_mvp | standard | enterprise
    currency = payload.get("currency", "USD").upper()
    if currency not in CURRENCY_RATES:
        currency = "USD"

    modules = _detect_domain_modules(description, platforms, business_model, compliance, lang)
    total_hours = sum(m["hours"] for m in modules)

    # Region & Speed multipliers
    region_mult = {"domestic": 0.92, "international": 1.12, "global": 1.22}.get(region_scope, 1.1)
    speed_mult = {"fast_mvp": 0.85, "standard": 1.0, "enterprise": 1.32}.get(delivery_speed, 1.0)

    adjusted_hours = int(round(total_hours * region_mult * speed_mult))

    # Complexity score (35 - 98)
    complexity = min(
        98,
        max(
            38,
            int(32 + len(platforms) * 8 + len(compliance) * 6 + (adjusted_hours / 28) + (8 if region_scope == "global" else 3)),
        ),
    )

    if complexity < 58:
        risk_label = t["risk_low"]
        risk_level = "low"
    elif complexity < 80:
        risk_label = t["risk_med"]
        risk_level = "medium"
    else:
        risk_label = t["risk_high"]
        risk_level = "high"

    # Team composition
    team = [
        {"role": "Principal Solutions Architect / Tech Lead", "allocation": "50%", "count": 1},
        {"role": "Senior Full-Stack Engineers (Next.js / FastAPI)", "allocation": "100%", "count": 2 if adjusted_hours > 550 else 1},
        {"role": "UI/UX Product Designer (Multi-lang & RTL)", "allocation": "75%", "count": 1},
    ]
    if any(m["category"] == "AI / ML" for m in modules):
        team.append({"role": "AI / LLM Systems Engineer (RAG & Agents)", "allocation": "100%", "count": 1})
    if any(m["category"] == "Mobile" for m in modules):
        team.append({"role": "Mobile App Engineer (Flutter / React Native)", "allocation": "100%", "count": 1})
    team.append({"role": "QA Automation & DevSecOps Engineer", "allocation": "75%", "count": 1})

    effective_weekly_capacity = sum(
        (40 * item["count"] * (int(item["allocation"].replace("%", "")) / 100.0)) for item in team
    )
    estimated_weeks = max(4, int(math.ceil(adjusted_hours / max(80.0, effective_weekly_capacity * 0.72))))
    if delivery_speed == "fast_mvp":
        estimated_weeks = max(4, int(round(estimated_weeks * 0.8)))

    # Financial modeling (Blended Global-Turkey Hybrid Engineering Rate: $58/hr optimal)
    rate_usd = 58.0
    optimal_usd = round((adjusted_hours * rate_usd) / 500) * 500
    min_usd = round((optimal_usd * 0.74) / 500) * 500
    enterprise_usd = round((optimal_usd * 1.42) / 500) * 500
    monthly_opex_usd = round(
        280
        + (190 if any(m["category"] == "AI / ML" for m in modules) else 0)
        + (160 if region_scope == "global" else 60)
        + (95 * len(platforms)),
        0,
    )

    conv = CURRENCY_RATES[currency]["rate"]
    symbol = CURRENCY_RATES[currency]["symbol"]

    # Architecture stack
    architecture = [
        {
            "layer": "Frontend & Experience",
            "stack": "Next.js 15 / React + TypeScript + Tailwind CSS + RTL-Ready i18n",
            "reason": "SEO, high-speed SaaS dashboard UX, and seamless TR/EN/DE/AR localization.",
        },
        {
            "layer": "Backend & API Gateway",
            "stack": "Python FastAPI + Async Micro-Modules + OpenAPI / GraphQL",
            "reason": "Native AI/ML interoperability, high throughput, and clean B2B webhook integrations.",
        },
        {
            "layer": "Data & Search Layer",
            "stack": "PostgreSQL 16 (Multi-Tenant) + Redis Cache + pgvector",
            "reason": "ACID financial transactions for trade/orders combined with vector search for AI matching.",
        },
        {
            "layer": "AI & Automation Engine",
            "stack": "Gemini / OpenAI Hybrid Router + Structured Output Guardrails + RAG",
            "reason": "Accurate scoping, multilingual advisor workflows, and predictable token budgets.",
        },
        {
            "layer": "Cloud, Security & Compliance",
            "stack": f"Docker + Kubernetes (EU-Central & TR Regions) + {', '.join(compliance) if compliance else 'TLS 1.3 & RBAC'}",
            "reason": "Data residency, zero-downtime CI/CD deployments, and enterprise audit readiness.",
        },
    ]

    # Roadmap phases
    p1 = max(1, round(estimated_weeks * 0.18))
    p2 = max(2, round(estimated_weeks * 0.36))
    p3 = max(1, round(estimated_weeks * 0.28))
    p4 = max(1, estimated_weeks - p1 - p2 - p3)
    roadmap = [
        {"phase": t["phase_1"], "start_week": 1, "duration_weeks": p1, "deliverable": "PRD, Wireframes, DB Schema & Cloud Blueprint"},
        {"phase": t["phase_2"], "start_week": p1 + 1, "duration_weeks": p2, "deliverable": "Auth/RBAC, Marketplace/SaaS Core & Admin Portal"},
        {"phase": t["phase_3"], "start_week": p1 + p2 + 1, "duration_weeks": p3, "deliverable": "AI Engine, Multi-Currency Payments & ERP/CRM APIs"},
        {"phase": t["phase_4"], "start_week": p1 + p2 + p3 + 1, "duration_weeks": p4, "deliverable": "Pen-Test, Load Testing, 4-Lang QA & Production Go-Live"},
    ]

    region_display = {
        "tr": {"domestic": "Yurt İçi (Türkiye)", "international": "Yurt Dışı (AB / MENA / Kuzey Amerika)", "global": "Yurt İçi & Yurt Dışı (Global)"},
        "en": {"domestic": "Domestic", "international": "International (EU / MENA / NA)", "global": "Domestic & Global Multi-Region"},
        "de": {"domestic": "National", "international": "International (EU / MENA)", "global": "National & Global Multi-Region"},
        "ar": {"domestic": "محلي", "international": "دولي (أوروبا / الخليج)", "global": "محلي وعالمي متعدد المناطق"},
    }[lang].get(region_scope, region_scope)

    exec_summary = t["exec_tpl"].format(
        name=project_name,
        region=region_display,
        model=business_model,
        platform_count=len(platforms),
        compliance_count=len(compliance),
        weeks=estimated_weeks,
    )

    llm_note = await _optional_llm_enhancement(api_key, model_name, project_name, description, lang, exec_summary)
    ai_mode = "live_llm_hybrid" if llm_note else "neseligelecek_deterministic_ai"
    if llm_note:
        exec_summary = f"{exec_summary} {llm_note}"

    return {
        "project_name": project_name,
        "client_name": payload.get("client_name") or "Kurumsal Müşteri",
        "business_model": business_model,
        "region_scope": region_scope,
        "region_display": region_display,
        "language": lang,
        "currency": currency,
        "currency_symbol": symbol,
        "ai_mode": ai_mode,
        "executive_summary": exec_summary,
        "complexity_score": complexity,
        "risk_level": risk_level,
        "risk_label": risk_label,
        "total_engineering_hours": adjusted_hours,
        "estimated_weeks": estimated_weeks,
        "budget": {
            "min": round(min_usd * conv),
            "optimal": round(optimal_usd * conv),
            "enterprise": round(enterprise_usd * conv),
            "monthly_opex": round(monthly_opex_usd * conv),
            "optimal_usd": optimal_usd,
        },
        "architecture": architecture,
        "modules": modules,
        "roadmap": roadmap,
        "team": team,
        "recommendations": t["recs"],
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


def run_cross_vertical_advisor(query: str, lang: str, listings: List[Dict[str, Any]]) -> Dict[str, Any]:
    q = (query or "").lower()
    if lang not in ("tr", "en", "de", "ar"):
        lang = "tr"

    # Score listings against query
    scored = []
    for item in listings:
        score = 0
        blob = " ".join(
            [
                item.get("vertical", ""),
                item.get("segment", ""),
                item.get("region_scope", ""),
                item.get("country", ""),
                item.get("title_tr", ""),
                item.get("title_en", ""),
                item.get("title_de", ""),
                item.get("title_ar", ""),
                item.get("summary_tr", ""),
                item.get("summary_en", ""),
                " ".join(item.get("tags", [])),
            ]
        ).lower()

        if any(w in q for w in ["eğitim", "egitim", "üniversite", "vize", "burs", "education", "study", "studium", "تعليم", "جامعة", "bootcamp", "akademi"]):
            if item["vertical"] == "education":
                score += 40
        if any(w in q for w in ["ticaret", "ihracat", "ithalat", "gümrük", "lojistik", "tekstil", "makine", "trade", "export", "import", "handel", "تجارة", "تصدير"]):
            if item["vertical"] == "trade":
                score += 40
        if any(w in q for w in ["yazılım", "yazilim", "saas", "uygulama", "ai", "yapay zeka", "teklif", "software", "app", "erp", "crm", "برمجيات"]):
            if item["vertical"] == "software":
                score += 40

        tokens = [tok for tok in re.split(r"[\s,.;:!?/]+", q) if len(tok) >= 3]
        for tok in tokens:
            if tok in blob:
                score += 12

        if score == 0:
            score = item.get("ai_match_score", 85) // 10
        scored.append((score, item))

    scored.sort(key=lambda x: (x[0], x[1].get("ai_match_score", 0)), reverse=True)
    top_matches = [item for _, item in scored[:3]]

    title_key = f"title_{lang}"
    matched_titles = ", ".join(m.get(title_key) or m["title_tr"] for m in top_matches)

    responses = {
        "tr": (
            f"Talebinizi yurt içi ve yurt dışı Eğitim, Ticaret ve Yazılım kataloğumuzla analiz ettim. "
            f"Size en yüksek uyum sağlayan çözümler: **{matched_titles}**. "
            f"Aşağıdaki kartlardan doğrudan başvuru/RFQ teklifi başlatabilir veya özel yazılım projeniz için **AI Yazılım Kapsam & Teklif Motoru** sekmesinde saniyeler içinde mimari + bütçe raporu üretebilirsiniz."
        ),
        "en": (
            f"I analyzed your request across our domestic and international Education, Trade, and Software catalog. "
            f"Top AI-matched solutions for you: **{matched_titles}**. "
            f"You can submit an instant application/RFQ from the cards below, or generate a full architecture & budget blueprint in the **AI Software Scope Engine**."
        ),
        "de": (
            f"Ich habe Ihre Anfrage über unseren nationalen und internationalen Bildungs-, Handels- und Softwarekatalog analysiert. "
            f"Beste KI-Treffer: **{matched_titles}**. "
            f"Sie können direkt eine Anfrage/RFQ starten oder in der **KI-Software-Analyse-Engine** eine vollständige Architektur- und Kostenkalkulation erstellen."
        ),
        "ar": (
            f"لقد قمت بتحليل طلبك عبر كتالوج التعليم والتجارة والبرمجيات المحلي والدولي. "
            f"أفضل الحلول المطابقة لك: **{matched_titles}**. "
            f"يمكنك بدء طلب أو عرض سعر مباشرة من البطاقات أدناه، أو إنشاء خطة معمارية وميزانية كاملة عبر **محرك نطاق وعروض البرمجيات بالذكاء الاصطناعي**."
        ),
    }

    return {
        "reply": responses[lang],
        "recommended_listings": [
            {
                "id": m["id"],
                "code": m["code"],
                "vertical": m["vertical"],
                "segment": m["segment"],
                "country": m["country"],
                "title": m.get(title_key) or m["title_tr"],
                "price_usd": m["price_usd"],
                "pricing_unit": m["pricing_unit"],
                "ai_match_score": m["ai_match_score"],
            }
            for m in top_matches
        ],
    }
