# -*- coding: utf-8 -*-
"""IPA -> русская практическая транскрипция по Ермоловичу.

Модуль для eng-to-ru-transcriber. Точка входа:

    from yermolovich import apply_rules
    apply_rules("doctor", "/ˈdɔktɝ/")   # -> "доктор"

Без регулярных выражений — только ручной разбор строк.
"""
from types import SimpleNamespace

VOWELS = set("iɪɛeæɑɒɔʊuəɜɝɚʌ")
MULTI = [
    "aɪɹ", "aɪɝ", "aɪə", "aʊɹ", "aʊɝ", "eɪɝ", "oʊɝ", "uɝ", "iɝ",
    "eɪ", "aɪ", "aʊ", "oʊ", "əʊ", "ɔɪ", "iə", "ɪə", "uə",
    "ɛɹ", "ɜɹ", "əɹ", "iɹ", "uɹ", "ɑɹ", "ɔɹ", "ɪɹ", "ʊɹ", "æɹ", "oɹ",
    "tʃ", "dʒ",
]
MULTI_SET = set(MULTI)
VOW_TOKS = {t for t in MULTI if t not in ("tʃ", "dʒ")} | VOWELS
DIPHTHONGS = {"eɪ", "aɪ", "aʊ", "oʊ", "əʊ", "ɔɪ", "iə", "ɪə", "uə"}

R_TOKENS = ("ɝ", "ɚ", "ɜɹ", "əɹ")
W_BEFORE_U = ("u", "ʊ", "uə", "uɹ", "uɝ")
HUSHING = ("ш", "ж", "ч", "дж")
TRAD_SUFFIX = ("land", "ham", "man")
FINAL_N_O = ("ton", "don", "son", "som", "thon")
RU_CONS = set("бвгджзклмнпрстфхцчшщ")

STATIC = {
    "p": "п", "b": "б", "d": "д", "k": "к", "ɡ": "г", "g": "г",
    "f": "ф", "v": "в", "s": "с", "ʃ": "ш", "ʒ": "ж", "m": "м",
    "n": "н", "ɹ": "р", "r": "р", "ɫ": "л", "l": "л", "θ": "т",
    "dʒ": "дж",
    "i": "и", "ɪ": "и", "ɑ": "а", "ɔ": "о", "ɒ": "о", "ʊ": "у", "u": "у",
    "ɜ": "е",
    "aɪ": "ай", "aʊ": "ау", "ɔɪ": "ой", "uə": "уэ", "uɝ": "уер", "iɝ": "иер",
    "ɛɹ": "эр", "iɹ": "ир", "ɪɹ": "ир", "uɹ": "ур", "ʊɹ": "ур",
    "ɑɹ": "ар", "ɔɹ": "ор", "oɹ": "ор",
    "aɪɹ": "айр", "aɪɝ": "айр", "oʊɝ": "оуэр",
}

JOT = {
    "u": ("ю", "ью"), "uɹ": ("юр", "ьюр"), "uə": ("юэ", "ьюэ"),
    "ʊ": ("ю", "ью"), "ʊɹ": ("юр", "ьюр"), "uɝ": ("юр", "ьюр"),
    "ɑ": ("я", "ья"), "ɑɹ": ("яр", "ьяр"), "æ": ("я", "ья"), "æɹ": ("яр", "ьяр"),
    "ɔ": ("йо", "ьо"), "ɔɹ": ("йор", "ьор"), "oʊ": ("йо", "ьо"), "oɹ": ("йор", "ьор"),
    "ɛ": ("йе", "ье"), "ɛɹ": ("йер", "ьер"), "ɜ": ("йе", "ье"),
    "i": ("йи", "ьи"), "ɪ": ("йи", "ьи"), "iɹ": ("йир", "ьир"), "ɪɹ": ("йир", "ьир"),
    "iɝ": ("йиер", "ьиер"),
    "ə": ("йе", "ье"), "əɹ": ("йер", "ьер"), "ɜɹ": ("йер", "ьер"),
    "ɝ": ("йер", "ьер"), "ɚ": ("йер", "ьер"),
    "eɪ": ("йей", "ьей"), "eɪɝ": ("йейер", "ьейер"),
    "aɪ": ("йай", "ьяй"), "aɪɹ": ("йайр", "ьяйр"), "aɪɝ": ("йайр", "ьяйр"),
    "aɪə": ("йайа", "ьяйа"),
    "aʊ": ("йау", "ьяу"), "aʊɹ": ("йаур", "ьяур"), "aʊɝ": ("йаур", "ьяур"),
    "ɔɪ": ("йой", "ьой"), "oʊɝ": ("йоуэр", "ьоуэр"),
    "iə": ("йиа", "ьиа"), "ɪə": ("йиа", "ьиа"),
}

SCHWA_BY_LETTER = {"a": "а", "o": "о", "ou": "о", "u": "у", "i": "и"}
R_BY_LETTER = {"a": "ар", "e": "ер", "i": "ир", "o": "ор", "u": "ур", "y": "ир"}
JOT_R_VOW = {"а": "я", "е": "е", "и": "и", "о": "о", "у": "ю"}

# настройки Ермоловича по умолчанию
_OPTS = SimpleNamespace(ae_a=False, gil=False, o_as_o=False, r_e=False)


def _vowel_groups(word):
    groups, cur = [], ""
    for ch in word.lower():
        if ch in "aeiouy":
            cur += ch
        elif cur:
            groups.append(cur)
            cur = ""
    if cur:
        groups.append(cur)
    return groups


def _align_vowels(word, toks):
    """Буквенная группа гласных <-> IPA-ядро. {} если не сошлось."""
    nuclei = [k for k, (t, _) in enumerate(toks) if t in VOW_TOKS]
    groups = _vowel_groups(word)
    w = word.lower()
    if len(groups) == len(nuclei) + 1:
        if w.endswith("e"):
            groups = groups[:-1]                    # немая конечная e
        elif w.endswith("ally") and len(groups) >= 2 and groups[-2] == "a":
            groups = groups[:-2] + groups[-1:]      # немая a в -ally
    return dict(zip(nuclei, groups)) if len(groups) == len(nuclei) else {}


def _tokenize(ipa):
    toks, stress, i, n = [], 0, 0, len(ipa)   # 0 безуд., 1 = ˌ, 2 = ˈ
    while i < n:
        ch = ipa[i]
        if ch == "ˈ":
            stress = 2; i += 1; continue
        if ch == "ˌ":
            stress = 1; i += 1; continue
        if ch == "ː":
            i += 1; continue
        tok = None
        for length in (3, 2):
            if ipa[i:i + length] in MULTI_SET:
                tok = ipa[i:i + length]
                break
        if tok is None:
            tok = ch
        is_vow = tok in VOW_TOKS
        toks.append((tok, stress if is_vow else 0))
        if is_vow:
            stress = 0
        i += len(tok)
    return toks


def _strip_possessive(word):
    for suf in ("'s", "'", "s"):
        if word.endswith(suf) and len(word) > len(suf) + 1:
            return word[:-len(suf)]
    return word

class _Ctx:
    def __init__(self, toks, i, letters, out, word_orig, orth, base, opts):
        self.i, self.n, self.out = i, len(toks), out
        self.word_orig = word_orig
        self.orth, self.base, self.opts = orth, base, opts
        self.tok, self.st = toks[i]
        self.prev = toks[i - 1][0] if i else None
        self.prev_st = toks[i - 1][1] if i else 0
        self.nt, self.st2 = toks[i + 1] if i + 1 < self.n else (None, 0)
        self.nt2 = toks[i + 2][0] if i + 2 < self.n else None
        self.pt = "start" if i == 0 else ("vow" if self.prev in VOW_TOKS else "cons")
        self.last = (i == self.n - 1)
        self.after_w = (self.prev == "w")
        self.front = self.pt in ("start", "vow") or self.after_w
        self.g = letters.get(i, "")
        self.g2 = letters.get(i + 1, "")
        self.syllabic_l = (i + 2 == self.n) or (
            self.nt2 is not None and self.nt2 not in VOW_TOKS)
        self.skip = 0


def _h_ae(c):
    if c.opts.ae_a or not c.st:
        return "а"
    prev = c.out[-1] if c.out else ""
    return "е" if prev.endswith(HUSHING) else "э"


def _h_ou(c):
    if c.opts.gil:
        return "о"
    return "оу" if (c.st and not c.last) else "о"


def _h_z(c):
    if c.opts.gil:
        near = c.last or (c.nt is not None and c.nt not in VOW_TOKS) or c.pt == "cons"
        return "с" if near and "s" in c.orth else "з"
    is_proper = c.word_orig[:1].isupper()
    return "с" if (c.last and c.orth.endswith("s") and is_proper) else "з"


def _h_er(c):
    if c.tok in ("ɝ", "ɚ") and c.prev == "w":
        return "ор"
    if not c.st and c.g and not c.opts.r_e:
        return R_BY_LETTER.get(c.g[:1], "ер")
    return "эр" if c.front else "ер"


def _h_schwa(c):
    if c.st:
        if c.opts.o_as_o and c.g == "o":
            return "о"
        if c.last and c.i == 1 and c.pt == "cons":
            return "е"
        return "а"
    if c.pt == "start":
        return "а"
    if c.last:
        return "е" if (c.i == 1 and c.pt == "cons") else "а"
    if c.pt == "vow" or c.after_w:
        return "э"
    if c.nt in ("ɫ", "l") and c.syllabic_l:
        return None
    if c.nt == "n" and c.i + 2 == c.n:
        if c.g[:1] == "o" or c.base.endswith(FINAL_N_O):
            return "о"
        return "е"
    if c.i >= c.n - 3 and c.base.endswith(TRAD_SUFFIX):
        return "е"
    return SCHWA_BY_LETTER.get(c.g, "е")


def _h_j(c):
    prev_cons = c.pt == "cons" or (
        c.prev is not None and (c.prev.endswith("ɹ") or c.prev in ("ɝ", "ɚ")))
    if c.nt is None:
        return "й" if c.pt == "vow" else "ь"
    if c.nt in R_TOKENS and not c.st2 and c.g2 and not c.opts.r_e:
        v = JOT_R_VOW[R_BY_LETTER.get(c.g2[:1], "ер")[0]]
        c.skip = 1
        if prev_cons:
            return "ь" + v + "р"
        if v in ("я", "ю") or (c.out and c.out[-1].endswith("й")):
            return v + "р"
        return "й" + v + "р"
    if c.nt in JOT:
        a, b = JOT[c.nt]
        c.skip = 1
        if prev_cons:
            return b
        if c.out and c.out[-1].endswith("й") and a.startswith("й"):
            a = a[1:]
        return a
    return None if (c.out and c.out[-1].endswith("й")) else "й"


def _h_t(c):
    if c.nt == "s" and "tz" in c.orth:
        c.skip = 1
        return "ц"
    return "т"


def _h_w(c):
    if c.prev in ("oʊ", "əʊ", "aʊ"):
        return None
    if c.nt in W_BEFORE_U:
        return "в"
    if c.pt == "vow" and c.i > 0:
        return "в"
    return "у"


def _h_l(c):
    not_diphthong = c.prev not in DIPHTHONGS
    in_stressed = (c.prev_st > 0 or c.st2 > 0) and not c.orth.endswith(("ally", "llow"))
    if "ll" in c.orth and not_diphthong and in_stressed and c.nt in VOW_TOKS:
        return "лл"
    return "л"


_HANDLERS = {
    "ɛ": lambda c: "э" if c.front else "е",
    "e": lambda c: "э" if c.front else "е",
    "eɪ": lambda c: "эй" if c.front else "ей",
    "eɪɝ": lambda c: "эйер" if c.front else "ейер",
    "æ": _h_ae,
    "æɹ": lambda c: "ар" if (c.opts.ae_a or not c.st) else "эр",
    "ʌ": lambda c: "о" if (c.opts.o_as_o and c.g[:1] == "o") else "а",
    "oʊ": _h_ou, "əʊ": _h_ou,
    "iə": lambda c: "ия" if c.last else "иа",
    "ɪə": lambda c: "ия" if c.last else "иа",
    "aɪə": lambda c: "айя" if c.last else "айа",
    "aʊɹ": lambda c: "ауэр" if "ower" in c.orth else "аур",
    "aʊɝ": lambda c: "ауэр" if "ower" in c.orth else "аур",
    "ɝ": _h_er, "ɚ": _h_er, "ɜɹ": _h_er, "əɹ": _h_er,
    "ə": _h_schwa,
    "j": _h_j,
    "w": _h_w,
    "ŋ": lambda c: "н" if c.nt in ("k", "ɡ", "g") else "нг",
    "z": _h_z,
    "t": _h_t,
    "tʃ": lambda c: "тч" if "tch" in c.orth else "ч",
    "ð": lambda c: "т" if c.opts.gil else "д",
    "h": lambda c: None if c.nt == "w" else "х",
    "l": _h_l,
    "ɫ": _h_l,
}


def _erm_tion(result, base):
    """Ермолович: -tion -> -шн, -tional -> -шнл."""
    if base.endswith("tional"):
        if result.endswith("шенал"):
            return result[:-5] + "шнл"
        if result.endswith("шенл"):
            return result[:-4] + "шнл"
    if base.endswith("tion"):
        if result.endswith("шен"):
            return result[:-3] + "шн"
    return result


def _convert(word, ipa):
    toks = _tokenize(ipa)
    letters = _align_vowels(word, toks)
    orth = word.lower()
    base = _strip_possessive(orth)
    out, i = [], 0
    while i < len(toks):
        c = _Ctx(toks, i, letters, out, word, orth, base, _OPTS)
        if c.prev == c.tok and c.tok in VOW_TOKS:
            i += 1
            continue
        handler = _HANDLERS.get(c.tok)
        piece = handler(c) if handler else STATIC.get(c.tok, "?" + c.tok + "?")
        if piece:
            if len(piece) == 1 and piece in RU_CONS and out and out[-1].endswith(piece):
                pass
            else:
                out.append(piece)
        i += 1 + c.skip
    result = "".join(out)
    if not _OPTS.gil:
        result = _erm_tion(result, base)
    return result


def _clean_ipa(text_ipa):
    """Убирает слэши и пробелы вокруг транскрипции."""
    ipa = text_ipa.strip()
    if len(ipa) >= 2 and ipa[0] == "/" and ipa[-1] == "/":
        ipa = ipa[1:-1]
    return ipa


def apply_rules(text_eng: str, text_ipa: str) -> str:
    """Одна запись: английское слово + IPA -> русская транскрипция.

    >>> apply_rules("doctor", "/ˈdɔktɝ/")
    'доктор'
    >>> apply_rules("insecure", "ˈɪnsəkjɝ")
    'инсекьюр'
    """
    return _convert(text_eng, _clean_ipa(text_ipa))


if __name__ == "__main__":
    cases = [
        ("doctor", "/ˈdɔktɝ/", "доктор"),
        ("rancor", "/ˈɹæŋkɝ/", "рэнкор"),
        ("record", "/ˈɹɛkɝd/", "рекорд"),
        ("insecure", "/ˈɪnsəkjɝ/", "инсекьюр"),
        ("mercury", "/ˈmɝkjɜɹi/", "меркьюри"),
        ("chronologically", "/ˌkɹɑnəˈɫɑdʒɪkɫi/", "краноладжикли"),
        ("cicily", "/ˈtʃɪtʃəɫi/", "чичили"),
        ("nation", "/ˈneɪʃən/", "нейшн"),
        ("Jones", "/dʒoʊnz/", "джонс"),
        ("reads", "/ˈɹidz/", "ридз"),
        ("stone", "/stoʊn/", "стоун"),
        ("gigworker", "/gɪgˈwɝkɜɹ/", "гигуоркер"),
        ("rizz", "/ɹɪzz/", "риз"),
        ("Hello", "/həˈɫoʊ/", "хелло"),
        ("anyway", "/ˈɛniˌweɪ/", "энивэй"),
        ("the", "/ˈðə/", "де"),
        ("usually", "/ˈjuʒəɫi/", "южели"),
        ("hungerish", "/ˈhəŋˈɹɪʃ/", "хангриш"),
        ("glowup", "/ˈɡɫoʊoʊwʌp/", "глоуап"),
        ("unfollow", "/ʌnˈfɑɫoʊ/", "анфало"),
        ("doomscrolling", "/ˈdumˈskɹoʊɫɪŋ/", "думскроулинг"),
    ]
    bad = 0
    for eng, ipa, exp in cases:
        got = apply_rules(eng, ipa)
        if got != exp:
            bad += 1
            print(f"FAIL {eng}: {got} != {exp}")
    print(f"selftest: {len(cases) - bad}/{len(cases)} ok")
