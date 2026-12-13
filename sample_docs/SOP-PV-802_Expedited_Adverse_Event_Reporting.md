# SOP-PV-802: Expedited Reporting and Triage of Suspected Unexpected Serious Adverse Reactions (SUSAR)

**Document ID:** SOP-PV-802  
**Effective Date:** 2026-11-01  
**Version:** 1.0  
**Target Repository:** Pharmacovigilance & Drug Safety  
**Regulatory Compliance:** FDA 21 CFR 312.32, FDA 21 CFR 314.80, ICH E2A, EMA GVP Module VI  
**Classification:** Standard Operating Procedure (GAMP-5 Validated)

---

## 1. Purpose & Scope
This Standard Operating Procedure defines the mandatory procedures for intake, medical triage, causality evaluation, and expedited reporting of Suspected Unexpected Serious Adverse Reactions (SUSARs) and Serious Adverse Events (SAEs) across all active clinical investigations (IND Phase I–III) and post-marketing commitments conducted by Novavita BioPharma Inc.

This policy applies to all Clinical Research Associates (CRAs), Safety Officers, Qualified Persons for Pharmacovigilance (QPPV), and Medical Monitors.

---

## 2. Regulatory Definitions & Severity Thresholds

### 2.1 Serious Adverse Event (SAE) Criteria
In accordance with ICH E2A guidelines, any untoward medical occurrence at any dose that results in any of the following outcomes must be classified as an **SAE**:
1. **Death** of the patient or clinical trial subject.
2. **Life-threatening condition** (subject was at immediate risk of death at the time of the event).
3. **Inpatient hospitalization** or prolongation of existing hospitalization.
4. **Persistent or significant disability / incapacity**.
5. **Congenital anomaly or birth defect** in offspring of exposed subject.
6. **Important Medical Event (IME)** that may jeopardize the subject or require intervention to prevent one of the outcomes listed above.

### 2.2 "Unexpected" Definition
An adverse reaction is considered **unexpected** if its nature, severity, or frequency is not consistent with the reference safety information (RSI) described in the approved Investigator’s Brochure (IB) or Summary of Product Characteristics (SmPC).

---

## 3. Expedited Notification Timelines

| Severity & Outcome Classification | Maximum Triage Window | Regulatory Filing Deadline | Primary Regulatory Recipient |
| :--- | :--- | :--- | :--- |
| **Fatal or Life-Threatening SUSAR** | ≤ 24 hours of first knowledge | **≤ 7 calendar days** (Initial report) + 8 days for complete follow-up | FDA MedWatch (Form 3500A) / EMA EudraVigilance Gateway |
| **Serious, Non-Fatal, Unexpected (SUSAR)** | ≤ 48 hours of first knowledge | **≤ 15 calendar days** | FDA CDER Safety Reporting Portal / EMA EVCTM |
| **Non-Serious Adverse Reaction** | ≤ 5 business days | Periodic Safety Update Report (PSUR / PBRER) | Annual Safety Dossier Archive |

---

## 4. Causality Assessment Protocol (WHO-UMC Algorithm)

All reported events must undergo formal causality adjudication by an assigned Medical Monitor using the World Health Organization–Uppsala Monitoring Centre (WHO-UMC) standardized causality scale:

1. **Certain:** Plausible temporal sequence from administration; positive dechallenge; positive rechallenge; cannot be explained by concurrent disease or other drugs.
2. **Probable / Likely:** Reasonable temporal sequence; unlikely to be attributed to concurrent disease; positive dechallenge; rechallenge not required.
3. **Possible:** Reasonable temporal sequence; could also be explained by concurrent disease or other drugs; information on dechallenge may be lacking or unclear.
4. **Unlikely:** A temporal relationship makes a causal relationship improbable; concurrent disease or other interventions provide plausible explanations.
5. **Conditional / Unclassified:** More data needed, or clarifying clinical reports under investigation.

---

## 5. Medical Triage & Workflow Execution

1. **Intake & Receipt (T = 0):** The Pharmacovigilance Intake Coordinator timestamps incoming CIOMS-I or MedWatch notification forms within the central safety database.
2. **Duplicate Check & MedDRA Coding:** System checks for existing subject ID and codes preferred terms (PT) using MedDRA version 28.0 or newer.
3. **Four-Eyes Independent Review:**
   - Safety Officer drafts E2B(R3) XML transmission dossier.
   - Medical Safety Director independently reviews and applies an electronic signature authorizing transmission.
4. **Gateway Transmission & Confirmation:**
   - E2B(R3) message transmitted via AS2 gateway.
   - Acknowledgement (ACK) code `01` (successful receipt) must be recorded and sealed in the compliance audit ledger.

---

## 6. Document Revision & Audit History
- **v1.0 (2026-11-01):** Initial standardized operating procedure published for global clinical safety monitoring and FDA IND compliance.

