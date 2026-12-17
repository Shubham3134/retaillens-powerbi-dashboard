# How to build the RetailLens dashboard in Power BI Desktop

Building it takes about 60–90 minutes. You need Power BI Desktop (free, Windows).
Do each step yourself and you will be able to explain all of it in an interview.

---

## Step 1: Load and clean the data (Power Query)

1. Open Power BI Desktop and go to **Home > Transform data**.
2. Create a parameter: **Home > Manage Parameters > New**.
   - Name: `FolderPath`
   - Type: Text
   - Value: the full path of the `data` folder, ending in `\`
3. Create each query from `power-query/queries.m`. For each one: **New Source > Blank Query > Advanced Editor**, paste the query, then rename it.
   Create them in this order: `Returns`, `FactSales`, `DimProduct`, `DimCustomer`, `DimStore`, `SalesTargets`.
4. Right-click `Returns` and untick **Enable load**. It is only used to add `ReturnReason` and `IsReturned` to FactSales.
5. Click **Close & Apply**. Check the row counts: FactSales (both yearly files appended) should have **44,679 rows** and DimCustomer **6,000**.

## Step 2: Create the calculated tables (DAX)

Go to **Modeling > New table** and paste each block from `dax/01_calculated_tables.dax`:
- `DimDate`. Then go to **Table tools > Mark as date table** and choose the `Date` column.
- `DimRegion`
- `Top N` (or use **Modeling > New parameter > Numeric range**, 3–15, default 5)

In DimDate, set **Month > Sort by column > Month No**, and **Weekday > Sort by column > Weekday No**.

## Step 3: Set up the data model (Model view)

Create these relationships. All are many-to-one, with single cross-filter direction.

| From (many) | To (one) | Active |
|---|---|---|
| FactSales[OrderDate] | DimDate[Date] | ✅ |
| FactSales[ShipDate] | DimDate[Date] | ❌ inactive (used by `USERELATIONSHIP`) |
| FactSales[ProductID] | DimProduct[ProductID] | ✅ |
| FactSales[CustomerID] | DimCustomer[CustomerID] | ✅ |
| FactSales[StoreID] | DimStore[StoreID] | ✅ |
| FactSales[SalesRegion] | DimRegion[Region] | ✅ |
| SalesTargets[MonthStart] | DimDate[Date] | ✅ |
| SalesTargets[Region] | DimRegion[Region] | ✅ |

The result is a **star schema**: one fact table in the centre, dimension tables around it, and a second fact table (targets) at a coarser grain.

Then tidy the model:
- Hide the ID columns from report view.
- Set data categories: `DimCustomer[State]` = State or Province, `[City]` = City, `[Country]` = Country.
- Set formats: currency `₹ #,##0` for amounts, and `0.0%` for percentages.

## Step 4: Add the measures

1. Create an empty table with **Home > Enter data**, name it `_Measures`, and click Load. Delete its column later.
2. Add every measure from `dax/02_measures.dax` to this table.
3. In Model view, put the measures into **display folders** as shown in the file, for example `01 Base` and `02 Time Intelligence`.

## Step 5: Build the report pages

Use one theme for the whole report. **View > Themes** works, or import a JSON theme. Suggested colours: navy `#1F3A5F`, teal `#2A9D8F`, amber `#F4A261`, red `#C62828`.

### Page 1: Executive Overview
- **Title:** card or text box using the `Dynamic Title` measure.
- **KPI cards:** Total Sales · Total Profit · Profit Margin % · Total Orders · Avg Order Value · Sales YoY %.
  - Use the new card visual with reference labels and add `Sales YoY Label` under Total Sales.
  - Colour Profit Margin % with `Margin Colour` (*Conditional formatting > Field value*).
- **Line chart:** Total Sales and Sales PY by DimDate[Year-Month].
- **Clustered bar chart:** DimRegion[Region] with Total Sales and Sales Target.
  - Add a table beside it showing Target Achievement %, coloured with `Target Colour`.
- **Donut chart:** Total Sales by FactSales[Channel].
- **Slicers:** Year, Region, Category and Channel. Sync them across pages with **View > Sync slicers**.

### Page 2: Sales Trends
- **Line chart:** Total Sales and Sales Rolling 3M Avg by month.
- **Column chart:** Sales MoM % by month. Colour negative values red.
- **Line chart:** Sales YTD vs Sales YTD PY.
- **Column chart:** Total Sales by DimDate[Weekday]. Also make a card for each DimDate[Day Type].
- **Small multiples:** Total Sales by month, split by Category.

### Page 3: Products & Categories
- **Matrix:** Category > SubCategory > ProductName, with Total Sales, Total Profit and Profit Margin %.
  - Add data bars on Sales and a background colour scale on Margin %.
- **Bar chart:** "Top N products by profit" using Top N Products Profit, with the Top N slicer next to it.
- **Column chart:** Profit Margin % by FactSales[Discount Band]. This shows how margin falls as discounts grow.
- **Decomposition tree:** analyse Total Profit, explained by Category, Channel, Region and Discount Band.
- **Card:** Loss-Making Lines %.

### Page 4: Customers & Regions
- **Filled map** (or Azure map): Total Sales by DimCustomer[State].
- **Bar chart:** Sales by DimCustomer[Segment], with Profit Margin % in the tooltip.
- **Column chart:** Active Customers by AgeGroup and Gender.
- **Cards:** Active Customers · New Customers · Repeat Customer % · Sales per Customer.
- **Table:** top 10 customers by Total Sales. Use *Filters > Top N* on CustomerName.

### Page 5: Returns & Delivery
- **Cards:** Return Rate % · Returned Sales Value · Avg Days to Ship.
- **Clustered bar chart:** Return Rate % by Category and Channel.
- **Donut chart:** Returned Lines by ReturnReason. Filter out "Not Returned".
- **Column chart:** Avg Days to Ship by ShipMode.

### Extra features (good interview talking points)
- **Drill-through page "Product Detail":** add ProductName as a drill-through field. Show KPIs, monthly sales and the return rate for that one product.
- **Tooltip page:** a small page (*Page size > Tooltip*) showing Sales, Profit and Margin. Assign it to the matrix and map visuals.
- **Bookmarks:** two bookmarks with a button to switch the Category view between a chart and a table.
- **Row-Level Security:** go to **Modeling > Manage roles** and create a role `North Manager` with the filter `[Region] = "North"` on DimRegion. Test it with **View as**.

## Step 6: Check your numbers

Compare your visuals with `docs/expected_kpis.md`. These values were computed from the same CSV files with Python. For example:
- **2025:** Total Sales ≈ **₹11.99 Cr**, Profit Margin ≈ **14.0%**, Sales YoY ≈ **19.7%**
- **2025 target achievement:** South 102.5%, West 97.4%, North 99.1%, East 94.8%

If a number does not match, the usual causes are:
- a relationship is missing or inactive
- DimDate is not marked as a date table
- a slicer is still filtering the page

## Step 7: Publish

1. Save the file as `RetailLens.pbix` in the project root.
2. Take a screenshot of each page and save them in `screenshots/`, for example `01_executive_overview.png`.
3. Optional: **Publish** to Power BI Service and add the link to the README. A free work or school account is needed for this.
4. Commit the `.pbix` and the screenshots to GitHub.
