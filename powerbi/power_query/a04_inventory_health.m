// a04_inventory_health: source data/processed/a04_inventory_health.parquet (column types are preserved from Parquet)
let
    Source = Parquet.Document(File.Contents(DataFolder & "a04_inventory_health.parquet"))
in
    Source
