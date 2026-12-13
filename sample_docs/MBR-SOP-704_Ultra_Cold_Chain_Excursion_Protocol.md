# MBR-SOP-704: Ultra-Cold Chain Storage (-80°C) and Thermal Excursion Quarantine Protocol

**Document ID:** MBR-SOP-704  
**Effective Date:** 2026-11-05  
**Version:** 1.0  
**Target Repository:** Formulation & Cold-Chain Batch Records  
**Applicability:** Master Drug Product Storage, Lyophilized Vials, and mRNA-LNP Formulations  
**Governing Regulations:** USP <1079>, WHO Good Distribution Practices, EU GDP (2013/C 343/01)

---

## 1. Objective & Product Scope
This Master Batch Standard Operating Procedure establishes the mandatory temperature controls, continuous monitoring protocols, and deviation quarantine workflows for ultra-cold storage units maintaining **NV-401 mRNA-Lipid Nanoparticle Formulations** and associated lyophilized biologic products.

---

## 2. Temperature Specifications & Tolerances

### 2.1 Standard Storage Regime
- **Target Operating Setpoint:** **-80.0°C**
- **Permissible Continuous Operating Band:** **-85.0°C to -75.0°C**
- **Monitoring Instrumentation:** Dual calibrated NIST-traceable Class A PT100 Resistance Temperature Detectors (RTD) logging at 60-second intervals.

### 2.2 Excursion Classification Thresholds

| Excursion Severity | Temperature Range | Cumulative Duration Allowed | Mandatory Action |
| :--- | :--- | :--- | :--- |
| **Normal Operational Fluctuation** | -75.0°C to -70.0°C | ≤ 5 minutes (door opening limit) | Routine telemetry logging; automatic recovery verification. |
| **Level 1 Deviation (Minor)** | -70.0°C to -65.0°C | > 10 minutes and ≤ 30 minutes | Automated alert to Facilities Engineer & Quality Assurance. Qualified Person (QP) notification within 4 hours. |
| **Level 2 Deviation (Critical)** | **> -60.0°C** | **> 15 minutes** | **IMMEDIATE ELECTRONIC BATCH QUARANTINE.** Physical transfer to verified backup cryogenic freezer; mandatory CAPA investigation. |

---

## 3. Emergency Transfer & Dry Ice Backup Procedure

In the event of active refrigeration compressor failure or Level 2 excursion alarm:
1. **Response Time:** On-site cryogenic technician must respond within **15 minutes** of visual/audible strobe activation.
2. **Pre-conditioned Transfer Shippers:** Transfer biologic vials into pre-conditioned VIP (Vacuum Insulated Panel) dry ice shippers containing food-grade solid $CO_2$ pellets (temperature verified $\le -78.5^\circ\text{C}$).
3. **Chain of Custody Sealing:** Apply tamper-evident cryptographic barcode seal (Series `TC-NOV-XXXX`). Log seal identifier in the GxP electronic ledger.

---

## 4. Stability Evaluation & Release Criteria Post-Excursion

Any lot subject to Level 1 or Level 2 thermal excursion must not be released for clinical or commercial distribution until the following analytical assays pass specifications:
1. **Sub-visible Particulate Matter (USP <788>):** Light obscuration assay must confirm $\le 6,000$ particles $\ge 10\,\mu\text{m}$ per container.
2. **Encapsulation Efficiency (RiboGreen Assay):** mRNA encapsulation efficiency must measure $\ge 92.5\%$.
3. **PDI (Polydispersity Index):** Dynamic light scattering measurement must maintain PDI $\le 0.150$.
4. **Sterility Verification:** Direct inoculation membrane filtration per USP <71> showing no microbial growth after 14 days incubation.

---

## 5. Approvals & 4-Eyes Sign-Off
- **Author:** Senior Formulation Scientist, Bioprocess Engineering
- **Independent QA Reviewer:** Director of Quality Assurance & GxP Compliance

