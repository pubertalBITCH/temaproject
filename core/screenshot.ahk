#Requires AutoHotkey v2.0
#SingleInstance Force
Persistent()

; ==============================================================================
; КОСМОДРОМ — Единый настраиваемый конструктор горячих клавиш (AHK v2)
; ==============================================================================
; 
; Уважаемый пользователь! 
; Этот скрипт является полноценным настраиваемым конструктором горячих клавиш.
; Весь наш стартовый витринный набор собран в единой карте `HotkeysConfig` ниже.
; 
; КАК ЭТИМ ПОЛЬЗОВАТЬСЯ:
; 
; а) Переназначить любую клавишу из витринного образца:
;    Просто измените строковое обозначение комбинации в ключе карты.
;    Пример: хотите повесить бэкап и пуш не на `^!SC030` (Ctrl+Alt+B), а на `^!n` (Ctrl+Alt+N):
;    Замените ключа `"Ctrl + Alt + B (SC030)"` / `"^!SC030"` на нужную комбинацию.
; 
; б) Добавить сколько угодно своих новых горячих клавиш (для проектов, команд, файлов):
;    Добавьте новую строку в карту `HotkeysConfig` по аналогии с существующими:
;    `"Ctrl + Alt + X (SC...)": { action: () => Run("notepad.exe"), desc: "Описание моей новой кнопки" }`
;    Скрипт автоматически зарегистрирует её и добавит в окно справки и меню трея!
; 
; в) Удалить или закомментировать любую ненужную комбинацию без поломки скрипта:
;    Просто удалите строку из карты или закомментируйте её точку с запятой `;`.
;    Динамическая регистрация сама обработает только активные элементы.
; ==============================================================================

global HotkeysConfig := Map(
    ; 1. Запуск встроенного средства выделения области экрана (Windows Snipping Tool)
    "F8", Map(
        "action", (*) => Run("ms-screenclip:"),
        "desc", "F8 — запуск ms-screenclip: (выделение области экрана)"
    ),
    
    ; 2. Вставка из буфера обмена (альтернатива Ctrl+V через скан-код)
    "^SC01A", Map(
        "action", (*) => Send("^v"),
        "desc", "Ctrl + ] (SC01A) — вставка из буфера обмена (^v)"
    ),
    
    ; 3. Бэкап + синхронизация со всеми репозиториями (Ctrl + Alt + B)
    "^!SC030", Map(
        "action", BackupAndPush,
        "desc", "Ctrl + Alt + B (SC030) — бэкап + GitHub Auto-Sync"
    ),
    
    ; 4. Явный Push через core/push.py (Ctrl + Alt + G)
    "^!SC022", Map(
        "action", PushRepo,
        "desc", "Ctrl + Alt + G (SC022) — Git Push через core/push.py"
    ),
    
    ; 5. Открыть корневую папку проекта в Проводнике (Ctrl + Alt + P)
    "^!SC019", Map(
        "action", OpenProjectDir,
        "desc", "Ctrl + Alt + P (SC019) — открыть папку проекта в Проводнике"
    ),
    
    ; 6. Открыть лог-файл бэкапа в Notepad (Ctrl + Alt + L)
    "^!SC026", Map(
        "action", OpenBackupLog,
        "desc", "Ctrl + Alt + L (SC026) — открыть backup.log в Notepad"
    ),
    
    ; 7. Вызвать всплывающую шпаргалку по всем активным хоткеям (Ctrl + Alt + H)
    "^!SC023", Map(
        "action", ShowHelp,
        "desc", "Ctrl + Alt + H (SC023) — эта шпаргалка"
    ),
    
    ; 8. Меню выбора горячего кэша ИИ (Ctrl + Alt + C)
    "^!SC02E", Map(
        "action", ShowContextMenu,
        "desc", "Ctrl + Alt + C (SC02E) — меню выбора контекста для ИИ"
    ),
    
    ; 9. Живой журнал сессии (санитайз + буфер) (Ctrl + Alt + J)
    "^!SC024", Map(
        "action", CopySessionLog,
        "desc", "Ctrl + Alt + J (SC024) — живой журнал последних шагов (эстафета)"
    )
)

; --- Динамическая регистрация горячих клавиш из конфигурационной карты ----------

for key, item in HotkeysConfig
{
    try
    {
        Hotkey(key, item["action"])
    }
    catch as err
    {
        TrayTip("Ошибка регистрации хоткея: " . key, "КОСМОДРОМ", 1)
    }
}

; --- Пути и инфраструктурные переменные ---------------------------------------

global ROOT := "C:\Users\user\Downloads\temaproject"
global PYTHONW := "C:\Users\user\AppData\Local\Programs\Python\Python315\pythonw.exe"
global VENV_PYTHONW := ROOT "\.venv\Scripts\pythonw.exe"
global BACKUP_PY := ROOT "\core\auto_backup.py"
global PUSH_PY := ROOT "\core\push.py"
global CLEANER_PY := ROOT "\projects\downloads_cleaner\cleaner.py"
global WATCHDOG_PY := ROOT "\projects\my_project\src\watchdog.py"
global START_VBS := ROOT "\projects\my_project\start_bot.vbs"
global BACKUP_LOG := ROOT "\backup\backup.log"
global CONTEXT_MD := ROOT "\handoff\PROJECT_CONTEXT.md"
; Путь к приватному горячему кэшу берём из локального (gitignored) ini,
; чтобы не хардкодить приватные имена проектов в коммитящемся файле.
global AHK_LOCAL_INI := A_ScriptDir "\ahk_local.ini"
global PROJECT_FOCUS_MD := ResolveProjectFocusMd()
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

ResolveProjectFocusMd()
{
    global ROOT, AHK_LOCAL_INI
    rel := ReadIniValue(AHK_LOCAL_INI, "paths", "PROJECT_FOCUS_MD")
    if (rel = "")
        rel := "projects\my_project\PROJECT_CONTEXT.md"
    if InStr(rel, ":") || SubStr(rel, 1, 1) = "\"
        return rel
    return ROOT "\" . rel
}

ReadIniValue(file, section, key)
{
    ; Надёжное чтение ini через FileRead с явной кодировкой UTF-8:
    ; IniRead в AHK чувствителен к UTF-8 без BOM и к относительным путям.
    if !FileExist(file)
        return ""
    text := ""
    try
        text := FileRead(file, "UTF-8")
    catch
        return ""
    section := StrLower(section)
    key := StrLower(key)
    cur := ""
    for line in StrSplit(text, "`n", "`r")
    {
        line := Trim(StrReplace(line, Chr(0xFEFF), ""))
        if (line = "")
            continue
        first := SubStr(line, 1, 1)
        if (first = ";" || first = "#")
            continue
        if (first = "[")
        {
            close := InStr(line, "]")
            cur := StrLower(Trim(SubStr(line, 2, close ? close - 2 : 0)))
            continue
        }
        eq := InStr(line, "=")
        if !eq
            continue
        if (cur = section && StrLower(Trim(SubStr(line, 1, eq - 1))) = key)
            return Trim(SubStr(line, eq + 1))
    }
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
    wmi := ComObjGet("winmgmts:")
    for proc in wmi.InstancesOf("Win32_Process")
    {
        cmd := proc.CommandLine ? proc.CommandLine : ""
        if (InStr(cmd, text) > 0)
            return true
    }
    return false
}

RunHiddenWait(cmd, workDir := "")
{
    global ROOT, CREATE_NO_WINDOW
    if (workDir = "")
        workDir := ROOT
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
    global HotkeysConfig
    helpText := "КОСМОДРОМ: Активные горячие клавиши (Конструктор AHK):`n`n"
    for key, item in HotkeysConfig
    {
        helpText .= item["desc"] . "`n"
    }
    helpText .= "`nВы можете свободно переназначать, добавлять или удалять любые комбинации в верхней части скрипта в карте HotkeysConfig!`n`nПункты трея защищены от дубликатов по таймауту и ProcessWithText."
    MsgBox(helpText, "Шпаргалка КОСМОДРОМ")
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
    global PROJECT_FOCUS_MD
    CopyContextFile(PROJECT_FOCUS_MD, "ВЕКТОР / TG Bot (Фокус)")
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
    sanitized := RegExReplace(sanitized, "i)((?:api[_-]?key|token|secret|password|passwd|pwd|authorization)\s*[:=]\s*)[^\s,;`"']+", "$1***SECRET***")
    sanitized := RegExReplace(sanitized, "\bAIza[0-9A-Za-z_\-]{20,}\b", "***SECRET***")
    sanitized := RegExReplace(sanitized, "\bsk-[A-Za-z0-9_\-]{16,}\b", "***SECRET***")
    sanitized := RegExReplace(sanitized, "\bgh[pousr]_[A-Za-z0-9_]{20,}\b", "***SECRET***")
    sanitized := RegExReplace(sanitized, "\b\d{7,12}:[A-Za-z0-9_\-]{20,}\b", "***SECRET***")
    steps := 0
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
        wmi := ComObjGet("winmgmts:")
        for proc in wmi.InstancesOf("Win32_Process")
        {
            cmd := proc.CommandLine ? proc.CommandLine : ""
            if (InStr(proc.Name, "python") = 1 && InStr(cmd, "\projects\") > 0 && InStr(cmd, "\src\main.py") > 0)
            {
                try proc.Terminate()
            }
        }
        return
    }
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
