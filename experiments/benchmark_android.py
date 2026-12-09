"""Run against a booted emulator using the Android SDK and JDK 17."""
import hashlib
import json
import math
import os
from pathlib import Path
import re
import statistics
import subprocess
import tempfile
import time
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SDK = Path(os.environ.get("ANDROID_HOME",Path(os.environ["LOCALAPPDATA"])/"Android/Sdk"))
BT = SDK/"build-tools/35.0.0"
JAR = SDK/"platforms/android-35/android.jar"
APK = ROOT/"mobile/build/app/outputs/flutter-apk/app-release.apk"
SRC = ROOT/"mobile/benchmark"
OUT = ROOT/"reports/expense_audit"


def run(*args):
    p = subprocess.run([str(a) for a in args],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding="utf-8",errors="replace")
    if p.returncode: raise RuntimeError(p.stdout)
    return p.stdout.strip()


def main():
    serial=os.environ.get("ANDROID_SERIAL","emulator-5554")
    def adb(*a): return run(SDK/"platform-tools/adb.exe","-s",serial,*a)
    shell=lambda *a: adb("shell",*a)
    if shell("getprop","ro.kernel.qemu")!="1": raise ValueError("Use the disposable benchmark emulator.")
    OUT.mkdir(parents=True, exist_ok=True)
    def network_state():
        settings = {k:shell("settings","get","global",k) for k in ["airplane_mode_on","wifi_on","mobile_data"]}
        settings["no_active_default_network"] = "Active default network: none" in shell("dumpsys","connectivity")
        assert [settings[k] for k in ["airplane_mode_on","wifi_on","mobile_data"]] == ["1","0","0"],settings
        assert settings["no_active_default_network"],settings
        return settings
    with tempfile.TemporaryDirectory(dir=ROOT/"tmp") as work:
        w=Path(work)
        run("javac","-encoding","UTF-8","--release","8","-cp",JAR,"-d",w,SRC/"Probe.java",SRC/"Paste.java")
        run(BT/"d8.bat","--min-api","26","--lib",JAR,"--output",w,*sorted(w.glob("org/expense/probe/*.class")))
        probe=w/"probe.apk"
        run(BT/"aapt.exe","package","-f","-M",SRC/"AndroidManifest.xml","-I",JAR,"-F",probe)
        with zipfile.ZipFile(probe,"a") as z:z.write(w/"classes.dex","classes.dex")
        run("keytool","-genkeypair","-keystore",w/"key.p12","-storepass","test1234","-keypass","test1234","-alias","probe","-keyalg","RSA","-dname","CN=local probe")
        run(BT/"apksigner.bat","sign","--ks",w/"key.p12","--ks-pass","pass:test1234",probe)
        adb("install","-r",APK)
        if shell("pm","path","org.expense.probe"):
            adb("uninstall","org.expense.probe")
        adb("install","-r",probe)
        shell("input","keyevent","KEYCODE_WAKEUP")
        shell("wm","dismiss-keyguard")
        shell("cmd","connectivity","airplane-mode","enable")
        shell("svc","wifi","disable")
        shell("svc","data","disable")
        time.sleep(2)
        offline = network_state()
        raw=shell("am","instrument","-w","org.expense.probe/.Probe")
        (OUT/"android_instrumentation.txt").write_text(raw,encoding="utf-8")
        matched=re.search(r"measurements=(\[.*\])",raw)
        if not matched:raise RuntimeError(raw)
        data=json.loads(matched[1])
        # Preserve device timings before metadata, validation or APK inspection can fail.
        (OUT/"android_runs.json").write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
        assert len(data)==42 and sum(r["mode"]=="cold" for r in data)==6 and sum(r["mode"]=="warm" for r in data)==36
        assert all(math.isfinite(r["ms"]) and r["ms"]>0 for r in data)
        after = network_state()
    sizes={}
    with zipfile.ZipFile(APK) as z:
        for name in ("unified.tflite","unified_features.json"):
            asset=z.read("assets/flutter_assets/assets/"+name)
            assert asset==(ROOT/"mobile/assets"/name).read_bytes()
            sizes[name]=len(asset)
    device=shell("getprop","ro.boot.qemu.avd_name")
    if not device:
        try:
            lines=[line.strip() for line in adb("emu","avd","name").splitlines() if line.strip() and line.strip()!="OK"]
            device=next(iter(lines),"unknown emulator")
        except RuntimeError:
            device="unknown emulator"
    result=dict(measurement_environment="Android emulator; not physical-device or inference-only timings",device=device,android=shell("getprop","ro.build.version.release"),abi=shell("getprop","ro.product.cpu.abi"),mode="release",apk_bytes=APK.stat().st_size,apk_sha256=hashlib.sha256(APK.read_bytes()).hexdigest(),asset_bytes=sizes,assets_match_checkout=True,network_settings=offline,network_settings_after=after,runs=data,
                timers={"cold":"Process stopped first. Device monotonic time from launch command through model loading, clipboard helper activity and its fixed 450 ms wait, text clearing/entry, activation and observed correct category. Includes shell/accessibility overhead; OS file cache may be warm.",
                        "warm":"Device monotonic time from accessibility button action to observed correct category after input entry. Includes UI rendering, accessibility and 15ms polling."})
    result["percentile_method"]="Nearest rank: sorted milliseconds at ceil(0.95*n), using 1-based indexing."
    result["per_input"]=[]
    for sample in dict.fromkeys(r["input"] for r in data):
        rows=[r for r in data if r["input"]==sample]
        assert len(rows)==7 and sum(r["mode"]=="cold" for r in rows)==1 and sum(r["mode"]=="warm" for r in rows)==6
        result["per_input"].append(dict(input=sample,expected_observed=rows[0]["expected_observed"],cold_passes=1,warm_passes=6))
    for mode in ["cold","warm"]:
        ms=sorted(r["ms"] for r in data if r["mode"]==mode)
        result[mode]=dict(n=len(ms),median_ms=statistics.median(ms),p95_ms=ms[math.ceil(.95*len(ms))-1])
    path=OUT/"android.json"
    path.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print(result["cold"],result["warm"])


if __name__=="__main__": main()

