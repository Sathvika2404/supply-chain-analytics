// a08_late_delivery_distribution: source data/processed/a08_late_delivery_distribution.parquet (column types are preserved from Parquet)
let
    Source = Parquet.Document(File.Contents(DataFolder & "a08_late_delivery_distribution.parquet"))
in
    Source
