// fact_purchase_lines: source data/processed/fact_purchase_lines.parquet (column types are preserved from Parquet)
let
    Source = Parquet.Document(File.Contents(DataFolder & "fact_purchase_lines.parquet"))
in
    Source
