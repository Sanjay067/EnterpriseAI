# Sample Documents for Governed Ingestion Testing

This directory contains realistic enterprise documents and structured records designed to test the **3-plane ingestion engine**, **governed access boundaries (RBAC)**, **4-eyes approval queues**, and **Query Studio semantic retrieval**.

---

## Document Index & Target Knowledge Bases

| File | Format | Target Knowledge Base | Suggested Testing Persona | Ingestion Mode |
| :--- | :--- | :--- | :--- | :--- |
| **`SOP-PV-802_Expedited_Adverse_Event_Reporting.md`** | Markdown (.md) | **Pharmacovigilance & Drug Safety** | `regulatory@novavita.bio` or `sanjay@gmail.com` | Documents & SOPs (File Upload or Direct Input) |
| **`MBR-SOP-704_Ultra_Cold_Chain_Excursion_Protocol.md`** | Markdown (.md) | **Formulation & Cold-Chain Batch Records** | `cra@novavita.bio` or `admin@novavita.bio` | Documents & SOPs (New Document or Amend v2) |
| **`CLIN-PROTO-NV204_Trial_Safety_Charter.md`** | Markdown (.md) | **Clinical Trials & Protocol Registry** | `cra@novavita.bio` or `investigator@novavita.bio` | Documents & SOPs (File Upload) |
| **`SOP-QA-502_Cleanroom_ISO5_Environmental_Monitoring.txt`** | Text (.txt) | **Quality Assurance & GxP SOPs** | `admin@novavita.bio` | Documents & SOPs (Direct Commit or Amend) |
| **`batch_records_nv401_lots.json`** | JSON (.json) | **Formulation & Cold-Chain Batch Records** | `cra@novavita.bio` or `admin@novavita.bio` | Structured Records plane |

---

## How to Test Ingestion in the UI

### Method 1: File Upload (PDF, DOCX, MD, TXT, CSV, JSON)
1. In the sidebar or on any Knowledge Base card, click **Upload Document**.
2. Select your target **Knowledge Base** (e.g. *Pharmacovigilance & Drug Safety*).
3. Under **Content Type**, select **Documents & SOPs**.
4. Choose **New Document (v1)** or **Amend Existing**.
5. Drag and drop `SOP-PV-802_Expedited_Adverse_Event_Reporting.md` into the file zone.
6. Click **Submit Document**.
   - If logged in as **Admin** &rarr; instantly committed and indexed into vector memory.
   - If logged in as **Regulatory Officer** or **CRA** &rarr; quarantined into the **4-Eyes Approval Queue** (`/approvals`).

### Method 2: Direct Text Input
1. Open **Upload Document & Ingestion Studio**.
2. Select **Direct Input**.
3. Open any sample file, copy its text, and paste it into the **Direct Content** field.
4. Enter a Title (e.g., `SOP-PV-802 Expedited Adverse Event Reporting`).
5. Click **Submit Document**.

---

## Verification in Query Studio (After Ingestion & Approval)

Switch to **Agent Assistant / Query Studio** and run questions directly against your injected documents:

1. **Test Pharmacovigilance Retrieval:**
   > *"What is the required reporting timeline for a fatal or life-threatening SUSAR under SOP-PV-802?"*
   - **Expected Answer:** Within 7 calendar days to FDA MedWatch (Form 3500A) and EMA EudraVigilance, with an initial triage window of ≤ 24 hours.

2. **Test Cold-Chain Deviation Rules:**
   > *"What are the critical excursion thresholds for NV-401 mRNA formulations under MBR-SOP-704?"*
   - **Expected Answer:** Temperatures exceeding -60.0°C for > 15 minutes trigger immediate electronic batch quarantine and CAPA investigation.

3. **Test Cleanroom Particulate Standards:**
   > *"What is the maximum non-viable particulate count for particles >= 0.5 microns in Grade A laminar flow zones?"*
   - **Expected Answer:** Maximum 3,520 particles per cubic meter of air during active operations.

