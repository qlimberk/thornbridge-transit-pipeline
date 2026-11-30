\# Change Request CR-1: Impact Estimate & Design Note

- \*\*Issued:\*\* 22 Nov 2026

- \*\*Target Completion:\*\* 27 Nov 2026

- \*\*Request Summary:\*\* Report revenue both with and without tolls and surcharges, including the difference per zone.


\#\# 1. What Changes

- \*\*Warehouse Layer (\`src/warehouse.sql\`):\*\*

  - \`fact\_trips\`: Add \`revenue\_excl\_tolls\_surcharges\` defined as \`total\_amount - COALESCE(tolls\_amount, 0) - COALESCE(congestion\_surcharge, 0) - COALESCE(airport\_fee, 0)\`.

  - \`agg\_hourly\_zone\_demand\`: Add \`total\_revenue\_excl\_tolls\_surcharges\` alongside \`total\_revenue\`.

  - \`mart\_zone\_revenue\_cr1\` (New Analytical View/Table): Aggregate total trips, gross revenue (with tolls/surcharges), net revenue (without tolls/surcharges), and the exact dollar/percentage difference per pickup zone (\`LocationID\`, \`Borough\`, \`Zone\`).

- \*\*Testing (\`tests/test\_pipeline.py\`):\*\*

  - Add unit test assertions verifying that \`gross\_revenue - net\_revenue == tolls\_and\_surcharges\_diff\` across zones and handling \`NULL\` surcharge columns safely.

- \*\*Dashboard Layer (\`src/app.py\` - Week 4 integration):\*\*

  - Expose a toggle or side-by-side comparison in the Executive Overview and Geographical Demand views showing gross vs. net revenue and surcharge impact by zone.


\#\# 2. Effort Estimate

- \*\*SQL & Warehouse Schema Updates:\*\* ~1.5 hours (updating fact/aggregate models and building the zone-level CR-1 summary table).

- \*\*Unit Testing & CI Verification:\*\* ~1 hour (writing automated assertions for edge cases such as null surcharges or zero-toll zones).

- \*\*Documentation & Data Dictionary Update:\*\* ~0.5 hours.

- \*\*Total Estimated Effort:\*\* \*\*3.0 engineering hours\*\* (low-to-moderate effort, as raw surcharge and toll columns already exist in \`clean\_trips\`).


\#\# 3. Risks & Mitigations

- \*\*Schema Consistency Across 2024–2025 Months (Low-Medium Risk):\*\* TLC Parquet files occasionally contain \`NULL\` values in \`congestion\_surcharge\` or \`airport\_fee\` (or column name casing variations). \*Mitigation:\* Wrap all subtracted fee components in \`COALESCE(..., 0)\` so valid revenue is never nullified.

- \*\*Metric Drift Across Dashboard Pages (Low Risk):\*\* Calculating net revenue separately in Python/Streamlit could cause discrepancies between summary cards and zone tables. \*Mitigation:\* Centralize the calculation inside \`src/warehouse.sql\` (\`fact\_trips\` and \`mart\_zone\_revenue\_cr1\`) as the single source of truth.

- \*\*Query Latency (Low Risk):\*\* Recomputing zone differences on the fly across ~40M+ annual rows could exceed the \<2s dashboard response target. \*Mitigation:\* Pre-materialize \`mart\_zone\_revenue\_cr1\` during \`make build\`.
