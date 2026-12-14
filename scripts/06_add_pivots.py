"""Add native Excel pivot tables to the workbook (Windows + Excel required).

`xlsxwriter` cannot create real pivot tables, so this second pass opens the
finished workbook through Excel COM, builds three pivot tables on
`Orders_Clean`, and saves it in place.

    1. Revenue and orders by year and device
    2. Revenue, refunds and order count by product
    3. Revenue, orders and units by channel

Notes learned the hard way:
  * A data field may not carry the same name as its source field, otherwise
    AddDataField raises a bare "Application-defined or object-defined error".
  * In this late-bound COM binding the data field collection must be indexed
    with `.Item(n)`, not called as `DataFields(n)`.

Usage (after scripts/05_build_excel.py):

    python scripts/06_add_pivots.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTFILE = ROOT / "excel" / "E-commerce_Business_Performance.xlsx"

XL_DATABASE = 1
XL_ROW_FIELD = 1
XL_TABULAR_ROW = 1
XL_SUM = -4157
XL_COUNT = -4112
XL_UP = -4162


def clear_previous(sheet) -> None:
    """Remove any pivot tables left by an earlier run."""
    for name in [pt.Name for pt in sheet.PivotTables()]:
        sheet.PivotTables(name).TableRange2.Clear()
    sheet.Range("B4:R400").Clear()


def style_heading(sheet, cell: str, text: str, *, bold: bool, size: int,
                  colour: int, italic: bool = False) -> None:
    rng = sheet.Range(cell)
    rng.Value = text
    rng.Font.Bold = bold
    rng.Font.Size = size
    rng.Font.Color = colour
    rng.Font.Italic = italic


def main() -> int:
    if not OUTFILE.exists():
        print(f"Missing {OUTFILE}. Run scripts/05_build_excel.py first.")
        return 1

    import win32com.client as win32

    excel = win32.DispatchEx("Excel.Application")
    excel.Visible = False
    excel.DisplayAlerts = False
    excel.ScreenUpdating = False

    workbook = None
    try:
        workbook = excel.Workbooks.Open(str(OUTFILE))
        data_ws = workbook.Worksheets("Orders_Clean")
        sheet = workbook.Worksheets("Pivot_Analysis")

        clear_previous(sheet)
        style_heading(sheet, "B1", "Pivot analysis", bold=True, size=20, colour=0x64381F)
        style_heading(
            sheet, "B2",
            "Native Excel pivot tables built on Orders_Clean (32,313 orders). "
            "Right-click a pivot and choose Refresh after editing the fact sheet.",
            bold=False, size=9, colour=0x7F7F7F, italic=True,
        )

        last_row = data_ws.Cells(data_ws.Rows.Count, 2).End(XL_UP).Row
        source = f"Orders_Clean!R5C2:R{last_row}C18"
        print(f"  source: {source}  ({last_row - 5:,} orders)")

        cache = workbook.PivotCaches().Create(SourceType=XL_DATABASE, SourceData=source)

        # ------------------------------------------------------------------
        # Pivot 1 — year x device
        # ------------------------------------------------------------------
        style_heading(sheet, "B4", "1. Revenue and orders by year and device",
                      bold=True, size=11, colour=0x64381F)
        p1 = cache.CreatePivotTable(TableDestination="'Pivot_Analysis'!R5C2",
                                    TableName="ptYearDevice")
        p1.PivotFields("Year").Orientation = XL_ROW_FIELD
        p1.PivotFields("Year").NumberFormat = "0"
        p1.PivotFields("Year").Subtotals = [False] * 12
        p1.PivotFields("Device").Orientation = XL_ROW_FIELD
        p1.AddDataField(p1.PivotFields("Gross revenue"), "Revenue", XL_SUM)
        p1.AddDataField(p1.PivotFields("Order ID"), "Orders", XL_COUNT)
        p1.DataFields.Item(1).NumberFormat = "#,##0"
        p1.DataFields.Item(2).NumberFormat = "#,##0"
        p1.RowAxisLayout(XL_TABULAR_ROW)
        try:
            p1.TableStyle2 = "PivotStyleMedium2"
        except Exception:
            pass

        # ------------------------------------------------------------------
        # Pivot 2 — product
        # ------------------------------------------------------------------
        style_heading(sheet, "B23", "2. Revenue and refunds by product",
                      bold=True, size=11, colour=0x64381F)
        p2 = cache.CreatePivotTable(TableDestination="'Pivot_Analysis'!R24C2",
                                    TableName="ptProduct")
        p2.PivotFields("Primary product").Orientation = XL_ROW_FIELD
        p2.AddDataField(p2.PivotFields("Gross revenue"), "Revenue", XL_SUM)
        p2.AddDataField(p2.PivotFields("Refunds"), "Refund value", XL_SUM)
        p2.AddDataField(p2.PivotFields("Order ID"), "Orders", XL_COUNT)
        p2.DataFields.Item(1).NumberFormat = "#,##0"
        p2.DataFields.Item(2).NumberFormat = "#,##0"
        p2.DataFields.Item(3).NumberFormat = "#,##0"
        p2.RowAxisLayout(XL_TABULAR_ROW)
        try:
            p2.TableStyle2 = "PivotStyleMedium9"
        except Exception:
            pass

        # ------------------------------------------------------------------
        # Pivot 3 — channel
        # ------------------------------------------------------------------
        style_heading(sheet, "B35", "3. Revenue and orders by channel",
                      bold=True, size=11, colour=0x64381F)
        p3 = cache.CreatePivotTable(TableDestination="'Pivot_Analysis'!R36C2",
                                    TableName="ptChannel")
        p3.PivotFields("Channel").Orientation = XL_ROW_FIELD
        p3.AddDataField(p3.PivotFields("Gross revenue"), "Revenue", XL_SUM)
        p3.AddDataField(p3.PivotFields("Order ID"), "Orders", XL_COUNT)
        p3.AddDataField(p3.PivotFields("Items"), "Units", XL_SUM)
        p3.DataFields.Item(1).NumberFormat = "#,##0"
        p3.DataFields.Item(2).NumberFormat = "#,##0"
        p3.DataFields.Item(3).NumberFormat = "#,##0"
        p3.RowAxisLayout(XL_TABULAR_ROW)
        try:
            p3.TableStyle2 = "PivotStyleMedium10"
        except Exception:
            pass

        sheet.Columns("B:R").ColumnWidth = 15

        # Excel generates the "Values" caption and the grand-total row label in
        # the UI language; force the ones that can be set back to English.
        for pt in sheet.PivotTables():
            try:
                pt.DataPivotField.Caption = "Measure"
            except Exception:
                pass
            try:
                pt.GrandTotalName = "Grand total"
            except Exception:
                pass

        # Report what was actually produced, so the build log is auditable.
        for pt in sheet.PivotTables():
            print(f"  {pt.Name}: {pt.TableRange2.Address}  "
                  f"{pt.TableRange2.Rows.Count - 1} body rows")

        style_heading(sheet, "B45", "Reading these pivots", bold=True, size=11, colour=0x64381F)
        note = sheet.Range("B46:H49")
        note.Merge()
        note.Value = (
            "Revenue here is at order grain, so a multi-item order is attributed in full to its primary "
            "product. That is why Mr. Fuzzy shows $1,419,767.83 on this sheet against $1,211,057.74 on the "
            "Products sheet, which works at line-item grain. Both are correct and both reconcile to the "
            "$1,938,509.75 total; only the attribution differs. Use line-item grain to judge a product, "
            "order grain to judge the customer's basket."
        )
        note.WrapText = True
        note.Font.Size = 9
        note.Font.Italic = True
        note.Font.Color = 0x7F7F7F
        note.VerticalAlignment = -4160  # xlTop
        sheet.Rows("46:49").RowHeight = 15

        workbook.Worksheets("Cover").Activate()
        workbook.Save()
        print("  three pivot tables written; workbook saved")
        return 0
    finally:
        if workbook is not None:
            workbook.Close(SaveChanges=False)
        excel.Quit()


if __name__ == "__main__":
    sys.exit(main())
