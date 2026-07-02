# v0.2.16
# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }
from genlayer import *

import json
import typing
from dataclasses import dataclass


@allow_storage
@dataclass
class VendorAuditRecord:
    vendor_policy_url: str
    school_requirements: str
    verdict: str  # COMPLIANT | NON_COMPLIANT | PARTIAL
    confidence: bigint
    audit_summary: str


def _normalize_verdict(verdict: str) -> str:
    v = str(verdict or "").strip().upper()
    if "NON_COMPLIANT" in v or "NON-COMPLIANT" in v or "NONCOMPLIANT" in v:
        return "NON_COMPLIANT"
    if "COMPLIANT" in v:
        return "COMPLIANT"
    if "PARTIAL" in v:
        return "PARTIAL"
    return "PARTIAL"


def _normalize_confidence(conf_val: typing.Any) -> int:
    try:
        c = int(conf_val)
    except Exception:
        c = 0
    return max(0, min(100, c))


class Contract(gl.Contract):
    records: TreeMap[str, VendorAuditRecord]
    next_id: bigint

    def __init__(self):
        self.next_id = bigint(0)

    @gl.public.write
    def audit_vendor(self, vendor_policy_url: str, school_requirements: str) -> None:
        if not vendor_policy_url or not vendor_policy_url.strip():
            raise gl.vm.UserError("vendor_policy_url must not be empty")
        if not school_requirements or not school_requirements.strip():
            raise gl.vm.UserError("school_requirements must not be empty")

        url_clean = vendor_policy_url.strip()
        url_lower = url_clean.lower()
        if not (url_lower.startswith("http://") or url_lower.startswith("https://")):
            raise gl.vm.UserError("vendor_policy_url must start with http:// or https://")

        reqs_clean = school_requirements.strip()

        def leader_fn() -> str:
            # Fetch privacy policy text from webpage
            policy_text = gl.nondet.web.render(url_clean, mode="text")
            
            # Truncate content to fit in LLM context limits safely
            policy_text_truncated = (policy_text or "").strip()[:6000]

            prompt = f"""You are a strict educational data privacy officer.
Evaluate the third-party educational vendor's privacy policy against the given school board requirements.

SCHOOL REQUIREMENTS:
---
{reqs_clean}
---

VENDOR PRIVACY POLICY TEXT (TRUNCATED):
---
{policy_text_truncated}
---

Rules for audit:
- Assign "COMPLIANT" if the policy satisfies all school board requirements, protects student data, prohibits selling/sharing for advertising, and includes appropriate parental consent mechanisms.
- Assign "NON_COMPLIANT" if the policy directly violates key school board requirements, sells/shares student data for advertising, collects excessive data, or lacks vital protection clauses.
- Assign "PARTIAL" if the policy meets some requirements but remains vague, ambiguous, or lacks explicit wording on certain protections, requiring revision or further clarification.
- Assign a confidence score from 0 to 100 representing how confident you are in this qualitative assessment.
- Provide a concise audit summary (maximum 200 characters) pointing out major findings or compliance issues.

Respond ONLY with a valid JSON object matching the following structure:
{{
  "verdict": "COMPLIANT" | "NON_COMPLIANT" | "PARTIAL",
  "confidence": <integer 0-100>,
  "audit_summary": "summary message string"
}}"""
            res = gl.nondet.exec_prompt(prompt, response_format="json")
            if not isinstance(res, dict):
                res = {}

            verdict = _normalize_verdict(res.get("verdict", "PARTIAL"))
            confidence = _normalize_confidence(res.get("confidence", 0))
            audit_summary = str(res.get("audit_summary", "")).strip()[:200]
            if not audit_summary:
                audit_summary = "No audit summary provided."

            return json.dumps({
                "verdict": verdict,
                "confidence": confidence,
                "audit_summary": audit_summary
            }, sort_keys=True)

        def validator_fn(leader_res: typing.Any) -> bool:
            if not isinstance(leader_res, gl.vm.Return):
                return False
            try:
                leader_data = json.loads(leader_res.calldata)
            except Exception:
                return False

            leader_verdict = _normalize_verdict(leader_data.get("verdict"))
            leader_confidence = _normalize_confidence(leader_data.get("confidence"))

            try:
                mine_json = leader_fn()
                mine_data = json.loads(mine_json)
            except Exception:
                return False

            mine_verdict = _normalize_verdict(mine_data.get("verdict"))
            mine_confidence = _normalize_confidence(mine_data.get("confidence"))

            if leader_verdict != mine_verdict:
                return False

            if abs(leader_confidence - mine_confidence) > 15:
                return False

            return True

        raw_result = gl.vm.run_nondet_unsafe(leader_fn, validator_fn)
        payload = json.loads(raw_result)

        rid = str(self.next_id)
        self.records[rid] = VendorAuditRecord(
            vendor_policy_url=url_clean,
            school_requirements=reqs_clean,
            verdict=_normalize_verdict(payload.get("verdict")),
            confidence=bigint(_normalize_confidence(payload.get("confidence"))),
            audit_summary=str(payload.get("audit_summary")).strip()[:200]
        )
        self.next_id = self.next_id + bigint(1)

    @gl.public.view
    def get_audit_record(self, record_id: str) -> str:
        if record_id not in self.records:
            raise gl.vm.UserError("Audit record not found")
        
        record = self.records[record_id]
        return json.dumps({
            "id": record_id,
            "vendor_policy_url": record.vendor_policy_url,
            "school_requirements": record.school_requirements,
            "verdict": record.verdict,
            "confidence": int(record.confidence),
            "audit_summary": record.audit_summary
        })

    @gl.public.view
    def get_total_records(self) -> int:
        return int(self.next_id)
