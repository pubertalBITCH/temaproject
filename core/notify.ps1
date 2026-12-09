# core/notify.ps1 — показывает нативное Windows-уведомление (Toast Notification).
#
# Использование:
#   powershell -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File core\notify.ps1 -Title "Заголовок" -Message "Текст уведомления"
#
# WinRT-типы явно загружаются в сессии — гарантированно работает в Windows PowerShell 5.1.
# Уведомление попадает в Центр уведомлений / журнал Windows.
# Скрипт не падает с ошибкой, если уведомления отключены в системе.

param(
    [string]$Title = "TemaProject",
    [string]$Message = ""
)

try {
    # Явная загрузка WinRT-типов (работает в PS 5.1; в PS 7 уже доступны по умолчанию)
    [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
    [Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] | Out-Null
    [Windows.UI.Notifications.ToastTemplateType, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null

    $AppId = '{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe'

    # XML-документ уведомления (шаблон ToastText02)
    $doc = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02)

    # Заполняем строки заголовка и текста
    $text1 = $doc.SelectSingleNode("//text[1]")
    if ($text1) { $text1.InnerText = $Title }
    $text2 = $doc.SelectSingleNode("//text[2]")
    if ($text2) { $text2.InnerText = $Message }

    # Показываем уведомление
    $notifier = [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($AppId)
    $notifier.Show([Windows.UI.Notifications.ToastNotification]::new($doc))
} catch {
    # Уведомления могут быть отключены в системе — не падаем с ошибкой
    Write-Warning ("Toast notification suppressed: " + $_.Exception.Message)
}
