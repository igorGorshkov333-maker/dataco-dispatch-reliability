# DataCo Dispatch Reliability

## How late does DataCo actually ship? A dispatch-timing check

This repository measures dispatch delay across 62,897 eligible DataCo v5 orders. It is independent work, not a client engagement, and it covers order to shipment only, not delivery to the customer. 36,048 orders, or 57.31%, shipped later than planned. Among the late ones the mean delay was 1.62 days. The pipeline runs CSV → Python checks → SQLite at order level → SQL report. Two loads into a single on-disk database produced identical rows and metrics, an independent CSV calculation matched, and four tests passed.

[Read the one-page report](Dispatch_Report.pdf) · [See the verification output](Verification.json)

This standalone addition uses Python 3.11+ and SQLite. No paid services are required.
PostgreSQL and a live Metabase dashboard are not part of this verified release.

## Reproduce

1. Download **DataCoSupplyChainDataset.csv** from [DataCo v5](https://doi.org/10.17632/8gx2fvg2k6.5).
   Verify SHA-256 `fa6d022ed437155e1a2f0378710602848703c8a7f203f7ff5d77805bf8480aa6`.
2. Run `python3 -m unittest -v` and `python3 verify.py DataCoSupplyChainDataset.csv > Verification.json`.
   The verifier creates a fresh disk-backed database and reloads the same source into it. It compares all order rows (deterministic SHA-256), counts, totals, and SQL breakdowns, then reconciles key figures to a separate CSV calculation.
3. For an inspectable database run `python3 load.py DataCoSupplyChainDataset.csv freight-dataco.sqlite`.
   Use a new dedicated file; the loader refreshes this project's orders and exceptions as a full snapshot in one transaction. Repeating the command must return `(62897, 36048, 58330, 57.31)`. Use the supplied SQL against that file.
4. To regenerate the PDF: install ReportLab, then run `python3 report.py Verification.json`.

## Rules

- One row per order after validating unique item IDs, agreement among item rows and the order-to-shipment date interval. The `exceptions` table lists rejected rows and reasons.
- Analysis uses orders outside CANCELED / SUSPECTED_FRAUD and excludes Shipping canceled. The seed includes 1,367 CANCELED orders and 1,488 SUSPECTED_FRAUD orders with shipping canceled. Delays use actual days minus planned days, not the source risk flag.
- 65,752 orders, 62,897 eligible, 36,048 late and 58,330 positive days over plan. Percentages use eligible distinct orders; mean delay uses only late orders.
- The measure is dispatch, not delivery to customers. The dataset does not identify causes. Monthly mix and item coverage shift after September 2017; do not infer a change in performance from the unadjusted overall monthly rate.
- Outputs contain no raw CSV, customer names, contacts or addresses.

Source: Constante, Fabian; Silva, Fernando; Pereira, António (2019), DataCo SMART SUPPLY CHAIN FOR BIG DATA ANALYSIS v5, Mendeley Data, DOI 10.17632/8gx2fvg2k6.5, CC BY 4.0. Metrics and reports are derived from the source.
