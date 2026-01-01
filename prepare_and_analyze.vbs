Set fso = CreateObject("Scripting.FileSystemObject")

folderPath = fso.GetParentFolderName(WScript.ScriptFullName)
summarizedPath = folderPath & "\SumarizedData"
outputPath = folderPath & "\respiratory_data.csv"

WScript.Echo "Combining data files from SumarizedData folder..."

' Create output file
Set outputFile = fso.CreateTextFile(outputPath, True)

' Process all day_*.csv files
Set folder = fso.GetFolder(summarizedPath)
isFirst = True
fileCount = 0

For Each file In folder.Files
    If LCase(fso.GetExtensionName(file.Name)) = "csv" Then
        fileCount = fileCount + 1
        WScript.Echo "  Reading: " & file.Name
        
        Set inputFile = fso.OpenTextFile(file.Path, 1)
        lineNum = 0
        
        Do While Not inputFile.AtEndOfStream
            line = inputFile.ReadLine
            lineNum = lineNum + 1
            
            ' Write header only from first file
            If lineNum = 1 Then
                If isFirst Then
                    outputFile.WriteLine line
                    isFirst = False
                End If
            Else
                ' Write all data lines
                If Len(Trim(line)) > 0 Then
                    outputFile.WriteLine line
                End If
            End If
        Loop
        
        inputFile.Close
    End If
Next

outputFile.Close

WScript.Echo ""
WScript.Echo "Combined " & fileCount & " files into respiratory_data.csv"
WScript.Echo "You can now run the analysis!"

