"""Wait only for explicitly supplied local installer/download processes, then train verified models."""
import json,subprocess,sys,time
from pathlib import Path
import psutil

def monitor(pids):
    tasks=['distil','xlm']
    status={k:'waiting for weights and libraries' for k in tasks}
    log=Path('reports/phase5/transformer_status.json')
    workers=[psutil.Process(i) if psutil.pid_exists(i) else None for i in pids]
    def running(i):
        return workers[i] is not None and workers[i].is_running()
    deadline=time.monotonic()+43200
    while tasks:
        log.write_text(json.dumps(status,indent=2))
        for key in tasks.copy():
            index=1 if key=='distil' else 2
            ready=(Path('tmp/phase5weights')/key/'revision.txt').is_file()
            if running(0) or running(index):
                if time.monotonic()<deadline:
                    continue
            tasks.remove(key)
            if not ready or not Path('tmp/phase5libs/torch/__init__.py').exists():
                status[key]='blocked: missing verified weights or PyTorch'
                continue
            status[key]='running'
            log.write_text(json.dumps(status,indent=2))
            with Path('reports/phase5',key+'.log').open('w') as f:
                ret=subprocess.run([sys.executable,'-m','experiments.phase5.transformer',key],stdout=f,stderr=f)
            status[key]='finished' if not ret.returncode else 'failed: see log'
        log.write_text(json.dumps(status,indent=2))
        if tasks:
            time.sleep(30)

if __name__=='__main__':
    monitor(list(map(int,sys.argv[1:])) or [0,0,0])
