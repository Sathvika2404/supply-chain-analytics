// dim_customer: source data/processed/dim_customer.parquet (column types are preserved from Parquet)
let
    Source = Parquet.Document(File.Contents(DataFolder & "dim_customer.parquet"))
in
    Source
