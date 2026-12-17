// =====================================================================
// RetailLens - Power Query (M) for every table
// Home > Transform data > New Source > Blank Query > Advanced Editor,
// paste one query, then rename the query to the name in the header.
// First create the text parameter  FolderPath  (Manage Parameters > New)
// with the full path of the data folder, ending in a backslash, e.g.
//   C:\Users\YourName\Documents\retaillens-powerbi-dashboard\data\
// =====================================================================


// ---------------- Query name: Returns  (staging - right-click > uncheck "Enable load") ----------------
let
    Source   = Csv.Document(File.Contents(FolderPath & "Returns.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Promoted, {{"OrderID", Int64.Type}, {"OrderLine", Int64.Type}, {"ReturnReason", type text}}),
    Deduped  = Table.Distinct(Typed, {"OrderID", "OrderLine"})
in
    Deduped


// ---------------- Query name: FactSales ----------------
let
    // the sales system exports one file per year -> load both and append them
    Load     = (fileName as text) as table =>
                   Table.PromoteHeaders(
                       Csv.Document(File.Contents(FolderPath & fileName), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
                       [PromoteAllScalars = true]),
    Appended = Table.Combine({ Load("FactSales_2024.csv"), Load("FactSales_2025.csv") }),
    Typed    = Table.TransformColumnTypes(Appended, {
                   {"OrderID", Int64.Type}, {"OrderLine", Int64.Type},
                   {"OrderDate", type date}, {"ShipDate", type date},
                   {"CustomerID", Int64.Type}, {"ProductID", Int64.Type}, {"StoreID", Int64.Type},
                   {"SalesRegion", type text}, {"Channel", type text}, {"ShipMode", type text},
                   {"Quantity", Int64.Type}, {"UnitPrice", Currency.Type}, {"DiscountPct", Percentage.Type},
                   {"SalesAmount", Currency.Type}, {"CostAmount", Currency.Type}, {"Profit", Currency.Type}}, "en-US"),
    // bring the return reason in from the Returns table (left outer join on the composite key)
    Merged   = Table.NestedJoin(Typed, {"OrderID", "OrderLine"}, Returns, {"OrderID", "OrderLine"}, "Ret", JoinKind.LeftOuter),
    Expanded = Table.ExpandTableColumn(Merged, "Ret", {"ReturnReason"}, {"ReturnReason"}),
    Flag     = Table.AddColumn(Expanded, "IsReturned", each [ReturnReason] <> null, type logical),
    Reason   = Table.ReplaceValue(Flag, null, "Not Returned", Replacer.ReplaceValue, {"ReturnReason"}),
    Band     = Table.AddColumn(Reason, "Discount Band", each
                   if [DiscountPct] = 0 then "0%"
                   else if [DiscountPct] <= 0.10 then "1-10%"
                   else if [DiscountPct] <= 0.20 then "11-20%"
                   else "21%+", type text),
    DaysShip = Table.AddColumn(Band, "Days to Ship", each Duration.Days([ShipDate] - [OrderDate]), Int64.Type)
in
    DaysShip


// ---------------- Query name: DimProduct ----------------
let
    Source   = Csv.Document(File.Contents(FolderPath & "DimProduct.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Promoted, {
                   {"ProductID", Int64.Type}, {"ProductName", type text}, {"SubCategory", type text},
                   {"Category", type text}, {"Brand", type text}, {"ListPrice", Currency.Type}, {"UnitCost", Currency.Type}}, "en-US"),
    PriceBand = Table.AddColumn(Typed, "Price Band", each
                   if [ListPrice] < 2000 then "Under 2K"
                   else if [ListPrice] < 10000 then "2K-10K"
                   else if [ListPrice] < 30000 then "10K-30K"
                   else "30K+", type text)
in
    PriceBand


// ---------------- Query name: DimCustomer ----------------
let
    Source   = Csv.Document(File.Contents(FolderPath & "DimCustomer.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Promoted, {
                   {"CustomerID", Int64.Type}, {"CustomerName", type text}, {"Gender", type text}, {"AgeGroup", type text},
                   {"Segment", type text}, {"City", type text}, {"State", type text}, {"Region", type text}}),
    Trimmed  = Table.TransformColumns(Typed, {{"CustomerName", Text.Trim, type text}, {"City", Text.Trim, type text}}),
    // helps the map visual find the right place
    Country  = Table.AddColumn(Trimmed, "Country", each "India", type text)
in
    Country


// ---------------- Query name: DimStore ----------------
let
    Source   = Csv.Document(File.Contents(FolderPath & "DimStore.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Promoted, {
                   {"StoreID", Int64.Type}, {"StoreName", type text}, {"City", type text},
                   {"State", type text}, {"Region", type text}, {"StoreType", type text}})
in
    Typed


// ---------------- Query name: SalesTargets ----------------
let
    Source   = Csv.Document(File.Contents(FolderPath & "SalesTargets.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Promoted, {{"MonthStart", type date}, {"Region", type text}, {"SalesTarget", Currency.Type}}, "en-US")
in
    Typed
