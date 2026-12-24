"""Extract the supply-chain tables from a restored WideWorldImporters database to Parquet.

Source: Microsoft SQL Server sample database WideWorldImporters (MIT License),
https://github.com/microsoft/sql-server-samples/releases/tag/wide-world-importers-v1.0
Restore WideWorldImporters-Full.bak to a local SQL Server first (see README, "Reproduce").

Only the columns needed for the analysis are extracted. People (fictional employee names, phone numbers, emails)
are not extracted. Writes data/extract/<schema>_<table>.parquet and data/extract/MANIFEST.json.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import pyodbc

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "extract"
SERVER = sys.argv[1] if len(sys.argv) > 1 else "localhost"

QUERIES = {
    "suppliers": """SELECT s.SupplierID, s.SupplierName, sc.SupplierCategoryName, s.PaymentDays,
                           dm.DeliveryMethodName
                    FROM Purchasing.Suppliers s
                    JOIN Purchasing.SupplierCategories sc ON sc.SupplierCategoryID = s.SupplierCategoryID
                    LEFT JOIN Application.DeliveryMethods dm ON dm.DeliveryMethodID = s.DeliveryMethodID""",
    "purchase_orders": """SELECT PurchaseOrderID, SupplierID, OrderDate, DeliveryMethodID, ExpectedDeliveryDate,
                                 CAST(IsOrderFinalized AS int) AS IsOrderFinalized
                          FROM Purchasing.PurchaseOrders""",
    "purchase_order_lines": """SELECT PurchaseOrderLineID, PurchaseOrderID, StockItemID, OrderedOuters, ReceivedOuters,
                                      CAST(ExpectedUnitPricePerOuter AS float) AS ExpectedUnitPricePerOuter,
                                      LastReceiptDate, CAST(IsOrderLineFinalized AS int) AS IsOrderLineFinalized
                               FROM Purchasing.PurchaseOrderLines""",
    "supplier_transactions": """SELECT SupplierTransactionID, SupplierID, TransactionTypeID, PurchaseOrderID,
                                       SupplierInvoiceNumber, TransactionDate,
                                       CAST(AmountExcludingTax AS float) AS AmountExcludingTax,
                                       CAST(TaxAmount AS float) AS TaxAmount,
                                       CAST(TransactionAmount AS float) AS TransactionAmount,
                                       CAST(OutstandingBalance AS float) AS OutstandingBalance, FinalizationDate
                                FROM Purchasing.SupplierTransactions""",
    "stock_items": """SELECT si.StockItemID, si.StockItemName, si.SupplierID, c.ColorName, si.Brand, si.Size,
                             up.PackageTypeName AS UnitPackage, op.PackageTypeName AS OuterPackage,
                             si.QuantityPerOuter, si.LeadTimeDays, CAST(si.IsChillerStock AS int) AS IsChillerStock,
                             CAST(si.UnitPrice AS float) AS UnitPrice,
                             CAST(si.RecommendedRetailPrice AS float) AS RecommendedRetailPrice,
                             CAST(si.TypicalWeightPerUnit AS float) AS TypicalWeightPerUnit
                      FROM Warehouse.StockItems si
                      LEFT JOIN Warehouse.Colors c ON c.ColorID = si.ColorID
                      JOIN Warehouse.PackageTypes up ON up.PackageTypeID = si.UnitPackageID
                      JOIN Warehouse.PackageTypes op ON op.PackageTypeID = si.OuterPackageID""",
    "stock_item_groups": """SELECT sisg.StockItemID, sg.StockGroupName
                            FROM Warehouse.StockItemStockGroups sisg
                            JOIN Warehouse.StockGroups sg ON sg.StockGroupID = sisg.StockGroupID""",
    "stock_item_holdings": """SELECT StockItemID, QuantityOnHand, LastStocktakeQuantity,
                                     CAST(LastCostPrice AS float) AS LastCostPrice, ReorderLevel, TargetStockLevel
                              FROM Warehouse.StockItemHoldings""",
    "stock_item_transactions": """SELECT StockItemTransactionID, StockItemID, TransactionTypeID, CustomerID, InvoiceID,
                                         SupplierID, PurchaseOrderID, TransactionOccurredWhen,
                                         CAST(Quantity AS float) AS Quantity
                                  FROM Warehouse.StockItemTransactions""",
    "transaction_types": "SELECT TransactionTypeID, TransactionTypeName FROM Application.TransactionTypes",
    "orders": """SELECT OrderID, CustomerID, BackorderOrderID, OrderDate, ExpectedDeliveryDate, PickingCompletedWhen
                 FROM Sales.Orders""",
    "order_lines": """SELECT OrderLineID, OrderID, StockItemID, Quantity, CAST(UnitPrice AS float) AS UnitPrice,
                             PickedQuantity, PickingCompletedWhen
                      FROM Sales.OrderLines""",
    "invoices": """SELECT InvoiceID, CustomerID, OrderID, DeliveryMethodID, InvoiceDate, ConfirmedDeliveryTime
                   FROM Sales.Invoices""",
    "invoice_lines": """SELECT InvoiceLineID, InvoiceID, StockItemID, Quantity, CAST(UnitPrice AS float) AS UnitPrice,
                               CAST(ExtendedPrice AS float) AS ExtendedPrice, CAST(LineProfit AS float) AS LineProfit
                        FROM Sales.InvoiceLines""",
    "customers": """SELECT c.CustomerID, cc.CustomerCategoryName, bg.BuyingGroupName, ci.CityName,
                           sp.StateProvinceName, sp.SalesTerritory
                    FROM Sales.Customers c
                    JOIN Sales.CustomerCategories cc ON cc.CustomerCategoryID = c.CustomerCategoryID
                    LEFT JOIN Sales.BuyingGroups bg ON bg.BuyingGroupID = c.BuyingGroupID
                    JOIN Application.Cities ci ON ci.CityID = c.DeliveryCityID
                    JOIN Application.StateProvinces sp ON sp.StateProvinceID = ci.StateProvinceID""",
}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    cn = pyodbc.connect(f"DRIVER={{ODBC Driver 18 for SQL Server}};SERVER={SERVER};DATABASE=WideWorldImporters;"
                        "Trusted_Connection=yes;TrustServerCertificate=yes")
    manifest = {"extracted_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "source": "WideWorldImporters-Full.bak, microsoft/sql-server-samples release wide-world-importers-v1.0",
                "license": "MIT", "tables": {}}
    for name, sql in QUERIES.items():
        df = pd.read_sql(sql, cn)
        path = OUT / f"{name}.parquet"
        df.to_parquet(path, index=False)
        manifest["tables"][name] = {"rows": len(df), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        print(f"{name:26s} {len(df):>8,} rows")
    (OUT / "MANIFEST.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
