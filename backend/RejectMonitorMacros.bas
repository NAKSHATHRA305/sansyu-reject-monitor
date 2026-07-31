Attribute VB_Name = "RejectMonitorMacros"
'==========================================================================
' SANSYU Reject Rate Monitor - VBA Macro Layer
'
' Two macros for shift supervisors / QC staff who use the Excel report
' day-to-day and don't touch the Python/backend side:
'
'   HighlightRiskRows   - re-applies the green/amber/red highlighting on
'                          the "Production Runs" sheet. Useful after
'                          pasting in new rows by hand, since pasted rows
'                          don't automatically inherit conditional
'                          formatting rules in every Excel version.
'
'   ExportSummaryToPDF  - exports the "Summary" sheet as a dated PDF into
'                          the same folder as the workbook, for the daily
'                          management report.
'
' Thresholds match backend/risk_engine.py exactly:
'   BASELINE_REJECT_RATE = 2%   CRITICAL_REJECT_RATE = 8%
'==========================================================================

Const BASELINE_RATE As Double = 0.02
Const CRITICAL_RATE As Double = 0.08

Sub HighlightRiskRows()

    Dim ws As Worksheet
    Dim lastRow As Long
    Dim i As Long
    Dim rateCol As Long
    Dim rateValue As Double

    Set ws = ThisWorkbook.Sheets("Production Runs")
    rateCol = 9 ' column I = Reject Rate

    lastRow = ws.Cells(ws.Rows.Count, "A").End(xlUp).Row

    If lastRow < 2 Then
        MsgBox "No production run rows found.", vbExclamation
        Exit Sub
    End If

    Application.ScreenUpdating = False

    For i = 2 To lastRow
        rateValue = ws.Cells(i, rateCol).Value

        If rateValue >= CRITICAL_RATE Then
            ws.Cells(i, rateCol).Interior.Color = RGB(248, 230, 228)   ' red fill
            ws.Cells(i, rateCol).Font.Color = RGB(178, 58, 50)          ' red text
        ElseIf rateValue >= BASELINE_RATE Then
            ws.Cells(i, rateCol).Interior.Color = RGB(251, 238, 224)   ' amber fill
            ws.Cells(i, rateCol).Font.Color = RGB(201, 122, 43)        ' amber text
        Else
            ws.Cells(i, rateCol).Interior.Color = RGB(231, 241, 236)   ' green fill
            ws.Cells(i, rateCol).Font.Color = RGB(60, 122, 92)          ' green text
        End If
    Next i

    Application.ScreenUpdating = True

    MsgBox "Highlighting refreshed for " & (lastRow - 1) & " rows.", vbInformation

End Sub

Sub ExportSummaryToPDF()

    Dim ws As Worksheet
    Dim exportPath As String
    Dim fileName As String

    Set ws = ThisWorkbook.Sheets("Summary")

    fileName = "Sansyu_Reject_Summary_" & Format(Date, "yyyy-mm-dd") & ".pdf"
    exportPath = ThisWorkbook.Path & Application.PathSeparator & fileName

    On Error GoTo ExportError

    ws.ExportAsFixedFormat Type:=xlTypePDF, _
        Filename:=exportPath, _
        Quality:=xlQualityStandard, _
        IncludeDocProperties:=True, _
        IgnorePrintAreas:=False, _
        OpenAfterPublish:=False

    MsgBox "Summary exported to:" & vbNewLine & exportPath, vbInformation
    Exit Sub

ExportError:
    MsgBox "Could not export PDF. Make sure the workbook has been saved to a folder first." _
        & vbNewLine & "Error: " & Err.Description, vbCritical

End Sub
