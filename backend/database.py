import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "neseligelecek.db"


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS listings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            vertical TEXT NOT NULL,          -- education | trade | software
            segment TEXT NOT NULL,           -- B2B | B2C | B2B/B2C
            region_scope TEXT NOT NULL,      -- domestic | international | global
            country TEXT NOT NULL,
            title_tr TEXT NOT NULL,
            title_en TEXT NOT NULL,
            title_de TEXT NOT NULL,
            title_ar TEXT NOT NULL,
            summary_tr TEXT NOT NULL,
            summary_en TEXT NOT NULL,
            summary_de TEXT NOT NULL,
            summary_ar TEXT NOT NULL,
            provider_name TEXT NOT NULL,
            verified INTEGER DEFAULT 1,
            price_usd REAL NOT NULL,
            pricing_unit TEXT NOT NULL,      -- project | month | semester | lot | package
            delivery_time TEXT NOT NULL,
            ai_match_score INTEGER DEFAULT 92,
            tags TEXT NOT NULL,              -- JSON list
            rating REAL DEFAULT 4.8,
            status TEXT DEFAULT 'active',
            created_at TEXT NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS proposals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            proposal_code TEXT UNIQUE NOT NULL,
            project_name TEXT NOT NULL,
            client_name TEXT NOT NULL,
            business_model TEXT NOT NULL,
            region_scope TEXT NOT NULL,
            currency TEXT NOT NULL,
            language TEXT NOT NULL,
            complexity_score INTEGER NOT NULL,
            estimated_weeks INTEGER NOT NULL,
            budget_min REAL NOT NULL,
            budget_optimal REAL NOT NULL,
            budget_enterprise REAL NOT NULL,
            monthly_opex REAL NOT NULL,
            input_payload TEXT NOT NULL,     -- JSON
            result_payload TEXT NOT NULL,    -- JSON
            status TEXT DEFAULT 'draft',     -- draft | shared | converted
            created_at TEXT NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_code TEXT UNIQUE NOT NULL,
            vertical TEXT NOT NULL,          -- education | trade | software
            order_type TEXT NOT NULL,        -- application | rfq | contract
            listing_id INTEGER,
            proposal_id INTEGER,
            title TEXT NOT NULL,
            customer_name TEXT NOT NULL,
            customer_email TEXT NOT NULL,
            company_name TEXT DEFAULT '',
            segment TEXT NOT NULL,
            region_scope TEXT NOT NULL,
            amount_usd REAL NOT NULL,
            status TEXT DEFAULT 'pending',   -- pending | reviewing | approved | in_progress | completed
            notes TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
        """
    )

    conn.commit()
    seed_if_empty(conn)
    conn.close()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def seed_if_empty(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    count = cur.execute("SELECT COUNT(*) FROM listings").fetchone()[0]
    if count == 0:
        now = _now()
        listings_seed = [
            # EDUCATION (Domestic & International)
            (
                "EDU-DE-001", "education", "B2C", "international", "Almanya / AB",
                "Almanya Devlet Üniversiteleri Lisans & Yüksek Lisans Kabul + Vize Paketi",
                "German Public Universities Admission & Student Visa Package",
                "Zulassung an deutschen staatlichen Universitäten & Visumpaket",
                "باقة القبول في الجامعات الحكومية الألمانية وتأشيرة الطالب",
                "Mühendislik, Bilgisayar ve İşletme bölümlerinde garantili başvuru yönetimi, bloke hesap, TestDaF/IELTS planı ve konaklama desteği.",
                "End-to-end university placement in Engineering, CS & Business, blocked account setup, language planning, and housing support.",
                "Komplette Bewerbungsbetreuung für Ingenieurwesen, Informatik & BWL inkl. Sperrkonto, Sprachplanung und Wohnungssuche.",
                "إدارة كاملة للتقديم في تخصصات الهندسة والحاسوب والأعمال مع الحساب المغلق وتخطيط اللغة والسكن.",
                "Neşeligelecek EduBridge Berlin & İstanbul", 1, 2450, "package", "4-8 Hafta", 96,
                json.dumps(["Üniversite Kabul", "Vize", "Burs", "Almanya", "Yurt Dışı"]), 4.9, "active", now
            ),
            (
                "EDU-TR-002", "education", "B2B", "global", "Türkiye & Avrupa",
                "Kurumsal Yapay Zeka, Bulut & Dijital Dönüşüm Akademisi (B2B)",
                "Enterprise AI, Cloud & Digital Transformation Academy (B2B)",
                "Unternehmensakademie für KI, Cloud & Digitale Transformation (B2B)",
                "أكاديمية الذكاء الاصطناعي والسحابة والتحول الرقمي للشركات (B2B)",
                "Yurt içi ve yurt dışı şirket ekipleri için uygulamalı LLM, veri mühendisliği, otomasyon ve yönetici AI strateji eğitimleri.",
                "Hands-on LLM engineering, data pipelines, automation, and executive AI strategy bootcamps for domestic and global corporate teams.",
                "Praxisnahe LLM-, Daten- und Automatisierungstrainings sowie KI-Strategie-Workshops für nationale und internationale Teams.",
                "برامج تدريبية عملية في نماذج اللغة والبيانات والأتمتة واستراتيجية الذكاء الاصطناعي لفرق الشركات محلياً وعالمياً.",
                "Neşeligelecek Corporate Academy", 1, 6800, "package", "6 Hafta", 95,
                json.dumps(["Kurumsal Eğitim", "Yapay Zeka", "B2B", "Sertifikalı"]), 4.9, "active", now
            ),
            (
                "EDU-UK-003", "education", "B2C", "international", "İngiltere & Kanada",
                "İngiltere & Kanada Burslu Yüksek Lisans + Kariyer Yerleştirme",
                "UK & Canada Scholarship Master's + Career Placement Program",
                "Master-Stipendienprogramm UK & Kanada + Karrierevermittlung",
                "برنامج الماجستير بالمنح في بريطانيا وكندا مع التوجيه المهني",
                "Russell Group ve Kanada devlet üniversitelerine AI destekli profil eşleştirme, burs başvurusu ve mezuniyet sonrası çalışma izni rehberliği.",
                "AI-assisted profile matching for Russell Group & Canadian universities, scholarship applications, and post-study work visa guidance.",
                "KI-gestütztes Profil-Matching für Top-Universitäten in UK & Kanada inkl. Stipendienantrag und Arbeitsvisum-Beratung.",
                "مطابقة ذكية للملف الأكاديمي مع جامعات بريطانيا وكندا مع التقديم للمنح وإرشاد تصريح العمل.",
                "Global Scholars Hub London", 1, 3200, "package", "6-10 Hafta", 93,
                json.dumps(["Burs", "İngiltere", "Kanada", "Yüksek Lisans"]), 4.8, "active", now
            ),
            (
                "EDU-TR-004", "education", "B2C", "domestic", "Türkiye (Hibrit)",
                "Yurt İçi Full-Stack Yazılım & AI Mühendisliği Kariyer Bootcamp",
                "Domestic Full-Stack Software & AI Engineering Career Bootcamp",
                "Full-Stack Software- & KI-Engineering Karriere-Bootcamp (Türkei)",
                "معسكر هندسة البرمجيات المتكاملة والذكاء الاصطناعي المهني",
                "İstanbul, Ankara ve canlı çevrim içi mentorlukla 16 haftada gerçek üretim projeleri geliştirerek global yazılım şirketlerine hazırlık.",
                "16-week intensive mentorship with real production deployments in Istanbul, Ankara & live online to launch global tech careers.",
                "16-wöchiges Intensiv-Mentoring mit echten Produktionsprojekten für den Einstieg in globale Tech-Unternehmen.",
                "برنامج مكثف لمدة 16 أسبوعاً مع مشاريع إنتاجية حقيقية وإرشاد مباشر للانطلاق في شركات التقنية العالمية.",
                "Neşeligelecek Tech Campus", 1, 1450, "semester", "16 Hafta", 94,
                json.dumps(["Bootcamp", "Yazılım", "Yurt İçi", "Kariyer"]), 4.9, "active", now
            ),
            # TRADE (Domestic & International)
            (
                "TRD-EU-001", "trade", "B2B", "international", "Türkiye -> AB / MENA",
                "Endüstriyel Teknik Tekstil & Sürdürülebilir Kumaş B2B İhracat Lotu",
                "Industrial Technical Textile & Sustainable Fabric B2B Export Lot",
                "Industrielle technische Textilien & nachhaltige Stoffe B2B-Export",
                "شحنة تصدير B2B للمنسوجات التقنية الصناعية والأقمشة المستدامة",
                "OEKO-TEX ve GRS sertifikalı üreticilerden doğrudan AB ve Körfez ülkelerine FOB/CIF teslimat, gümrük ve kalite denetimi dahil.",
                "Direct from OEKO-TEX & GRS certified mills with FOB/CIF delivery to EU & GCC markets, including customs & QA inspection.",
                "Direkt ab OEKO-TEX- & GRS-zertifizierten Werken mit FOB/CIF-Lieferung in die EU & MENA inkl. Zoll und Qualitätsprüfung.",
                "مباشرة من المصانع المعتمدة بشهادات OEKO-TEX وGRS مع تسليم FOB/CIF لأوروبا والخليج شاملاً الجمارك والفحص.",
                "Anatolia TexGlobal Trade", 1, 18500, "lot", "14-21 Gün", 94,
                json.dumps(["İhracat", "Tekstil", "B2B", "FOB/CIF", "AB"]), 4.8, "active", now
            ),
            (
                "TRD-GL-002", "trade", "B2B", "global", "Almanya <-> Türkiye",
                "CNC Hassas Makine Parçaları & Endüstriyel Otomasyon Tedarik Koridoru",
                "CNC Precision Machinery Parts & Industrial Automation Trade Corridor",
                "CNC-Präzisionsteile & Industrieautomation Handelskorridor DE-TR",
                "ممر توريد قطع آلات CNC الدقيقة والأتمتة الصناعية (ألمانيا - تركيا)",
                "ISO 9001 onaylı üreticilerle çift yönlü ithalat/ihracat eşleştirmesi, EUR.1 dolaşım belgesi, gümrükleme ve kapıdan kapıya lojistik.",
                "Two-way import/export sourcing with ISO 9001 factories, EUR.1 certification, customs brokerage, and door-to-door freight.",
                "Bidirektionales Import-/Export-Sourcing mit ISO-9001-Werken, EUR.1-Nachweis, Verzollung und Tür-zu-Tür-Logistik.",
                "توريد ثنائي الاتجاه مع مصانع معتمدة ISO 9001 وشهادة EUR.1 وتخليص جمركي وشحن من الباب إلى الباب.",
                "EuroBosphorus Industrial Trade", 1, 24000, "lot", "10-18 Gün", 92,
                json.dumps(["Makine", "İthalat", "İhracat", "Almanya", "Lojistik"]), 4.9, "active", now
            ),
            (
                "TRD-GL-003", "trade", "B2B", "global", "Global (45+ Ülke)",
                "Anahtar Teslim Dış Ticaret, Pazar Araştırması & Gümrük Danışmanlığı",
                "Turnkey Global Trade, Market Intelligence & Customs Advisory",
                "Schlüsselfertiger Außenhandel, Marktanalyse & Zollberatung",
                "استشارات التجارة الدولية وبحوث الأسواق والتخليص الجمركي المتكامل",
                "GTİP analizi, hedef ülke alıcı listeleri, devlet ihracat teşvikleri başvurusu, CE/FDA uyumluluk ve uluslararası ödeme güvenliği.",
                "HS-code tariff analysis, verified buyer lead lists, export incentive grants, CE/FDA compliance, and trade finance structuring.",
                "HS-Code-Zollanalyse, verifizierte Käuferlisten, Exportförderung, CE/FDA-Konformität und Handelsfinanzierung.",
                "تحليل الرموز الجمركية وقوائم المشترين الموثقين وحوافز التصدير ومطابقة CE/FDA وتمويل التجارة.",
                "Neşeligelecek Global Trade Desk", 1, 4200, "package", "2-4 Hafta", 97,
                json.dumps(["Dış Ticaret", "GTİP", "Teşvik", "Pazar Analizi"]), 4.9, "active", now
            ),
            (
                "TRD-TR-004", "trade", "B2B/B2C", "domestic", "Türkiye (81 İl)",
                "Yurt İçi Akıllı Tarım, Gıda & Soğuk Zincir Toptan Dağıtım Ağı",
                "Domestic Smart Agri-Food & Cold-Chain Wholesale Distribution Network",
                "Nationales Smart-Agri-Food & Kühlketten-Großhandelsnetzwerk",
                "شبكة التوزيع بالجملة للأغذية الزراعية الذكية وسلسلة التبريد المحلية",
                "Üreticiden kurumsal alıcılara ve zincir marketlere IoT sıcaklık takipli soğuk zincir lojistiği ve dinamik B2B fiyatlama.",
                "Direct farm-to-enterprise distribution featuring IoT cold-chain telemetry, transparent B2B volume tiers, and 24h dispatch.",
                "Direktvertrieb vom Erzeuger an Großkunden mit IoT-Kühlkettenüberwachung und transparenten B2B-Staffelpreisen.",
                "توزيع مباشر من المنتج إلى الشركات مع تتبع سلسلة التبريد عبر IoT وتسعير مرن للجملة.",
                "AgroNex Lojistik & Ticaret", 1, 7900, "lot", "3-5 Gün", 90,
                json.dumps(["Yurt İçi Ticaret", "Gıda", "Soğuk Zincir", "B2B"]), 4.7, "active", now
            ),
            # SOFTWARE & AI
            (
                "SW-AI-001", "software", "B2B", "global", "Global (Cloud / Multi-Region)",
                "Çok Dilli B2B/B2C Pazaryeri & SaaS Platformu Geliştirme Paketi",
                "Multilingual B2B/B2C Marketplace & SaaS Platform Engineering Suite",
                "Mehrsprachige B2B/B2C-Marktplatz- & SaaS-Plattform-Entwicklung",
                "باقة تطوير منصات الأسواق الإلكترونية B2B/B2C وأنظمة SaaS متعددة اللغات",
                "Çoklu para birimi, tedarikçi/müşteri panelleri, RFQ teklif akışı, AI arama/eşleştirme ve Stripe/iyzico ödeme entegrasyonu.",
                "Multi-currency commerce, vendor/buyer portals, RFQ workflows, AI search & matching, and global payment gateways.",
                "Mehrwährungs-Commerce, Anbieter-/Käuferportale, RFQ-Workflows, KI-Matching und globale Zahlungsgateways.",
                "تجارة متعددة العملات، لوحات الموردين والمشترين، طلبات الأسعار، مطابقة بالذكاء الاصطناعي وبوابات دفع عالمية.",
                "Neşeligelecek AI Engineering Lab", 1, 28500, "project", "8-12 Hafta", 99,
                json.dumps(["SaaS", "Pazaryeri", "AI", "Full-Stack", "Global"]), 5.0, "active", now
            ),
            (
                "SW-AI-002", "software", "B2B", "global", "Global / Yurt İçi",
                "Kurumsal AI Ajan, RAG Bilgi Bankası & ERP/CRM Otomasyon Paketi",
                "Enterprise AI Agent, RAG Knowledge Base & ERP/CRM Automation Suite",
                "Enterprise KI-Agenten, RAG-Wissensdatenbank & ERP/CRM-Automatisierung",
                "حزمة وكلاء الذكاء الاصطناعي وقاعدة المعرفة RAG وأتمتة ERP/CRM",
                "Şirket dokümanları, SAP/Logo/Netsis/Salesforce ile entegre çalışan KVKK & GDPR uyumlu 7/24 çok dilli otonom AI ajanları.",
                "KVKK & GDPR compliant 24/7 multilingual autonomous AI agents connected to internal docs, SAP, Salesforce, and ERP systems.",
                "DSGVO- & KVKK-konforme mehrsprachige KI-Agenten mit direkter Anbindung an SAP, Salesforce und interne Dokumente.",
                "وكلاء ذكاء اصطناعي متعددون للغات متوافقون مع GDPR وKVKK ومتصلون بأنظمة SAP وCRM ووثائق الشركة.",
                "Neşeligelecek AI Engineering Lab", 1, 14500, "project", "4-6 Hafta", 98,
                json.dumps(["AI Agent", "RAG", "ERP", "Otomasyon", "KVKK/GDPR"]), 4.9, "active", now
            ),
            (
                "SW-ED-003", "software", "B2B", "global", "Türkiye & MENA & AB",
                "Eğitim Kurumları İçin AI Destekli LMS, Sınav & Öğrenci CRM SaaS",
                "AI-Powered LMS, Assessment & Student Recruitment CRM SaaS",
                "KI-gestütztes LMS, Prüfungs- & Studierenden-CRM als SaaS",
                "نظام SaaS لإدارة التعلم LMS والتقييم وعلاقات الطلاب بالذكاء الاصطناعي",
                "Üniversiteler, dil okulları ve danışmanlık firmaları için canlı sınıf, adaptif AI öğrenme rotası, vize takip ve veli/öğrenci portalı.",
                "Live classrooms, adaptive AI study paths, visa application tracker, and automated admissions CRM for academies & agencies.",
                "Virtuelle Klassenzimmer, adaptive KI-Lernpfade, Visum-Tracker und Admissions-CRM für Bildungsinstitute.",
                "فصول مباشرة ومسارات تعلم تكيفية بالذكاء الاصطناعي وتتبع التأشيرات ونظام قبول ذكي للمؤسسات التعليمية.",
                "EduCloud Systems", 1, 1290, "month", "Anında Kurulum", 95,
                json.dumps(["LMS", "EdTech", "SaaS", "Eğitim Yazılımı"]), 4.8, "active", now
            ),
            (
                "SW-CL-004", "software", "B2B", "global", "AWS / GCP / Azure",
                "Yüksek Ölçekli Bulut Mimarisi, DevSecOps & Mikro-Servis Modernizasyonu",
                "High-Scale Cloud Architecture, DevSecOps & Microservices Modernization",
                "Hochskalierbare Cloud-Architektur, DevSecOps & Microservices",
                "معمارية سحابية عالية التوسع وDevSecOps وتحديث الخدمات المصغرة",
                "Kubernetes, CI/CD, sıfır kesintili geçiş, ISO 27001 güvenlik sertleştirmesi ve %35'e kadar bulut maliyet optimizasyonu.",
                "Kubernetes, CI/CD pipelines, zero-downtime migration, ISO 27001 security hardening, and up to 35% cloud FinOps savings.",
                "Kubernetes, CI/CD, Zero-Downtime-Migration, ISO-27001-Härtung und bis zu 35 % Cloud-Kostenoptimierung.",
                "Kubernetes وخطوط CI/CD وترحيل دون توقف وتأمين ISO 27001 وخفض تكاليف السحابة حتى 35%.",
                "CloudForge Global", 1, 11800, "project", "3-5 Hafta", 91,
                json.dumps(["Cloud", "DevSecOps", "Kubernetes", "ISO 27001"]), 4.8, "active", now
            ),
        ]
        cur.executemany(
            """
            INSERT INTO listings (
                code, vertical, segment, region_scope, country,
                title_tr, title_en, title_de, title_ar,
                summary_tr, summary_en, summary_de, summary_ar,
                provider_name, verified, price_usd, pricing_unit, delivery_time,
                ai_match_score, tags, rating, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            listings_seed,
        )

    order_count = cur.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    if order_count == 0:
        now = _now()
        orders_seed = [
            (
                "ORD-2026-1001", "software", "contract", 9, None,
                "Çok Dilli B2B İhracat Pazaryeri & AI Teklif Portalı",
                "Ahmet Yılmaz", "ahmet@anatoliatech.com", "Anatolia Tech A.Ş.",
                "B2B", "global", 34500, "in_progress",
                "Faz 2 API & ödeme entegrasyonları aktif sprintte.", now, now
            ),
            (
                "ORD-2026-1002", "trade", "rfq", 5, None,
                "Almanya Münih Teslim 12 Ton Teknik Tekstil İhracat Talebi",
                "Lukas Weber", "l.weber@bavariatex.de", "BavariaTex GmbH",
                "B2B", "international", 42000, "approved",
                "EUR.1 ve OEKO-TEX dokümanları onaylandı, yükleme planlanıyor.", now, now
            ),
            (
                "ORD-2026-1003", "education", "application", 1, None,
                "TU München Bilgisayar Mühendisliği Yüksek Lisans + Vize Başvurusu",
                "Zeynep Kaya", "zeynep.kaya@example.com", "",
                "B2C", "international", 2450, "reviewing",
                "Transkript ve IELTS 7.5 doğrulandı; Uni-Assist başvurusu hazırlanıyor.", now, now
            ),
            (
                "ORD-2026-1004", "education", "contract", 2, None,
                "45 Kişilik Mühendislik Ekibi İçin Kurumsal AI & LLM Akademisi",
                "Omar Al-Mansoor", "omar@gulfventures.ae", "Gulf Ventures Holding",
                "B2B", "international", 13600, "completed",
                "Dubai ve İstanbul hibrit oturumları %98 memnuniyetle tamamlandı.", now, now
            ),
            (
                "ORD-2026-1005", "trade", "rfq", 6, None,
                "CNC 5-Eksen Havacılık Parçaları Çift Yönlü Tedarik Anlaşması",
                "Selim Demir", "selim@demirprecision.com.tr", "Demir Hassas Makine",
                "B2B", "global", 28900, "pending",
                "Teknik çizimler yüklendi, tedarikçi fiyat karşılaştırması bekleniyor.", now, now
            ),
        ]
        cur.executemany(
            """
            INSERT INTO orders (
                order_code, vertical, order_type, listing_id, proposal_id,
                title, customer_name, customer_email, company_name,
                segment, region_scope, amount_usd, status, notes, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            orders_seed,
        )

    settings_defaults = [
        ("workspace_name", "Neşeligelecek"),
        ("default_currency", "USD"),
        ("active_role", "super_admin"),
        ("ai_provider", "built_in_hybrid"),
        ("llm_api_key", ""),
        ("llm_model", "gemini-2.5-flash"),
    ]
    for k, v in settings_defaults:
        cur.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (k, v))

    conn.commit()


def dict_from_row(row: sqlite3.Row) -> Dict[str, Any]:
    d = dict(row)
    if "tags" in d and isinstance(d["tags"], str):
        try:
            d["tags"] = json.loads(d["tags"])
        except Exception:
            d["tags"] = []
    if "input_payload" in d and isinstance(d["input_payload"], str):
        try:
            d["input_payload"] = json.loads(d["input_payload"])
        except Exception:
            pass
    if "result_payload" in d and isinstance(d["result_payload"], str):
        try:
            d["result_payload"] = json.loads(d["result_payload"])
        except Exception:
            pass
    return d


def get_setting(key: str, default: str = "") -> str:
    conn = get_connection()
    row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    conn.close()
    return row["value"] if row else default


def set_settings(updates: Dict[str, str]) -> Dict[str, str]:
    conn = get_connection()
    for k, v in updates.items():
        conn.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (k, str(v)),
        )
    conn.commit()
    rows = conn.execute("SELECT key, value FROM settings").fetchall()
    conn.close()
    return {r["key"]: r["value"] for r in rows}
