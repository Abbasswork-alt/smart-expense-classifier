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
    # A completed WAV detaches its input; another Recognize() would throw and
    # discard the transcript we already received.
    $parts = do {
        $result = $engine.Recognize()
        if ($result -and $result.Confidence -lt 0.20) { exit 3 }
        if ($result) { $result.Text }
    } while ($result -and $engine.AudioState -ne [System.Speech.Recognition.AudioState]::Stopped)
    [Console]::Write(($parts -join ' '))
} finally {
    $engine.Dispose()
    $stream.Dispose()
}
