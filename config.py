"""
Configuration, resume profile, country exclusion rules, and email filtering constants.
"""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
CONNECTIONS_CSV = BASE_DIR / "Connections.csv"
PROXIES_FILE = BASE_DIR / "proxies.txt"
ENV_FILE = BASE_DIR / ".env"

QUALIFIED_LEADS_JSON = BASE_DIR / "leads_qualified.json"
QUALIFIED_LEADS_CSV = BASE_DIR / "leads_qualified.csv"
EXCLUDED_LOG_JSON = BASE_DIR / "excluded_log.json"
EMAIL_DRAFTS_JSON = BASE_DIR / "email_drafts.json"
EMAIL_DRAFTS_HTML = BASE_DIR / "email_drafts_preview.html"
SENT_LOG_JSON = BASE_DIR / "sent_log.json"

# Saumya's verified profile from Saumya_Patel_Resume (2).pdf
CANDIDATE_PROFILE = {
    "name": "Saumya Patel",
    "email": "saumyavishwam@gmail.com",
    "phone": "+91 8866553976",
    "portfolio": "https://webrox.xyz",
    "github": "https://github.com/sp25126",
    "linkedin": "https://www.linkedin.com/in/saumya-rajeshbhai-patel-857290372",
    "stage_url": "https://stage.entrext.com",
    "demos": {
        "neuromail": "https://youtu.be/6axLFUMPTMs",
        "fab": "https://youtu.be/aZr25Oo_l4o",
        "shiksha": "https://youtu.be/IS2LBRzACwQ",
        "sapril": "https://drive.google.com/file/d/1g7BZkOELs3hDNoT-NXgPKgRs2B23dZCW/view",
    },
    "positioning": "AI Product Developer / Vibe Coder / Frontend-Leaning Product Engineer",
    "availability": "part-time (preferred), contract, freelance, or full-time",
    "stack": [
        "React", "Next.js", "TypeScript", "Node.js", "Three.js / WebGL",
        "Shopify Themes", "n8n", "RAG / Qdrant", "AI-assisted rapid prototyping",
    ],
}

# Strictly excluded countries: India, Pakistan, Bangladesh, Sri Lanka
EXCLUDED_COUNTRY_KEYWORDS = {
    "india", "bharat", "pakistan", "bangladesh", "sri lanka", "srilanka",
    "gujarat", "maharashtra", "karnataka", "tamil nadu", "telangana",
    "kerala", "rajasthan", "uttar pradesh", "haryana", "punjab", "west bengal",
    "madhya pradesh", "andhra pradesh", "odisha", "bihar", "assam", "jharkhand",
    "mumbai", "delhi", "new delhi", "bengaluru", "bangalore", "hyderabad",
    "chennai", "kolkata", "pune", "ahmedabad", "gandhinagar", "surat",
    "vadodara", "jaipur", "noida", "gurgaon", "gurugram", "chandigarh",
    "kochi", "indore", "lucknow", "nagpur", "coimbatore", "mohali",
    "thiruvananthapuram", "bhubaneswar", "rajkot", "udaipur",
    "karachi", "lahore", "islamabad", "rawalpindi", "faisalabad", "multan",
    "peshawar", "quetta", "sialkot",
    "dhaka", "chittagong", "chattogram", "sylhet", "rajshahi", "khulna",
    "colombo", "kandy", "galle", "negombo", "jaffna",
}

EXCLUDED_TLDS = (
    ".in", ".co.in", ".org.in", ".net.in", ".ac.in", ".edu.in", ".gov.in",
    ".pk", ".com.pk", ".org.pk", ".net.pk", ".edu.pk",
    ".bd", ".com.bd", ".org.bd", ".net.bd", ".edu.bd",
    ".lk", ".com.lk", ".org.lk", ".net.lk", ".edu.lk",
)

EXCLUDED_PHONE_PREFIXES = ("+91", "+92", "+880", "+94", "0091", "0092", "00880", "0094")

# Career/hiring email prefixes are now ALLOWED per user request
CAREER_EMAIL_PREFIXES = {
    "careers", "career", "jobs", "job", "hr", "humanresources",
    "recruiting", "recruitment", "talent", "people", "hiring",
}

# Generic / role-based email prefixes that MUST NEVER be used
GENERIC_EMAIL_PREFIXES = {
    "info", "hello", "contact", "support", "sales", "admin", "administrator",
    "team", "office", "hi", "hey", "noreply", "no-reply", "donotreply", "do-not-reply",
    "press", "media", "marketing", "enquiries", "enquiry", "inquiries", "inquiry",
    "help", "billing", "accounts", "accounting", "finance", "feedback", "mail",
    "webmaster", "privacy", "legal", "security", "service", "services",
    "staff", "general", "ask", "welcome", "connect", "reach", "work", "partner", "partners",
    "collab", "collaboration", "business", "bd", "pr", "news", "newsletter",
    "notifications", "alerts", "bot", "system", "postmaster", "hostmaster",
    "abuse", "compliance", "ops", "operations", "dev", "engineering", "design",
    "studio", "agency", "founders", "founder", "ceo", "cto", "getintouch",
    "sayhello", "talk", "chat", "booking", "bookings", "orders", "order",
    "website", "web", "desk", "frontdesk", "reception", "social", "community",
    "growth", "outreach", "client", "clients", "editorial", "events",
    "creators", "creator", "influencer", "influencers",
}

# Domains that are never valid company contact targets
IGNORED_EMAIL_DOMAINS = {
    "example.com", "example.org", "sentry.io", "wixpress.com", "wix.com",
    "squarespace.com", "shopify.com", "wordpress.com", "webflow.com",
    "godaddy.com", "cloudflare.com", "amazonaws.com", "googleusercontent.com",
    "gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "icloud.com",
    "protonmail.com", "aol.com", "live.com", "me.com",
}

# Target categorization keywords
AGENCY_KEYWORDS = (
    "agency", "studio", "labs", "digital", "solutions", "consultancy",
    "consulting", "ventures", "creative", "interactive", "media", "design",
    "development", "software", "web", "shopify", "ecommerce", "e-commerce",
    "ai", "automation", "marketing", "product", "tech", "technologies",
    "systems", "works", "craft", "forge", "build", "builders", "collective",
)

HR_KEYWORDS = (
    "hr", "human resources", "talent", "recruiter", "recruiting",
    "recruitment", "people ops", "people operations", "head of people",
    "hiring", "staffing", "sourcer", "sourcing", "acquisition",
)

REFERRER_KEYWORDS = (
    "engineer", "developer", "architect", "tech lead", "team lead", "lead",
    "cto", "chief technology", "vp engineering", "head of engineering",
    "product manager", "product owner", "ai", "ml", "machine learning",
    "frontend", "front-end", "fullstack", "full-stack", "full stack",
    "software", "founder", "co-founder", "cofounder", "ceo", "partner",
    "director", "managing director", "principal", "staff",
)

# Pacing & safety defaults
HTTP_TIMEOUT_SECONDS = 15
MIN_DELAY_SECONDS = 2.0
MAX_DELAY_SECONDS = 4.5
DAILY_EMAIL_LIMIT = 25
SEND_MIN_DELAY_SECONDS = 60
SEND_MAX_DELAY_SECONDS = 90
