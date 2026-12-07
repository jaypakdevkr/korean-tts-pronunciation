"""python3 -m unittest discover -s skills/korean-tts-pronunciation/scripts"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from ko_say import native, say, sino  # noqa: E402

STANDARD = {
    # 고유어 + 단위명사 (1~99)
    "6개": "여섯 개", "10개": "열 개", "1개": "한 개", "2명": "두 명", "3마리": "세 마리", "4장": "네 장",
    "20명": "스무 명", "21명": "스물한 명", "25살": "스물다섯 살", "99개": "아흔아홉 개", "11시": "열한 시",
    "3시간": "세 시간", "2달": "두 달", "5권": "다섯 권", "7잔": "일곱 잔", "8가지": "여덟 가지", "스티커 6종": "스티커 여섯 종",
    "2번 시도": "두 번 시도",
    # 100 이상은 한자어
    "100개": "백 개", "159종": "백오십구 종", "900개": "구백 개", "253가지": "이백오십삼 가지", "1,000명": "천 명",
    # 한자어 단위
    "30분": "삼십분", "10초": "십초", "5층": "오층", "3회": "삼회", "2배": "이배", "1등": "일등", "3개월": "삼개월", "25세": "이십오세",
    "2026년": "이천이십육년", "7일": "칠일", "3인분": "삼인분",
    # 월 (유월·시월)
    "6월": "유월", "10월": "시월", "12월 7일": "십이월 칠일", "2026년 6월 1일": "이천이십육년 유월 일일",
    # 시간
    "저녁 6시 30분": "저녁 여섯 시 삼십분", "오후 2시": "오후 두 시",
    # 측정 단위
    "16cm": "십육 센티미터", "3L 통": "삼 리터 통", "4km": "사 킬로미터", "50%": "오십 퍼센트", "36.5°C": "삼십육 점 오도",
    # 소수·분수
    "1.2개": "일 점 이 개", "14.7개": "십사 점 칠 개", "3.14": "삼 점 일사", "6분의 1": "육 분의 일",
    # 만·억
    "100만 번": "백만 번", "4만 킬로미터": "사만 킬로미터", "12345678": "천이백삼십사만 오천육백칠십팔", "50000원": "오만원",
    "13,300원": "만 삼천삼백원", "1억 원": "일억 원",
    # 서수
    "1번째": "첫 번째", "2번째": "두 번째", "10번째": "열 번째",
    # 번호로 읽는 '번'
    "정답은 3번": "정답은 삼 번", "3번 보기": "삼 번 보기", "2번 출구": "이 번 출구", "3학년 2반 15번": "삼학년 이반 십오 번",
    "4~5개": "네댓 개", "정답을 3번이라고": "정답을 삼 번이라고", "답이 2번": "답이 이 번",
    # 어림수
    "2~3개": "두세 개", "3~4명": "서너 명", "5~6개": "대여섯 개", "1~2시간": "한두 시간", "3~7개": "세 개에서 일곱 개",
    # 점수·비율
    "3대 2": "삼 대 이", "3:2": "삼 대 이",
    # 전화번호
    "010-1234-5678": "공일공, 일이삼사, 오육칠팔",
    # 단위 없는 수
    "61 곱하기 53": "육십일 곱하기 오십삼", "23명이 모이면 253가지": "스물세 명이 모이면 이백오십삼 가지",
}

COLLOQUIAL = {"1.2개": "일쩜이 개", "14.7개": "십사쩜칠 개", "3.14": "삼쩜일사", "평균 1.5개": "평균 일쩜오 개"}


class T(unittest.TestCase):
    def test_standard(self):
        for src, want in STANDARD.items():
            with self.subTest(src=src):
                self.assertEqual(say(src), want)

    def test_colloquial(self):
        for src, want in COLLOQUIAL.items():
            with self.subTest(src=src):
                self.assertEqual(say(src, mode="colloquial"), want)

    def test_native_max(self):
        self.assertEqual(say("99명", native_max=49), "구십구 명")
        self.assertEqual(say("12명", native_max=49), "열두 명")
        self.assertEqual(say("55살", native_max=49), "쉰다섯 살")  # 나이는 항상 고유어
        self.assertEqual(say("99명"), "아흔아홉 명")

    def test_breaks(self):
        self.assertEqual(say("단, 이 병은 100명 중 1명", breaks="ssml"), '단,<break time="0.5s" /> 이 병은 백 명 중 한 명')
        self.assertEqual(say("그런데 1명이", breaks="ssml"), "그런데 한 명이")  # 쉼표 없으면 그대로
        self.assertEqual(say("결과는 [쉼 0.8] 50%", breaks="ssml"), '결과는 <break time="0.8s" /> 오십 퍼센트')
        self.assertEqual(say("결과는 [쉼] 50%", breaks="ssml"), '결과는 <break time="0.6s" /> 오십 퍼센트')
        self.assertEqual(say("맞아요. 다만, 6개는", breaks="ssml"), '맞아요. 다만,<break time="0.5s" /> 여섯 개는')
        self.assertEqual(say("단, 3개", breaks="v3"), "단, [pause] 세 개")
        self.assertEqual(say("결과는 [쉼] 50%"), "결과는, 오십 퍼센트")
        self.assertEqual(say("단, 3개"), "단, 세 개")  # 기본은 쉼표만

    def test_aliases_and_log(self):
        log = []
        out = say("소수점 아래 6개", aliases={"소수점": "소수쩜"}, log=log)
        self.assertEqual(out, "소수쩜 아래 여섯 개")
        self.assertTrue(any("발음사전" in x for x in log) and any("단위" in x for x in log))

    def test_numbers(self):
        self.assertEqual(sino(0), "영")
        self.assertEqual(sino(10000), "만")
        self.assertEqual(sino(110000), "십일만")
        self.assertEqual(native(20), "스무")
        self.assertEqual(native(100), "백")


if __name__ == "__main__":
    unittest.main()
