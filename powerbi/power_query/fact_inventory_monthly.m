// fact_inventory_monthly: source data/processed/fact_inventory_monthly.parquet (column types are preserved from Parquet)
let
    Source = Parquet.Document(File.Contents(DataFolder & "fact_inventory_monthly.parquet"))
in
    Source
