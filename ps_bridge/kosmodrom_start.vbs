' KOSMODROM CUP watchdog - silent launcher
' Role Guard:
'   primary PC (allow_background_daemons = true):
'       runs the watchdog loop and keeps ORBITA, MONSTER_BRIDGE and LORD_INQUISITOR alive.
'   laptop client (allow_background_daemons = false):
'       heavy background daemons are NOT started; only the local ORBITA browser bridge
'       is kept alive via its guarded launcher (start_orbita_silent.vbs).
Function AllowBackgroundDaemons()
    Dim fso, ts, txt, re
    AllowBackgroundDaemons = True
    Set fso = CreateObject("Scripting.FileSystemObject")
    If Not fso.FileExists("C:\WORK\node_role.json") Then Exit Function
    On Error Resume Next
    Set ts = fso.OpenTextFile("C:\WORK\node_role.json", 1, False)
    If Err.Number <> 0 Then
        Err.Clear
        Exit Function
    End If
    txt = ts.ReadAll
    ts.Close
    On Error GoTo 0
    Set re = New RegExp
    re.IgnoreCase = True
    re.Pattern = """allow_background_daemons""\s*:\s*false"
    If re.Test(txt) Then AllowBackgroundDaemons = False
End Function

Dim WshShell
Set WshShell = CreateObject("WScript.Shell")
Set objWMIService = GetObject("winmgmts:")
Set fso = CreateObject("Scripting.FileSystemObject")
WshShell.CurrentDirectory = "C:\WORK\01_PROJECTS\KOSMODROM"

If WScript.Arguments.Count = 0 Then
    If Not AllowBackgroundDaemons() Then
        ' Laptop client mode: no heavy daemons, no popup, only the local browser bridge
        If fso.FileExists("ps_bridge\start_orbita_silent.vbs") Then
            WshShell.Run "wscript.exe ""ps_bridge\start_orbita_silent.vbs""", 0, False
        End If
        WScript.Quit
    End If

    ' Single-instance guard: stop previous watchdog loops before starting a new one
    Set oldWd = objWMIService.ExecQuery("SELECT * FROM Win32_Process WHERE Name = 'wscript.exe' AND CommandLine LIKE '%kosmodrom_start.vbs%'")
    For Each p In oldWd
        If InStr(p.CommandLine, "--loop") > 0 Then p.Terminate()
    Next

    WshShell.Run "wscript.exe """ & WScript.ScriptFullName & """ --loop", 0, False
    MsgBox "KOSMODROM CUP: STARTED! All background services are active.", 64, "KOSMODROM CUP - START"
    WScript.Quit
End If

Set re = New RegExp
re.Global = True
re.Pattern = "\{[^\}]*""match""\s*:\s*""([^""]+)""[^\}]*""cmd""\s*:\s*""([^""]+)""[^\}]*\}"

Do
    If AllowBackgroundDaemons() Then
        If fso.FileExists("ps_bridge\kosmodrom_services.json") Then
            Set f = fso.OpenTextFile("ps_bridge\kosmodrom_services.json", 1, False, -1)
            txt = f.ReadAll()
            f.Close()
            Set matches = re.Execute(txt)
            For Each m In matches
                matchKey = m.SubMatches(0)
                runCmd = Replace(m.SubMatches(1), "\\", "\")
                If matchKey = "8765" Then
                    Set execCheck = WshShell.Exec("cmd /c netstat -ano | findstr :8765 | findstr LISTENING")
                    outStr = execCheck.StdOut.ReadAll()
                    If Trim(outStr) = "" Then
                        WshShell.Run runCmd, 0, False
                    End If
                Else
                    Set colProcs = objWMIService.ExecQuery("SELECT * FROM Win32_Process WHERE CommandLine LIKE '%" & matchKey & "%'")
                    If colProcs.Count = 0 Then
                        WshShell.Run runCmd, 0, False
                    End If
                End If
            Next
        End If
    Else
        ' Laptop client mode: only keep the local browser bridge (port 8765) alive
        Set execCheck = WshShell.Exec("cmd /c netstat -ano | findstr :8765 | findstr LISTENING")
        outStr = execCheck.StdOut.ReadAll()
        If Trim(outStr) = "" Then
            If fso.FileExists("ps_bridge\start_orbita_silent.vbs") Then
                WshShell.Run "wscript.exe ""ps_bridge\start_orbita_silent.vbs""", 0, False
            End If
        End If
    End If
    WScript.Sleep 10000
Loop
