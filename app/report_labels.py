"""Libellés propres au rapport. Les noms de KPI et unités viennent de l’interface."""

LANGUAGES = ("fr", "en", "ar", "ary", "es", "tr")

# Une entrée par ligne facilite la vérification des six traductions d’un même titre.
LABELS = {
    "title": (
        "Analyse touristique",
        "Tourism analysis",
        "تحليل النشاط السياحي",
        "تحليل النشاط السياحي",
        "Análisis turístico",
        "Turizm analizi",
    ),
    "date": (
        "Édité le",
        "Issued on",
        "تاريخ الإصدار",
        "تاريخ الإصدار",
        "Fecha de emisión",
        "Düzenleme tarihi",
    ),
    "disclaimer": (
        "Données synthétiques à usage académique · Statistiques non officielles",
        "Synthetic data for academic use · Unofficial statistics",
        "بيانات اصطناعية لأغراض أكاديمية وليست إحصاءات رسمية",
        "معطيات تركيبية للدراسة وماشي إحصائيات رسمية",
        "Datos sintéticos de uso académico · Estadísticas no oficiales",
        "Akademik amaçlı sentetik veriler · Resmî istatistik değildir",
    ),
    "performance": (
        "Performance",
        "Performance",
        "الأداء السياحي",
        "الأداء السياحي",
        "Rendimiento",
        "Performans",
    ),
    "commercial": (
        "Connectivité aérienne",
        "Air connectivity",
        "الربط الجوي",
        "الربط الجوي",
        "Conectividad aérea",
        "Hava bağlantıları",
    ),
    "finance": ("Finance", "Finance", "المالية", "المالية", "Finanzas", "Finans"),
    "ratio": (
        "Intermodules",
        "Cross-module",
        "بين الوحدات",
        "بين الوحدات",
        "Intermodular",
        "Modüller arası",
    ),
    "trend": (
        "Évolution mensuelle",
        "Monthly trend",
        "التطور الشهري",
        "التطور بالشهر",
        "Evolución mensual",
        "Aylık değişim",
    ),
    "compare": (
        "Comparaison des périodes",
        "Period comparison",
        "مقارنة الفترتين",
        "مقارنة بين المدتين",
        "Comparación de periodos",
        "Dönem karşılaştırması",
    ),
    "formula": ("Formule", "Formula", "الصيغة", "طريقة الحساب", "Fórmula", "Formül"),
    "fields": (
        "Champs sources",
        "Source fields",
        "حقول المصدر",
        "الخانات الأصلية",
        "Campos de origen",
        "Kaynak alanlar",
    ),
    "maximum": ("Maximum", "Maximum", "أعلى قيمة", "أعلى قيمة", "Máximo", "En yüksek"),
    "minimum": ("Minimum", "Minimum", "أدنى قيمة", "أقل قيمة", "Mínimo", "En düşük"),
    "limits": (
        "Limites",
        "Limitations",
        "حدود التحليل",
        "حدود التحليل",
        "Limitaciones",
        "Sınırlamalar",
    ),
    "zero": (
        "Division par zéro",
        "Zero denominator",
        "القسمة على صفر",
        "القسمة على صفر",
        "División por cero",
        "Sıfıra bölme",
    ),
    "incomplete": (
        "Série incomplète. Seules les lignes disponibles sont agrégées.",
        "Incomplete series. Totals cover available rows only.",
        "السلسلة غير مكتملة. تشمل المجاميع الصفوف المتاحة فقط.",
        "السلسلة ناقصة. المجموع كيشمل غير السطور الموجودة.",
        "Serie incompleta. Los totales solo incluyen filas disponibles.",
        "Eksik seri. Toplamlar yalnızca mevcut satırları içerir.",
    ),
}


def report_labels(lang):
    position = LANGUAGES.index(lang)
    return {key: translations[position] for key, translations in LABELS.items()}
