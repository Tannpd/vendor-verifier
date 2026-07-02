import pytest
import json

def test_initial_state(direct_deploy):
    # Deploy contract and check initial count is 0
    contract = direct_deploy("contracts/vendor_verifier.py", sdk_version="v0.2.16")
    assert contract.get_total_records() == 0

def test_input_validation(direct_deploy, direct_vm):
    contract = direct_deploy("contracts/vendor_verifier.py", sdk_version="v0.2.16")
    
    # Test empty vendor_policy_url
    with pytest.raises(Exception) as excinfo:
        contract.audit_vendor("", "Requirements")
    assert "vendor_policy_url must not be empty" in str(excinfo.value)
    
    # Test empty school_requirements
    with pytest.raises(Exception) as excinfo:
        contract.audit_vendor("https://example.com/privacy", "")
    assert "school_requirements must not be empty" in str(excinfo.value)

    # Test invalid URL protocol
    with pytest.raises(Exception) as excinfo:
        contract.audit_vendor("ftp://example.com/privacy", "Requirements")
    assert "vendor_policy_url must start with http:// or https://" in str(excinfo.value)

def test_audit_vendor_happy_path(direct_deploy, direct_vm):
    contract = direct_deploy("contracts/vendor_verifier.py", sdk_version="v0.2.16")
    
    # Mock web page rendering
    direct_vm.mock_web(
        r".*example\.com.*",
        {"method": "GET", "status": 200, "body": "Our educational app values privacy. We do not sell student data. We comply with COPPA."}
    )

    # Mock LLM verdict
    direct_vm.mock_llm(
        r".*",
        '{"verdict": "COMPLIANT", "confidence": 95, "audit_summary": "Policy explicitly protects student data and complies with COPPA requirements."}'
    )
    
    # Execute evaluation
    contract.audit_vendor(
        vendor_policy_url="https://example.com/privacy",
        school_requirements="No third-party sharing for advertising purposes."
    )
    
    assert contract.get_total_records() == 1
    
    # Retrieve and parse record
    record_json = contract.get_audit_record("0")
    record = json.loads(record_json)
    
    assert record["id"] == "0"
    assert record["vendor_policy_url"] == "https://example.com/privacy"
    assert record["school_requirements"] == "No third-party sharing for advertising purposes."
    assert record["verdict"] == "COMPLIANT"
    assert record["confidence"] == 95
    assert record["audit_summary"] == "Policy explicitly protects student data and complies with COPPA requirements."
