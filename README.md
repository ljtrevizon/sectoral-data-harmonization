# Manufacturing can grow while its economic share falls

A higher manufacturing value in current US dollars can coincide with a declining share of value added. This project separates two accounting contributions and audits how country identifiers and sector definitions affect the comparison.

![Endpoint comparison across 177 economies](sector_finding.svg)

## Empirical run · 2005–2024

In **111 of 177 economies** with valid output and employment shares at both endpoints, nominal manufacturing value added increased while its share of total value added fell. The endpoint filter defines the comparison sample. It does not require a complete annual history. The other 66 economies include multiple patterns.

Across 4,180 matched manufacturing observations, UNdata and UNIDO current-dollar values agreed to numerical precision. Agreement checks that the series were extracted consistently. Shared underlying sources can explain such close agreement. The employment join yielded 3,631 valid economy-years.

## Accounting and validation

Let M denote manufacturing value added, V total value added, and s = M/V. For two dates, the exact midpoint decomposition is

$$
M_1-M_0 = (V_1-V_0)(s_1+s_0)/2 + (s_1-s_0)(V_1+V_0)/2.
$$

The first contribution measures nominal scale and the second composition. The script checks that their sum recovers the observed change. Exchange rates and prices affect current-dollar values. Neither term identifies real output growth or causality.

Use numeric country IDs for the accounts and an explicit label crosswalk for employment. Preserve unmatched observations. The source comparison uses twice the absolute gap divided by the sum of absolute values, expressed as a percentage. The zero-zero case is undefined. ILO employment covers mining and utilities, a different sector from manufacturing. Its share is a separate coverage check. It is never used as the denominator of manufacturing productivity.

## Reproduce the analysis

Keep the files together at the repository root. Tested with Python 3.12. From a clean environment run

```bash
python -m pip install -r requirements-sector.txt
python sector_analysis.py
```

After installation the analysis runs offline. Inspect `results/comparison.csv` for source matches, `yearly.csv` for coverage, `unlinked_labels.csv` for unmatched employment labels including aggregates, and `decomposition.csv` for the 177 endpoint observations. Only observed values enter the ratios. The grid retains missing years so employment coverage can be checked independently.

### Validation against the UNSD AMA workbook

The UNdata download on 26 December 2026 yielded 4,242 economy-years with both indicators. All shared values agreed to within USD 0.04. Six historical economy-years were absent from UNdata, covering the former Netherlands Antilles (2010–2012) and former Sudan (2008–2010). None was filled from another source. Four had a matching manufacturing observation in UNIDO.

| Check | Included UNdata extract | AMA workbook |
|---|---:|---:|
| Matched nonmissing manufacturing pairs with defined gap | 4,180 | 4,184 |
| Valid employment shares | 3,631 | 3,631 |
| Economies retained at both endpoints | 177 | 177 |
| Nominal increase with falling share | 111 | 111 |

All 177 classifications agreed individually. The workbook includes empty rows for historical territories. To reproduce the workbook comparison, set the environment variable `AMA_XLSX` to the path of the original [UNSD AMA](https://unstats.un.org/unsd/snaama/Downloads) current USD country workbook, then rerun with the included CSVs. Results go to `results_ama/`. Unset the variable to return to UNdata.

## Sources and reuse

| File | Source and transformation |
|---|---|
| undata_value_added.csv | [UNdata, UNSD National Accounts Estimates of Main Aggregates](https://data.un.org/legacy/Handlers/DownloadHandler.ashx?DataFilter=grID:201;currID:USD;pcFlag:0&DataMartId=SNAAMA&Format=csv&c=1,2,3,5,6). Current USD, 2005–2024. Manufacturing (ISIC D) and Total Value Added pivoted by area code and year. [Credit UNdata on redistribution](https://data.un.org/Host.aspx?Content=UNdataUse). |
| unido_manufacturing.csv | [UNIDO Statistics Portal](https://stat.unido.org/), National Accounts data, current USD MvaCud, 2005–2024, 4,204 rows. [UNIDO terms](https://stat.unido.org/terms-and-conditions). Retain source acknowledgment in downstream uses. |
| ilostat_employment.csv | International Labour Organization, [ILOSTAT](https://ilostat.ilo.org/data/), EMP_2EMP_SEX_ECO_NB_A, November 2025 modelled estimates in thousands. Filtered to total sex, total employment and the mining and utilities aggregate, 2005–2024. [ILO data terms](https://www.ilo.org/rights-and-permissions). |

The UNIDO and ILO extracts are shared under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit the sources, retain license links and identify further changes.

The analysis is independent. The institutions do not endorse it. Code and documentation were prepared with AI assistance.
