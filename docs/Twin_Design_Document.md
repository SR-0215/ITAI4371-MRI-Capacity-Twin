# Twin Checkpoint: Brain Tumor MRI Capacity Twin
ITAI 4371 | Midterm Project Checkpoint | Sufyan Rafiq
Files: MRITwin.zip, Screenshot_A_Baseline.png, Screenshot_B_Fault.png, MRI_Scanner_MRI_01.usda, MRI_Scanner_MRI_01.blend, MRI_01_Viewport_Outliner.png, Midterm_Design_Document_Rafiq_Sufyan.pdf

## 1. Target Physical System & Core Inquiry
- **System Scope:** One closed-bore MRI scanner (MRI_01) used for check-up scans of brain tumor patients during treatment. The twin matches each new patient to similar past patients (tumor type, tumor size, treatment) and flags likely non-responders for an early re-scan on the same scanner.
- **Core Inquiry:** If the share of patients flagged for an early re-scan rises from 15% to 30%, does the line waiting for the MRI go above 3 people during a 10-hour day?

## 2. Five-Tier Architecture Specification
- **Physical Asset:** MRI_01 magnet and gantry (2.0 × 1.8 × 2.2 m, 0.70 m bore) with its motorized patient table (2.5 × 0.6 m, 0.9 m high).
- **Sensing Layer:** Check-in and scan start/end timestamps from the scanner console (DICOM Modality Performed Procedure Step), the table position encoder (Sensor_01, shows when a patient is inside the bore), helium level gauge (Sensor_02, scanner availability), and waiting room check-in kiosk counts.
- **Data Pipeline:** Scanner events go over HL7/DICOM to the hospital integration engine, which publishes them on an internal MQTT broker (TLS) as `mri01/events`. Scheduling data comes from the RIS through an HTTPS REST API. The twin subscribes to both.
- **Virtual Model:** AnyLogic discrete-event model MRITwin (Source ×2 → Queue → Service + ResourcePool → Sink) paired with the MRI_01 USD asset, whose prim names (e.g., `Sensor_01_TablePositionEncoder`) match the telemetry topics.
- **Control / Feedback Loop:** Human-in-the-loop. Each morning the twin runs the day's expected arrivals. If the predicted max line is above 3, it alerts the imaging department manager, who opens an evening scan block. The twin never reschedules patients on its own.

## 3. Abstractions & Simplifications
- **Omitted dynamics:** Patient prep (safety screening, changing, contrast IV), no-shows, emergency add-ons, scanner downtime and helium/maintenance events, and different scan lengths per protocol. Patient matching uses three simple facts, not image-based AI.
- **Homogeneous assumptions:** Every patient has the same scan time distribution (uniform 40–50 min). Arrivals are independent uniform intervals (regular scans every 45–65 min; early re-scans every 150–250 min at 15% flagged). One FIFO line, no priority for flagged patients. Response rates per group are estimates, not real hospital data.
- **Parameter rationale (my estimates, minutes):** Scan time uniform(40, 50) covers a brain MRI with contrast plus getting the patient on and off the table. Regular check-ups every 45–65 min fill a 10-hour day with about 10 booked scans for one scanner. Early re-scans every 150–250 min add about 3 a day at the 15% flag rate; doubling the flag rate to 30% doubles that to about 6 a day, uniform(75, 125). One ResourcePool unit = the single MRI_01 scanner. 600 min = one 10-hour day, fixed seed 1 so both runs are comparable.
- **Enterprise requirements:** Live RIS/PACS integration, real historical scan durations to fit distributions, multiple scanners and priority rules, model calibration and version control, role-based access, and an audit log for every alert.

## 4. Empirical Fault Injection Analysis
- **Perturbed Parameter (Surge scenario):** Early re-scan interarrival time on `sourceEarlyRescans`, from uniform(150, 250) min (15% flagged, ~3/day) to uniform(75, 125) min (30% flagged, ~6/day). Nothing else changed. Both runs: 600 min, seed 1.
- **Technical Hypothesis:** The scanner is already busy most of the day at baseline (offered load ≈ 45/55 + 45/200 ≈ 1.04), so adding ~3 more re-scans should push the line above 3 people and add roughly 30–40 minutes to time in system. Utilization will only rise a little, because it is already close to 100%.
- **Quantitative Telemetry (AnyLogic):**

| Metric | Baseline (15%) | Fault (30%) | Change |
|---|---|---|---|
| Average queue length | 0.44 | 1.43 | +0.99 (3.3×) |
| Maximum queue length | 2 | **4** | +2 (crosses 3) |
| MRI utilization | 85.0% | 90.1% | +5.1 pts |
| Mean time in system (min) | 66.2 | 95.7 | +29.5 (+45%) |
| Scans completed | 11 | 12 | +1 |

- **Systems Impact:** Yes, the line goes above 3. With 30% flagged, the waiting line peaked at 4 people and the average line went from 0.44 to 1.43. The root cause is capacity, not a broken step. At baseline the scanner is already busy 85% of the day, so it only has about 90 idle minutes. The surge added 3 more re-scans (5 vs 2), which is roughly 135 minutes of extra scan work. The scanner cannot absorb that, so the extra demand turns into waiting instead of more scans: utilization only rose 5 points, scans completed went up by just 1 (11 → 12), and 4 patients were still in the building at closing time. Patients who finished spent about 30 minutes longer in the system on average. For the imaging manager, this means a 30% flag rate needs an evening block.

## 5. Model Verification & Evaluation
- **Vector: Accuracy.**
- **Verification check:** I built an independent Python Monte Carlo model of the same spec and ran it for 2,000 simulated days per scenario. It gave average queue 0.45 → 1.60, utilization 87% → 90%, time in system 65 → 100 min, and a max line above 3 on 0% → 79% of days. The AnyLogic run (one 10-hour day, seed 1) gave average line 0.44 → 1.43, max line 2 → 4, utilization 85% → 90%, and time in system 66 → 96 min. These are close to the Monte Carlo averages (within about 0.2 people, 2 points of utilization and 4 minutes), and the single AnyLogic day crossing 3 people in the surge matches the Monte Carlo result that this happens on 79% of surge days. Note: the line here counts mriWaitingLine plus the one patient waiting inside mriScan's built-in queue, because AnyLogic does not allow that queue to be 0.
- **Ground-truth audit:** Once connected, I would compare the twin's predicted daily max line and mean wait against the real console timestamps for 30 days. The model passes if the mean wait is within ±10% and the predicted "line > 3" alert matches what actually happened on at least 90% of days. If it drifts, I would refit the scan-time and arrival distributions from the latest month of data.

## 6. Responsible AI & Cyber-Physical Security
- **Data Subject Analysis:** Brain tumor patients (tumor type, size, treatment, predicted response, scan times). That is protected health information under HIPAA. MRI technologists' activity is also captured through console timestamps.
- **Threat Profile:** Telemetry spoofing on the MQTT feed. An attacker who publishes fake "scan complete" events could make the twin under-predict the line, so no evening block is opened and flagged patients wait. There is also a fairness risk: the response groups could flag some patients more often than others for reasons that are not medical.
- **Engineering Safeguards:** Mutual-TLS on the broker with per-device certificates and topic-level ACLs (only the scanner console may publish to `mri01/events`). The twin runs in a separate hospital network segment (zero-trust boundary) with no write path back to the scanner. Patient data is de-identified to a study ID before it reaches the twin, and the data is encrypted at rest (AES-256). Rate-limiting and sanity checks reject impossible events (e.g., a scan shorter than 20 min). Every alert and flag is logged for audit, and flag rates are reviewed by tumor type each quarter for bias.
