#!/usr/bin/env python3
"""할머니 집 — 코드로 집을 짓고 사진처럼 뽑기.
  python3 house.py setup                          처음 한 번. 그림 자료(약 640MB)를 받고, 필요한 파이썬 묶음을 이 폴더 안(.venv)에만 설치
  python3 house.py shot                           안방, 마루, 마당, 부엌을 한 장씩 out/ 에
  python3 house.py shot 장독대 감나무              골라서 뽑기 (안방 마루 마당 부엌 감나무 장독대 대문)
  python3 house.py shot --t 2,31                  영상의 그 초(0~46)에서
  python3 house.py shot --cam=2.5,-3.5,1.6 --look=-1,1,1.2 --fov 55     내가 정한 자리에서 (단위 m, 자리는 CLAUDE.md)
  python3 house.py shot 안방 --res 432x540 --spp 16     작게 빨리
  python3 house.py shot 안방 --light              메모리가 작은 컴퓨터에서 (재질 그림을 줄임)
  python3 house.py shot 안방 --out out/고침1        다른 폴더에 뽑기 (같은 폴더면 앞 그림을 덮어쓴다)
  python3 house.py shot 안방 --save out/house.blend     Blender로 열어 볼 파일도 남기기
Blender가 다른 데 있으면 BLENDER=<실행 파일 경로>를 앞에 붙인다."""
import os, sys, subprocess, json, shutil, tempfile, glob, hashlib, zipfile, re, time
R = os.path.dirname(os.path.abspath(__file__)); V = os.path.join(R, '.venv'); PY = os.path.join(V, 'Scripts', 'python.exe') if os.name == 'nt' else os.path.join(V, 'bin', 'python')
URL = 'https://github.com/jera0520/korean-grandma-house/releases/download/v1/'
DATA = json.load(open(os.path.join(R, 'data.json'), encoding='utf-8'))      # [파일 이름, 크기, sha256]
SPOT = {'안방': 4.4, '마루': 11.8, '마당': 10.6, '부엌': 44.5, '감나무': 16.8, '장독대': 28.6, '대문': 24.6}
SAME = {'room': '안방', 'porch': '마루', 'maru': '마루', 'yard': '마당', 'kitchen': '부엌', 'tree': '감나무', 'jars': '장독대', 'gate': '대문'}
def blender():
    c = [os.environ.get('BLENDER'), shutil.which('blender'), '/Applications/Blender.app/Contents/MacOS/Blender', os.path.expanduser('~/Applications/Blender.app/Contents/MacOS/Blender'), *sorted(glob.glob('C:/Program Files/Blender Foundation/Blender*/blender.exe'), reverse=True)]
    p = next((x for x in c if x and os.path.exists(x)), None) or sys.exit('Blender를 못 찾음. blender.org에서 5.2를 받아 설치하거나, 앞에 BLENDER=<경로>를 붙이세요.')
    o = subprocess.run([p, '--version'], capture_output=True, text=True, encoding='utf-8', errors='replace').stdout; v = re.search(r'Blender (\d+)\.(\d+)', o)
    if v and (int(v[1]), int(v[2])) < (5, 2): sys.exit(f'Blender {v[1]}.{v[2]}이 깔려 있음. 5.2 이상이 필요합니다.')
    return p
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''): h.update(b)
    return h.hexdigest()
def fetch(name, size):
    """받다가 끊기면 이어 받는다. 손으로 받은 파일을 이 폴더에 두어도 그것을 쓴다"""
    p = os.path.join(R, name)
    if os.path.exists(p) and os.path.getsize(p) == size: return p
    print(f'받는 중 {name} ({size / 1e6:.0f}MB, 모두 {len(DATA)}조각)', flush=True); curl = shutil.which('curl')
    if curl:
        for _ in range(4):
            if subprocess.call([curl, '-L', '--fail', '-sS', '-C', '-', '--retry', '3', '-o', p, URL + name]) == 0: break
            time.sleep(3)
    else:
        import urllib.request
        with urllib.request.urlopen(URL + name) as i, open(p, 'wb') as o: shutil.copyfileobj(i, o, 1 << 20)
    if not os.path.exists(p) or os.path.getsize(p) != size: sys.exit(f'{name}을 다 못 받음. 다시 돌리면 이어 받습니다. 안 되면 {URL}{name} 을 손으로 받아 이 폴더에 두고 다시 돌리세요.')
    return p
def setup():
    b = blender(); ok = os.path.join(R, '.data_ok')
    if not os.path.exists(ok):
        done = set(open(ok + '.part', encoding='utf-8').read().split()) if os.path.exists(ok + '.part') else set()      # 앞서 받아 푼 조각은 건너뛴다
        for name, size, h in DATA:
            if h in done: continue
            p = fetch(name, size)
            if sha(p) != h: os.remove(p); sys.exit(f'{name}이 깨져서 지웠습니다. 다시 돌리세요.')
            with zipfile.ZipFile(p) as z:
                for n in z.namelist():
                    if not os.path.realpath(os.path.join(R, n)).startswith(os.path.realpath(os.path.join(R, 'scene')) + os.sep): sys.exit(f'이상한 경로가 들어 있음: {n}')
                z.extractall(R)
            os.remove(p); open(ok + '.part', 'a', encoding='utf-8').write(h + '\n')
        os.replace(ok + '.part', ok)
    if not os.path.exists(PY): subprocess.check_call([sys.executable, '-m', 'venv', V])
    subprocess.check_call([PY, '-m', 'pip', 'install', '-q', '--disable-pip-version-check', '-r', os.path.join(R, 'requirements.txt')]); print('준비 끝. Blender:', b, '\n다음: python3 house.py shot')
def shot(a):
    if not os.path.exists(PY) or not os.path.exists(os.path.join(R, '.data_ok')): sys.exit('먼저: python3 house.py setup')
    o = {'--t': None, '--cam': None, '--look': None, '--fov': None, '--res': None, '--spp': None, '--save': None, '--out': None}; names = []; light = False; i = 0; a = [y for x in a for y in (x.split('=', 1) if x.startswith('--') and '=' in x else [x])]      # --cam=-1,2,1.6 꼴도 받는다
    while i < len(a):
        if a[i] == '--light': light = True
        elif a[i] in o:
            if i + 1 >= len(a): sys.exit(f'{a[i]} 뒤에 값이 없습니다')
            o[a[i]] = a[i + 1]; i += 1
        elif SAME.get(a[i], a[i]) in SPOT: names.append(SAME.get(a[i], a[i]))
        else: sys.exit(f'모르는 말: {a[i]}\n{__doc__}')
        i += 1
    if (o['--cam'] is None) != (o['--look'] is None): sys.exit('--cam과 --look은 같이 적습니다')
    out = os.path.abspath(o['--out'] or os.path.join(R, 'out')); os.makedirs(out, exist_ok=True); exr = tempfile.mkdtemp(prefix='house_'); jobs = os.path.join(exr, 'jobs.json'); b = blender()
    if o['--cam']: goal = [os.path.join(out, time.strftime('내자리_%H%M%S.jpg'))]; what = ['--cam=' + o['--cam'], '--look=' + o['--look']] + (['--fov', o['--fov']] if o['--fov'] else [])
    else:
        T = [(f'{float(t):04.1f}초', float(t)) for t in o['--t'].split(',')] if o['--t'] else [(n, SPOT[n]) for n in (names or ['안방', '마루', '마당', '부엌'])]
        goal = [os.path.join(out, n + '.jpg') for n, _ in T]; what = ['--frames', ','.join(str(int(round(t * 30)) + 1) for _, t in T)]
    if o['--res']: what += ['--res', o['--res']]
    if o['--spp']: what += ['--spp', o['--spp']]
    if light: what += ['--light']
    if o['--save']: s = os.path.abspath(o['--save']); os.makedirs(os.path.dirname(s), exist_ok=True); what += ['--save', s]
    log = os.path.join(out, 'log.txt'); print(f'집을 짓고 {len(goal)}장을 뽑는 중. 자세한 기록은 {log}', flush=True); env = dict(os.environ)
    if sys.platform == 'darwin': env.setdefault('CYCLES_METAL_GROW_PERCENT', '0'); env.setdefault('CYCLES_METAL_WORKING_SET_PERCENT', '55')      # 그래픽 메모리를 다 차지하지 않게
    try:
        with open(log, 'w', encoding='utf-8') as f:
            p = subprocess.Popen([b, '-b', '--factory-startup', '--disable-autoexec', '-P', os.path.join(R, 'scene', 'shot.py'), '--', *what, '--exr', exr, '--jobs', jobs], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace', env=env)
            for l in p.stdout:
                f.write(l)
                if l.startswith(('그리는 장치', '지은 시간', '그림 ', '실패', '저장')) or 'Error' in l or ('does not exist' in l and 's_0000.png' not in l): print(l.rstrip()[:300], flush=True)
            p.wait()
        if not os.path.exists(jobs): sys.exit(f'그림이 안 나왔습니다. {log} 끝을 보세요. 메모리가 모자라 꺼졌으면 --light를 붙여 보세요.')
        E = json.load(open(jobs)); json.dump(list(zip(E, goal)), open(jobs, 'w', encoding='utf-8')); subprocess.check_call([PY, os.path.join(R, 'post', 'develop.py'), jobs])
    finally: shutil.rmtree(exr, ignore_errors=True)
if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['setup']: setup()
    elif a[:1] == ['shot']: shot(a[1:])
    else: print(__doc__)
