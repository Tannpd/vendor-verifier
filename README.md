# EdTech Vendor Compliance Verifier

A decentralized administrative compliance primitive built on GenLayer (v0.2.16).

Before school boards or educational institutions deploy new third-party tools (like math learning games or class organizers), they must audit the vendor's privacy policy to verify it complies with strict kid-data laws (such as COPPA, GDPR-K, or local district rules). This primitive automates the policy vetting. It takes a `vendor_policy_url` and a natural language set of `school_requirements`. Using a decentralized LLM jury, it fetches the live webpage, audits it against the rules, and outputs a consensus-backed compliance verdict: `COMPLIANT`, `NON_COMPLIANT`, or `PARTIAL`.

---

## 🌟 Reusable Vetting Primitive (Beyond a "One-Off Demo")

This contract serves as a decentralized compliance oracle that can be integrated across multiple institutional flows:
1.  **EdTech Marketplaces:** Vett new apps automatically before publishing them on an app store for schools.
2.  **Educational DAOs:** Use on-chain governance to automatically approve third-party software subscriptions based on compliance audits.
3.  **District Software Procurement:** Log audits on-chain as a permanent, tamper-proof record of due diligence before signing procurement contracts.

---

## 🏗️ Storage & State Design

The contract maintains state using GenLayer's persistent storage:
*   **`VendorAuditRecord` (Struct):** An `@allow_storage @dataclass` holding the vendor policy URL, the school board requirements, the verdict (`COMPLIANT`, `NON_COMPLIANT`, or `PARTIAL`), the validator confidence score (`bigint`), and the qualitative audit summary.
*   **`records` (TreeMap):** A persistent lookup table mapped from `str(record_id)` to `VendorAuditRecord`.
*   **`next_id` (bigint):** An auto-incrementing ID tracking the total number of audits recorded.

---

## 🤝 Custom Validator Consensus Logic

Vetting privacy policies requires complex interpretation of legal clauses. To reach consensus stable against individual model biases, the contract uses a **Custom Validator** via `gl.vm.run_nondet_unsafe(leader_fn, validator_fn)`:

```mermaid
graph TD
    A[User calls audit_vendor] --> B[Leader Node executes leader_fn]
    B --> C[Leader fetches policy page and runs LLM audit]
    C --> D[Leader normalizes verdict, confidence, and summary]
    D --> E[Leader returns normalized JSON string]
    E --> F[Validator Node receives Leader's result]
    F --> G[Validator Node runs validator_fn]
    G --> H[Validator runs its own leader_fn locally]
    H --> I{Do compliance verdicts match & confidence scores differ by <= 15?}
    I -- Yes --> J[Validator votes APPROVED]
    I -- No --> K[Validator votes REJECTED]
    J --> L[Consensus reached: state updated with Leader's payload]
```

### Consensus Rules:
1.  **Normalization:** The LLM's winner verdict is normalized into either `"COMPLIANT"`, `"NON_COMPLIANT"`, or `"PARTIAL"`. The confidence score is coerced to a `0..100` integer.
2.  **Verdict Category Equality:** The validator checks if its independent run yields the **exact same verdict** (e.g., both agree that the vendor is `COMPLIANT`).
3.  **Confidence Score Banding:** The validator checks if its confidence score is within an **absolute difference of 15 points** of the leader's score (`abs(leader_confidence - mine_confidence) <= 15`).
4.  **Audit Summary Exemption:** The validator **ignores** differences in the qualitative `audit_summary` string, preventing consensus failure due to harmless synonym variations in the generated explanation text.

---

## 🧪 Edge Case Testing Guidelines

You can test the contract using GenLayer Studio or CLI using the following scenarios:

*   **School Requirements:** "The application must not share student personal data with third parties for advertising purposes, and must require parental consent mechanisms."

### 1. Compliant App (COMPLIANT Path)
*   **Vendor Policy URL:** Use the URL of a kid-safe privacy policy (e.g., a reputable educational platform).
*   **Expected Result:** Verdict: `COMPLIANT`, Confidence: `~90-100`, Summary confirming robust protections and COPPA alignment.

### 2. General Commercial App (NON_COMPLIANT Path)
*   **Vendor Policy URL:** Use the URL of a standard social media site or commercial web game.
*   **Expected Result:** Verdict: `NON_COMPLIANT`, Confidence: `~90-100`, Summary highlighting advertising trackers or data sharing violations.

### 3. Vague Policy (PARTIAL Path)
*   **Vendor Policy URL:** Use a privacy policy of a generic utility that states they collect data but doesn't mention school or minor protection controls.
*   **Expected Result:** Verdict: `PARTIAL`, Confidence: `~80-100`, Summary calling out the need for addendums.

### 4. Edge Case: Invalid inputs
*   **Inputs:** `vendor_policy_url = "ftp://invalid-protocol"`
*   **Expected Result:** The contract throws a `UserError` immediately.

---

## 🌐 Deployment & Test Evidence

*   **Contract Address:** `0xd40CFb012a9f7AF711cc8ECf39DA009090C860fD`
*   **Network:** `studionet`

### Worked Example (Illustrative Example)

#### Example Call:
```python
contract.audit_vendor(
    vendor_policy_url="https://example.com/privacy",
    school_requirements="No third-party sharing for advertising purposes."
)
```

#### Expected Output (JSON from `get_audit_record` view):
```json
{
  "id": "0",
  "vendor_policy_url": "https://example.com/privacy",
  "school_requirements": "No third-party sharing for advertising purposes.",
  "verdict": "COMPLIANT",
  "confidence": 95,
  "audit_summary": "Policy explicitly protects student data and complies with COPPA requirements."
}
```
*Note: The summary field is illustrative of the natural language response, while the verdict and confidence band represent the verified consensus values.*
