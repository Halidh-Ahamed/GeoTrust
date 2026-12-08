# Diagrams

Editable Mermaid sources (`*.mmd`). GitHub renders the blocks below directly; to edit, change the `.mmd` file and paste it here, or open it in https://mermaid.live. They describe the method as run; they do not add results.

## 1. Overall research pipeline

Source: [`01_overall_pipeline.mmd`](01_overall_pipeline.mmd)

```mermaid
flowchart TB
    subgraph DATA["Evaluation data (not in git)"]
        K["Khartoum<br/>SpaceNet AOI_5<br/>60 chips"]
        P["Paris<br/>SpaceNet AOI_3<br/>100 chips"]
        H["HOT clean five<br/>fAIr test split<br/>5 projects"]
        M["Mozambique<br/>HOT project 18515<br/>sensitivity only"]
    end
    MODEL["fAIr dinov3s-buildings<br/>ONNX, CPU, catalogue defaults<br/>(unchanged)"]
    DATA --> MODEL
    MODEL --> POLY["Predicted building polygons<br/>+ per-polygon confidence<br/>+ 10 geometry/probability features"]
    POLY --> MATCH["Match to reference outlines<br/>Hungarian, IoU ≥ 0.5<br/>→ correct / incorrect<br/>→ error category"]
    MATCH --> SPLIT["Spatial split<br/>(Amendment 01)<br/>strips / blocks + buffer"]
    SPLIT --> CAL["Calibrators<br/>raw · Platt · isotonic ·<br/>temperature · 11-feature LR"]
    CAL --> EVAL["Evaluation<br/>ECE · Brier · AUROC<br/>cluster bootstrap"]
    EVAL --> E1["E1 within-region"]
    EVAL --> E2["E2 cross-region transfer"]
    EVAL --> E3["E3 few-shot"]
    EVAL --> E4["E4 review order (simulated)"]
    MATCH --> E5["E5 error categories"]
    E5 --> AUD["Human audit<br/>120 crops, single rater"]
    PRE["Pre-registration (frozen)<br/>+ Amendment 01 (frozen)"] -. fixes criteria P1–P5, S1–S4 .-> EVAL
    PRE -. fixes protocol .-> AUD
```

## 2. fAIr model inference (as used here)

Source: [`02_fair_inference.mmd`](02_fair_inference.mmd)

```mermaid
flowchart TB
    IMG["Image chip / HOT tile mosaic<br/>(16-bit SpaceNet → 8-bit by per-band 2–98 % stretch)"]
    NORM["Normalise with HOT_MEAN / HOT_STD"]
    SW["Sliding-window ONNX inference<br/>stride 256 (dinov3_hot.serve)"]
    subgraph NET["dinov3s_buildings.onnx (single file)"]
        ENC["DINOv3 ViT-S/16 encoder<br/>LVD-1689M pretraining, frozen"]
        DEC["UperNet-style decoder<br/>(HOT-trained)"]
        ENC --> DEC
        DEC --> HM["mask probability"]
        DEC --> HB["boundary map"]
        DEC --> HD["distance map"]
    end
    IMG --> NORM --> SW --> NET
    HM & HB & HD --> WS["Instance separation<br/>watershed on distance (h-maxima 0.2,<br/>seed min distance 6, threshold 0.4371)"]
    WS --> VEC["Vectorise + simplify + regularise<br/>(Douglas–Peucker / minimum bounding rectangle,<br/>min area 2.65 m²)"]
    VEC --> OUT["Polygon + confidence = mean mask probability<br/>inside the instance"]
    WS --> ST["Per-instance statistics<br/>prob std / min / p10 / share > 0.9,<br/>boundary mean, distance max / mean, size"]
    ST --> OUT
    NOTE["Upstream code is imported from a local clone at run time.<br/>Nothing in the HOT repositories is modified or copied."]
    NOTE -.- SW
```

## 3. Calibration workflow

Source: [`03_calibration_workflow.mmd`](03_calibration_workflow.mmd)

```mermaid
flowchart TB
    SRC["Source region polygons<br/>(confidence, features, correct?)"]
    DST["Destination region polygons"]
    subgraph FIT["Fit on source labels only"]
        PL["Platt: logistic regression on logit(confidence)"]
        ISO["Isotonic regression on confidence"]
        TS["Temperature scaling (no bias term)"]
        FLR["11-feature logistic regression"]
    end
    SRC --> FIT
    FIT --> APPLY["Apply to destination polygons"]
    DST --> APPLY
    APPLY --> MET["Metrics on destination evaluation set"]
    MET --> CALQ["Calibration: ECE (10 equal-width bins, primary),<br/>equal-mass ECE, Brier + reliability term"]
    MET --> RANKQ["Ranking: AUROC for correct vs incorrect"]
    CALQ & RANKQ --> BOOT["95 % cluster bootstrap over spatial units<br/>(2,000 resamples, seed 0; HOT stratified by project)"]
    LOCAL["Local reference: Platt fitted on spatially separated<br/>destination data (cross-fitted over strips)"] --> MET
    FS["Few-shot: source Platt + local intercept,<br/>or local Platt, on n = 25…200 local polygons"] --> MET
    WARN["Monotone maps (Platt, temperature) cannot change ranking.<br/>Calibration ≠ ranking: reported separately."]
    WARN -.- RANKQ
```

## 4. Spatial evaluation design

Source: [`04_spatial_evaluation.mmd`](04_spatial_evaluation.mmd)

```mermaid
flowchart TB
    subgraph KP["Khartoum and Paris (Amendment 01)"]
        CELLS["1 km grid cells"] --> STRIPS["3 balanced strips by polygon count<br/>West→east (primary) · South→north (robustness, never pooled)"]
        STRIPS --> CF["For each evaluation strip:<br/>calibration pool = cells at Chebyshev distance ≥ 2<br/>from every evaluation cell"]
        CF --> XF["E1: cross-fitted over the 3 strips<br/>E2/E4: evaluate on all polygons (source data is another city)"]
    end
    subgraph HM["HOT and Mozambique (pre-registered)"]
        BLK["Blocks of 4×4 tiles<br/>(HOT: 33 blocks in 5 projects)"] --> PART["5 random block partitions, same buffer rule"]
        PART --> P0["Partition 0 = analysis set"]
        PART --> P14["Partitions 1–4 = few-shot sensitivity only"]
    end
    CHECK["Separation check (counts only, before any outcome):<br/>all 22 partitions pass; brute-force distance check agrees"]
    XF --> CHECK
    P0 --> CHECK
    WHY["Why: the pre-registered random-cell split left Paris with<br/>0 calibration polygons. It was replaced by an approved, frozen<br/>amendment before outcomes were computed. Buffer not weakened."]
    WHY -.- STRIPS
```

## 5. Review prioritisation (simulation)

Source: [`05_review_prioritisation.mmd`](05_review_prioritisation.mmd)

```mermaid
flowchart LR
    Q["All predicted polygons<br/>in the destination region"] --> ORD{"Order the review queue by"}
    ORD --> R1["lowest raw confidence first"]
    ORD --> R2["lowest Platt score first<br/>(identical order: Platt is monotone, τ = 1)"]
    ORD --> R3["lowest 11-feature score first"]
    ORD --> RND["random order (1,000 shuffles)"]
    ORD --> ORC["oracle (all errors first)"]
    R1 & R2 & R3 & RND & ORC --> CNT["Count incorrect polygons found<br/>after reviewing 5 %, 10 %, 25 %, 50 %<br/>(using reference labels)"]
    CNT --> P5["P5: does lowest-confidence-first beat<br/>the random 97.5th percentile?"]
    CNT --> P4["P4: does the feature model rank errors<br/>better than raw confidence?"]
    LIM["Simulation on existing labels only.<br/>Not a measure of mapper time or workload.<br/>High-confidence polygons are still reviewed —<br/>nothing is accepted automatically."]
    LIM -.- CNT
```

## 6. Human audit process

Source: [`06_human_audit.mmd`](06_human_audit.mmd)

```mermaid
flowchart TB
    CAT["Geometric error category per polygon<br/>correct · fragment/merge · background"] --> MAP["Mapped to an implied mapper action<br/>accept · edit · delete"]
    MAP --> SAMP["Stratified sample: 120 crops<br/>40 per action × 40 per dataset (K, P, HOT)"]
    SAMP --> CROPS["Crops rendered from imagery + predicted outline<br/>Answer key written to audit_key.csv (sealed until the labels were hashed)"]
    CROPS --> PAGE["Labelling page built from crops only<br/>(cannot reveal the key)"]
    PAGE --> HUM["Human rater (Halidh) labels each crop<br/>accept / edit / delete / can't tell"]
    DECL["Single-rater fallback declared<br/>2026-12-08 10:04 UTC (Amendment 01 §7a)<br/>→ no inter-rater κ"] -.- HUM
    HUM --> HASH["Labels file hashed (SHA-256) and stored read-only<br/>BEFORE the answer key is read"]
    HASH --> KEY["Read answer key"]
    KEY --> KAPPA["Cohen's κ (rule vs rater), can't-tell excluded<br/>+ worst case: can't-tell = disagreement<br/>stratified bootstrap CI"]
    KAPPA --> S3{"S3: κ ≥ 0.6 and<br/>≤ 20 % can't tell?"}
    S3 --> RES["Result: κ 0.4445 [0.3201, 0.56], 11.7 % can't tell<br/>→ S3 FAIL"]
```
