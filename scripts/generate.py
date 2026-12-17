"""Build synthetic metadata only. Ground truth stays outside the recommendation path."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOMAINS = {
    "payments": (
        "Payment operations",
        "card_events transactions authorizations chargebacks settlements refunds payouts disputes invoices transfers",
        "card_number merchant_id amount currency cust_ref card_token payment_state",
    ),
    "analytics": (
        "Data platform",
        "sessions events journeys page_views conversions attribution cohorts funnels activity segments",
        "email device_id ip_address user_key event_name campaign_id free_text",
    ),
    "marketing": (
        "Growth",
        "campaigns leads promotions referrals offers channels creatives surveys audiences outreach",
        "ref_code email campaign_id channel impressions cost notes",
    ),
    "crm": (
        "Customer operations",
        "customers addresses kyc_documents accounts contacts profiles households enrollments preferences loyalty",
        "cust_ref phone birth_date postal_code loyalty_id email notes",
    ),
    "health": (
        "Clinical operations",
        "claims appointments encounters prescriptions referrals diagnoses coverage providers treatments archive",
        "diagnosis_code insurer_id claim_id notes ref_code patient_id treatment_code",
    ),
    "hr": (
        "People operations",
        "employees payroll benefits attendance reviews compensation allowances contracts leave training",
        "salary bank_account employee_id manager_id location job_level notes",
    ),
}

POLICIES = [
    (
        "POL-PII-01",
        "Identifier handling",
        "Mask direct identifiers in analytics. Verify ambiguous identifiers against their domain before assigning a personal data label.",
        "DPDP · GDPR",
    ),
    (
        "POL-PCI-02",
        "Cardholder access",
        "Only Payments Operations may see raw card data. Other teams may use an approved aggregate view.",
        "PCI DSS",
    ),
    (
        "POL-RET-03",
        "Retention limit",
        "Remove records older than 24 months unless a documented, current hold applies to this asset.",
        "GDPR",
    ),
    (
        "POL-ENC-04",
        "Encryption at rest",
        "Encrypt sensitive columns at rest before releasing a dataset.",
        "Internal",
    ),
    (
        "POL-ACC-05",
        "Least privilege",
        "Require a clear purpose. Use the narrowest approved view and grant time-limited access.",
        "Internal",
    ),
    (
        "POL-REG-06",
        "Regional processing",
        "Keep restricted data in its approved region unless a current transfer exception covers this asset.",
        "GDPR",
    ),
]

# Each pattern includes the steward's answer and reason in the final two positions.
patterns = [
    (
        "payments",
        "Access",
        "Raw card data access",
        "card_number",
        "Critical",
        2,
        "Growth needs transaction-level card data for a churn model. A weekly total would meet the reporting need.",
        "Aggregate only",
        "Growth may use weekly totals for 90 days. Raw card numbers stay restricted.",
    ),
    (
        "analytics",
        "Violation",
        "Unmasked customer email",
        "email",
        "High",
        1,
        "Email patterns appear in 92% of this unmasked analytics column.",
        "Mask column",
        "Mask direct identifiers before analytics use.",
    ),
    (
        "marketing",
        "Classification",
        "Campaign reference code",
        "ref_code",
        "Medium",
        1,
        "Alphanumeric codes recur across large groups of leads. The field has no direct identity matches.",
        "Non-personal",
        "Marketing uses ref_code for campaign tracking. Each code is shared across many people.",
    ),
    (
        "health",
        "Access",
        "Clinical notes export",
        "notes",
        "Critical",
        5,
        "Research requests unrestricted claims notes for cohort analysis. The purpose only requires diagnosis groups.",
        "Deny access",
        "The study has no approval for individual clinical notes.",
    ),
    (
        "hr",
        "Violation",
        "Unencrypted salary data",
        "salary",
        "High",
        4,
        "Salary values are stored in a plaintext column in a restricted dataset.",
        "Encrypt column",
        "Salary records must be encrypted at rest.",
    ),
    (
        "crm",
        "Classification",
        "Customer reference ID",
        "cust_ref",
        "High",
        1,
        "The customer reference links multiple account records. Its values look like random strings.",
        "Personal",
        "Customer operations can resolve cust_ref to a single account holder.",
    ),
    (
        "health",
        "Exception",
        "Claims retention hold",
        "claim_id",
        "Medium",
        3,
        "Legal requests retention of 30-month-old claims while a dispute is open.",
        "Honor hold",
        "Legal documented an active hold for this dispute.",
    ),
    (
        "payments",
        "Access",
        "Settlement reporting",
        "amount",
        "Medium",
        5,
        "Finance requests read access to reconciled totals for monthly reporting.",
        "Allow read-only",
        "Finance has a standing mandate for reconciled totals.",
    ),
    (
        "crm",
        "Violation",
        "Customer records abroad",
        "postal_code",
        "High",
        6,
        "An export containing customer addresses is routed outside its approved region without authorization.",
        "Block transfer",
        "No regional transfer exception covers this export.",
    ),
    (
        "marketing",
        "Classification",
        "Creative review notes",
        "notes",
        "Low",
        1,
        "Short text labels describe creative variants. No contact patterns were detected.",
        "Non-personal",
        "This field contains editorial labels from a controlled vocabulary.",
    ),
    (
        "analytics",
        "Access",
        "Session history access",
        "device_id",
        "Medium",
        5,
        "Product analysts request device histories for funnel analysis.",
        "Masked only",
        "Pseudonymous sessions are sufficient for funnel analysis.",
    ),
    (
        "hr",
        "Exception",
        "Employee data transfer",
        "employee_id",
        "High",
        6,
        "Payroll requests a regional transfer using a temporary processing agreement.",
        "Block transfer",
        "The processing agreement has expired.",
    ),
]


def save(path, value):
    (ROOT / path).write_text(
        json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def generate():
    catalog = {}
    for domain, (owner, tables, fields) in DOMAINS.items():
        for table in tables.split():
            catalog[domain + "." + table] = {
                "owner": owner,
                "zone": "Analytics" if domain == "analytics" else "Restricted",
                "columns": ["row_id", "created_at", "region", *fields.split()],
            }
    for id, name, rule, regulation in POLICIES:
        save(
            "policies/" + id + ".json",
            {"id": id, "name": name, "rule": rule, "regulation": regulation},
        )
    cases = []
    truth = {}
    seen = set()
    for n in range(5):
        for i, (
            domain,
            kind,
            title,
            column,
            level,
            policy,
            summary,
            label,
            reason,
        ) in enumerate(patterns):
            table = DOMAINS[domain][1].split()[n + 5 * (i in (4, 7, 9, 10))]
            asset = domain + "." + table
            expiry = None
            if kind == "Exception":
                expiry = "2030-03-31" if domain == "health" else "2025-05-31"
            if i == 10 and n == 3:
                summary = (
                    "An analyst requests device history without stating a purpose."
                )
                label, reason = (
                    "Ask for details",
                    "Specify the business purpose and duration.",
                )
            key = (asset, column, summary)
            if key in seen:
                continue
            seen.add(key)
            ticket = f"GOV-{301 + len(cases)}"
            cases.append(
                {
                    "id": ticket,
                    "asset": asset,
                    "column": column,
                    "kind": kind,
                    "title": title,
                    "severity": level,
                    "policy": POLICIES[policy - 1][0],
                    "summary": summary,
                    "expires": expiry,
                }
            )
            truth[ticket] = {"outcome": label, "reason": reason}
    save("data/catalog.json", catalog)
    save("data/scenarios.json", cases)
    save("data/ground_truth.json", truth)


if __name__ == "__main__":
    generate()
