#Requires AutoHotkey v2.0
#SingleInstance Force

if not A_IsAdmin {
    try Run '*RunAs "' A_AhkPath '" /restart "' A_ScriptFullPath '"'
    ExitApp
}

global MyExplorerHwnd := 0

*SC029:: {
    global MyExplorerHwnd
    DetectHiddenWindows false

    if (MyExplorerHwnd && WinExist("ahk_id " MyExplorerHwnd)) {
        if (WinActive("ahk_id " MyExplorerHwnd) && WinGetMinMax("ahk_id " MyExplorerHwnd) != -1) {
            WinMinimize "ahk_id " MyExplorerHwnd
        } else {
            if (WinGetMinMax("ahk_id " MyExplorerHwnd) = -1)
                WinRestore "ahk_id " MyExplorerHwnd
            WinActivate "ahk_id " MyExplorerHwnd
            WinMaximize "ahk_id " MyExplorerHwnd
        }
        return
    }

    before := WinGetList("ahk_class CabinetWClass ahk_exe explorer.exe")
    Run 'explorer.exe shell:MyComputerFolder'

    Loop 30 {
        Sleep 50
        after := WinGetList("ahk_class CabinetWClass ahk_exe explorer.exe")
        for hwnd in after {
            isNew := true
            for oldHwnd in before {
                if (hwnd = oldHwnd) {
                    isNew := false
                    break
                }
            }
            if (isNew) {
                MyExplorerHwnd := hwnd
                WinActivate "ahk_id " MyExplorerHwnd
                WinMaximize "ahk_id " MyExplorerHwnd
                return
            }
        }
    }
}
