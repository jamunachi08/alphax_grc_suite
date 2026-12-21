# Copyright (c) 2026, Neotec Integrated Solutions
"""Arabic-aware text normalisation for matching and scoring. Pure Python.

Treats spelling variants as the same word: alef forms (أ إ آ ٱ -> ا), ya and alef maqsura (ى ئ -> ي), waw hamza (ؤ -> و),
ta marbuta (ة -> ه), no diacritics or tatweel, Arabic-Indic digits as Western digits, and the article ال on long words.
"""

import re

_TASHKEEL = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]")
_MAP = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ئ": "ي", "ؤ": "و", "ة": "ه", "\u0640": "",
	"٠": "0", "١": "1", "٢": "2", "٣": "3", "٤": "4", "٥": "5", "٦": "6", "٧": "7", "٨": "8", "٩": "9",
	"۰": "0", "۱": "1", "۲": "2", "۳": "3", "۴": "4", "۵": "5", "۶": "6", "۷": "7", "۸": "8", "۹": "9"})
_AR = re.compile(r"[\u0600-\u06FF]")


def has_arabic(text):
	return bool(_AR.search(text or ""))


def normalize(text):
	text = _TASHKEEL.sub("", (text or "").lower()).translate(_MAP)
	return re.sub(r"\s+", " ", text).strip()


def strip_al(token):
	for pre in ("وال", "بال", "كال", "فال", "لل", "ال"):
		if token.startswith(pre) and len(token) - len(pre) >= 3:
			return token[len(pre):]
	return token


def tokens(text):
	return [strip_al(t) for t in re.findall(r"[0-9a-z\u0621-\u064A]+", normalize(text)) if len(t) > 1]
