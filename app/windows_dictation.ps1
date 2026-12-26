param([string]$Language)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
Add-Type -AssemblyName System.Speech
$recognizer = [System.Speech.Recognition.SpeechRecognitionEngine]::InstalledRecognizers() |
    Where-Object { $_.Culture.TwoLetterISOLanguageName -eq $Language } | Select-Object -First 1
if (!$recognizer) { exit 2 }
$engine = [System.Speech.Recognition.SpeechRecognitionEngine]::new($recognizer)
$stream = [IO.MemoryStream]::new([Convert]::FromBase64String([Console]::In.ReadToEnd()))
try {
    $engine.LoadGrammar([System.Speech.Recognition.DictationGrammar]::new())
    $engine.SetInputToWaveStream($stream)
    $parts = while ($result = $engine.Recognize()) { $result.Text }
    [Console]::Write(($parts -join ' '))
} finally {
    $engine.Dispose()
    $stream.Dispose()
}
