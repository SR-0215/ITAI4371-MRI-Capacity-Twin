# Brain Tumor MRI Capacity Twin

My ITAI 4371 capstone: a small digital twin of one MRI scanner, built to answer one question for one decision-maker.

## The story

Brain tumor patients get check-up MRI scans during treatment. My twin matches each new patient to similar past patients (tumor type, tumor size, treatment). If those patients didn't respond, the new patient is flagged for an **early re-scan** so a treatment that isn't working gets caught sooner.

The catch: early re-scans use the same single scanner. More flags means more load.

**Core question:** if the share of patients flagged for an early re-scan rises from **15% to 30%**, does the line for the MRI go **above 3 people** in a 10-hour day?

**Decision-maker:** the imaging department manager, who can open an evening scan block.

**Answer:** yes. At 30% flagged the line peaks at **4 people**, so the manager should open the evening block.

## Architecture

![Five-stage architecture](architecture/Capstone_Architecture_MRI_Twin.png)

| Stage | What it is |
|---|---|
| 1. Physical asset | MRI_01 closed-bore scanner (2.0 × 1.8 × 2.2 m housing, 0.70 m bore) and its motorized table (2.5 × 0.6 m, 0.9 m high) |
| 2. Sensors | Scanner console scan start/complete (DICOM MPPS), `Sensor_01_TablePositionEncoder`, `Sensor_02_HeliumLevelGauge`, check-in kiosk |
| 3. Data pipeline | HL7 / DICOM → hospital integration engine → MQTT broker over mTLS, topic `mri01/events`; RIS schedule over HTTPS REST |
| 4. Virtual model | Patient-matching twin check, AnyLogic MRITwin model, USD asset MRI_01 |
| 5. Feedback | Alert to the imaging manager, who decides on an evening block. Human-in-the-loop, no write path back to the scanner |

The diagram source is [`architecture/Capstone_Architecture_MRI_Twin.drawio`](architecture/Capstone_Architecture_MRI_Twin.drawio) (opens in draw.io / diagrams.net). `build_architecture.py` regenerates the .drawio, .svg and .png from one layout table.

## Results (AnyLogic, one 600-minute day, seed 1)

The only change between runs is how often early re-scans arrive: uniform(150, 250) min at 15% flagged vs uniform(75, 125) min at 30%.

| Metric | Baseline (15%) | Fault (30%) |
|---|---|---|
| Max waiting line | 2 | **4** |
| Average waiting line | 0.437 | 1.432 |
| Scanner utilization | 0.85 | 0.901 |
| Mean time in system | 66.2 min | 95.7 min |
| Scans completed | 11 | 12 |

The scanner is already 85% busy at baseline, so it can't absorb the extra re-scans. The extra demand turns into waiting instead of more scans. Full numbers: [`anylogic/anylogic_metrics.txt`](anylogic/anylogic_metrics.txt).

| Baseline (15%) | Fault (30%) |
|---|---|
| ![Baseline](anylogic/screenshots/Screenshot_A_Baseline.png) | ![Fault](anylogic/screenshots/Screenshot_B_Fault.png) |

The "line" counts `mriWaitingLine` plus the one slot inside `mriScan`'s built-in queue, because AnyLogic doesn't allow that queue to have capacity 0.

## How to open the model and the asset

**AnyLogic model.** Open `anylogic/MRITwin/MRITwin.alp` in AnyLogic 8 (I used 8.9.10 PLE) and run the Simulation experiment. To switch scenarios, change the interarrival time on `sourceEarlyRescans` between `uniform(150, 250)` and `uniform(75, 125)`.

**USD asset.** `usd/MRI_Scanner_MRI_01.usda` opens in any USD viewer (usdview, NVIDIA Omniverse, Blender's USD import). It uses `metersPerUnit = 1` and `upAxis = "Z"`, so it loads at real size. Prims are named by what they are (`Gantry_Assembly`, `PatientTable_Assembly`, `Sensor_Assembly/Sensor_01_TablePositionEncoder`, ...), and the sensor names match the telemetry sources.

```usda
def Xform "Sensor_Assembly" {
    def Xform "Sensor_01_TablePositionEncoder" {
        double3 xformOp:translate = (0.27, -1.35, 0.80)
        def Mesh "Sensor_01_TablePositionEncoder" { ... }
    }
    def Xform "Sensor_02_HeliumLevelGauge" { ... }
}
```

**Blender.** `usd/MRI_Scanner_MRI_01.blend` is the source scene. The build scripts in `usd/scripts/` rebuild it from scratch:

```bash
blender --background --python usd/scripts/build_mri_asset.py -- MRI_Scanner_MRI_01.blend MRI_Scanner_MRI_01.usda
```

`render_seed.py` makes the room render used in Lab 5, and `viewport_screenshot.py` takes the viewport/outliner screenshot.

## Verification (accuracy vector)

**Sanity checks (passed).** Patients in = finished + still inside (12 = 11 + 1 at baseline, 16 = 12 + 4 in the surge). Busy time ÷ a 45-min average scan matches scans done (510 min ≈ 11, 541 min ≈ 12). A hand calculation put demand at about 104% of one scanner, so a line was expected.

One seeded AnyLogic day is one sample, so I wrote a separate Monte Carlo model of the same spec in plain Python ([`verification/monte_carlo_check.py`](verification/monte_carlo_check.py)) and ran 2,000 days per scenario.

| Metric (15% → 30%) | AnyLogic, 1 day | Monte Carlo, 2,000 days |
|---|---|---|
| Time in system | 66 → 96 min | 65 → 100 min |
| Utilization | 85% → 90% | 87% → 90% |
| Average line | 0.44 → 1.43 | 0.45 → 1.60 |
| Max line above 3 | no → yes (4) | 0% → 79% of days |

The two models agree closely, and the Monte Carlo shows the AnyLogic surge day is a typical one: the line crosses 3 on most 30% days and never at 15%. (My midterm run reported 79%. Re-running this script with seed 1 prints 78%, which is within sampling noise for 2,000 days. See `verification/monte_carlo_output.txt`.)

```bash
python3 verification/monte_carlo_check.py
```

**Ground-truth audit plan.** Once the twin is connected, compare its predicted daily max line and mean wait against 30 days of real console timestamps. It passes if the mean wait is within ±10% and the "line > 3" alert matches what happened on at least 90% of days. If it drifts, refit the scan-time and arrival distributions from the latest month.

**Limits.** Scan times and arrival rates are my estimates, not hospital data. The model leaves out patient prep, no-shows, emergency add-ons and scanner downtime. There's one FIFO line with no priority for flagged patients. Patient matching uses three simple facts, not image-based AI.

## Responsible AI summary

Full 1-pager: [`docs/Capstone_Responsible_AI_Rafiq_Sufyan.pdf`](docs/Capstone_Responsible_AI_Rafiq_Sufyan.pdf)

- **Data subjects.** Patients' tumor type, size, treatment and scan times are PHI under HIPAA, and the "likely non-responder" flag is itself sensitive. Technologists show up in console timestamps, so the twin only reports scanner totals, never per person.
- **Main threat.** Spoofed telemetry on `mri01/events`. Fake "scan complete" events would make the twin predict a line of 2 instead of 4, so no alert fires and flagged patients wait.
- **Safeguards.** mTLS with per-device certificates and topic ACLs, a separate network segment with no write path back to the scanner or RIS, sanity checks (reject scans under 20 min, cross-check the table encoder), de-identified study IDs, AES-256 at rest, audit logs, and a quarterly bias review of flag rates by tumor type.
- **Human in the loop.** The twin only advises. The manager makes the call.

## Optional extension: generated edge cases (Lab 5)

I used NVIDIA Cosmos to generate edge cases from a render of MRI_01: night lighting, a crowded room, and a contrast spill. Prompts are in [`cosmos_lab5/Lab5_Prompts.txt`](cosmos_lab5/Lab5_Prompts.txt), keyframes in `cosmos_lab5/images/`, write-up in the Lab 5 PDF. It was fast, but the outputs weren't trustworthy (7 people when I asked for 5, and the table encoder disappeared in the spill scene), so every generated frame would need a geometry check against the USD asset first.

## Roadmap

1. Live RIS / PACS feed instead of fixed estimates
2. Real scan-time data from console timestamps, then the 30-day audit
3. Multiple scanners and a priority rule for flagged patients
4. Optional: Cosmos edge cases with a USD geometry gate

## Repo layout

```
architecture/   diagram (.drawio, .png, .svg) and the script that builds it
anylogic/       MRITwin AnyLogic model, metrics, baseline/fault screenshots
usd/            MRI_01 .usda and .blend, outliner screenshot, Blender build scripts
verification/   Python Monte Carlo check and its output
cosmos_lab5/    Lab 5 prompts, seed render, Cosmos keyframes, write-up
docs/           slides, Responsible AI 1-pager, twin design document
```

## Data note

No patient data is in this repo. All model inputs are estimated distributions, and the images are renders of my own 3D model or generated from them.

Sufyan Rafiq · ITAI 4371 · 2026
