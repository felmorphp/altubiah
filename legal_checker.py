"""
Revisor orientativo de términos sensibles según el marco español de
publicidad sanitaria (Ley 14/1986 General de Sanidad, RD 1907/1996 y
Código Deontológico de APENB).
"""
import re
from typing import Dict, List

RESTRICTED_RULES: List[Dict[str, str]] = [
    {
        "pattern": r"\bcur(?:a|ar|ación|ativo|ativa|amos|an)\b",
        "term": "curar / curación / curativo",
        "severity": "alta",
        "suggestion": "bienestar, armonía, equilibrio, acompañamiento o cuidado personal",
    },
    {
        "pattern": r"\bsan(?:a|ar|ación|ador|adora|amos)\b",
        "term": "sanar / sanación",
        "severity": "media",
        "suggestion": "revitalizar, reconectar, calmar o aportar serenidad",
    },
    {
        "pattern": r"\bdiagnostic(?:a|ar|o|amos)\b",
        "term": "diagnóstico / diagnosticar",
        "severity": "alta",
        "suggestion": "valoración de hábitos de bienestar o escucha personal",
    },
    {
        "pattern": r"\bpaciente(?:s)?\b",
        "term": "paciente",
        "severity": "alta",
        "suggestion": "persona, cliente, usuario o alumno",
    },
    {
        "pattern": r"\bcáncer|cancer|tumor(?:es|al)?|diabet(?:es|ico)|sida|vih\b",
        "term": "enfermedades graves (cáncer, diabetes, VIH, etc.)",
        "severity": "alta",
        "suggestion": "No mencionar patologías graves. Hablar solo de bienestar general.",
    },
    {
        "pattern": r"\binsomnio crónico|patolog[ií]a(?:s)?|enfermedad(?:es)?\b",
        "term": "patología / enfermedad / insomnio crónico",
        "severity": "alta",
        "suggestion": "tensión acumulada, cansancio, descanso nocturno o hábitos saludables",
    },
    {
        "pattern": r"\bterapia(?:s)? m[eé]dica(?:s)?|tratamiento(?:s)? m[eé]dico(?:s)?|cl[ií]nica(?:s)?|consulta sanitaria\b",
        "term": "terapia médica / clínica / consulta sanitaria",
        "severity": "alta",
        "suggestion": "sesión de bienestar, espacio natural o acompañamiento complementario",
    },
    {
        "pattern": r"\bmilagro(?:so|sa|sos|sas)?|infalible(?:s)?|alivio garantizado|soluci[oó]n definitiva\b",
        "term": "milagroso / infalible / garantizado / solución definitiva",
        "severity": "alta",
        "suggestion": "técnica tradicional, experiencia relajante o apoyo natural",
    },
    {
        "pattern": r"\badelgaz(?:a|ante|antes|ar)|quema grasa(?:s)?|contra la obesidad\b",
        "term": "adelgazante / contra la obesidad",
        "severity": "alta",
        "suggestion": "hábitos de alimentación consciente y cuidado corporal",
    },
    {
        "pattern": r"\bsustituye(?:n)? al m[eé]dico|sin necesidad de medicaci[oó]n|avalado por sanidad\b",
        "term": "sustituye al médico / avalado por Sanidad",
        "severity": "alta",
        "suggestion": "actividad complementaria no sanitaria (no sustituye atención médica)",
    },
    {
        "pattern": r"\bprescri(?:bir|pción|pcion)|recet(?:a|ar) m[eé]dica\b",
        "term": "prescripción / receta médica",
        "severity": "alta",
        "suggestion": "recomendación de hábitos saludables o pauta de bienestar",
    },
]


def check_text(text: str) -> List[Dict[str, str]]:
    """Return list of warnings found in the provided Spanish text."""
    if not text:
        return []
    plain = re.sub(r"<[^>]+>", " ", text)
    findings = []
    seen = set()
    for rule in RESTRICTED_RULES:
        match = re.search(rule["pattern"], plain, flags=re.IGNORECASE)
        if match and rule["term"] not in seen:
            seen.add(rule["term"])
            findings.append(
                {
                    "matched": match.group(0),
                    "term": rule["term"],
                    "severity": rule["severity"],
                    "suggestion": rule["suggestion"],
                }
            )
    return findings


def get_rules_for_js() -> List[Dict[str, str]]:
    return [
        {
            "pattern": r["pattern"],
            "term": r["term"],
            "severity": r["severity"],
            "suggestion": r["suggestion"],
        }
        for r in RESTRICTED_RULES
    ]
