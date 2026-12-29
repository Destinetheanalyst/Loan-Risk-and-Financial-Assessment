# Power Query (Excel) reference steps

The pipeline cleans data in Python so it is reproducible. This is the equivalent Power Query (M) for an Excel-only workflow. **Reference translation: paste into Data > Get Data > Advanced Editor and adjust the file path; test it before relying on it.**

```
let
    Source   = Csv.Document(File.Contents("C:\\path\\financial_loan.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    // 1. Trim text (the term column has a leading space)
    Trimmed  = Table.TransformColumns(Promoted, {{"term", Text.Trim, type text}, {"purpose", Text.Trim, type text}, {"home_ownership", Text.Trim, type text}}),
    // 2. Numeric types
    Typed    = Table.TransformColumnTypes(Trimmed, {{"id", Int64.Type}, {"loan_amount", type number}, {"total_payment", type number}, {"int_rate", type number}, {"dti", type number}, {"annual_income", type number}}, "en-US"),
    // 3. Dates are dd-mm-yyyy: force a UK culture so day and month are not swapped
    Dated    = Table.TransformColumnTypes(Typed, {{"issue_date", type date}, {"last_payment_date", type date}, {"last_credit_pull_date", type date}, {"next_payment_date", type date}}, "en-GB"),
    // 4. Standardise purpose to sentence case
    Purpose  = Table.TransformColumns(Dated, {{"purpose", each Text.Upper(Text.Start(Text.Replace(_, "_", " "), 1)) & Text.Lower(Text.Middle(Text.Replace(_, "_", " "), 1)), type text}}),
    // 5. Merge NONE into OTHER
    Home     = Table.ReplaceValue(Purpose, "NONE", "OTHER", Replacer.ReplaceValue, {"home_ownership"}),
    // 6. Derived fields
    Resolved = Table.AddColumn(Home, "resolved", each if [loan_status] = "Current" then "No" else "Yes", type text),
    Charged  = Table.AddColumn(Resolved, "charged_off", each if [loan_status] = "Charged Off" then 1 else 0, Int64.Type),
    Size     = Table.AddColumn(Charged, "loan_size_band", each if [loan_amount] <= 5000 then "Up to $5K" else if [loan_amount] <= 10000 then "$5-10K" else if [loan_amount] <= 15000 then "$10-15K" else if [loan_amount] <= 20000 then "$15-20K" else "Over $20K", type text),
    Income   = Table.AddColumn(Size, "income_band", each if [annual_income] < 30000 then "Under $30K" else if [annual_income] < 50000 then "$30-50K" else if [annual_income] < 75000 then "$50-75K" else if [annual_income] < 100000 then "$75-100K" else "$100K+", type text),
    Dti      = Table.AddColumn(Income, "dti_band", each if [dti] < 0.10 then "Under 10%" else if [dti] < 0.15 then "10-15%" else if [dti] < 0.20 then "15-20%" else if [dti] < 0.25 then "20-25%" else "25-30%", type text)
in
    Dti
```

Band edges match `scripts/01_clean_data.py`: Python uses right-closed bins `(a, b]` for amount and income, and the M code above uses `<=` for loan size and `<` for income and DTI; check the boundary values after loading (e.g. a loan of exactly $10,000 and income of exactly $50,000).
