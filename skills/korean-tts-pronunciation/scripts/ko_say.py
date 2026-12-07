#!/usr/bin/env python3
"""
ko_say — 한국어 TTS용 '읽는 문장' 변환기 (표준 라이브러리만 사용)

대본에 쓴 숫자·단위·기호를 사람이 소리 내어 읽는 말로 바꾼다.
  6개 → 여섯 개          20명 → 스무 명          2~3개 → 두세 개
  14.7개 → 십사 점 칠 개 (구어 모드: 십사쩜칠 개)
  6분의 1 → 육 분의 일    50% → 오십 퍼센트        16cm → 십육 센티미터
  100만 번 → 백만 번      6월 → 유월               010-1234-5678 → 공일공, 일이삼사, 오육칠팔
  3대 2 → 삼 대 이        3번 보기 → 삼 번 보기    1번째 → 첫 번째

사용:
  python3 ko_say.py "평균 14.7개가 필요합니다"               # 표준 모드
  python3 ko_say.py --mode colloquial "평균 14.7개"           # 소수점 '쩜'
  python3 ko_say.py --dict pronunciation.json -f script.txt --log changes.log
  (라이브러리) from ko_say import say; say("6개", mode="colloquial", aliases={...})

규칙 근거: ../references/02-numbers.md (숫자), ../references/03-tensification-insertion.md (바꿔 읽기 사전)
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SINO_DIG = "영일이삼사오육칠팔구"
NATIVE_ONES = ["", "한", "두", "세", "네", "다섯", "여섯", "일곱", "여덟", "아홉"]
NATIVE_TENS = ["", "열", "스물", "서른", "마흔", "쉰", "예순", "일흔", "여든", "아흔"]
# 이웃한 두 수의 어림수 (2~3개 → 두세 개)
APPROX = {(1, 2): "한두", (2, 3): "두세", (3, 4): "서너", (4, 5): "네댓", (5, 6): "대여섯", (6, 7): "예닐곱",
          (7, 8): "일고여덟", (8, 9): "여덟아홉"}

# 고유어 수사와 어울리는 단위명사 (1~99일 때)
NATIVE_UNITS = [
    "개", "명", "번", "장", "마리", "살", "시", "시간", "가지", "칸", "조각", "종", "통", "바퀴", "줄", "잔", "병", "권", "대",
    "벌", "켤레", "송이", "그루", "채", "척", "쪽", "사람", "군데", "곳", "판", "알", "봉지", "상자", "걸음", "달", "끼", "모금",
    "발", "방", "쌍", "자루", "접시", "그릇", "덩어리", "손", "통", "포기", "톨", "닢", "꼬치", "가닥", "줄기", "푼",
]
# 한자어 수사로 읽는 단위 (기호 → 읽는 말). 값 앞 공백 여부는 SPACE_BEFORE 로 결정
SINO_UNITS = {
    "km": "킬로미터", "cm": "센티미터", "mm": "밀리미터", "m": "미터", "kg": "킬로그램", "mg": "밀리그램", "g": "그램",
    "ml": "밀리리터", "mL": "밀리리터", "L": "리터", "l": "리터", "%": "퍼센트", "°C": "도", "℃": "도", "°": "도",
    "km/h": "킬로미터", "GB": "기가바이트", "MB": "메가바이트", "TB": "테라바이트", "kWh": "킬로와트시",
    "초": "초", "분": "분", "원": "원", "년": "년", "월": "월", "일": "일", "회": "회", "층": "층", "호": "호", "위": "위",
    "배": "배", "점": "점", "등": "등", "주": "주", "주년": "주년", "개월": "개월", "세": "세", "인분": "인분", "인": "인",
    "평": "평", "편": "편", "부": "부", "차": "차", "기": "기", "학년": "학년", "교시": "교시", "달러": "달러", "엔": "엔",
    "유로": "유로", "위안": "위안", "번지": "번지", "동": "동", "리": "리", "항": "항", "조": "조", "장": None,
}
SINO_UNITS = {k: v for k, v in SINO_UNITS.items() if v is not None}
# '번' 뒤에 이 말이 오면 번호(한자어): 3번 보기 → 삼 번 보기
BEON_NUMBER_NOUNS = ("보기", "문제", "출구", "버스", "게이트", "트랙", "타자", "선", "홈", "방", "자리", "좌석", "카드", "채널", "항목",
                     "선수", "타석", "레인", "문", "질문", "그림", "사진", "칸")
BEON_NUMBER_BEFORE = re.compile(r"((정답|답|번호|등번호)[은는을를이가도]?|반|학년|조|팀|호|동)\s*$")


# ---------- 수 → 말 ----------
def sino(n: int) -> str:
    """정수 → 한자어. 만 단위로 끊어 띄운다 (12345678 → 천이백삼십사만 오천육백칠십팔)"""
    if n == 0:
        return "영"
    parts = []
    for unit_val, unit_name in ((10**16, "경"), (10**12, "조"), (10**8, "억"), (10**4, "만")):
        if n >= unit_val:
            q, n = divmod(n, unit_val)
            parts.append(("" if (q == 1 and unit_name == "만") else _sino_small(q)) + unit_name)
    if n:
        parts.append(_sino_small(n))
    return " ".join(parts)


def _sino_small(n: int) -> str:
    s = ""
    for val, name in ((1000, "천"), (100, "백"), (10, "십")):
        if n >= val:
            q, n = divmod(n, val)
            s += ("" if q == 1 else SINO_DIG[q]) + name
    if n:
        s += SINO_DIG[n]
    return s


def native(n: int) -> str:
    """1~99 → 고유어 관형형 (1→한, 20→스무, 21→스물한). 범위 밖은 한자어."""
    if not 1 <= n <= 99:
        return sino(n)
    t, o = divmod(n, 10)
    if t == 2 and o == 0:
        return "스무"
    return NATIVE_TENS[t] + NATIVE_ONES[o]


def decimal(s: str, mode: str) -> str:
    i, _, f = s.replace(",", "").partition(".")
    frac = "".join(SINO_DIG[int(c)] for c in f)
    if mode == "colloquial":
        return f"{sino(int(i))}쩜{frac}"
    return f"{sino(int(i))} 점 {frac}"


def digits(s: str, zero: str = "공") -> str:
    return "".join(zero if c == "0" else SINO_DIG[int(c)] for c in s if c.isdigit())


# ---------- 규칙 ----------
_UNITS_ALL = sorted(set(NATIVE_UNITS) | set(SINO_UNITS), key=len, reverse=True)
NUM = r"(\d[\d,]*(?:\.\d+)?)"
RE_PHONE = re.compile(r"(?<!\d)(0\d{1,2})-(\d{3,4})-(\d{4})(?!\d)")
RE_SCORE = re.compile(r"(?<![\d.])(\d+)\s*(?:대|:)\s*(\d+)(?![\d.]|\s*(?:" + "|".join(map(re.escape, _UNITS_ALL)) + r"))")
RE_ORD = re.compile(r"(\d+)\s*번째")
RE_FRAC = re.compile(r"(\d+)\s*분의\s*(\d+)")
RE_MONTH = re.compile(r"(\d{1,2})\s*월")
RE_BIG = re.compile(r"(\d+(?:\.\d+)?)\s*(만|억|조)(?![가-힣]*원\s*짜리)")
RE_RANGE = re.compile(r"(\d+)\s*[~∼-]\s*(\d+)\s*(" + "|".join(map(re.escape, _UNITS_ALL)) + r")")
RE_UNIT = re.compile(NUM + r"(\s?)(" + "|".join(map(re.escape, _UNITS_ALL)) + r")(?![a-zA-Z])")
RE_BARE = re.compile(NUM)

SPACE_BEFORE = {"킬로미터", "센티미터", "밀리미터", "미터", "킬로그램", "밀리그램", "그램", "밀리리터", "리터", "퍼센트",
                "기가바이트", "메가바이트", "테라바이트", "킬로와트시", "달러", "엔", "유로", "위안"}


# native_max 와 상관없이 1~99를 항상 고유어로 읽는 단위 (나이·시각·기간)
ALWAYS_NATIVE = {"살", "시", "시간", "달"}


def _unit_word(num: str, unit: str, following: str, preceding: str, mode: str, native_max: int = 99) -> str:
    if "." in num:
        word = decimal(num, mode)
    else:
        n = int(num.replace(",", ""))
        limit = 99 if unit in ALWAYS_NATIVE else native_max
        if unit == "번" and (following.lstrip().startswith(BEON_NUMBER_NOUNS) or BEON_NUMBER_BEFORE.search(preceding)):
            word = sino(n)  # 번호
        elif unit in NATIVE_UNITS and unit not in SINO_UNITS and 1 <= n <= limit:
            word = native(n)
        else:
            word = sino(n)
    spoken_unit = SINO_UNITS.get(unit, unit)
    sep = " " if (unit in NATIVE_UNITS and unit not in SINO_UNITS) or spoken_unit in SPACE_BEFORE else ""
    return f"{word}{sep}{spoken_unit}"


# ---------- 쉼(휴지) ----------
# 문장 첫머리의 담화 표지·접속어 뒤 쉼표 → 조금 긴 쉼 (references/05-prosody.md)
DISCOURSE_MARKERS = ("단", "다만", "그런데", "하지만", "그러나", "그래서", "그러니까", "즉", "곧", "예를 들어", "예컨대", "이를테면",
                     "첫째", "둘째", "셋째", "결국", "사실", "반면", "게다가", "물론", "그럼", "자", "또")
RE_DISCOURSE = re.compile(r"(^|[.?!]\s+)(" + "|".join(sorted(map(re.escape, DISCOURSE_MARKERS), key=len, reverse=True)) + r"),\s*")
RE_PAUSE_MARK = re.compile(r"\[쉼(?:\s*([\d.]+))?\]")  # 대본에 직접: [쉼] 또는 [쉼 0.8]


def _break(sec: float, style: str) -> str:
    if style == "ssml":  # ElevenLabs multilingual v2·flash, Google·Azure SSML
        return f'<break time="{sec:g}s" />'
    if style == "v3":  # ElevenLabs v3 오디오 태그
        return " [long pause] " if sec >= 0.8 else " [pause] "
    return ", "  # none: 쉼표로만


def say(text: str, mode: str = "standard", aliases: dict[str, str] | None = None, log: list | None = None,
        native_max: int = 99, breaks: str = "none", marker_pause: float = 0.5, default_pause: float = 0.6) -> str:
    """대본 문장 → TTS 입력 문장.
    mode: 'standard'(소수점 '점') | 'colloquial'(소수점 '쩜')
    native_max: 고유어로 읽는 최대 수 (기본 99). 통계·뉴스체는 49 등으로 낮추면 '구십구 명'처럼 읽는다.
                살·시·시간·달은 항상 99까지 고유어.
    breaks: 'none'(쉼표만) | 'ssml'(<break time="0.5s" />) | 'v3'([pause] 태그)
            - 대본의 [쉼], [쉼 0.8] 표시를 쉼으로 바꾸고
            - 문장 첫머리 '단, / 다만, / 그런데, …' 뒤에 marker_pause 초 쉼을 넣는다."""

    def rec(kind, before, after):
        if log is not None and before != after:
            log.append(f"{kind}: {before} -> {after}")

    # 쉼 표시는 숫자 변환 전에 자리표시자로 빼 둔다 (0.8 같은 숫자가 바뀌지 않도록)
    held: list[str] = []

    def hold(s: str) -> str:
        held.append(s)
        return chr(0xE000 + len(held) - 1)

    if breaks != "none":
        def pause_mark(m):
            out = hold(_break(float(m.group(1)) if m.group(1) else default_pause, breaks))
            rec("쉼", m.group(0), held[-1])
            return out

        text = RE_PAUSE_MARK.sub(pause_mark, text)

        def marker(m):
            rec("쉼", f"{m.group(2)},", f"{m.group(2)}, {_break(marker_pause, breaks)}")
            return f"{m.group(1)}{m.group(2)},{hold(_break(marker_pause, breaks))} "

        text = RE_DISCOURSE.sub(marker, text)
    else:
        text = re.sub(r"\s*" + RE_PAUSE_MARK.pattern + r"\s*", ", ", text)

    def sub(regex, fn, kind):
        nonlocal text
        def wrap(m):
            out = fn(m)
            rec(kind, m.group(0), out)
            return out
        text = regex.sub(wrap, text)

    sub(RE_PHONE, lambda m: ", ".join(digits(g) for g in m.groups()), "전화번호")
    sub(RE_SCORE, lambda m: f"{sino(int(m.group(1)))} 대 {sino(int(m.group(2)))}", "점수·비율")
    sub(RE_ORD, lambda m: ("첫" if m.group(1) == "1" else native(int(m.group(1)))) + " 번째", "서수")
    sub(RE_FRAC, lambda m: f"{sino(int(m.group(1)))} 분의 {sino(int(m.group(2)))}", "분수")
    sub(RE_MONTH, lambda m: {"6": "유월", "10": "시월"}.get(m.group(1).lstrip("0") or "0", sino(int(m.group(1))) + "월"), "월")
    sub(RE_BIG, lambda m: (decimal(m.group(1), mode) + m.group(2)) if "." in m.group(1)
        else sino(int(m.group(1)) * {"만": 10**4, "억": 10**8, "조": 10**12}[m.group(2)]), "만·억·조")

    def range_fn(m):
        a, b, unit = int(m.group(1)), int(m.group(2)), m.group(3)
        if unit in NATIVE_UNITS and unit not in SINO_UNITS and (a, b) in APPROX:
            return f"{APPROX[(a, b)]} {unit}"
        return f"{_unit_word(str(a), unit, '', '', mode, native_max)}에서 {_unit_word(str(b), unit, '', '', mode, native_max)}"

    sub(RE_RANGE, range_fn, "범위")

    # 주변 문맥(앞뒤 몇 글자)을 보도록 한 번에 하나씩 치환
    out, pos = [], 0
    for m in RE_UNIT.finditer(text):
        w = _unit_word(m.group(1), m.group(3), text[m.end():m.end() + 6], text[max(0, m.start() - 8):m.start()], mode, native_max)
        rec("단위", m.group(0), w)
        out.append(text[pos:m.start()] + w)
        pos = m.end()
    text = "".join(out) + text[pos:]

    sub(RE_BARE, lambda m: decimal(m.group(1), mode) if "." in m.group(1) else sino(int(m.group(1).replace(",", ""))), "숫자")

    for k, v in (aliases or {}).items():
        if k in text:
            rec("발음사전", k, v)
            text = text.replace(k, v)
    for k, s in enumerate(held):  # 쉼 자리표시자 되돌리기
        text = text.replace(chr(0xE000 + k), s)
    text = re.sub(r"[ \t]{2,}", " ", text)
    return text


def main(argv=None):
    ap = argparse.ArgumentParser(description="한국어 TTS 읽는 문장 변환")
    ap.add_argument("text", nargs="*", help="변환할 문장 (없으면 -f 또는 표준입력)")
    ap.add_argument("-f", "--file", help="대본 파일 (한 줄 = 한 문장)")
    ap.add_argument("--mode", choices=["standard", "colloquial"], default="standard")
    ap.add_argument("--dict", help="바꿔 읽기 사전 JSON ({\"소수점\": \"소수쩜\"})")
    ap.add_argument("--log", help="변경 로그를 저장할 파일")
    ap.add_argument("--native-max", type=int, default=99, help="고유어로 읽는 최대 수 (기본 99, 통계체는 49 권장)")
    ap.add_argument("--breaks", choices=["none", "ssml", "v3"], default="none",
                    help="쉼 표시 방식: none(쉼표) / ssml(<break time=…/>) / v3(ElevenLabs v3 [pause])")
    ap.add_argument("--marker-pause", type=float, default=0.5, help="'단, 다만, 그런데,' 뒤 쉼 길이(초)")
    a = ap.parse_args(argv)
    aliases = json.loads(Path(a.dict).read_text(encoding="utf-8")) if a.dict else {}
    if a.text:
        lines = [" ".join(a.text)]
    elif a.file:
        lines = Path(a.file).read_text(encoding="utf-8").splitlines()
    else:
        lines = sys.stdin.read().splitlines()
    log: list[str] = []
    for i, line in enumerate(lines, 1):
        before = len(log)
        print(say(line, a.mode, aliases, log, a.native_max, a.breaks, a.marker_pause))
        for k in range(before, len(log)):
            log[k] = f"{i:03d} {log[k]}"
    if a.log:
        Path(a.log).write_text("\n".join(log) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
