# Asks the speech recogniser that Windows carries (System.Speech, the desktop engine: it runs on this computer and
# sends nothing anywhere) which run of a script's words each sound file starts with. Called by voice.py.
#   -Grammar  an SRGS grammar that allows any run of consecutive words of the script, and says where the run starts
#   -List     a text file, one WAV path a line (16 kHz, one channel, one stretch of the reading each)
#   -Out      where to write what was heard, as JSON: for each file the place in the script of the first word of
#             its first phrase (-1 if none was heard) and, for every word of that phrase, its text, how sure the
#             recogniser is (0 to 1), when it begins (seconds from the start of the file) and how long it lasts
# Only the first phrase of a file is read: the place of a later one in the file is not given reliably. voice.py
# sends what follows a phrase again as a file of its own.
param([string]$Grammar, [string]$List, [string]$Out)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$culture = New-Object System.Globalization.CultureInfo('en-US')
$engine = New-Object System.Speech.Recognition.SpeechRecognitionEngine($culture)
$engine.LoadGrammar((New-Object System.Speech.Recognition.Grammar($Grammar)))
$engine.InitialSilenceTimeout = [TimeSpan]::FromSeconds(10)
$engine.BabbleTimeout = [TimeSpan]::FromSeconds(0)
$engine.EndSilenceTimeout = [TimeSpan]::FromSeconds(3)
$engine.EndSilenceTimeoutAmbiguous = [TimeSpan]::FromSeconds(3)
try { $engine.UpdateRecognizerSetting('CFGConfidenceRejectionThreshold', 0) } catch { }
$found = New-Object System.Collections.ArrayList
foreach ($wav in [System.IO.File]::ReadAllLines($List)) {
    if (-not $wav) { continue }
    $engine.SetInputToWaveFile($wav)
    $result = $engine.Recognize()
    $entry = [ordered]@{ file = $wav; first = -1; confidence = 0.0; words = @() }
    if ($result -and $result.Semantics -and $null -ne $result.Semantics.Value) {
        $entry.first = [int]$result.Semantics.Value
        $entry.confidence = [math]::Round($result.Confidence, 3)
        # a word's place is counted from the start of the phrase's own sound, and that from the start of the file
        $from = $result.Audio.AudioPosition.TotalSeconds
        $rows = New-Object System.Collections.ArrayList
        foreach ($word in $result.Words) {
            $audio = $result.GetAudioForWordRange($word, $word)
            [void]$rows.Add(@($word.Text, [math]::Round($word.Confidence, 3),
                              [math]::Round($from + $audio.AudioPosition.TotalSeconds, 3), [math]::Round($audio.Duration.TotalSeconds, 3)))
        }
        $entry.words = $rows
    }
    [void]$found.Add($entry)
    $engine.SetInputToNull()
}
[System.IO.File]::WriteAllText($Out, (ConvertTo-Json -InputObject $found -Depth 6), (New-Object System.Text.UTF8Encoding($false)))
