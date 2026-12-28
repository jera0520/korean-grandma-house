# 할머니 집 (Blender + Claude Code)

<p>
<img src="docs/room.jpg" width="24%" alt="안방">
<img src="docs/porch.jpg" width="24%" alt="마루">
<img src="docs/yard.jpg" width="24%" alt="마당">
<img src="docs/kitchen.jpg" width="24%" alt="부엌">
</p>

스레드 [@jinlamyeon 4일차 영상](https://www.threads.com/@jinlamyeon/post/DhcwW7aDVQl)에 나온 시골 할머니 집이에요. Claude Opus 5.6이 쓴 파이썬 코드를 Blender로 돌리면 위 그림 네 장이 그대로 나와요. 집을 지을 때 쓴 프롬프트도 `prompts/`에 있어요.

## Claude Code에 붙여 넣기

```
아래 주소에서 파일을 받아 설명서대로 돌려 줘. 돌리기 전에 코드부터 훑어봐 줘.
안방, 마루, 마당, 부엌을 한 장씩 뽑아 보여 주고, 그다음은 내가 말하는 대로 고쳐 줘.
https://github.com/jera0520/korean-grandma-house
```

그다음은 말로 고치면 돼요. 아래는 「벽지를 연한 분홍으로 바꿔 줘」라고 한 번 말한 결과예요(왼쪽이 처음).

<img src="docs/pink.jpg" width="720" alt="벽지만 연한 분홍으로 바뀐 안방">

## 직접 돌리기
Claude가 없어도 그림은 나와요.

1. [Blender](https://www.blender.org/download/) 5.2 이상(무료)과 파이썬 3.9 이상을 설치해요.
2. 이 폴더에서 아래 두 줄을 돌려요. 첫 줄은 처음 한 번만이에요. 자료 640MB를 받으니 빈 공간이 2GB쯤 있어야 해요.

```
python3 house.py setup
python3 house.py shot
```

`out/` 폴더에 그림이 나와요. 옵션은 `python3 house.py`를 치면 보여요.

| 하고 싶은 것 | 명령 |
|---|---|
| 다른 곳 뽑기 | `python3 house.py shot 장독대 감나무 대문` |
| 영상의 그 초에서 뽑기(0~46) | `python3 house.py shot --t 2,31` |
| 작게 빨리 뽑기 | `python3 house.py shot 안방 --res 432x540 --spp 16` |
| 메모리가 작을 때 | `python3 house.py shot 안방 --light` |
| 고치기 전 그림을 남기고 뽑기 | `python3 house.py shot 안방 --out out/고침1` |
| Blender로 열어 볼 파일 남기기 | `python3 house.py shot 안방 --save out/house.blend` |

## 시험한 환경
- 맥미니(Apple M6, 메모리 32GB), Blender 5.2.3에서만 돌려 봤어요. 네 장이 2분 40초쯤 걸렸고, 메모리를 19GB까지 썼어요. `--light`를 붙이면 10GB쯤이에요.
- 윈도와 리눅스, 다른 그래픽카드에서는 아직 안 돌려 봤어요. 그래픽카드가 없으면 CPU로 그려서 많이 느려요.
- 안 되면 `out/log.txt` 끝부분을 Claude에게 붙여 주세요.

## 들어 있는 것과 없는 것
- 있어요: 안방, 마루, 마당, 장독대, 감나무, 부엌, 담 밖 마을을 짓는 코드. 재질 그림, 불과 김, 카메라가 걷는 길. 지을 때 쓴 프롬프트.
- 없어요: 46초 영상을 통째로 뽑는 명령과 소리. 영상은 이 코드로 그림 1,386장을 뽑아 이은 것인데, 맥미니로 여덟 시간 넘게 걸렸어요.

## 써도 되는 범위
코드는 MIT, 프롬프트와 그림은 CC BY 4.0이에요. 뽑은 그림을 영상이나 글에 써도 되고, 고쳐서 다시 나눠도 돼요. 프롬프트를 옮길 때는 아래 원작자 이름도 같이 적어 주세요.

## 출처
- 참고한 원작: Gary 曹淦(X @GaryAIytb)의 「江南老家」 https://github.com/garycaogan/gary-hometown-3d (코드 MIT, 문서 CC BY 4.0). 만드는 방법과 프롬프트를 한국 시골집에 맞게 고쳐 썼고, 집 코드는 보고 배워 새로 썼어요.
- 재질 사진과 하늘: Poly Haven(CC0, 목록은 `assets.csv`)
- 액자 속 사람 모형: Blender Studio(CC0)

자세한 것은 `CREDITS.md`에 있어요.

## English
A Korean countryside grandma's house, built with Python code in Blender. Claude Opus 5.6 wrote the code. Tested only on a Mac mini (Apple M6, 32 GB) with Blender 5.2.3.

```
python3 house.py setup              # once: downloads 640 MB of textures
python3 house.py shot               # renders room, porch, yard, kitchen into out/
python3 house.py shot jars tree gate
```

Code: MIT. Prompts (in Korean) and images: CC BY 4.0. Method and prompts adapted from [gary-hometown-3d](https://github.com/garycaogan/gary-hometown-3d) by Gary 曹淦 (CC BY 4.0). Textures and sky: Poly Haven (CC0).
