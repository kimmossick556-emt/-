# 검증 도구 (세계수 신성 연출 패치)

로블록스 스튜디오 없이 스크립트를 실행해 보기 위한 도구다. 패치 zip 에는 넣지 않았다.

- `roblox_mock.lua` — 로블록스 API 흉내. 모르는 클래스·속성·자료형·열거형이 쓰이면 바로 에러를 낸다.
- `run_mock.py` — Luau 소스를 표준 Lua 5.4 로 살짝 옮겨(`+=`, `pairs` 없는 `for`, `if` 식) 실행한다. `pip install lupa` 필요.
- `extract_scripts.py` — 플레이스 파일(.rbxlx)에서 모든 스크립트를 파일로 꺼낸다.
- `test_zonefx.py` / `test_setup.py` — 클라이언트 효과 스크립트 / 설치 도구·조명 스크립트 실행 시험.
- `dump_fx.py` — HQ_ZoneFX 가 만든 Beam·입자·조명을 JSON 으로 뽑는다 (미리보기 렌더용).

```
python tools/verify/extract_scripts.py PetRPG_HQ_v5.2/PetRPG_World_v5.2.rbxlx /tmp/scripts
python tools/verify/test_zonefx.py PetRPG_HQ_v5.2/Source/WorldTreeHoly/lua
python tools/verify/test_setup.py  PetRPG_HQ_v5.2/Source/WorldTreeHoly/lua /tmp/scripts
```

한계: 표준 Lua 로 옮겨 돌리는 것이라 실제 Luau 문법 검사나 실제 엔진 동작 확인을 대신하지는 못한다.
