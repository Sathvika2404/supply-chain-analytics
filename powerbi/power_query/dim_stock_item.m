// dim_stock_item: source data/processed/dim_stock_item.parquet (column types are preserved from Parquet)
let
    Source = Parquet.Document(File.Contents(DataFolder & "dim_stock_item.parquet"))
in
    Source
