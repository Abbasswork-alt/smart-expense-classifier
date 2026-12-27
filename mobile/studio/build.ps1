param([Parameter(Mandatory)][string]$Sdk, [Parameter(Mandatory)][string]$Jdk)
$ErrorActionPreference = 'Stop'
$env:JAVA_HOME = $Jdk
$env:Path = "$Jdk/bin;$env:Path"
$bt = "$Sdk/build-tools/35.0.0"
$platform = "$Sdk/platforms/android-35/android.jar"
$stage = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
New-Item -Type Directory "$stage/classes","$stage/dex" | Out-Null
function Run([string]$tool, [string[]]$arguments) {
    & $tool @arguments
    if ($LASTEXITCODE) { throw "$tool failed ($LASTEXITCODE)" }
}
Push-Location $PSScriptRoot
try {
    Run "$bt/aapt2.exe" @("compile","--dir","res","-o","$stage/res.zip")
    Run "$bt/aapt2.exe" @("link","-I",$platform,"--manifest","AndroidManifest.xml","-o","$stage/base.apk","$stage/res.zip")
    Run "$Jdk/bin/javac.exe" @("-source","8","-target","8","-classpath",$platform,"-d","$stage/classes","app/src/main/java/com/example/expense_mobile/StudioActivity.java")
    Run "$Jdk/bin/jar.exe" @("cf","$stage/classes.jar","-C","$stage/classes",".")
    Run "$bt/d8.bat" @("--min-api","26","--lib",$platform,"--output","$stage/dex","$stage/classes.jar")
    Run "$Jdk/bin/jar.exe" @("uf","$stage/base.apk","-C","$stage/dex","classes.dex")
    Run "$bt/zipalign.exe" @("-f","4","$stage/base.apk","$stage/aligned.apk")
    $key = Join-Path $env:USERPROFILE ".android/debug.keystore"
    if (!(Test-Path $key)) {
        New-Item -Type Directory -Force (Split-Path $key) | Out-Null
        Run "$Jdk/bin/keytool.exe" @("-genkeypair","-keystore",$key,"-storepass","android","-keypass","android","-alias","androiddebugkey","-dname","CN=Android Debug","-keyalg","RSA","-validity","10000")
    }
    Run "$bt/apksigner.bat" @("sign","--ks",$key,"--ks-pass","pass:android","--out","Violet-8544.apk","$stage/aligned.apk")
    Run "$bt/apksigner.bat" @("verify","Violet-8544.apk")
} finally { Pop-Location }
