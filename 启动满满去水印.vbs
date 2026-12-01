' Douyin no-watermark downloader - silent launcher
Option Explicit
Dim fso, shell, here, pyw, app
Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")
here = fso.GetParentFolderName(WScript.ScriptFullName)
pyw = here & "\.venv\Scripts\pythonw.exe"
app = here & "\app.py"
If Not fso.FileExists(pyw) Then
    pyw = here & "\.venv\Scripts\python.exe"
End If
If Not fso.FileExists(pyw) Then
    MsgBox "Python runtime not found: " & pyw & vbCrLf & vbCrLf & "Please run install.bat first.", 16, "Douyin Downloader"
    WScript.Quit 1
End If
shell.CurrentDirectory = here
shell.Run """" & pyw & """ """ & app & """", 0, False
