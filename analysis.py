"""Contrastar manufactura a precios corrientes y auditar el enlace laboral."""
from pathlib import Path
import pandas as pd
import numpy as np
import html
import os

# 1. Fuentes y conceptos. Nunca mezclar dólares constantes y corrientes.
base = Path(__file__).resolve().parent
excel = os.getenv("AMA_XLSX")
salida = base / ("results_ama" if excel else "results")
salida.mkdir(exist_ok=True)
if not (salida / ".gitignore").exists():
    (salida / ".gitignore").write_text("*\n")
url = base / "undata_value_added.csv"
url_u = base / "unido_manufacturing.csv"
url_i = base / "ilostat_employment.csv"
keys = ["id", "year"]
a = pd.read_csv(url, float_precision="round_trip")
# Normalizar etiquetas para enlazar con los nombres históricos del panel.
nombres = {156: 'China',
 180: 'D.R. of the Congo',
 364: 'Iran (Islamic Republic of)',
 408: 'D.P.R. of Korea',
 418: "Lao People's DR",
 446: 'China, Macao SAR',
 583: 'Micronesia (FS of)',
 670: 'St. Vincent and the Grenadines',
 736: 'Sudan (Former)',
 748: 'Eswatini',
 807: 'North Macedonia',
 826: 'United Kingdom',
 835: 'U.R. of Tanzania: Mainland',
 836: 'Zanzibar'}
a["country"] = a.id.map(nombres).fillna(a.country)
# Mantener los años sin datos contables para poder cotejar el empleo.
grid = a[["id", "country"]].drop_duplicates().merge(
    pd.DataFrame({"year": range(2005, 2025)}), how="cross")
a = grid.merge(a, on=["id", "country", "year"], how="left", validate="1:1")
if excel:
    a = pd.read_excel(excel,header=2)
    conceptos = {"Manufacturing (ISIC D)":"mva_un","Total Value Added":"va_un"}
    a = a[a.IndicatorName.isin(conceptos)].rename(columns={"CountryID":"id","Country":"country"})
    a["series"] = a.IndicatorName.map(conceptos)
    a = a.melt(id_vars=["id","country","series"], value_vars=list(range(2005,2025)), var_name="year")
    a = a.pivot(index=["id","country","year"],columns="series",values="value").reset_index()
    a["year"] = a.year.astype(int)
    print("Fuente: AMA local")
else:
    print("Fuente: UNdata")
assert not a.duplicated(keys).any()
u = pd.read_csv(url_u)
u = u[u.VariableCode.eq("MvaCud") & u.Year.between(2005,2024)]
u = u.rename(columns={"CountryCode":"id","Year":"year","Value":"mva_unido","Country":"unido_name"})
u = u[keys+["mva_unido","unido_name"]]
i = pd.read_csv(url_i)
i = i[i["sex.label"].eq("Total") & i.time.between(2005,2024)].copy()
i["series"] = i["classif1.label"].map({
    "Economic activity (Broad sector): Total":"employment",
    "Economic activity (Aggregate): Mining and quarrying; Electricity, gas and water supply":"utilities_mining"})
i = i[i.series.notna()].rename(columns={"time":"year","ref_area.label":"label"})
i = i.pivot(index=["label","year"],columns="series",values="obs_value").reset_index()
# 2. Enlazar nombres sin recurrir a coincidencias aproximadas.
alias = {"Bolivia, Plurinational State of":"Bolivia (Plurinational State of)",
         "Congo, Democratic Republic of the":"D.R. of the Congo","Cape Verde":"Cabo Verde",
         "United Kingdom of Great Britain and Northern Ireland":"United Kingdom",
         "United States of America":"United States","Hong Kong, China":"China, Hong Kong SAR",
         "Iran, Islamic Republic of":"Iran (Islamic Republic of)",
         "Lao People's Democratic Republic":"Lao People's DR",
         "Korea, Democratic People's Republic of":"D.P.R. of Korea",
         "Palestine, State of":"State of Palestine","Saint Vincent and the Grenadines":"St. Vincent and the Grenadines",
         "Venezuela, Bolivarian Republic of":"Venezuela (Bolivarian Republic of)"}
i["country"] = i.label.map(html.unescape).replace(alias)
i.loc[~i.country.isin(a.country),["label","country"]].drop_duplicates().to_csv(salida/"unlinked_labels.csv",index=False)
panel = a.merge(u,on=keys,how="outer",validate="1:1",indicator="accounts_link")
panel = panel.merge(i,on=["country","year"],how="left",validate="m:1",indicator="employment_link")
for col in ["mva_un","mva_unido","va_un","employment","utilities_mining"]:
    panel[col] = pd.to_numeric(panel[col],errors="coerce")

# 3. Comparar importes equivalentes. Mantener aparte las participaciones laborales.
denom = panel.mva_un.abs()+panel.mva_unido.abs()
panel["symmetric_gap_pct"] = 200*(panel.mva_un - panel.mva_unido).abs()/denom.replace(0,np.nan)
panel["manufacturing_share"] = panel.mva_un/panel.va_un.where(panel.va_un.gt(0))
panel["employment_share"] = panel.utilities_mining/panel.employment.where(panel.employment.gt(0))
panel["valid_jobs"] = panel.employment_share.between(0,1)
panel["valid_va"] = panel.manufacturing_share.between(0,1)
panel.to_csv(salida/"comparison.csv",index=False)
gap = panel.symmetric_gap_pct.dropna()
assert len(gap)>0 and gap.between(0,200.00001).all() and not panel.duplicated(keys).any()
yearly = panel.groupby("year").agg(pairs=("symmetric_gap_pct","count"),median_gap=("symmetric_gap_pct","median"),
                                    valid_employment=("valid_jobs","sum"),valid_output=("valid_va","sum"))
yearly.to_csv(salida/"yearly.csv")
print("Matches, median gap, gaps >1%, valid jobs, valid VA:",len(gap),gap.median(),gap.gt(1).sum(),panel.valid_jobs.sum(),panel.valid_va.sum())
print(panel.accounts_link.value_counts(),panel.employment_link.value_counts())

# 4. Descomposición exacta del cambio en manufactura nominal entre extremos.
# M = s * V. La fórmula de puntos medios reparte el término de interacción.
cols = ["id","country","mva_un","va_un","manufacturing_share","employment_share"]
pares = panel[panel.valid_jobs & panel.valid_va]
inicio = pares.loc[pares.year.eq(2005),cols]
fin = pares.loc[pares.year.eq(2024),cols]
cambio = inicio.merge(fin,on=["id","country"],suffixes=("_0","_1"),validate="1:1")
s0, s1 = cambio.manufacturing_share_0, cambio.manufacturing_share_1
v0, v1 = cambio.va_un_0, cambio.va_un_1
cambio["scale_usd"] = (s0+s1)/2 * (v1-v0)
cambio["composition_usd"] = (v0+v1)/2 * (s1-s0)
cambio["change_usd"] = cambio.mva_un_1 - cambio.mva_un_0
cambio["share_change_pp"] = 100*(s1-s0)
assert len(cambio)>0
np.testing.assert_allclose(cambio.scale_usd+cambio.composition_usd,cambio.change_usd,atol=.01,rtol=1e-10)
cambio.to_csv(salida/"decomposition.csv",index=False)
print("Países con ambos extremos:",len(cambio),"Aumenta el valor y cae la participación:",
      (cambio.change_usd.gt(0) & cambio.share_change_pp.lt(0)).sum())
actual = (len(gap), int(panel.valid_jobs.sum()), len(cambio),
          int((cambio.change_usd.gt(0) & cambio.share_change_pp.lt(0)).sum()))
expected = (4184 if excel else 4180, 3631, 177, 111)
if actual != expected:
    print("Revisa la edición de las fuentes. Referencia:", expected, "Actual:", actual)
