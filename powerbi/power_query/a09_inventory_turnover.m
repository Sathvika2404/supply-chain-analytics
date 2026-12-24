// a09_inventory_turnover: source data/processed/a09_inventory_turnover.parquet (column types are preserved from Parquet)
let
    Source = Parquet.Document(File.Contents(DataFolder & "a09_inventory_turnover.parquet"))
in
    Source
