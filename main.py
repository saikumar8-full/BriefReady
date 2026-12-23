from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from pathlib import Path
from typing import Optional
import re

ROOT = Path(__file__).parent
app = FastAPI(title="BriefReady", version="0.2.0", description="Turn vague client requests into actionable project briefs.")
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")

class AnalyzeRequest(BaseModel):
    request: str = Field(min_length=20, max_length=10000)
    project_name: Optional[str] = Field(default=None, max_length=120)

def unique(items):
    seen, out = set(), []
    for x in items:
        key = x.lower()
        if key not in seen:
            seen.add(key); out.append(x)
    return out

def analyze_text(text: str, project_name: Optional[str] = None):
    raw = " ".join(text.split())
    lower = raw.lower()
    confirmed, unclear, missing = [], [], []
    evidence = []

    def add_confirmed(label, pattern, category):
        m = re.search(pattern, raw, re.I)
        if m:
            item = {"item": label, "category": category, "evidence": m.group(0), "status": "confirmed"}
            confirmed.append(item); evidence.append(item)

    # Detect explicit requirements using source snippets.
    page_terms = re.findall(r'\b(?:\d+\s+)?(?:pages?|screens?)\b', raw, re.I)
    if page_terms:
        for term in unique(page_terms):
            m = re.search(re.escape(term), raw, re.I)
            confirmed.append({"item": f"Page/screen requirement: {term}", "category":"scope", "evidence":m.group(0) if m else term, "status":"confirmed"})
    feature_patterns = [
        ("User authentication", r'\b(login|log in|sign[- ]?up|authentication|user accounts?)\b'),
        ("Payment functionality", r'\b(payment|payments|checkout|billing|online payment)\b'),
        ("Contact form", r'\b(contact form|contact us|enquiry form)\b'),
        ("Admin dashboard", r'\b(admin dashboard|administrator dashboard|admin panel)\b'),
        ("Search functionality", r'\b(search|filtering|filters)\b'),
        ("Booking functionality", r'\b(booking|reservation|appointments?)\b'),
        ("Mobile responsiveness", r'\b(mobile[- ]friendly|responsive|mobile view)\b'),
        ("Email notifications", r'\b(email notifications?|email alerts?)\b'),
        ("Blog/content management", r'\b(blog|articles?|content management|cms)\b'),
        ("Product catalogue", r'\b(product catalogue|product catalog|product listing|inventory)\b'),
    ]
    for label, pat in feature_patterns:
        add_confirmed(label, pat, "feature")

    deadline_match = re.search(r'\b(?:by|before|on)\s+(?:the\s+)?(?:\w+\s+\d{1,2}|\d{1,2}(?:st|nd|rd|th)?\s+\w+|\w+day)\b', raw, re.I)
    if deadline_match:
        confirmed.append({"item":"Requested deadline", "category":"timeline", "evidence":deadline_match.group(0), "status":"confirmed"})
    budget_match = re.search(r'(?:₹|rs\.?|inr|\$)\s?\d[\d,]*(?:\.\d+)?|\b(?:budget|cost|price)\s+(?:is|of|around|under)\s+[\w₹$,.]+', raw, re.I)
    if budget_match:
        confirmed.append({"item":"Budget / cost reference", "category":"budget", "evidence":budget_match.group(0), "status":"confirmed"})

    # Detect ambiguous phrases, preserving their original evidence.
    ambiguous_patterns = [
        ("Unclear scope", r'\b(something simple|basic website|modern website|make it attractive|everything needed|full features|as soon as possible)\b'),
        ("Unclear quantity", r'\b(multiple|few|several|many|some)\b'),
        ("Unclear timing", r'\b(soon|quickly|urgent|asap)\b'),
        ("Unclear design direction", r'\b(attractive|beautiful|professional|modern|clean design)\b'),
    ]
    for label, pat in ambiguous_patterns:
        for m in re.finditer(pat, raw, re.I):
            unclear.append({"item":label, "category":"ambiguity", "evidence":m.group(0), "status":"unclear"})

    # Missing fields are inferred only when not explicitly found.
    if not re.search(r'\b(?:website|web app|mobile app|application|landing page|e-commerce|ecommerce|dashboard|portal|software|platform)\b', lower):
        missing.append({"item":"Project type", "category":"scope", "question":"What exactly are we building: a website, mobile app, dashboard, online store or something else?"})
    if not re.search(r'\b(?:pages?|screens?|sections?)\b', lower):
        missing.append({"item":"Pages / screens", "category":"scope", "question":"How many pages or screens are required, and what should each one contain?"})
    if not re.search(r'\b(?:deadline|by\s+\w+|before\s+\w+|within\s+\d+\s+(?:days?|weeks?))\b', lower):
        missing.append({"item":"Deadline", "category":"timeline", "question":"What is the target launch date or delivery deadline?"})
    if not budget_match:
        missing.append({"item":"Budget", "category":"budget", "question":"What budget range has been approved for this project?"})
    if not re.search(r'\b(?:logo|brand|colour|color|font|reference|design|figma|style)\b', lower):
        missing.append({"item":"Design direction", "category":"design", "question":"Do you have brand assets, design references, preferred colours or examples to follow?"})
    if not re.search(r'\b(?:content|copy|text|images?|photos?|videos?)\b', lower):
        missing.append({"item":"Content and assets", "category":"content", "question":"Who will provide the text, images, logo and other content?"})
    if not re.search(r'\b(?:approve|approval|sign[- ]?off|feedback|revision)\b', lower):
        missing.append({"item":"Review and approval", "category":"process", "question":"Who will review the work, and how many revision rounds are expected?"})
    if not re.search(r'\b(?:hosting|domain|deployment|deploy|publish|launch)\b', lower):
        missing.append({"item":"Hosting and launch", "category":"delivery", "question":"Who will arrange the domain, hosting and final deployment?"})

    confirmed = confirmed[:12]
    unclear = unique_dicts(unclear)[:8]
    missing = missing[:8]
    score = max(0, min(100, round(100 * (len(confirmed) + 0.25) / (len(confirmed) + len(unclear) * 1.5 + len(missing) + 1))))
    project_type = "Website / web application" if re.search(r'\b(website|web app|landing page|e-commerce|ecommerce|portal)\b', lower) else ("Mobile application" if "mobile app" in lower else "Project (type to confirm)")
    questions = [x["question"] for x in missing]
    questions += [f"When you say “{x['evidence']}”, what specific outcome or functionality do you expect?" for x in unclear[:3]]
    deliverables = [
        "Approved project scope and requirements",
        "Confirmed page / screen list and user flows",
        "Agreed visual direction and supplied content/assets",
        "Functional implementation of approved features",
        "Testing against agreed acceptance criteria",
        "Deployment / handover instructions"
    ]
    if any("payment" in x["item"].lower() for x in confirmed):
        deliverables.append("Payment flow tested in the agreed payment environment")
    if any("authentication" in x["item"].lower() for x in confirmed):
        deliverables.append("Login, logout and account-access flows tested")
    brief = {
        "project_name": project_name.strip() if project_name and project_name.strip() else "Client project",
        "project_type": project_type,
        "objective": "Deliver the requested solution while resolving the open questions listed below before implementation.",
        "source_request": raw,
        "confirmed_requirements": [x["item"] for x in confirmed],
        "unclear_requirements": [x["item"] for x in unclear],
        "open_questions": questions,
        "deliverables": unique(deliverables),
        "assumptions": ["Items not explicitly stated in the client request are not treated as approved scope.", "Timeline, budget and acceptance criteria must be confirmed before work begins."],
        "definition_of_done": ["All approved requirements are implemented.", "The client reviews and approves the agreed deliverables.", "The final solution is tested and handed over."]
    }
    return {
        "project_name": brief["project_name"], "project_type": project_type,
        "readiness_score": score, "readiness_label": "Needs clarification" if missing or unclear else "Ready for scoping",
        "confirmed": confirmed, "unclear": unclear, "missing": missing,
        "questions": questions, "deliverables": unique(deliverables), "brief": brief,
        "summary": f"Found {len(confirmed)} explicit requirement(s), {len(unclear)} ambiguous phrase(s), and {len(missing)} information gap(s)."
    }

def unique_dicts(items):
    seen=set(); out=[]
    for item in items:
        k=(item["item"].lower(), item.get("evidence","").lower())
        if k not in seen: seen.add(k); out.append(item)
    return out

@app.get("/", response_class=HTMLResponse)
def home():
    return (ROOT / "static" / "index.html").read_text(encoding="utf-8")

@app.get("/api/health")
def health():
    return {"status":"ok", "service":"BriefReady", "version":"0.2.0"}

@app.post("/api/analyze")
def analyze(payload: AnalyzeRequest):
    try:
        return analyze_text(payload.request, payload.project_name)
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Analysis failed. Please try again with a shorter request.") from exc
