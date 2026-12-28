"""develop.py — 렌더(EXR)를 휴대폰으로 찍은 것처럼 바꾼다. house.py가 부른다.
영상 장면은 ae.json에 적힌 그 장의 밝기와 흰색을 그대로 쓴다(4일차 영상과 같은 값). 내가 정한 자리에서 뽑은 그림은 저절로 맞춘다."""
import sys, os, json
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); import phone, numpy as np
np.seterr(divide='ignore', over='ignore', invalid='ignore')      # 맥 기본 파이썬(3.9)의 numpy는 행렬 곱마다 헛경고를 낸다. 결과는 같다
J = json.load(open(sys.argv[1], encoding='utf-8')); AE = json.load(open(H + '/ae.json', encoding='utf-8'))
for e, p in J:
    x = phone.read(e); f = str(phone.num(e))
    if os.path.basename(e).startswith('cam'): ev = phone.meter(x); phone.save(p, phone.render(x, ev, phone.white(x, ev), noise=.6))
    elif x.shape[0] >= 1350: phone.one((e, p, AE['ev'][f], AE['wb'][f], AE['bp'].get(f)))
    else: phone.save(p, phone.render(x, AE['ev'][f], AE['wb'][f], bp=AE['bp'].get(f)))
    print('저장', p, flush=True)
