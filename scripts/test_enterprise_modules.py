"""End-to-end verification script for all 5 enterprise modules."""

import io
import json
import urllib.request
import urllib.error

BASE = "http://127.0.0.1:8000"


def req(method, path, data=None, headers=None):
    url = f"{BASE}{path}"
    h = headers or {}
    body = None
    if data is not None:
        if isinstance(data, dict):
            body = json.dumps(data).encode("utf-8")
            h["Content-Type"] = "application/json"
        elif isinstance(data, bytes):
            body = data
        else:
            body = str(data).encode("utf-8")
    r = urllib.request.Request(url, data=body, headers=h, method=method)
    try:
        with urllib.request.urlopen(r) as resp:
            content = resp.read().decode("utf-8")
            ct = resp.headers.get("Content-Type", "")
            if "application/json" in ct:
                return resp.status, json.loads(content)
            return resp.status, content
    except urllib.error.HTTPError as e:
        err_content = e.read().decode("utf-8")
        try:
            return e.code, json.loads(err_content)
        except Exception:
            return e.code, err_content


def main():
    print("=== Testing GovRAG Enterprise Platform Modules ===")

    # 1. System Status
    st, data = req("GET", "/api/system/status")
    print(f"[1] System Status: {st} -> initialized={data.get('initialized')}, org_count={data.get('org_count')}")
    assert st == 200 and data.get("initialized") is True

    # Get organizations
    st, orgs = req("GET", "/api/auth/organizations")
    print(f"[1] Organizations: {st} -> {len(orgs)} org(s) found: {[o['name'] for o in orgs]}")
    org_id = orgs[0]["org_id"]

    # Get roles matrix from admin
    st, matrix = req("GET", f"/api/admin/roles/matrix?org_id={org_id}")
    print(f"[1] Roles Matrix: {st} -> {[m['name'] for m in matrix]}")
    admin_m = next(m for m in matrix if "Admin" in m["name"])
    compliance_m = next(m for m in matrix if "Compliance" in m["name"])
    compliance_key = compliance_m["access_key"]
    print(f"[1] Compliance Access Key: {compliance_key}")

    # Get users
    st, users = req("GET", "/api/users")
    admin_user = users[0]
    admin_id = admin_user["user_id"]
    print(f"[1] Root Admin: {admin_user['email']} (ID: {admin_id})")

    # Create or fetch Compliance Officer user for 4-Eyes Separation of Duties test
    compliance_email = "compliance@novisbio.com"
    existing_compliance = next((u for u in users if u["email"] == compliance_email), None)
    if not existing_compliance:
        st, signup_res = req("POST", "/api/auth/signup", {
            "org_id": org_id,
            "role_id": compliance_m["role_id"],
            "email": compliance_email,
            "password": "compliance_password",
            "role_key": compliance_key,
        })
        print(f"[1] Compliance Officer Signup: status={st}")
        st, users = req("GET", "/api/users")
        compliance_user = next(u for u in users if u["email"] == compliance_email)
    else:
        compliance_user = existing_compliance

    compliance_id = compliance_user["user_id"]
    print(f"[1] Compliance User active: {compliance_id}")

    # Provision Enterprise KB
    st, kb_res = req("POST", "/api/admin/kbs", {
        "org_id": org_id,
        "name": "Quality Assurance & Formulations",
        "description": "Enterprise repository for batch manufacturing and equipment standards",
        "created_by": admin_id,
        "write_mode": "governed",
    })
    print(f"[1] Provision KB: {st} -> {kb_res}")
    kb_id = kb_res["kb_id"]

    # 2. Module 2: Heterogeneous 3-Plane Ingestion Engine
    # Plane A: Unstructured Document via direct API (quarantined under 4-Eyes governance)
    doc_payload = {
        "title": "SOP-801 Cleanroom Gowning and Sterilization",
        "content": "All personnel entering Grade B cleanrooms must don sterile non-shedding coveralls and face shields.\n\nMicrobial environmental monitoring must be conducted before and after batch synthesis.",
        "type": "policy",
    }
    st, doc_res = req("POST", "/api/ingestion/direct", {
        "kb_id": kb_id,
        "data_plane": "document",
        "actor_id": compliance_id,
        "payload": doc_payload,
        "title": "SOP-801 Cleanroom Gowning",
        "direct_push": False,
    })
    print(f"[2] Plane A (Unstructured Document): status={st} -> {doc_res.get('status')}")
    assert doc_res.get("status") == "pending_approval"
    doc_vid = doc_res["item_id"]

    # Plane B: Structured Records (Batch specs / equipment calibration JSON)
    records_payload = [
        {"equipment_id": "AUTOCLAVE-01", "room": "Grade B Cleanroom", "temp_celsius": 121.5, "pressure_psi": 15.2, "status": "CALIBRATED"},
        {"equipment_id": "BIOREACTOR-03", "room": "Grade C Suite", "capacity_liters": 500, "ph_target": 7.2, "status": "ACTIVE"},
    ]
    st, rec_res = req("POST", "/api/ingestion/direct", {
        "kb_id": kb_id,
        "data_plane": "record",
        "actor_id": admin_id,
        "payload": records_payload,
        "title": "Cleanroom Equipment Registry Q4",
        "entity_type": "equipment_calibration",
    })
    print(f"[2] Plane B (Structured Records): status={st} -> count={rec_res.get('count')} status={rec_res.get('status')}")
    assert rec_res.get("count") == 2

    # Plane C: Transaction Logs (Electronic Signature / Audit Trace)
    logs_payload = [
        {"event_type": "BATCH_SIGN_OFF", "actor": "compliance@novisbio.com", "target": "LOT-2026-X09", "disposition": "RELEASED_TO_LABELING"},
    ]
    st, log_res = req("POST", "/api/ingestion/direct", {
        "kb_id": kb_id,
        "data_plane": "transaction_log",
        "actor_id": admin_id,
        "payload": logs_payload,
        "title": "Batch Lot 2026-X09 Release Trail",
    })
    print(f"[2] Plane C (Transaction Logs): status={st} -> count={log_res.get('count')} status={log_res.get('status')}")
    assert log_res.get("count") == 1

    # 3. Module 3 & 4: Strict Draft Quarantine & 21 CFR Part 11 Electronic Signature
    # Check approvals queue has the quarantined document
    st, approvals = req("GET", f"/api/admin/approvals?org_id={org_id}")
    print(f"[3] Approvals Queue: {st} -> {len(approvals)} pending item(s)")
    assert any(a["version_id"] == doc_vid for a in approvals)

    # Invariant I5 Test: Author cannot self-approve
    st, self_appr = req("POST", f"/api/admin/approvals/{doc_vid}/decision", {
        "decision": "approve",
        "reviewer_id": compliance_id,  # Author!
        "meaning": "I approve my own doc",
        "comments": "Self sign-off",
    })
    print(f"[4] Invariant I5 Author Self-Approval Block: status={st} -> {self_appr.get('detail')}")
    assert st == 403 and "Invariant I5" in self_appr.get("detail", "")

    # Reviewer Electronic Signature Approval with password
    st, esign_res = req("POST", f"/api/admin/approvals/{doc_vid}/decision", {
        "decision": "approve",
        "reviewer_id": admin_id,
        "meaning": "I have reviewed and approved this version for operational release.",
        "comments": "Quality assurance validation passed. Cleanroom sterilization protocol released.",
        "reviewer_password": "password",
    })
    print(f"[4] 21 CFR Part 11 Electronic Signature Approval: status={st} -> {esign_res}")
    assert st == 200 and esign_res.get("status") == "approved"

    # Verify Approvals Queue is now clear
    st, approvals_after = req("GET", f"/api/admin/approvals?org_id={org_id}")
    print(f"[3] Approvals Queue After Sign-off: {len(approvals_after)} pending items")
    assert not any(a["version_id"] == doc_vid for a in approvals_after)

    # 4. Module 5: Regulatory Audit Export (FDA / CDSCO 21 CFR Part 11)
    st, csv_content = req("GET", f"/api/audit/export?format=csv&org_id={org_id}")
    print(f"[5] Regulatory Audit CSV Export: status={st} -> {len(csv_content.splitlines())} lines exported")
    assert st == 200 and "Sequence" in csv_content and "Previous Hash" in csv_content

    # Verify Cryptographic Chain Integrity
    st, v_res = req("GET", "/api/audit/verify")
    print(f"[5] Audit Chain Cryptographic Verification: status={st} -> {v_res}")
    assert v_res.get("valid") is True and v_res.get("status") == "CHAIN_INTEGRITY_VERIFIED"

    print("\n ALL 5 ENTERPRISE PRODUCT MODULES VERIFIED SUCCESSFULLY!")


if __name__ == "__main__":
    main()
