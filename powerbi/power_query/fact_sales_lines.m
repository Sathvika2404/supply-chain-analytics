// fact_sales_lines: source data/processed/fact_sales_lines.parquet (column types are preserved from Parquet)
let
    Source = Parquet.Document(File.Contents(DataFolder & "fact_sales_lines.parquet"))
in
    Source
