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


class Contract(gl.Contract):
    records: TreeMap[str, VendorAuditRecord]
    next_id: bigint

    def __init__(self):
        self.next_id = bigint(0)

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
