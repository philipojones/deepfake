# app.py
import os
import re
import asyncio
import random
from urllib.parse import urlparse, parse_qs
from typing import List, Dict, Any
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from dotenv import load_dotenv

# pydantic_ai imports
from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIModel

load_dotenv()
OPENAI_KEY = os.getenv("OPENAI_API_KEY", None)

app = FastAPI(title="Shield — Link & Claim Checker with MCPS (Hackathon MVP)")

# Serve static + templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# -------------------------
# Mock database of known suspicious websites
# -------------------------
SUSPICIOUS_WEBSITES = [
    "fakebank-login.com",
    "secure-login-verify.net",
    "192.168.1.100",
    "phishy-site.org",
    "malicious-login-attempt.com",
    "longgibberishdomainthatlookssuspicious1234567890abcdef.com"
]

# -------------------------
# Pydantic models for AI
# -------------------------
class LinkRiskVerdict(BaseModel):
    is_risky: bool
    risk_score: float  # 0..1, probability of being risky based on MCPS
    reasons: List[str]  # Explanations for the risk assessment
    matched_suspicious_domains: List[str]  # Domains that matched or are similar
    confidence: float  # Confidence in the AI's verdict (if applicable)

# -------------------------
# Build Agents
# -------------------------
link_agent = Agent(
    model=OpenAIModel("gpt-4o"),
    result_type=LinkRiskVerdict,
    system_prompt=(
        "You are a security analyst using Monte Carlo Phishing Simulation (MCPS). "
        "Given a JSON with keys url, domain, path, signals, and suspicious_domains, "
        "assess if the URL is risky by comparing it to known suspicious websites and analyzing signals. "
        "Return JSON matching LinkRiskVerdict with is_risky, risk_score (0-1), reasons, "
        "matched_suspicious_domains, and confidence."
    )
)

# -------------------------
# Helpers: Basic URL checks and MCPS
# -------------------------
def basic_url_checks(url: str) -> Dict[str, Any]:
    """Simple syntactic & keyword heuristics to surface fast signals."""
    parsed = urlparse(url)
    domain = parsed.netloc.lower()
    path = parsed.path.lower()
    q = parse_qs(parsed.query)

    signals = []

    # Sensitive keywords
    keywords = ["login", "signin", "verify", "password", "bank", "account", "secure", "update", "confirm"]
    if any(k in domain for k in keywords) or any(k in path for k in keywords):
        signals.append("sensitive-keyword-in-domain-or-path")

    # Sensitive query params
    private_keys = ["password", "pass", "user", "username", "ssn", "credit", "card", "token"]
    for k in q.keys():
        if k.lower() in private_keys:
            signals.append(f"query-requests-{k}")

    # IP address in host
    if re.match(r"^(?:\d{1,3}\.){3}\d{1,3}$", domain):
        signals.append("raw-ip-in-domain")

    # Suspicious length / gibberish domain
    if len(domain) > 60:
        signals.append("very-long-domain")

    return {"domain": domain, "path": path, "signals": signals}

def monte_carlo_phishing_simulation(url: str, domain: str, signals: List[str], iterations: int = 100) -> Dict[str, Any]:
    """Run Monte Carlo simulation to estimate phishing risk."""
    suspicious_count = 0
    reasons = set()
    matched_domains = set()

    for _ in range(iterations):
        # Simulate heuristic checks with randomness
        score = 0.0

        # Check for exact or partial domain matches
        for suspicious_domain in SUSPICIOUS_WEBSITES:
            if suspicious_domain in domain or domain in suspicious_domain:
                score += 0.4
                matched_domains.add(suspicious_domain)
                reasons.add(f"Domain closely matches known suspicious site: {suspicious_domain}")

        # Add weight for each signal
        for signal in signals:
            if "sensitive-keyword" in signal:
                score += random.uniform(0.1, 0.2)
                reasons.add("Contains sensitive keywords in domain or path")
            if "query-requests" in signal:
                score += random.uniform(0.1, 0.2)
                reasons.add("Requests sensitive information in query parameters")
            if "raw-ip-in-domain" in signal:
                score += random.uniform(0.2, 0.3)
                reasons.add("Uses raw IP address in domain")
            if "very-long-domain" in signal:
                score += random.uniform(0.1, 0.2)
                reasons.add("Domain is suspiciously long")

        # Random noise to simulate uncertainty
        score += random.uniform(-0.05, 0.05)

        # Cap score between 0 and 1
        score = min(max(score, 0.0), 1.0)

        # Threshold for considering this iteration suspicious
        if score > 0.5:
            suspicious_count += 1

    risk_score = suspicious_count / iterations
    is_risky = risk_score > 0.5

    return {
        "is_risky": is_risky,
        "risk_score": risk_score,
        "reasons": list(reasons),
        "matched_suspicious_domains": list(matched_domains)
    }

# -------------------------
# Routes
# -------------------------
@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/api/check_link")
async def check_link(payload: Dict[str, Any]):
    url = payload.get("url")
    if not url:
        return JSONResponse({"error": "missing url"}, status_code=400)

    # Basic quick checks
    basic = basic_url_checks(url)

    # Run Monte Carlo Phishing Simulation
    mcps_result = monte_carlo_phishing_simulation(
        url=url,
        domain=basic["domain"],
        signals=basic["signals"]
    )

    # Build input for AI agent
    agent_input = {
        "url": url,
        "domain": basic["domain"],
        "path": basic["path"],
        "signals": basic["signals"],
        "suspicious_domains": SUSPICIOUS_WEBSITES
    }

    # Call pydantic_ai link_agent (asynchronous run)
    try:
        ai_res = await link_agent.run(agent_input)
        # Combine MCPS and AI results
        return {
            "url": url,
            "basic": basic,
            "mcps_verdict": mcps_result,
            "ai_verdict": ai_res.data.model_dump()
        }
    except Exception as e:
        # If AI fails, return basic and MCPS results
        return {
            "url": url,
            "basic": basic,
            "mcps_verdict": mcps_result,
            "ai_error": str(e)
        }

# -------------------------
# Run instructions:
# uvicorn app:app --reload --port 8000
# -------------------------