' Doble clic para detener el servidor de descargas (sin ventana de consola)
Set fso = CreateObject("Scripting.FileSystemObject")
dir = fso.GetParentFolderName(WScript.ScriptFullName)
pythonw = dir & "\.venv\Scripts\pythonw.exe"

If Not fso.FileExists(pythonw) Then
    MsgBox "No se encuentra el entorno virtual (.venv)." & vbCrLf & _
           "Créalo siguiendo los pasos de instalación del README.", vbCritical, "YouTube Downloader"
    WScript.Quit 1
End If

Set sh = CreateObject("WScript.Shell")
sh.CurrentDirectory = dir
sh.Run """" & pythonw & """ launcher.py stop", 0, False
