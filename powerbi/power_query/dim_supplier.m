// dim_supplier: source data/processed/dim_supplier.parquet (column types are preserved from Parquet)
let
    Source = Parquet.Document(File.Contents(DataFolder & "dim_supplier.parquet"))
in
    Source
