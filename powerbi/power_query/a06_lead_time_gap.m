// a06_lead_time_gap: source data/processed/a06_lead_time_gap.parquet (column types are preserved from Parquet)
let
    Source = Parquet.Document(File.Contents(DataFolder & "a06_lead_time_gap.parquet"))
in
    Source
