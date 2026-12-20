"""Libellés et vocabulaire de sélection de la démonstration multilingue."""

import json
import re
import unicodedata
from pathlib import Path
from typing import Literal

Language = Literal["fr", "ar", "ary", "en", "es", "tr"]
TEXT = json.loads(Path(__file__).with_name("web").joinpath("i18n.json").read_text(encoding="utf-8"))
RTL = {"ar", "ary"}
LANGUAGE_NAMES = {
    "ar": "Arabic (Modern Standard)",
    "ary": "Moroccan Darija in Arabic script",
    "en": "English",
    "es": "Spanish",
    "tr": "Turkish",
}
MONTHS_FR = (
    "janvier fevrier mars avril mai juin juillet aout septembre octobre novembre decembre".split()
)
MONTHS = {
    "en": "january february march april may june july august september october november december",
    "es": "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre",
    "tr": "ocak şubat mart nisan mayıs haziran temmuz ağustos eylül ekim kasım aralık",
    "ar": "يناير فبراير مارس أبريل مايو يونيو يوليو أغسطس سبتمبر أكتوبر نوفمبر ديسمبر",
    "ary": "يناير فبراير مارس أبريل ماي يونيو يوليوز غشت شتنبر أكتوبر نونبر دجنبر",
}
COMMON = {
    "marrakech": ("marrakesh", "marrakech", "marakeş", "مراكش", "فمراكش"),
    "fes": ("fes", "fez", "fas", "فاس", "ففاس"),
    "agadir": ("agadir", "agadir", "أكادير", "أغادير", "فأكادير", "فأغادير"),
    "casablanca": ("casablanca", "kazablanka", "الدار البيضاء", "فالدار البيضاء"),
    "france": ("france", "francia", "fransa", "فرنسا"),
    "espagne": ("spain", "españa", "ispanya", "إسبانيا", "اسبانيا"),
    "italie": ("italy", "italia", "italya", "إيطاليا", "ايطاليا"),
    "allemagne": ("germany", "alemania", "almanya", "ألمانيا", "المانيا"),
    "royaume-uni": ("united kingdom", "uk", "reino unido", "birleşik krallık", "المملكة المتحدة"),
}
METRIC_WORDS = {
    "ati": (
        "international tourist arrivals",
        "tourist arrivals",
        "international arrivals",
        "arrivals",
        "llegadas de turistas internacionales",
        "llegadas turísticas internacionales",
        "llegadas internacionales",
        "llegadas",
        "uluslararası varışları",
        "uluslararası varışlar",
        "uluslararası varış",
        "varış",
        "الوافدين الدوليين",
        "الوافدون الدوليون",
        "وافد دولي",
        "الوافدين",
        "الوافدون",
        "وافد",
        "ati",
    ),
    "nuitees": (
        "overnight stays",
        "nights",
        "pernoctaciones",
        "noches",
        "geceleme",
        "gecelemeler",
        "الليالي السياحية",
        "ليالي المبيت",
        "ليلة",
        "الليالي",
    ),
    "dms": (
        "average length of stay",
        "length of stay",
        "estancia media",
        "duración media de la estancia",
        "ortalama kalış süresi",
        "متوسط مدة الإقامة",
        "معدل مدة الإقامة",
        "dms",
    ),
    "sieges": (
        "airline seats",
        "air seats",
        "seats",
        "asientos aéreos",
        "asientos",
        "uçak koltukları",
        "koltuk",
        "المقاعد الجوية",
        "مقاعد",
        "بلايص الطيارة",
        "بلاصة",
    ),
    "budget engage": (
        "committed budget",
        "presupuesto comprometido",
        "taahhüt edilen bütçe",
        "الميزانية الملتزم بها",
        "الميزانية",
        "budget",
        "presupuesto",
        "bütçe",
    ),
    "budget par arrivee": (
        "budget per arrival",
        "presupuesto por llegada",
        "varış başına bütçe",
        "الميزانية لكل وافد",
    ),
    "arrivees par siege": (
        "arrivals per seat",
        "llegadas por asiento",
        "koltuk başına varış",
        "الوافدون لكل مقعد",
    ),
    "croissance": (
        "growth in arrivals",
        "arrival growth",
        "crecimiento de las llegadas",
        "varışlardaki büyüme",
        "نمو الوافدين",
        "تغيّر الوافدين",
    ),
    "intermodules": (
        "cross-module analysis",
        "cross module",
        "análisis entre módulos",
        "modüller arası analiz",
        "تحليل متعدد الوحدات",
        "تحليل بين الوحدات",
    ),
    "par rapport a": (
        "compared with",
        "compared to",
        "respecto a",
        "en comparación con",
        "ile karşılaştırıldığında",
        "مقارنة مع",
        "مقارنة بـ",
        "مقارنة ب",
        "مقارنة مع",
        "مقابل",
    ),
    "compare": ("compare", "comparar", "compara", "karşılaştır", "قارن"),
    "a": ("to", "إلى", "حتى"),
    "combien": (
        "how many",
        "how much",
        "cuántas",
        "cuántos",
        "cuánto",
        "kaç",
        "كم",
        "شحال",
        "ch7al",
    ),
}
STOP = {
    "en": "what were are was is recorded there in from for the market of at did total please give show me count number during and generate prepare write create report summary on",
    "es": "cuál es fueron se registraron hubo hay cuente en de del desde para el la las los mercado por favor muestre muestra muéstrame dame durante número total y genera prepara redacta un informe resumen sobre",
    "tr": "için döneminde ayında yılında pazarı pazarından pazarında ve adet sayısı toplam göster lütfen rapor raporu hazırla",
    "ar": "عدد في من سوق السوق الوجهة خلال لشهر شهر سنة عام و ما هو هي قيمة إجمالي أعد تقرير تقريرا عن",
    "ary": "عدد في ف من سوق السوق ديال المدينة فشهر شهر نهار و عطيني كاين كاينة عدد مجموع وجد ليا تقرير على",
}
DOC_WORDS = {
    "en": "how is|how are|how do|formula|what does|definition|what is|what are",
    "es": "como|formula|que significa|definicion|que es",
    "tr": "nasil|formul|nedir|ne demek",
    "ar": "كيف|صيغة|تعريف|ما المقصود",
    "ary": "كيفاش|صيغة|تعريف|شنو معنى",
}
# Ces mots peuvent aussi introduire un filtre. Ils n'expriment une référence
# qu'avec une demande de comparaison et une période de chaque côté.
COMPARISON_LINKS = {"es": "con", "en": "with|to", "ar": "مع", "ary": "مع", "tr": "ile"}
DIMENSION_LABELS = {
    "ar": (
        "أكادير",
        "الدار البيضاء",
        "فاس",
        "مراكش",
        "ألمانيا",
        "إسبانيا",
        "فرنسا",
        "إيطاليا",
        "المملكة المتحدة",
    ),
    "ary": (
        "أكادير",
        "الدار البيضاء",
        "فاس",
        "مراكش",
        "ألمانيا",
        "إسبانيا",
        "فرنسا",
        "إيطاليا",
        "المملكة المتحدة",
    ),
    "en": (
        "Agadir",
        "Casablanca",
        "Fès",
        "Marrakech",
        "Germany",
        "Spain",
        "France",
        "Italy",
        "United Kingdom",
    ),
    "es": (
        "Agadir",
        "Casablanca",
        "Fez",
        "Marrakech",
        "Alemania",
        "España",
        "Francia",
        "Italia",
        "Reino Unido",
    ),
    "tr": (
        "Agadir",
        "Kazablanka",
        "Fes",
        "Marakeş",
        "Almanya",
        "İspanya",
        "Fransa",
        "İtalya",
        "Birleşik Krallık",
    ),
}
DIMENSIONS = (
    "Agadir",
    "Casablanca",
    "Fès",
    "Marrakech",
    "Allemagne",
    "Espagne",
    "France",
    "Italie",
    "Royaume-Uni",
)


def dimension_label(value, lang):
    if value is None:
        return TEXT[lang]["all"]
    if lang == "fr":
        return value
    return dict(zip(DIMENSIONS, DIMENSION_LABELS[lang], strict=True)).get(value, value)


def folded(text):
    # Les césures et espaces de largeur nulle d'un copier-coller peuvent couper un mot.
    text = text.translate({0x00AD: None, 0x200B: None, 0xFEFF: None})
    text = unicodedata.normalize("NFD", text.casefold()).replace("ı", "i")
    return "".join(
        str(unicodedata.decimal(char)) if char.isdecimal() else char
        for char in text
        if not unicodedata.combining(char)
    )


def plain(text):
    return " ".join(re.findall(r"\w+|[0-9]{4}-[0-9]{2}", folded(text)))


def dms_question(question, lang):
    text = plain(question)
    if text == plain(TEXT[lang]["doc_query"]):
        return True
    # Accepter les variantes du sigle, sans absorber de filtre ou de seconde question.
    variants = {
        "en": (
            r"(?:how (?:do (?:you|we)|to) calculate|what is (?:the )?formula for|what is) "
            r"(?:the )?(?:dms|average length of stay)|how is (?:the )?dms calculated"
        ),
        "es": (
            r"(?:como (?:se calcula|calcular)|que es|cual es la formula de) "
            r"(?:la )?(?:dms|estancia media|duracion media de la estancia)"
        ),
        "tr": r"dms (?:nedir|nasil hesaplanir)",
        "ar": r"(?:كيف نحسب|كيف يتم حساب|ما هي صيغة|ما معنى) dms",
        "ary": r"(?:كيفاش كنحسبو|كيفاش كيتحسب|شنو هي) dms",
    }
    return lang in variants and bool(re.fullmatch(variants[lang], text))


# Traductions relues de la définition du glossaire. Ne les employer qu'après
# vérification de la citation et de la phrase originale.
ATI_DEFINITION = {
    "fr": "ATI signifie arrivées touristiques internationales.",
    "en": "ATI stands for international tourist arrivals.",
    "es": "ATI significa llegadas turísticas internacionales.",
    "ar": "يشير اختصار ATI إلى عدد الوافدين السياح الدوليين.",
    "ary": "ATI كتعني عدد السياح الدوليين اللي وصلو.",
    "tr": "ATI, uluslararası turist varışları anlamına gelir.",
}


def ati_definition_question(question):
    return bool(
        re.fullmatch(
            r"(?:what (?:does ati (?:mean|stand for)|is ati)|que significa ati|que es ati|"
            r"ما معنى ati|ماذا يعني (?:مصطلح |اختصار )?ati|شنو (?:المعنى ديال |كتعني |كيعني )?ati|"
            r"ati (?:ne demek|nedir))",
            plain(question),
        )
    )


LANGUAGE_HINTS = {lang: set(labels["language_hints"].split()) for lang, labels in TEXT.items()}


def effective_language(question, lang):
    """Les noms propres, dates ou sigles seuls gardent la langue de l’interface."""
    words = set(plain(question).split())
    if words & LANGUAGE_HINTS["ary"]:
        return "ary"
    if "¿" in question:
        return "es"
    if re.search(r"[ء-ي]", question):
        return "ar"
    scores = {code: len(words & hints) for code, hints in LANGUAGE_HINTS.items()}
    best = max(scores.values())
    winners = [code for code, score in scores.items() if score == best]
    return winners[0] if len(winners) == 1 else lang


def numeric_prompt(question, lang):
    """Normalise des termes connus. Les mots non reconnus restent soumis à validation."""
    if lang == "fr":
        return question
    text = " ".join(folded(question).split())
    date = bool(re.search(r"\b[0-9]{4}\b", text))
    if re.search(rf"\b(?:{DOC_WORDS[lang]})\b", text) and not date:
        return None
    replacements = {
        folded(word): term
        for term, variants in (COMMON | METRIC_WORDS).items()
        for word in variants
    }
    # « to » désigne normalement la fin d'un intervalle. Conserver le mot
    # jusqu'à la résolution de « compare … to … ».
    if (
        lang == "en"
        and re.search(r"\bcompare\b", text)
        and not re.search(r"\b(with|compared|versus|vs)\b", text)
    ):
        replacements.pop("to")
    for other in (("ar", "ary") if lang in RTL else (lang,)):
        months = dict(zip(map(folded, MONTHS[other].split()), MONTHS_FR, strict=True))
        replacements.update(months)
        if lang in RTL:
            replacements.update({f"ف{month}": name for month, name in months.items()})
    stops = {folded(word) for word in STOP[lang].split()}
    pattern = re.compile(
        r"(?<!\w)(?:"
        + "|".join(map(re.escape, sorted(replacements, key=len, reverse=True)))
        + r")(?!\w)"
    )
    numeric = [
        replacements[match[0]]
        for match in pattern.finditer(text)
        if replacements[match[0]] in METRIC_WORDS
    ]
    if not numeric and not date:
        return None
    # Les expressions composées sont résolues avant la suppression des mots de liaison.
    rewritten = pattern.sub(lambda match: f" {replacements[match[0]]} ", text)
    stops -= {"a", "par", "rapport", "en", "entre", "et"}
    cleaned = re.sub(r"\b(?:" + "|".join(sorted(stops)) + r")\b", " ", rewritten)
    return " ".join(cleaned.split())


def number_text(value, lang, decimals=4):
    if value is None:
        return TEXT[lang]["unavailable"]
    output = str(value) if type(value) is int else f"{value:.{decimals}f}".rstrip("0").rstrip(".")
    return output.replace(".", ",") if lang in {"fr", "es", "tr"} else output


def unit_text(key, raw, lang):
    return TEXT[lang].get(f"unit_{key}", raw)
