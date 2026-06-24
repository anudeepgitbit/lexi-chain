"""Risk detection engine for legal documents.

Combines rule-based analysis with Legal-BERT semantic risk scoring
for more accurate risk assessment on legal text.
"""

from typing import List

from app.core.config import settings


# ──────────────── Risk Rules ────────────────

RISK_RULES = [
    {
        "id": "missing_confidentiality",
        "description": "Missing confidentiality / NDA clause",
        "severity": "high",
        "check": lambda clauses: not any(c["type"] == "Confidentiality" for c in clauses),
        "suggestion": "Consider adding a confidentiality clause to protect sensitive information.",
    },
    {
        "id": "auto_renewal_no_notice",
        "description": "Auto-renewal without clear notice period",
        "severity": "medium",
        "check": lambda clauses: (
            any(c["type"] == "Auto-Renewal" for c in clauses)
            and not any("notice" in c.get("text", "").lower() for c in clauses if c["type"] == "Auto-Renewal")
        ),
        "suggestion": "Ensure auto-renewal clauses include a clear notice period for opting out.",
    },
    {
        "id": "long_termination_notice",
        "description": "Termination notice period exceeds 60 days",
        "severity": "medium",
        "check": lambda clauses: _check_long_termination(clauses),
        "suggestion": "A termination notice period over 60 days may be unfavorable. Negotiate shorter terms.",
    },
    {
        "id": "one_sided_indemnity",
        "description": "Potentially one-sided indemnity clause",
        "severity": "high",
        "check": lambda clauses: _check_one_sided_indemnity(clauses),
        "suggestion": "Review indemnity clauses for mutual protection. One-sided indemnity exposes you to risk.",
    },
    {
        "id": "missing_governing_law",
        "description": "No governing law / jurisdiction specified",
        "severity": "low",
        "check": lambda clauses: not any(c["type"] == "Governing Law" for c in clauses),
        "suggestion": "Add a governing law clause to avoid jurisdictional disputes.",
    },
    {
        "id": "missing_liability_limit",
        "description": "No limitation of liability clause",
        "severity": "high",
        "check": lambda clauses: not any(c["type"] == "Limitation of Liability" for c in clauses),
        "suggestion": "Add a limitation of liability clause to cap potential damages.",
    },
    {
        "id": "missing_ip_clause",
        "description": "No intellectual property clause",
        "severity": "medium",
        "check": lambda clauses: not any(c["type"] == "Intellectual Property" for c in clauses),
        "suggestion": "Consider adding IP ownership terms, especially for service/development contracts.",
    },
    {
        "id": "missing_termination",
        "description": "No termination clause found",
        "severity": "high",
        "check": lambda clauses: not any(c["type"] == "Termination" for c in clauses),
        "suggestion": "A termination clause is essential. Define conditions under which either party can exit.",
    },
    # ── New expanded rules ──
    {
        "id": "missing_dispute_resolution",
        "description": "No dispute resolution mechanism specified",
        "severity": "medium",
        "check": lambda clauses: not any(c["type"] == "Dispute Resolution" for c in clauses),
        "suggestion": "Add arbitration, mediation, or other dispute resolution mechanism to avoid costly litigation.",
    },
    {
        "id": "missing_data_protection",
        "description": "No data protection / privacy clause",
        "severity": "medium",
        "check": lambda clauses: not any(c["type"] == "Data Protection" for c in clauses),
        "suggestion": "If personal data is involved, add GDPR/CCPA compliant data protection terms.",
    },
    {
        "id": "missing_payment_terms",
        "description": "No payment terms defined",
        "severity": "medium",
        "check": lambda clauses: not any(c["type"] == "Payment" for c in clauses),
        "suggestion": "Define clear payment amounts, schedules, and late payment penalties.",
    },
    {
        "id": "missing_warranty",
        "description": "No warranty or disclaimer clause",
        "severity": "low",
        "check": lambda clauses: not any(c["type"] == "Warranty" for c in clauses),
        "suggestion": "Consider adding warranty terms or a warranty disclaimer to manage expectations.",
    },
    {
        "id": "unlimited_liability_exposure",
        "description": "Liability cap may be absent or unlimited",
        "severity": "high",
        "check": lambda clauses: _check_unlimited_liability(clauses),
        "suggestion": "Ensure a monetary cap on aggregate liability. Uncapped liability creates extreme risk.",
    },
    {
        "id": "non_compete_overly_broad",
        "description": "Non-compete may be overly broad (no geographic/time limit)",
        "severity": "medium",
        "check": lambda clauses: _check_broad_non_compete(clauses),
        "suggestion": "Non-compete should specify reasonable geographic and temporal limits to be enforceable.",
    },
    {
        "id": "risky_clause_language",
        "description": "Clause contains potentially risky language",
        "severity": "medium",
        "check": lambda clauses: _check_risky_keywords(clauses),
        "suggestion": "Review clauses containing terms like 'sole discretion', 'irrevocable', or 'waives all rights'.",
    },
]


def _check_long_termination(clauses: List[dict]) -> bool:
    """Check if any termination clause mentions a notice period > 60 days."""
    import re
    for clause in clauses:
        if clause["type"] == "Termination":
            text = clause.get("text", "").lower()
            # Look for day counts in termination context
            day_matches = re.findall(r"(\d+)\s*(?:calendar\s+)?days?\s*(?:prior|notice|written)", text)
            for days_str in day_matches:
                if int(days_str) > 60:
                    return True
    return False


def _check_one_sided_indemnity(clauses: List[dict]) -> bool:
    """Check for one-sided indemnity (only one party indemnifies)."""
    import re
    for clause in clauses:
        if clause["type"] == "Indemnity":
            text = clause.get("text", "").lower()
            # Heuristic: if "mutual" is absent and only one party is mentioned
            if "mutual" not in text and "each party" not in text:
                return True
    return False


def _check_unlimited_liability(clauses: List[dict]) -> bool:
    """Check if limitation of liability exists but lacks a monetary cap."""
    import re
    lol_clauses = [c for c in clauses if c["type"] == "Limitation of Liability"]
    if not lol_clauses:
        return False  # Already handled by missing_liability_limit rule
    for clause in lol_clauses:
        text = clause.get("text", "").lower()
        # If there's a LoL clause but no dollar/currency amount or "aggregate" cap
        has_cap = bool(re.search(r"(\$|usd|eur|gbp|inr)\s*[\d,]+", text))
        has_aggregate = "aggregate" in text or "total" in text or "maximum" in text or "cap" in text
        if not has_cap and not has_aggregate:
            return True
    return False


def _check_broad_non_compete(clauses: List[dict]) -> bool:
    """Check if non-compete clauses lack geographic or time limitations."""
    import re
    nc_clauses = [c for c in clauses if c["type"] == "Non-Compete"]
    if not nc_clauses:
        return False
    for clause in nc_clauses:
        text = clause.get("text", "").lower()
        has_time = bool(re.search(r"(\d+)\s*(year|month|day)", text))
        has_geo = any(w in text for w in ["radius", "mile", "kilometer", "geographic", "territory", "region", "state of", "country"])
        if not has_time and not has_geo:
            return True
    return False


# Risky keyword patterns that indicate potentially unfavorable terms
_RISKY_KEYWORDS = [
    "sole discretion",
    "sole and absolute discretion",
    "irrevocable",
    "waives all rights",
    "waive any claim",
    "without limitation",
    "perpetual",
    "unconditional",
    "unilateral",
    "at-will",
]


def _check_risky_keywords(clauses: List[dict]) -> bool:
    """Check if any clause contains potentially risky language."""
    for clause in clauses:
        text = clause.get("text", "").lower()
        if any(kw in text for kw in _RISKY_KEYWORDS):
            return True
    return False


def calculate_risk(clauses: List[dict]) -> dict:
    """
    Run all risk rules against extracted clauses.
    
    Returns:
        {
            score: float (0-100),
            level: "Low" | "Medium" | "High",
            flags: [{rule_id, description, severity, suggestion, page_numbers, affected_clauses}]
        }
    """
    flags = []

    for rule in RISK_RULES:
        try:
            if rule["check"](clauses):
                # Extract page numbers and affected clauses for this rule
                page_numbers = _extract_pages_for_rule(rule["id"], clauses)
                affected_clauses = _extract_affected_clauses_for_rule(rule["id"], clauses)
                
                flags.append({
                    "rule_id": rule["id"],
                    "description": rule["description"],
                    "severity": rule["severity"],
                    "suggestion": rule["suggestion"],
                    "page_numbers": page_numbers,
                    "affected_clauses": affected_clauses,
                    "confidence": 0.85,  # Default confidence for rule-based detection
                })
        except Exception as e:
            print(f"Risk rule '{rule['id']}' error: {e}")

    # Calculate score
    total_rules = len(RISK_RULES)
    risky_count = len(flags)

    # Weighted score: high=3, medium=2, low=1
    severity_weights = {"high": 3, "medium": 2, "low": 1}
    max_weight = sum(severity_weights.get(r["severity"], 1) for r in RISK_RULES)
    actual_weight = sum(severity_weights.get(f["severity"], 1) for f in flags)

    score = round((actual_weight / max_weight) * 100, 1) if max_weight > 0 else 0

    # Determine level
    if score >= 50:
        level = "High"
    elif score >= 25:
        level = "Medium"
    else:
        level = "Low"

    return {
        "score": score,
        "level": level,
        "flags": flags,
        "total_rules_checked": total_rules,
        "risks_found": risky_count,
    }


def _extract_pages_for_rule(rule_id: str, clauses: List[dict]) -> list:
    """Extract page numbers of clauses relevant to a specific rule."""
    pages = []
    
    # Rule-specific clause type mappings
    rule_clause_types = {
        "missing_confidentiality": ["Confidentiality", "NDA"],
        "auto_renewal_no_notice": ["Auto-Renewal"],
        "long_termination_notice": ["Termination"],
        "one_sided_indemnity": ["Indemnity"],
        "missing_governing_law": ["Governing Law"],
        "missing_liability_limit": ["Limitation of Liability"],
        "missing_ip_clause": ["Intellectual Property"],
        "missing_termination": ["Termination"],
        "missing_dispute_resolution": ["Dispute Resolution"],
        "missing_data_protection": ["Data Protection", "Privacy"],
        "missing_payment_terms": ["Payment"],
        "missing_warranty": ["Warranty"],
    }
    
    # Get clause types for this rule
    clause_types = rule_clause_types.get(rule_id, [])
    
    # If rule checks for presence, extract found clauses
    if not rule_id.startswith("missing_"):
        # For negative checks, return pages of related clauses
        for clause in clauses:
            if clause.get("type") in clause_types and clause.get("page_number"):
                pages.append(clause.get("page_number"))
    else:
        # For missing checks, return pages of related clauses that exist
        for clause in clauses:
            if clause.get("type") in clause_types and clause.get("page_number"):
                pages.append(clause.get("page_number"))
    
    return sorted(list(set(pages)))  # Remove duplicates and sort


def _extract_affected_clauses_for_rule(rule_id: str, clauses: List[dict]) -> list:
    """Extract affected clause details for a specific rule."""
    affected = []
    
    # Rule-specific clause type mappings (same as above)
    rule_clause_types = {
        "missing_confidentiality": ["Confidentiality", "NDA"],
        "auto_renewal_no_notice": ["Auto-Renewal"],
        "long_termination_notice": ["Termination"],
        "one_sided_indemnity": ["Indemnity"],
        "missing_governing_law": ["Governing Law"],
        "missing_liability_limit": ["Limitation of Liability"],
        "missing_ip_clause": ["Intellectual Property"],
        "missing_termination": ["Termination"],
        "missing_dispute_resolution": ["Dispute Resolution"],
        "missing_data_protection": ["Data Protection", "Privacy"],
        "missing_payment_terms": ["Payment"],
        "missing_warranty": ["Warranty"],
    }
    
    clause_types = rule_clause_types.get(rule_id, [])
    
    # Find related clauses
    for clause in clauses:
        if clause.get("type") in clause_types:
            affected.append({
                "type": clause.get("type", "Unknown"),
                "text": clause.get("text", "")[:200],  # First 200 chars
                "page_number": clause.get("page_number"),
                "confidence": clause.get("confidence", 0.8),
            })
    
    return affected[:3]  # Limit to top 3 affected clauses


async def calculate_risk_enhanced(clauses: List[dict]) -> dict:
    """
    Enhanced risk calculation combining rule-based + Legal-BERT semantic analysis.

    Falls back to rule-based only if Legal-BERT is not available.
    Returns same shape as calculate_risk() with extra 'semantic_risks' key.
    """
    # 1) Run rule-based analysis first (always works)
    base_result = calculate_risk(clauses)

    if not settings.LEGAL_BERT_ENABLED:
        return base_result

    # 2) Run Legal-BERT semantic risk on each clause
    try:
        from app.services.legal_bert import legal_bert

        semantic_risks = []
        for clause in clauses:
            text = clause.get("text", "")
            clause_type = clause.get("type")
            if not text:
                continue
            sr = await legal_bert.semantic_risk_score(text, clause_type)
            if sr["risk_level"] in ("HIGH", "MEDIUM"):
                semantic_risks.append({
                    "clause_type": clause_type or "Unknown",
                    "risk_level": sr["risk_level"],
                    "risk_score": sr["risk_score"],
                    "factors": sr["risk_factors"],
                    "text_preview": text[:150],
                })

        # 3) Blend scores: 60% rule-based, 40% semantic average
        if semantic_risks:
            avg_semantic = sum(r["risk_score"] for r in semantic_risks) / len(semantic_risks)
            blended_score = round(base_result["score"] * 0.6 + avg_semantic * 0.4, 1)

            if blended_score >= 50:
                blended_level = "High"
            elif blended_score >= 25:
                blended_level = "Medium"
            else:
                blended_level = "Low"

            base_result["score"] = blended_score
            base_result["level"] = blended_level

        base_result["semantic_risks"] = semantic_risks
        return base_result

    except Exception as e:
        print(f"⚠️ Legal-BERT risk analysis failed ({e}), using rule-based only")
        return base_result
