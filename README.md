# korean-tts-pronunciation

**한국어 TTS 대본을 '사람이 말하는 그대로' 만드는 에이전트 스킬.**
숫자·기호·약어 읽기와 표준 발음법 30항(된소리·ㄴ 첨가·유음화 예외)을 정리해, AI 에이전트가 TTS 입력 문장을 만들 때 바로 따를 수 있게 했습니다.

> An Agent Skill for writing Korean text-to-speech scripts: native vs Sino-Korean number readings, symbols and acronyms, and the 30 articles of the Korean Standard Pronunciation rules (tensification, ㄴ-insertion, lateralization exceptions), with a dependency-free normalizer script.

## 왜 필요한가
TTS 엔진은 글자를 그대로 읽습니다.

| 대본 | 엔진이 흔히 읽는 소리 | 사람이 읽는 소리 |
|---|---|---|
| 6개 | 육 개 | **여섯 개** |
| 6월 | 육월 | **유월** |
| 14.7개 | 십사 점 칠 개 (딱딱함) | **십사 점 칠 개 / 십사쩜칠 개** |
| 2~3명 | 이 물결 삼 명 | **두세 명** |
| 정답은 3번 | 정답은 세 번 | **정답은 삼 번** |
| AI | 아이 | **에이아이** |
| 색연필 | 새견필 | **생년필** |
| 갈등 | 갈등 | **갈뜽** |

글쓰기용 한국어 스킬은 있지만, **소리 내어 읽는 한국어**를 다루는 스킬은 없어서 만들었습니다.

## 설치
```bash
# skills CLI
npx skills add jaypakdevkr/korean-tts-pronunciation

# GitHub CLI
gh skill install jaypakdevkr/korean-tts-pronunciation --agent claude-code

# Claude Code 플러그인
claude /plugin marketplace add jaypakdevkr/korean-tts-pronunciation
claude /plugin install korean-tts-pronunciation@korean-tts-pronunciation
```
또는 `skills/korean-tts-pronunciation/SKILL.md` 하나만 에이전트에게 전달해도 됩니다 (참고 파일은 필요할 때만 읽도록 구성).

## 구성
```
skills/korean-tts-pronunciation/
├─ SKILL.md                         # 작업 순서 + 핵심 규칙 1쪽 요약
├─ references/
│  ├─ 01-standard-pronunciation.md  # 표준 발음법 7장 30항 + TTS 영향도(A/B/C)
│  ├─ 02-numbers.md                 # 고유어/한자어, 단위명사, 날짜·시간·돈·전화번호
│  ├─ 03-tensification-insertion.md # 철자에 안 보이는 된소리·ㄴ 첨가 단어장
│  ├─ 04-symbols-abbreviations.md   # 수식·기호·약어·외래어
│  ├─ 05-prosody.md                 # 띄어 읽기·쉼·억양
│  ├─ 06-engine-notes.md            # ElevenLabs·Google·Azure·국내 엔진 메모
│  └─ sources.md
├─ scripts/
│  ├─ ko_say.py                     # 숫자·단위 → 읽는 말 (표준 라이브러리만)
│  └─ test_ko_say.py
└─ examples/
   ├─ pronunciation.json            # 발음 사전(바꿔 읽기) 예시
   └─ before-after.md
```

## 스크립트
```bash
python3 skills/korean-tts-pronunciation/scripts/ko_say.py "스티커 6종을 다 모으려면 평균 14.7개"
# 스티커 여섯 종을 다 모으려면 평균 십사 점 칠 개

python3 skills/korean-tts-pronunciation/scripts/ko_say.py --mode colloquial \
  --dict skills/korean-tts-pronunciation/examples/pronunciation.json \
  -f script.txt --log changes.log
```
- `--mode standard`(기본, 소수점 '점') / `colloquial`(소수점 '쩜')
- `--dict`: `{"표기": "읽는 말"}` 발음 사전, `--log`: 변경 내역

## 원칙
1. 자막(쓰는 글)과 읽는 문장(TTS 입력)을 분리한다.
2. 엔진이 맞게 읽는 단어는 건드리지 않는다. 틀린 단어만 발음 사전에 등록한다.
3. 표준 발음이 기본, 필요하면 구어 모드. 규범상 비표준인 과잉 된소리(효꽈, 짝다)는 쓰지 않는다.
4. 첫 오디오는 반드시 사람이 듣는다.

## 근거
국립국어원 「표준어 규정」 제2부 표준 발음법, 「한글 맞춤법」, 표준국어대사전, 한국어 TTS 텍스트 정규화 연구, 각 TTS 엔진 문서. 자세한 목록은 [sources.md](skills/korean-tts-pronunciation/references/sources.md).

## 기여
발음이 틀리는 단어·문장을 이슈로 알려 주세요. `test_ko_say.py`에 사례를 추가하는 PR을 환영합니다.

## 라이선스
코드(`scripts/`)는 MIT, 문서는 CC BY 4.0.
