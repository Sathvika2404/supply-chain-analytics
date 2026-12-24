// dim_date: source data/processed/dim_date.parquet (column types are preserved from Parquet)
let
    Source = Parquet.Document(File.Contents(DataFolder & "dim_date.parquet"))
in
    Source
