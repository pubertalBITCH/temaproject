#Requires AutoHotkey v2.0
#SingleInstance Force
Persistent()

; --- Пути и защита от дублей -------------------------------------------------
; Один экземпляр скрипта (#SingleInstance Force) и один экземпляр каждой
; тяжёлой задачи (ProcessWithText + AllowAction) — повторный клик по трею
; не порождает второй бэкап, пуш, сортировщик или watchdog.

global ROOT := "C:\Users\user\Downloads\temaproject"
global PYTHONW := "C:\Users\user\AppData\Local\Programs\Python\Python315\pythonw.exe"
global VENV_PYTHONW := ROOT "\.venv\Scripts\pythonw.exe"
global BACKUP_PY := ROOT "\core\auto_backup.py"
global PUSH_PY := ROOT "\core\push.py"
global CLEANER_PY := ROOT "\projects\downloads_cleaner\cleaner.py"
global WATCHDOG_PY := ROOT "\projects\tg_control\src\watchdog.py"
global START_VBS := ROOT "\projects\tg_control\start_bot.vbs"
global BACKUP_LOG := ROOT "\backup\backup.log"
global CONTEXT_MD := ROOT "\handoff\PROJECT_CONTEXT.md"
global BOT_CONTEXT_MD := ROOT "\projects\tg_control\BOT_CONTEXT.md"
global SESSION_LOG_MD := ROOT "\handoff\SESSION_ROLLING.md"
global SESSION_LOG_PY := ROOT "\core\session_log.py"
global CREATE_NO_WINDOW := 0x08000000
global LastAction := Map()

PythonExe()
{
    global PYTHONW, VENV_PYTHONW
    if FileExist(PYTHONW)
        return PYTHONW
    if FileExist(VENV_PYTHONW)
        return VENV_PYTHONW
    return ""
}

AllowAction(key, minSec)
{
    global LastAction
    now := A_TickCount
    last := LastAction.Has(key) ? LastAction[key] : 0
    if (now - last < minSec * 1000)
        return false
    LastAction[key] := now
    return true
}

ProcessWithText(text)
{
    ; WMI напрямую (ComObjGet), без powershell.exe и мелькающей консоли.
    wmi := ComObjGet("winmgmts:")
    for proc in wmi.InstancesOf("Win32_Process")
    {
        cmd := proc.CommandLine ? proc.CommandLine : ""
        if (InStr(cmd, text) > 0)
            return true
    }
    return false
}

; Запуск без консольного окна: CreateProcessW + CREATE_NO_WINDOW (0x08000000).
; RunWait(..., "Hide") не гарантирует отсутствие мелькания консоли, поэтому
; для консольных python.exe используем явный флаг создания процесса.
RunHiddenWait(cmd, workDir := "")
{
    global ROOT, CREATE_NO_WINDOW
    if (workDir = "")
        workDir := ROOT
    ; STARTUPINFO: 104 байта на x64, 68 на x86; первое поле — cb.
    si := Buffer(A_PtrSize = 8 ? 104 : 68, 0)
    NumPut("UInt", si.Size, si, 0)
    pi := Buffer(A_PtrSize = 8 ? 24 : 16, 0)
    cmdBuf := Buffer(StrPut(cmd, "UTF-16") * 2, 0)
    StrPut(cmd, cmdBuf, "UTF-16")
    ok := DllCall("CreateProcessW", "Ptr", 0, "Ptr", cmdBuf, "Ptr", 0, "Ptr", 0, "Int", 0,
                  "UInt", CREATE_NO_WINDOW, "Ptr", 0, "Str", workDir,
                  "Ptr", si, "Ptr", pi, "Int")
    if (!ok)
        return false
    hProc := NumGet(pi, 0, "Ptr")
    hThread := NumGet(pi, A_PtrSize, "Ptr")
    DllCall("WaitForSingleObject", "Ptr", hProc, "UInt", 0xFFFFFFFF)
    DllCall("CloseHandle", "Ptr", hThread)
    DllCall("CloseHandle", "Ptr", hProc)
    return true
}

RunPython(script, title)
{
    global ROOT
    if !FileExist(script)
    {
        TrayTip("Не найден скрипт: " . script, "КОСМОДРОМ", 1)
        return false
    }
    exe := PythonExe()
    if (exe = "")
    {
        TrayTip("Не найден pythonw.exe (системный или .venv)", "КОСМОДРОМ", 1)
        return false
    }
    RunWait('"' exe '" "' script '"', ROOT, "Hide")
    TrayTip(title, "КОСМОДРОМ", 1)
    return true
}

; --- Существующие хоткеи (F8 и Ctrl+SC01A без изменений) ---------------------

; F8 — запуск средства выделения области экрана (ms-screenclip:)
F8::Run "ms-screenclip:"

; Вставка из буфера обмена
^SC01A::Send "^v"

; --- Хоткеи панели управления (скан-коды — работают на любой раскладке) ------

; Ctrl + Alt + B (SC030) — бэкап + Git Auto-Sync
^!SC030::BackupAndPush()
; Ctrl + Alt + G (SC022) — явный Push через core/push.py
^!SC022::PushRepo()
; Ctrl + Alt + P (SC019) — открыть папку проекта в Проводнике
^!SC019::OpenProjectDir()
; Ctrl + Alt + L (SC026) — открыть лог-файл backup.log в Notepad
^!SC026::OpenBackupLog()
; Ctrl + Alt + H (SC023) — шпаргалка со всеми горячими клавишами скрипта
^!SC023::ShowHelp()
; Ctrl + Alt + C (SC02E) — меню выбора горячего кэша для ИИ (общий / фокус TG)
^!SC02E::ShowContextMenu()
; Ctrl + Alt + J (SC024) — живой журнал сессии (санитайз + буфер)
^!SC024::CopySessionLog()

; --- Действия хоткеев и пунктов меню трея -----------------------------------

BackupAndPush(*)
{
    global BACKUP_PY
    if !AllowAction("backup", 30)
        return
    if ProcessWithText(BACKUP_PY)
    {
        TrayTip("Бэкап уже выполняется — дубль не запущен", "КОСМОДРОМ", 1)
        return
    }
    RunPython(BACKUP_PY, "Бэкап и GitHub синхронизированы!")
}

PushRepo(*)
{
    global PUSH_PY
    if !AllowAction("push", 60)
        return
    if ProcessWithText(PUSH_PY)
    {
        TrayTip("Push уже выполняется — дубль не запущен", "КОСМОДРОМ", 1)
        return
    }
    RunPython(PUSH_PY, "Git Push выполнен!")
}

SortDownloads(*)
{
    global CLEANER_PY
    if !AllowAction("sort", 30)
        return
    if ProcessWithText(CLEANER_PY)
    {
        TrayTip("Разбор Загрузок уже идёт — дубль не запущен", "КОСМОДРОМ", 1)
        return
    }
    RunPython(CLEANER_PY, "Загрузки разобраны по категориям!")
}

OpenProjectDir(*)
{
    global ROOT
    if DirExist(ROOT)
        Run("C:\Windows\explorer.exe " . ROOT)
    else
        TrayTip("Папка проекта не найдена", "КОСМОДРОМ", 1)
}

OpenBackupLog(*)
{
    global BACKUP_LOG
    if FileExist(BACKUP_LOG)
        Run("C:\Windows\System32\notepad.exe " . BACKUP_LOG)
    else
        TrayTip("Лог бэкапа ещё не создан", "КОСМОДРОМ", 1)
}

ShowHelp(*)
{
    MsgBox("Горячие клавиши этого скрипта:`nF8 — запуск ms-screenclip: (выделение области экрана)`nCtrl + ] (SC01A) — вставка из буфера обмена (^v)`nCtrl + Alt + B (SC030) — бэкап + GitHub Auto-Sync`nCtrl + Alt + G (SC022) — Git Push через core/push.py`nCtrl + Alt + P (SC019) — открыть папку проекта в Проводнике`nCtrl + Alt + L (SC026) — открыть backup.log в Notepad`nCtrl + Alt + H (SC023) — эта шпаргалка`nCtrl + Alt + C (SC02E) — меню: 1) Космодром (общий кэш) или 2) ВЕКТОР / TG Bot (фокус)`nCtrl + Alt + J (SC024) — живой журнал последних 10 шагов (эстафета)`n`nПункты трея дублируются защитой по ProcessWithText + таймауту.")
}

; --- Горячий кэш для ИИ: всплывающее меню выбора (Ctrl+Alt+C) ----------------

ShowContextMenu(*)
{
    ctxMenu := Menu()
    ctxMenu.Add("1. Космодром (Общий кэш)", CopyCoreContext)
    ctxMenu.Add("2. ВЕКТОР / TG Bot (Фокус)", CopyBotContext)
    ctxMenu.Show()
}

CopyContextFile(path, label)
{
    if !FileExist(path)
    {
        TrayTip("Не найден файл: " . path, "КОСМОДРОМ", 1)
        return
    }
    try
        A_Clipboard := FileRead(path, "UTF-8")
    catch as e
    {
        TrayTip("Не удалось прочитать контекст", "КОСМОДРОМ", 1)
        return
    }
    ToolTip("Скопировано: " . label)
    SetTimer(() => ToolTip(), -1500)
}

CopyCoreContext(*)
{
    global CONTEXT_MD
    CopyContextFile(CONTEXT_MD, "Космодром (Общий кэш)")
}

CopyBotContext(*)
{
    global BOT_CONTEXT_MD
    CopyContextFile(BOT_CONTEXT_MD, "ВЕКТОР / TG Bot (Фокус)")
}

CopySessionLog(*)
{
    global SESSION_LOG_MD, SESSION_LOG_PY, ROOT
    if !FileExist(SESSION_LOG_MD)
    {
        TrayTip("Не найден журнал: " . SESSION_LOG_MD, "КОСМОДРОМ", 1)
        return
    }
    exe := PythonExe()
    if (exe = "")
    {
        TrayTip("Не найден pythonw.exe (системный или .venv)", "КОСМОДРОМ", 1)
        return
    }
    sanitized := ""
    if FileExist(SESSION_LOG_PY)
    {
        tmpOut := A_Temp "\cosmodrom_session_rolling.txt"
        try FileDelete(tmpOut)
        cmd := '"' exe '" "' SESSION_LOG_PY '" sanitize --in "' SESSION_LOG_MD '" --out "' tmpOut '"'
        ; CREATE_NO_WINDOW: без мелькающей консоли даже для python.exe.
        if RunHiddenWait(cmd, ROOT) && FileExist(tmpOut)
        {
            try sanitized := FileRead(tmpOut, "UTF-8")
            try FileDelete(tmpOut)
        }
    }
    if (sanitized = "")
    {
        try sanitized := FileRead(SESSION_LOG_MD, "UTF-8")
    }
    if (Trim(sanitized) = "")
    {
        TrayTip("Журнал пуст — копировать нечего", "КОСМОДРОМ", 1)
        return
    }
    ; Фолбэк-санитайзер на случай отсутствия Python-скрипта: маскируем типовые секреты.
    sanitized := RegExReplace(sanitized, "i)((?:api[_-]?key|token|secret|password|passwd|pwd|authorization)\s*[:=]\s*)[^\s,;`"']+", "$1***SECRET***")
    sanitized := RegExReplace(sanitized, "\bAIza[0-9A-Za-z_\-]{20,}\b", "***SECRET***")
    sanitized := RegExReplace(sanitized, "\bsk-[A-Za-z0-9_\-]{16,}\b", "***SECRET***")
    sanitized := RegExReplace(sanitized, "\bgh[pousr]_[A-Za-z0-9_]{20,}\b", "***SECRET***")
    sanitized := RegExReplace(sanitized, "\b\d{7,12}:[A-Za-z0-9_\-]{20,}\b", "***SECRET***")
    steps := 0
    ; считаем шаги по заголовкам "### время | проект"
    for line in StrSplit(sanitized, "`n", "`r")
        if (SubStr(line, 1, 4) = "### ")
            steps += 1
    try
    {
        A_Clipboard := sanitized
        ToolTip("Скопировано: живой журнал сессии (эстафета) — шагов: " . steps)
        SetTimer(() => ToolTip(), -1800)
        TrayTip("Живой журнал (санитайз) в буфере: " . steps . " шагов", "КОСМОДРОМ", 1)
    }
    catch as e
    {
        TrayTip("Не удалось скопировать журнал", "КОСМОДРОМ", 1)
    }
}

; --- TG-панель: рестарт только main.py, watchdog оставляем живым -------------

RestartTgBot(*)
{
    global ROOT, WATCHDOG_PY, START_VBS
    if !AllowAction("restart", 15)
        return
    TrayTip("Перезапуск TG-бота...", "КОСМОДРОМ", 1)
    if FileExist(WATCHDOG_PY) && ProcessWithText(WATCHDOG_PY)
    {
        ; Watchdog жив: завершаем только ребёнка, он поднимет нового за <= 5 сек
        ; и не создаст дубль (start_main повторно проверяет порт).
        wmi := ComObjGet("winmgmts:")
        for proc in wmi.InstancesOf("Win32_Process")
        {
            cmd := proc.CommandLine ? proc.CommandLine : ""
            if (InStr(proc.Name, "python") = 1 && InStr(cmd, "tg_control\src\main.py") > 0)
            {
                try proc.Terminate()
            }
        }
        return
    }
    ; Watchdog не запущен: VBS сам проверит дубли и поднимет ровно один экземпляр.
    if FileExist(START_VBS)
        Run('"' START_VBS '"', ROOT, "Hide")
    else
        TrayTip("Не найден start_bot.vbs", "КОСМОДРОМ", 1)
}

; --- Кастомное меню трея (A_TrayMenu) ---------------------------------------

A_TrayMenu.Add("Перезапустить TG-бота", RestartTgBot)
A_TrayMenu.Add("Сделать бэкап и Push", BackupAndPush)
A_TrayMenu.Add("Git Push (репозитории)", PushRepo)
A_TrayMenu.Add("Открыть папку проекта", OpenProjectDir)
A_TrayMenu.Add("Открыть лог бэкапа", OpenBackupLog)
A_TrayMenu.Add("Справка по клавишам", ShowHelp)
A_TrayMenu.Add("Скопировать контекст для ИИ (Ctrl+Alt+C)", ShowContextMenu)
A_TrayMenu.Add("Скопировать живой журнал сессии (Ctrl+Alt+J)", CopySessionLog)
A_TrayMenu.Add("Разобрать Загрузки", SortDownloads)
