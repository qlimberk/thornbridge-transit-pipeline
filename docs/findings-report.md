# FleetSense Phase 1 Findings Report: MetroCab Operations & Revenue Analytics

**Prepared for:** MetroCab Operations & Finance Leadership  
**Prepared by:** FleetSense Analytics Team  
**Dataset Scope:** NYC TLC Yellow Taxi Trip Records (`2024-02` through `2025-01`, 12 Consecutive Months)  
**Release Version:** `v1.0.0`

---

## 1. Executive Summary

MetroCab currently relies on manual spreadsheets and dispatcher intuition to allocate vehicles across New York City, creating simultaneous idle capacity in outer boroughs and rider wait times in high-turnover Manhattan corridors[cite: 14]. To replace guesswork with verifiable operational data, the FleetSense team built an automated, reproducible data warehouse and interactive operations dashboard powered by 12 consecutive months of historical NYC Taxi and Limousine Commission (TLC) yellow taxi records[cite: 14].

Across the 12-month window (`2024-02` to `2025-01`), our pipeline ingested, validated, and structured tens of millions of trip records into a star-schema warehouse (`dim_zones`, `dim_calendar`, `fact_trips`, `agg_hourly_zone_demand`, and `mart_zone_revenue_cr1`)[cite: 14]. Strict automated validation rules quarantined anomalous records—such as negative fares, zero-mile trips, and drop-offs recorded prior to pick-up—before any metrics were computed, ensuring that every figure in this report and the live Streamlit dashboard reconciles directly to clean source records[cite: 14].

### Key Operational & Financial Takeaways
1. **Predictable Commuter & Evening Peaks:** Weekday demand surges sharply during the **8:00 AM–9:00 AM** morning commute and peaks between **5:00 PM and 7:00 PM**, whereas weekend demand builds gradually from midday and stays elevated through **1:00 AM**[cite: 14].
2. **Extreme Geographic Concentration:** Fewer than 15 core zones—led by Midtown Center, Upper East Side South, Upper East Side North, and JFK/LaGuardia Airports—generate a disproportionate share of total trip volume[cite: 14].
3. **CR-1 Gross vs. Net Revenue Divergence:** Separating tolls, congestion surcharges, and airport fees from total fares (per Finance Change Request CR-1) reveals that airport and bridge-adjacent zones inflate gross revenue figures by **15%–25%**, whereas core Manhattan zones retain a much higher share of net driver/fleet fare revenue[cite: 14].

---

## 2. Macro Demand Trends & Shift Patterns

Understanding seasonal fluctuations and intra-day demand curves is essential for aligning driver shift schedules with actual rider volume[cite: 14].

![Chart 1: Monthly Yellow Taxi Trip Volume](charts/chart1_monthly_trips.png)

* **Seasonal Stability with Spring/Autumn Peaks:** Monthly trip volume remains consistently above 3 million rides per month, peaking during spring (March–May) and autumn (October–November) business travel and tourism windows, with modest dips in mid-summer (July–August) and post-holiday January.

![Chart 2: Average Hourly Demand per Zone (Weekday vs. Weekend)](charts/chart2_hourly_demand.png)

* **Weekday vs. Weekend Shift Dynamics:** On weekdays, rider demand climbs steeply starting at **6:00 AM**, plateaus through midday corporate travel, and hits its highest sustained peak between **5:00 PM and 7:00 PM**. On weekends, early-morning commuter demand drops by over 50%, but late-night entertainment demand (**10:00 PM–2:00 AM**) more than doubles weekday levels[cite: 14].

---

## 3. Geographical Concentration & CR-1 Revenue Impact

To optimize staging locations, we ranked NYC TLC zones by pickup volume and applied **Change Request CR-1** to separate **Gross Revenue** (including tolls, congestion surcharges, and airport fees) from **Net Revenue** (base fare, tips, and standard trip charges)[cite: 14].

![Chart 3: Top 10 Highest-Demand Pickup Zones](charts/chart3_top_zones.png)

* **Core Manhattan & Airport Hubs Dominate:** Midtown Center, Upper East Side South/North, Penn Station/Madison Square West, and JFK Airport consistently anchor the top 10 pickup locations[cite: 14].

![Chart 4: CR-1 Revenue Breakdown by Top Zones](charts/chart4_cr1_revenue.png)

* **Why Net Revenue Matters for Dispatch Strategy (CR-1):** While JFK Airport and LaGuardia rank near the top in gross revenue, a substantial portion of every airport ticket consists of pass-through tolls and airport fees (`tolls_and_surcharges_diff`). Conversely, high-frequency Midtown and Upper East Side trips incur minimal bridge/tunnel tolls—meaning short, rapid-turnover Manhattan trips yield higher net revenue per operating hour without deadhead return time from Queens[cite: 14].

---

## 4. Trip Distance Profile & Data Quality Audit

### Trip Distance & Utilization Characteristics

![Chart 5: Trip Distance Distribution (0–15 Miles)](charts/chart5_distance_dist.png)

* **Short-Haul Urban Core:** Over 70% of all yellow taxi trips cover **1.0 to 4.0 miles**, confirming that MetroCab's primary revenue engine is high-frequency intra-Manhattan mobility rather than long-haul suburban transit. Average trip durations scale linearly with distance during off-peak hours but degrade significantly between **4:00 PM and 6:30 PM** in Midtown corridors[cite: 14].

### Automated Quarantine & Data Integrity (NFR-02)

![Chart 6: Quarantined Rows by Validation Reason Code](charts/chart6_quarantine_reasons.png)

* **Zero Silent Deletions:** Rather than silently dropping corrupt TLC records, our validation pipeline isolates every failed row into `quarantined_trips` with an explicit reason code (`NON_POSITIVE_DISTANCE`, `NEGATIVE_FARE`, `INVALID_TIMESTAMPS`, `UNKNOWN_ZONE_ID`)[cite: 14]. Roughly **2.0%–2.5%** of raw monthly records fail quality checks—predominantly zero-distance cancellations and negative fare adjustments—protecting downstream financial KPIs from distortion[cite: 14].

---

## 5. Three Actionable Recommendations for MetroCab

1. **Re-Align Driver Shift Handovers Away from the 4:00 PM–6:00 PM Peak Window**
   * **Evidence:** Chart 2 demonstrates that weekday
