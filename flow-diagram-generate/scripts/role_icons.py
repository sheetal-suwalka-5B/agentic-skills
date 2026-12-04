#!/usr/bin/env python3
"""Original generic role icons for architecture diagrams.

Each icon is a white line glyph on a rounded, category-coloured tile (64 x 64 design grid).
They are NOT vendor artwork. Use them for roles with no approved brand logo
(API gateway, payment gateway, notification, maps, queue, database...).
An approved brand logo (assets/logos) always wins over a role icon.

    python3 role_icons.py --list              # roles and categories
    python3 role_icons.py --sheet OUT.svg     # gallery of every icon (also writes OUT.png when rsvg-convert exists)
"""
import re
import subprocess
import sys

CATEGORY = {  # category -> tile colour
    "client": "#5B6EE1", "edge": "#2E6FD8", "compute": "#3F51B5", "data": "#4B5B73",
    "messaging": "#7C4DDB", "alerts": "#F08A24", "location": "#0E9AA7", "payments": "#1E9E6A",
    "business": "#D1495B", "security": "#C2410C", "ai": "#B8338A", "ops": "#607D8B",
    "external": "#7D8998",
}

W = 'stroke="#fff" stroke-width="3" fill="none" stroke-linecap="round" stroke-linejoin="round"'
F = 'fill="#fff" stroke="none"'


def _arrow(x1, y1, x2, y2, d=5):
    return (f'<path d="M{x1} {y1}L{x2} {y2}" {W}/>'
            f'<path d="M{x2 - d} {y2 - d}L{x2} {y2}L{x2 - d} {y2 + d}" {W}/>')


def _p(d):
    return f'<path d="{d}" {W}/>'


def _c(cx, cy, r):
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" {W}/>'


def _dot(cx, cy, r=2.6):
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" {F}/>'


def _r(x, y, w, h, rx=3):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" {W}/>'


def _e(cx, cy, rx, ry):
    return f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" {W}/>'


def _db(top=16):
    return _e(32, top, 16, 6) + _p(f"M16 {top}v{40 - top + 12}c0 3.3 7 6 16 6s16-2.7 16-6V{top}") + _p(f"M16 {top + 14}c0 3.3 7 6 16 6s16-2.7 16-6")


# role -> (category, label, glyph svg body)
ICONS = {
    # ---- clients
    "mobile": ("client", "Mobile app", _r(20, 8, 24, 48, 5) + _p("M28 49h8")),
    "web": ("client", "Web app", _r(8, 14, 48, 36, 4) + _p("M8 24h48") + _dot(14, 19, 1.8) + _dot(20, 19, 1.8)),
    "desktop": ("client", "Desktop / kiosk", _r(8, 12, 48, 32, 3) + _p("M24 54h16M32 44v10")),
    "user": ("client", "User", _c(32, 22, 9) + _p("M14 54c0-14 36-14 36 0")),
    "users": ("client", "Users / team", _c(23, 22, 8) + _p("M7 52c0-12 32-12 32 0") + _c(43, 24, 6.5) + _p("M38 40c8-4 18 0 18 10")),
    "rider": ("client", "Delivery rider", _c(14, 44, 8) + _c(50, 44, 8) + _p("M14 44l10-18h10l16 18M26 26l-3-6h-6") + _r(30, 14, 14, 10, 2)),
    "store": ("client", "Store / merchant", _p("M10 28l4-16h36l4 16") + _p("M10 28c0 5 5 5 7.3 0 2.3 5 7.4 5 7.4 0 0 5 5 5 7.3 0 2.4 5 7.4 5 7.4 0 2.3 5 7.3 5 7.3 0") + _p("M14 36v18h36V36") + _r(27, 42, 10, 12, 1)),
    "iot": ("client", "IoT device", _r(20, 20, 24, 24, 3) + _p("M28 20v-8M36 20v-8M28 44v8M36 44v8M20 28h-8M20 36h-8M44 28h8M44 36h8")),
    # ---- edge
    "api_gateway": ("edge", "API gateway", _arrow(6, 32, 22, 32) + _r(22, 17, 16, 30, 4) + _p("M27 26h6M27 32h6M27 38h6") + _p("M38 32h14M38 25l10-8M38 39l10 8") + _dot(53, 32) + _dot(50, 15) + _dot(50, 49)),
    "api": ("edge", "API service", _p("M22 20L10 32l12 12M42 20l12 12-12 12M35 14l-6 36")),
    "load_balancer": ("edge", "Load balancer", _dot(10, 32, 3.2) + _p("M13 32h12M25 32l14-16M25 32h14M25 32l14 16") + _r(39, 9, 14, 14, 3) + _r(39, 25, 14, 14, 3) + _r(39, 41, 14, 14, 3)),
    "cdn": ("edge", "CDN / DNS", _c(32, 32, 21) + _e(32, 32, 9, 21) + _p("M11 32h42")),
    "firewall": ("edge", "Firewall / WAF", _r(8, 14, 48, 36, 3) + _p("M8 26h48M8 38h48M24 14v12M40 14v12M16 26v12M32 26v12M48 26v12M24 38v12M40 38v12")),
    # ---- compute
    "service": ("compute", "Microservice", _p("M32 8l20 11v24L32 56 12 43V19z") + _p("M12 19l20 11 20-11M32 30v26")),
    "server": ("compute", "Server", _r(10, 10, 44, 18, 3) + _r(10, 36, 44, 18, 3) + _p("M18 19h4M18 45h4")),
    "function": ("compute", "Serverless function", _p("M18 12h8l20 40M34 30L18 52")),
    "container": ("compute", "Container", _r(10, 16, 44, 32, 3) + _p("M22 16v32M32 16v32M42 16v32")),
    "scheduler": ("compute", "Scheduler / cron", _c(32, 32, 21) + _p("M32 19v13l9 6")),
    "worker": ("compute", "Worker / job", _c(32, 32, 8) + _p("M32 8v9M32 47v9M8 32h9M47 32h9M15 15l6 6M43 43l6 6M49 15l-6 6M21 43l-6 6")),
    "workflow": ("compute", "Workflow engine", _c(14, 32, 6) + _c(32, 16, 6) + _c(32, 48, 6) + _c(50, 32, 6) + _p("M20 29l6-8M20 35l6 8M38 21l6 8M38 43l6-8")),
    # ---- data
    "database": ("data", "Database", _db(16)),
    "nosql": ("data", "NoSQL / document DB", _r(12, 10, 28, 36, 3) + _r(24, 18, 28, 36, 3) + _p("M31 30h14M31 38h14")),
    "cache": ("data", "Cache", _c(32, 32, 21) + _p("M35 14L22 34h9l-3 16 14-22h-9z")),
    "object_storage": ("data", "Object storage", _e(32, 18, 20, 6) + _p("M12 18l6 36h28l6-36")),
    "file_storage": ("data", "File storage", _p("M8 16h16l6 6h26v30H8z")),
    "warehouse": ("data", "Data warehouse", _e(32, 14, 16, 5) + _p("M16 14v12c0 3 7 5 16 5s16-2 16-5V14M16 26v12c0 3 7 5 16 5s16-2 16-5V26M16 38v10c0 3 7 5 16 5s16-2 16-5V38")),
    "data_lake": ("data", "Data lake", _p("M8 22c6-5 10 5 16 0s10 5 16 0 10 5 16 0M8 34c6-5 10 5 16 0s10 5 16 0 10 5 16 0M8 46c6-5 10 5 16 0s10 5 16 0 10 5 16 0")),
    "search": ("data", "Search index", _c(28, 28, 15) + _p("M39 39l15 15")),
    # ---- messaging
    "queue": ("messaging", "Message queue", _r(6, 22, 12, 20) + _r(24, 22, 12, 20) + _p("M42 32h14M51 27l5 5-5 5")),
    "event_stream": ("messaging", "Event stream / bus", _p("M6 20h52M6 32h52M6 44h52") + _dot(16, 20) + _dot(40, 32) + _dot(26, 44) + _dot(50, 20)),
    "email": ("messaging", "Email", _r(8, 16, 48, 32, 4) + _p("M8 20l24 18 24-18")),
    "chat": ("messaging", "SMS / chat", _p("M10 14h44a2 2 0 012 2v26a2 2 0 01-2 2H30l-12 10v-10h-8a2 2 0 01-2-2V16a2 2 0 012-2z") + _p("M20 26h24M20 34h14")),
    "webhook": ("messaging", "Webhook / callback", _c(20, 42, 7) + _c(44, 42, 7) + _c(32, 16, 7) + _p("M27 21l-5 14M37 21l5 14M27 42h10")),
    # ---- alerts
    "notification": ("alerts", "Notification", _p("M32 10c-9 0-13 6-13 14v6l-4 8h34l-4-8v-6c0-8-4-14-13-14z") + _p("M26 46a6 6 0 0012 0") + '<circle cx="46" cy="16" r="6.5" fill="#E5484D" stroke="#fff" stroke-width="2.5"/>'),
    "alert": ("alerts", "Alert", _p("M32 10L8 52h48z") + _p("M32 26v12") + _dot(32, 45, 2.4)),
    # ---- location
    "map": ("location", "Maps", _p("M8 16l16-6 16 6 16-6v38l-16 6-16-6-16 6z") + _p("M24 10v38M40 16v38")),
    "location": ("location", "Location / geo", _p("M32 56C20 41 15 33 15 26a17 17 0 0134 0c0 7-5 15-17 30z") + _c(32, 26, 6)),
    "route": ("location", "Route / navigation", _c(14, 46, 5) + _p("M19 46h18c8 0 8-14 0-14H27c-8 0-8-14 0-14h14") + _p("M48 8c-5 0-8 4-8 8 0 6 8 14 8 14s8-8 8-14c0-4-3-8-8-8z")),
    "tracking": ("location", "Live tracking", _c(32, 32, 7) + _p("M32 8v8M32 48v8M8 32h8M48 32h8") + _c(32, 32, 20)),
    # ---- payments
    "payment_gateway": ("payments", "Payment gateway", _r(6, 14, 44, 30, 5) + '<path d="M6 24h44" stroke="#fff" stroke-width="5"/>' + _r(12, 32, 10, 7, 1.5) + '<circle cx="47" cy="44" r="11" fill="#1E9E6A" stroke="#fff" stroke-width="3"/>' + _p("M42 44l4 4 7-8")),
    "wallet": ("payments", "Wallet / UPI", _r(8, 16, 48, 36, 5) + _p("M8 26h48") + _r(38, 32, 18, 10, 3) + _dot(44, 37, 2)),
    "card": ("payments", "Card", _r(6, 14, 52, 36, 5) + '<path d="M6 25h52" stroke="#fff" stroke-width="5"/>' + _p("M14 40h12")),
    "invoice": ("payments", "Invoice / billing", _p("M14 8h36v48l-6-4-6 4-6-4-6 4-6-4-6 4z") + _p("M22 20h20M22 29h20M22 38h12")),
    "refund": ("payments", "Refund", _p("M52 32a20 20 0 10-6 14") + _p("M52 20v12H40") + _p("M32 24v16M28 28c0-4 8-4 8 0s-8 4-8 8 8 4 8 0")),
    "payment_tracking": ("payments", "Payment tracking", _c(24, 24, 14) + _p("M20 24h8M24 18v12") + _p("M10 54l14-12 10 8 20-20M46 30h8v8")),
    "fraud": ("payments", "Fraud check", _p("M32 8l20 8v14c0 12-8 20-20 26-12-6-20-14-20-26V16z") + _p("M32 24v10") + _dot(32, 41, 2.4)),
    # ---- business logic
    "order": ("business", "Order management", _r(14, 12, 36, 44, 4) + _r(24, 8, 16, 8, 2) + _p("M22 30l4 4 8-9M22 44h20")),
    "cart": ("business", "Cart / checkout", _p("M6 12h8l6 28h28l6-20H16") + _c(24, 50, 3.5) + _c(44, 50, 3.5)),
    "catalog": ("business", "Catalog / menu", _p("M12 18h4M12 32h4M12 46h4M24 18h28M24 32h28M24 46h28")),
    "offers": ("business", "Pricing / offers", _p("M8 32L32 8h24v24L32 56z") + _c(44, 20, 3) + _p("M26 38l12-12")),
    "inventory": ("business", "Inventory", _r(8, 34, 22, 20, 2) + _r(34, 34, 22, 20, 2) + _r(21, 12, 22, 20, 2)),
    "dispatch": ("business", "Dispatch / assignment", _c(12, 32, 6) + _p("M18 32h12M30 32l14-14M30 32h14M30 32l14 14") + _c(50, 16, 5) + _c(50, 32, 5) + _c(50, 48, 5)),
    "rating": ("business", "Ratings / reviews", _p("M32 8l7.5 15.5L56 26l-12 11.5L47 54l-15-8-15 8 3-16.5L8 26l16.5-2.5z")),
    "support": ("business", "Support / ticketing", _p("M12 38V30a20 20 0 0140 0v8") + _r(8, 34, 10, 16, 4) + _r(46, 34, 10, 16, 4) + _p("M51 50c0 6-6 8-14 8")),
    # ---- security
    "auth": ("security", "Auth / login", _r(14, 28, 36, 26, 5) + _p("M22 28v-6a10 10 0 0120 0v6") + _dot(32, 41, 3.2)),
    "identity": ("security", "Identity / SSO", _r(8, 14, 48, 36, 4) + _c(24, 30, 5) + _p("M16 44c0-8 16-8 16 0M38 26h12M38 34h12")),
    "key": ("security", "Key vault / secrets", _c(20, 32, 10) + _p("M30 32h26M46 32v8M54 32v6")),
    "shield": ("security", "Security / compliance", _p("M32 8l20 8v14c0 12-8 20-20 26-12-6-20-14-20-26V16z") + _p("M23 32l6 6 12-13")),
    "audit": ("security", "Audit log", _r(12, 8, 40, 48, 4) + _p("M20 22h24M20 32h24M20 42h12")),
    # ---- data and AI
    "pipeline": ("ai", "ETL / data pipeline", _r(6, 24, 14, 16, 3) + _r(25, 24, 14, 16, 3) + _r(44, 24, 14, 16, 3) + _p("M20 32h5M39 32h5")),
    "analytics": ("ai", "Analytics", '<path d="M12 52V30M26 52V16M40 52V36M54 52V22" stroke="#fff" stroke-width="6" stroke-linecap="round"/>'),
    "dashboard": ("ai", "Dashboard / BI", _r(8, 10, 48, 44, 4) + _p("M16 44V34M26 44V24M36 44V30M46 44V20")),
    "ml_model": ("ai", "ML model", _c(12, 32, 5) + _c(32, 16, 5) + _c(32, 48, 5) + _c(52, 32, 5) + _p("M17 30l11-12M17 34l11 12M37 18l11 11M37 46l11-11M32 21v22")),
    "llm": ("ai", "LLM / AI assistant", _p("M32 8c1 14 6 19 20 20-14 1-19 6-20 20-1-14-6-19-20-20 14-1 19-6 20-20z") + _p("M50 8v8M46 12h8")),
    "recommendation": ("ai", "Recommendation", _p("M32 52S8 38 8 22a12 12 0 0124-4 12 12 0 0124 4c0 16-24 30-24 30z")),
    # ---- operations
    "monitoring": ("ops", "Monitoring", _r(8, 12, 48, 36, 4) + _p("M14 32h8l4-10 8 18 4-8h8") + _p("M24 56h16")),
    "logs": ("ops", "Logs", _r(10, 8, 44, 48, 4) + _p("M18 20h28M18 30h28M18 40h20")),
    "cicd": ("ops", "CI/CD", _p("M16 24a18 18 0 0130-6M48 40a18 18 0 01-30 6") + _p("M46 8v10H36M18 56V46h10")),
    "config": ("ops", "Config / settings", _p("M10 20h44M10 44h44") + _c(24, 20, 6) + _c(42, 44, 6)),
    # ---- external
    "external": ("external", "External system", _p("M18 46C6 46 6 28 19 28c1-14 22-16 25-2 13-1 14 20 2 20z")),
    "third_party": ("external", "Third-party API", _p("M18 46C6 46 6 28 19 28c1-14 22-16 25-2 13-1 14 20 2 20z") + _p("M28 36h8M32 32v8")),
}

ALIASES = {
    "api gateway": "api_gateway", "gateway": "api_gateway", "apigateway": "api_gateway", "api_gw": "api_gateway",
    "payment": "payment_gateway", "payments": "payment_gateway", "payment service": "payment_gateway",
    "pg": "payment_gateway", "psp": "payment_gateway", "billing": "invoice", "invoicing": "invoice",
    "notify": "notification", "notifications": "notification", "push": "notification", "bell": "notification",
    "sms": "chat", "message": "chat", "messaging": "chat", "maps": "map", "geo": "location", "gps": "location",
    "navigation": "route", "bus": "event_stream", "stream": "event_stream", "kafka": "event_stream",
    "db": "database", "sql": "database", "rdbms": "database", "document db": "nosql", "mongo": "nosql",
    "redis": "cache", "s3": "object_storage", "bucket": "object_storage", "blob": "object_storage",
    "files": "file_storage", "dwh": "warehouse", "lake": "data_lake", "etl": "pipeline",
    "microservice": "service", "svc": "service", "app server": "server", "lambda": "function",
    "cron": "scheduler", "job": "worker", "jobs": "worker", "workflow engine": "workflow",
    "app": "mobile", "ios": "mobile", "android": "mobile", "browser": "web", "website": "web", "portal": "web",
    "admin": "web", "kiosk": "desktop", "customer": "user", "person": "user", "people": "users", "team": "users",
    "delivery partner": "rider", "courier": "rider", "driver": "rider", "restaurant": "store", "shop": "store",
    "merchant": "store", "login": "auth", "authentication": "auth", "sso": "identity", "idp": "identity",
    "secrets": "key", "vault": "key", "security": "shield", "waf": "firewall", "lb": "load_balancer",
    "ai": "llm", "model": "ml_model", "ml": "ml_model", "bi": "dashboard", "reports": "dashboard",
    "monitor": "desktop", "observability": "monitoring", "logging": "logs", "ci": "cicd", "pipeline cicd": "cicd",
    "settings": "config", "cloud": "external", "provider": "external", "third party": "third_party",
    "partner api": "third_party", "gear": "worker", "document": "logs",
    "menu": "catalog", "products": "catalog", "stock": "inventory", "review": "rating",
    "reviews": "rating", "ticket": "support", "helpdesk": "support", "coupon": "offers", "promo": "offers",
    "pricing": "offers", "checkout": "cart", "orders": "order", "assignment": "dispatch",
}

# (keywords any-of, role): checked in order against the lower-cased label. More specific first.
INFER = [
    (("api gateway", "gateway"), "api_gateway"),
    ((" db", "database", "datastore", "data store"), "database"),
    (("payment tracking", "payment status", "settlement", "reconcil"), "payment_tracking"),
    (("refund",), "refund"), (("fraud", "risk check"), "fraud"),
    (("invoice", "billing"), "invoice"), (("wallet", "upi"), "wallet"),
    (("payment", "checkout payment", "pay "), "payment_gateway"),
    (("notification", "notify", "push", "alert service"), "notification"),
    (("email", "mail"), "email"), (("sms", "chat", "whatsapp", "messaging"), "chat"),
    (("delivery tracking", "live tracking", "tracking", "eta"), "tracking"),
    (("route", "routing", "navigation"), "route"), (("geo", "location", "gps"), "location"),
    (("map",), "map"),
    (("dispatch", "assignment", "allocation", "matching"), "dispatch"),
    (("order",), "order"), (("cart", "checkout"), "cart"),
    (("catalog", "menu", "product"), "catalog"), (("offer", "pricing", "promo", "coupon", "discount"), "offers"),
    (("inventory", "stock"), "inventory"), (("rating", "review"), "rating"), (("support", "ticket", "helpdesk"), "support"),
    (("search", "elastic", "index"), "search"), (("recommend",), "recommendation"),
    (("event bus", "event stream", "event hub", "streaming", "bus"), "event_stream"),
    (("queue", "broker", "pub/sub", "pubsub", "topic"), "queue"), (("webhook", "callback"), "webhook"),
    (("cache", "redis"), "cache"), (("nosql", "document db", "mongo"), "nosql"),
    (("data warehouse", "warehouse"), "warehouse"), (("data lake", "lakehouse"), "data_lake"),
    (("object storage", "bucket", "blob"), "object_storage"), (("file storage", "file share"), "file_storage"),
    (("database", " db", "db ", "sql", "datastore", "data store", "repository"), "database"),
    (("etl", "pipeline", "ingest"), "pipeline"), (("dashboard", "report", "bi "), "dashboard"),
    (("analytics",), "analytics"), (("llm", "genai", "assistant", "copilot"), "llm"), (("model", "ml ", "inference"), "ml_model"),
    (("auth", "login", "sign in", "sign-in"), "auth"), (("identity", "sso", "idp"), "identity"),
    (("secret", "vault", "kms", "key "), "key"), (("audit",), "audit"), (("security", "compliance"), "shield"),
    (("firewall", "waf"), "firewall"), (("load balancer", "balancer"), "load_balancer"), (("cdn", "dns"), "cdn"),
    (("monitoring", "observability", "metrics"), "monitoring"), (("log",), "logs"), (("ci/cd", "cicd", "deploy"), "cicd"),
    (("config",), "config"), (("scheduler", "cron", "timer"), "scheduler"), (("workflow", "orchestr"), "workflow"),
    (("worker", "batch", "job"), "worker"), (("function", "lambda", "serverless"), "function"),
    (("container", "docker", "kubernetes", "pod"), "container"),
    (("rider", "courier", "delivery partner", "driver"), "rider"),
    (("restaurant", "merchant", "store", "shop", "seller", "vendor app"), "store"),
    (("iot", "sensor", "device"), "iot"),
    (("web", "portal", "admin", "dashboard ui", "browser"), "web"),
    (("customer app", "mobile", "app"), "mobile"), (("users", "team"), "users"), (("user", "customer", "person"), "user"),
    (("third party", "third-party", "partner", "provider", "external", "vendor"), "third_party"),
    (("api",), "api"), (("service", "engine", "manager", "processor"), "service"), (("server",), "server"),
]


def resolve(name):
    """Role id for an explicit name or alias, else None."""
    if not name:
        return None
    k = str(name).lower().strip().replace("-", "_")
    if k in ICONS:
        return k
    k2 = k.replace("_", " ")
    return ALIASES.get(k2) or ALIASES.get(k)


def infer(label):
    """Best-guess role from a component label, else None."""
    t = " " + str(label or "").lower().strip() + " "
    for kws, role in INFER:
        for kw in kws:
            if kw in t:
                return role
    return None


def icon_svg(role, x, y, s=56, radius=None, color=None):
    """Tile + glyph in an s x s box at (x, y)."""
    cat, _label, body = ICONS[role]
    fill = color or CATEGORY[cat]
    k = s / 64.0
    rx = radius if radius is not None else 13
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({k:.4f})"><rect width="64" height="64" rx="{rx}" fill="{fill}"/>{body}</g>')


def sheet(path):
    cols = 5
    cell_w, cell_h = 190, 120
    names = list(ICONS)
    rows = (len(names) + cols - 1) // cols
    w, h = cols * cell_w + 40, rows * cell_h + 90
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><rect width="{w}" height="{h}" fill="#fff"/>',
           '<text x="24" y="38" font-family="Inter,Segoe UI,Arial" font-size="20" font-weight="700" fill="#1a1a1a">Role icons (name = id used in specs)</text>']
    for i, n in enumerate(names):
        cx, cy = 24 + (i % cols) * cell_w, 64 + (i // cols) * cell_h
        cat, label, _ = ICONS[n]
        out.append(icon_svg(n, cx + 4, cy, 64))
        out.append(f'<text x="{cx + 4}" y="{cy + 86}" font-family="Inter,Segoe UI,Arial" font-size="13" font-weight="600" fill="#1a1a1a">{n}</text>')
        out.append(f'<text x="{cx + 4}" y="{cy + 102}" font-family="Inter,Segoe UI,Arial" font-size="11" fill="#5a6b85">{label}</text>')
    out.append("</svg>")
    open(path, "w").write("".join(out))
    png = re.sub(r"\.svg$", ".png", path)
    try:
        subprocess.run(["rsvg-convert", "-z", "1.5", path, "-o", png], check=True)
        print(f"wrote {path} and {png}")
    except Exception:
        print(f"wrote {path}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--list"]:
        for n, (cat, label, _) in ICONS.items():
            print(f"{n:18} {cat:10} {label}")
    elif a[:1] == ["--sheet"] and len(a) > 1:
        sheet(a[1])
    else:
        print(__doc__)
