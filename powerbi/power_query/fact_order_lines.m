// fact_order_lines: source data/processed/fact_order_lines.parquet (column types are preserved from Parquet)
let
    Source = Parquet.Document(File.Contents(DataFolder & "fact_order_lines.parquet"))
in
    Source
