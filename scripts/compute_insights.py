"""
Computes the numbers that the Power BI dashboard should show, so the
dashboard can be cross-checked after it is built (and so the insights in
the README are real, not guessed).  Output: ../docs/expected_kpis.md
"""
import os
import pandas as pd

D = os.path.join(os.path.dirname(__file__), "..", "data")
f = pd.concat([pd.read_csv(os.path.join(D, f"FactSales_{y}.csv"), parse_dates=["OrderDate", "ShipDate"]) for y in (2024, 2025)], ignore_index=True)
p = pd.read_csv(os.path.join(D, "DimProduct.csv"))
c = pd.read_csv(os.path.join(D, "DimCustomer.csv"))
r = pd.read_csv(os.path.join(D, "Returns.csv"))
t = pd.read_csv(os.path.join(D, "SalesTargets.csv"), parse_dates=["MonthStart"])

f = f.merge(p[["ProductID", "Category", "SubCategory", "ProductName"]], on="ProductID").merge(c[["CustomerID", "Segment"]], on="CustomerID")
f["Year"] = f.OrderDate.dt.year
f["Returned"] = f.set_index(["OrderID", "OrderLine"]).index.isin(r.set_index(["OrderID", "OrderLine"]).index)

lines = []
def out(s=""):
    lines.append(s)

def cr(x):  # rupees -> crore / lakh text
    return f"₹{x/1e7:.2f} Cr" if x >= 1e7 else f"₹{x/1e5:.1f} L"

y = f.groupby("Year").agg(Sales=("SalesAmount", "sum"), Profit=("Profit", "sum"), Orders=("OrderID", "nunique"),
                          Units=("Quantity", "sum"), Customers=("CustomerID", "nunique"))
y["Margin%"] = 100 * y.Profit / y.Sales
y["AOV"] = y.Sales / y.Orders
out("# Expected KPI values (use these to check your Power BI visuals)\n")
out("## Yearly KPIs\n")
out("| Year | Total Sales | Total Profit | Profit Margin % | Orders | Units | Customers | Avg Order Value |")
out("|---|---|---|---|---|---|---|---|")
for yr, row in y.iterrows():
    out(f"| {yr} | {row.Sales:,.0f} ({cr(row.Sales)}) | {row.Profit:,.0f} ({cr(row.Profit)}) | {row['Margin%']:.1f}% | {row.Orders:,.0f} | {row.Units:,.0f} | {row.Customers:,.0f} | {row.AOV:,.0f} |")
yoy = 100 * (y.loc[2025, "Sales"] / y.loc[2024, "Sales"] - 1)
yoyp = 100 * (y.loc[2025, "Profit"] / y.loc[2024, "Profit"] - 1)
out(f"\n- Sales YoY growth 2025 vs 2024: **{yoy:.1f}%**")
out(f"- Profit YoY growth 2025 vs 2024: **{yoyp:.1f}%**")

f25 = f[f.Year == 2025]
out("\n## 2025 by Category\n")
cat = f25.groupby("Category").agg(Sales=("SalesAmount", "sum"), Profit=("Profit", "sum"))
cat["Margin%"] = 100 * cat.Profit / cat.Sales
cat["Share%"] = 100 * cat.Sales / cat.Sales.sum()
cat = cat.sort_values("Sales", ascending=False)
out("| Category | Sales | Share % | Profit | Margin % |")
out("|---|---|---|---|---|")
for k, row in cat.iterrows():
    out(f"| {k} | {row.Sales:,.0f} | {row['Share%']:.1f}% | {row.Profit:,.0f} | {row['Margin%']:.1f}% |")

out("\n## 2025 by Sales Region vs Target\n")
reg = f25.groupby("SalesRegion").SalesAmount.sum()
tgt = t.groupby("Region").SalesTarget.sum()
out("| Region | Sales | Target | Achievement % |")
out("|---|---|---|---|")
for k in reg.sort_values(ascending=False).index:
    out(f"| {k} | {reg[k]:,.0f} | {tgt[k]:,.0f} | {100*reg[k]/tgt[k]:.1f}% |")
out(f"| **Total** | {reg.sum():,.0f} | {tgt.sum():,.0f} | {100*reg.sum()/tgt.sum():.1f}% |")

out("\n## Channel mix\n")
ch = f.groupby(["Year", "Channel"]).SalesAmount.sum().unstack()
ch_share = 100 * ch.div(ch.sum(axis=1), axis=0)
for yr in ch_share.index:
    out(f"- {yr}: Online **{ch_share.loc[yr, 'Online']:.1f}%**, Store {ch_share.loc[yr, 'Store']:.1f}%")

out("\n## Returns (2025)\n")
rr_line = 100 * f25.Returned.mean()
rr_val = 100 * f25.loc[f25.Returned, "SalesAmount"].sum() / f25.SalesAmount.sum()
out(f"- Return rate (order lines): **{rr_line:.2f}%**; returned sales value: {f25.loc[f25.Returned,'SalesAmount'].sum():,.0f} ({rr_val:.2f}% of sales)")
rc = f25[f25.Returned].groupby(["Channel", "Category"]).size().div(f25.groupby(["Channel", "Category"]).size()).mul(100).dropna().sort_values(ascending=False)
out(f"- Highest return rate: **{rc.index[0][1]} ({rc.index[0][0]}) {rc.iloc[0]:.1f}%**")
rs = r.merge(f25[["OrderID", "OrderLine"]], on=["OrderID", "OrderLine"]).ReturnReason.value_counts(normalize=True).mul(100)
out("- Top return reasons: " + ", ".join(f"{k} {v:.0f}%" for k, v in rs.head(3).items()))

out("\n## Monthly pattern (2025 Sales)\n")
m = f25.groupby(f25.OrderDate.dt.month).SalesAmount.sum()
out("| " + " | ".join(pd.to_datetime([f'2025-{i}-01' for i in m.index]).strftime('%b')) + " |")
out("|" + "---|" * len(m))
out("| " + " | ".join(f"{v/1e5:.1f} L" for v in m.values) + " |")
out(f"\n- Best month: **{pd.Timestamp(2025, m.idxmax(), 1):%B}** ({cr(m.max())}); Oct+Nov = {100*(m[10]+m[11])/m.sum():.1f}% of the year's sales")

out("\n## Top 5 products by 2025 profit\n")
tp = f25.groupby("ProductName").Profit.sum().sort_values(ascending=False).head(5)
for k, v in tp.items():
    out(f"- {k}: {v:,.0f}")
bp = f25.groupby("ProductName").Profit.sum().sort_values().head(3)
out("\nLowest-profit products 2025: " + ", ".join(f"{k} ({v:,.0f})" for k, v in bp.items()))

out("\n## Discount impact (2025)\n")
dd = f25.groupby("DiscountPct").agg(Lines=("OrderID", "size"), Margin=("Profit", "sum"), Sales=("SalesAmount", "sum"))
dd["Margin%"] = 100 * dd.Margin / dd.Sales
out("| Discount | Order lines | Profit margin % |")
out("|---|---|---|")
for k, row in dd.iterrows():
    out(f"| {k:.0%} | {int(row.Lines):,} | {row['Margin%']:.1f}% |")
loss = 100 * (f25.Profit < 0).mean()
out(f"\n- Order lines sold at a loss: **{loss:.1f}%**")

out("\n## Customer segments (2025)\n")
seg = f25.groupby("Segment").agg(Sales=("SalesAmount", "sum"), Profit=("Profit", "sum"), Customers=("CustomerID", "nunique"))
seg["Margin%"] = 100 * seg.Profit / seg.Sales
for k, row in seg.sort_values("Sales", ascending=False).iterrows():
    out(f"- {k}: sales {cr(row.Sales)}, margin {row['Margin%']:.1f}%, {int(row.Customers):,} customers")

os.makedirs(os.path.join(os.path.dirname(__file__), "..", "docs"), exist_ok=True)
with open(os.path.join(os.path.dirname(__file__), "..", "docs", "expected_kpis.md"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines) + "\n")
print("\n".join(lines))
