$folderPath = "C:\Users\ASUS\OneDrive\שולחן העבודה\Plethysmograph"
$searchTerms = @("avarage", "n", "stdev")

$excel = New-Object -ComObject Excel.Application
$excel.Visible = $false
$excel.DisplayAlerts = $false

$files = Get-ChildItem -Path $folderPath -Filter "*.xlsx"

foreach ($file in $files) {
    Write-Host "Processing: $($file.Name)"
    
    $workbook = $excel.Workbooks.Open($file.FullName)
    
    foreach ($worksheet in $workbook.Worksheets) {
        Write-Host "  Sheet: $($worksheet.Name)"
        
        $usedRange = $worksheet.UsedRange
        $rowCount = $usedRange.Rows.Count
        
        # Go from bottom to top to avoid index shifting issues
        for ($row = $rowCount; $row -ge 1; $row--) {
            $deleteRow = $false
            
            for ($col = 1; $col -le $usedRange.Columns.Count; $col++) {
                $cellValue = $worksheet.Cells.Item($row, $col).Text
                
                foreach ($term in $searchTerms) {
                    if ($cellValue -eq $term) {
                        $deleteRow = $true
                        Write-Host "    Found '$term' in row $row, column $col"
                        break
                    }
                }
                
                if ($deleteRow) { break }
            }
            
            if ($deleteRow) {
                $worksheet.Rows.Item($row).Delete() | Out-Null
                Write-Host "    Deleted row $row"
            }
        }
    }
    
    $workbook.Save()
    $workbook.Close()
    Write-Host "  Saved: $($file.Name)"
}

$excel.Quit()
[System.Runtime.Interopservices.Marshal]::ReleaseComObject($excel) | Out-Null

Write-Host "`nDone! All files processed."

