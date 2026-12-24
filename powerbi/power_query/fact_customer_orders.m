// fact_customer_orders: source data/processed/fact_customer_orders.parquet (column types are preserved from Parquet)
let
    Source = Parquet.Document(File.Contents(DataFolder & "fact_customer_orders.parquet"))
in
    Source
