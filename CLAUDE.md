# 할머니 집 (Blender + 파이썬 코드)

시골 할머니 집(안방, 마루, 마당, 장독대, 부엌, 담 밖 마을)을 코드로 짓고, 휴대폰으로 찍은 것 같은 사진으로 뽑는 폴더다. Blender 화면을 손으로 만지지 않는다. 코드를 고치고 `python3 house.py shot`으로 뽑아 눈으로 본다.

## 처음 받았을 때
1. `house.py`와 `scene/shot.py`, `post/develop.py`를 훑어보고 무엇을 하는지 사용자에게 한두 줄로 알린다.
2. Blender 5.2 이상과 파이썬 3.9 이상이 있는지 본다. 없으면 blender.org와 python.org에서 받아 설치하도록 안내한다.
3. `python3 house.py setup` — 자료 약 640MB를 받는다(빈 공간 2GB).
4. `python3 house.py shot` — 안방, 마루, 마당, 부엌을 한 장씩 `out/`에 뽑는다. 네 장을 사용자에게 보여 준다.

메모리가 작은 컴퓨터면 `--light`를 붙이고 한 장씩 뽑는다. 콘솔에 `실패`나 `Error`가 있으면 그림이 나왔어도 끝난 것이 아니다. `out/log.txt`를 본다.

## 돌리는 법
- 옵션은 `python3 house.py`가 보여 준다. 렌더는 한 번에 하나만 돌린다.
- 고치는 동안은 `--res 432x540 --spp 16`으로 작게, 다 되면 옵션 없이.
- 같은 자리를 다시 뽑으면 앞 그림을 덮어쓴다. 고치기 전과 견주려면 `--out out/고침1`처럼 다른 폴더에 뽑는다.
- 자리 이름: 안방 마루 마당 부엌 감나무 장독대 대문. 영상의 다른 순간은 `--t 초`(0~46), 다른 자리는 `--cam x,y,z --look x,y,z`(첫 값이 음수면 `--cam=-1,2,1.6`처럼 =로 붙인다).

## 자리 (단위 m)
+X 동, +Y 북(집 안쪽), +Z 위. 마당 바닥 z 0, 집 앞 기둥 줄 y 0. 숫자의 정본은 `scene/plan.py`다. 숫자를 옮겨 적지 말고 거기서 가져다 쓴다.
- 부엌 x -6.3~-3.3, 안방 -3.3~.3, 마루방 .3~3.1, 작은방 3.1~5.9. 방바닥 z .80, 툇마루 z .75, 천장 2.98
- 마당 y -10.2~-.8. 감나무 (1.3, -6.6), 장독대 x -6.8~-4.3 y -7.6~-5.2, 대문 x -3.6~-1.2 (남쪽 담 y -10.2)

## 어디를 고치나
무엇을 짓는지는 파일마다 맨 아래 `build()`에 있다.

| 파일 | 맡은 것 | 자주 고치는 함수 |
|---|---|---|
| `scene/mod_room.py` | 안방 속 | 벽지·바닥 `shell`(벽지 색은 `m_wall`), 액자 `photos`, 달력 `calendar`, 시계 `clock`, 문갑 `console`, 텔레비전 `tv`, 문갑 위 `stuff`, 조끼 `vest`, 이불 `bedding`, 바닥 살림 `clutter` |
| `scene/mod_table.py` | 양은상 | 상 `tray`, 커피 `cup`, 귤 `gyuls`, 신문 `news`, 안경 `glasses`, 사탕 `candy` |
| `scene/mod_maru.py` | 처마 밑, 툇마루, 댓돌 | 메주 `meju`, 곶감 `gotgam`, 시래기 `siraegi`, 마늘 `maneul`, 고추 `gochu`, 호박 `hobak`, 김치통 `kimchi`, 신발 `sinbal`, 보행기 `bohaenggi` |
| `scene/mod_house.py` | 집 겉 | 문 `door`, 지붕 `roof`, 처마 `eave`, 부엌문 `kdoor`, 굴뚝 `chimney`, 전선·계량기 `modern` |
| `scene/mod_kitchen.py` | 부엌 속 | 부뚜막 `stove`, 가마솥 `sots`, 불 `fire`, 김 `steam`, 장작 `firewood`, 벽 살림 `tools`, 찬장 `cupboard`, 싱크대 `sink` |
| `scene/mod_yard.py` | 마당 바닥, 담, 대문 | 바닥 `ground`, 블록 담 `block_wall`, 돌담 `stone_wall`, 대문 `gate` |
| `scene/mod_madang.py` | 마당 살림 | 빨래 `laundry`, 평상 `deck`, 수돗가 `tap`, 김장 `kimjang`, 가스통 `gastank`, 자전거 `bicycle` |
| `scene/mod_jang.py` | 장독대 | 독 `jars`, 간장 `soy`, 채반 `basket`, 국화 `mums` |
| `scene/mod_tree.py` | 감나무, 낙엽, 풀 | 나무 `tree`, 낙엽 `litter`, 텃밭 `garden` |
| `scene/mod_village.py` | 담 밖 | 산 `mountains`, 이웃집 `house1`~`house4`, 대숲 `bamboo`, 트럭 `truck`, 전선 `wires` |

- 해와 하늘은 `scene/lib/light.py`, 해의 방향은 `plan.py`의 `SUN_AZ`, `SUN_EL`.
- 모양 도구는 `scene/lib/core.py`, 재질 도구는 `scene/lib/mats.py`. 새로 만들기 전에 여기 있는 것을 쓴다.
- 벽지, 달력, 액자 사진 같은 그림은 `scene/tex/`에 그려 둔 PNG다. 바꿀 때는 크기와 칸 자리를 그대로 둔다. 색만 바꿀 때는 PNG를 건드리지 말고 코드에서 곱하는 색을 고친다(벽지는 `m_wall`의 `t.mul` 값).
- `scene/tex/`의 `.npz`, 불과 김은 미리 계산해 둔 것이라 지우지 않는다.

## 지킬 것
- 한 번에 한 가지만 고치고, 뽑은 그림을 직접 열어 본 뒤 다음으로 간다. 고칠 파일은 먼저 복사해 둔다.
- 새 물건은 이미 있는 물건의 크기, 두께, 때를 보고 맞춘다. 다 짓고 나서 `prompts/00_design.md` 6절의 「들키는 것」 열 가지를 하나씩 대조한다.
- 실제 회사 이름과 로고, 남의 사진은 넣지 않는다.
- 새 방이나 새 집을 지어 달라고 하면 `prompts/README.md`부터 읽는다.
