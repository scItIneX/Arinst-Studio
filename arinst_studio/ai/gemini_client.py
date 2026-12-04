"""Zero-bloat Gemini REST API client for multimodal spectrum/AFC analysis."""

from __future__ import annotations

import base64
import json
import urllib.error
import urllib.request


class GeminiError(RuntimeError):
    """Raised when Gemini API call fails or is misconfigured."""


PRESET_PROMPTS: dict[str, str] = {
    "Анализ АЧХ фильтра": (
        "Проанализируй АЧХ исследуемого устройства по графику и числовым параметрам. "
        "Определи тип фильтра (ФНЧ/ФВЧ/ПФ/РФ), центральную частоту, полосу пропускания по -3 дБ, "
        "неравномерность в полосе и качество согласования. Ответь структурированно на русском."
    ),
    "Поиск помех и гармоник": (
        "Изучи спектр сигнала. Найди основные несущие, возможные гармоники, интермодуляционные "
        "составляющие или широкополосные помехи. Укажи точные частоты и уровни из данных."
    ),
    "Вывод для отчёта": (
        "Сформулируй краткий академический вывод для лабораторной работы в вузе по полученному "
        "графику и измерениям (3-5 предложений, технически грамотно на русском языке)."
    ),
}

_SYSTEM_INSTRUCTION = (
    "Ты — опытный инженер по радиотехнике и СВЧ-измерениям, помогающий студенту в лабораторной работе "
    "с анализатором спектра Arinst SSA-TG LC R2. Опирайся строго на переданные числовые данные и график. "
    "Не выдумывай частоты и уровни, которых нет в данных."
)


def list_gemini_models(api_key: str, timeout_s: int = 15) -> list[str]:
    """Query Gemini API for models available to the given API key that support generateContent."""
    key = api_key.strip()
    if not key:
        raise GeminiError("Не указан Gemini API ключ.")

    url = f"https://generativelanguage.googleapis.com/v1beta/models?key={key}"
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="ignore")
        raise GeminiError(f"Ошибка проверки ключа ({exc.code}): {body[:250]}") from exc
    except Exception as exc:
        raise GeminiError(f"Сетевая ошибка при опросе моделей: {exc}") from exc

    models: list[str] = []
    for item in data.get("models") or []:
        methods = item.get("supportedGenerationMethods") or []
        if "generateContent" in methods:
            name = str(item.get("name", ""))
            if name.startswith("models/"):
                name = name[len("models/"):]
            if name and "gemini" in name.lower():
                models.append(name)

    if not models:
        raise GeminiError("Ключ валиден, но доступных моделей Gemini не найдено.")
    return sorted(set(models))


def analyze_spectrum_with_gemini(
    api_key: str,
    prompt: str,
    metrics_summary: str,
    image_png_bytes: bytes | None = None,
    model: str = "gemini-3.5-flash-lite",
    timeout_s: int = 35,
) -> str:
    """Send plot screenshot and numerical summary to Gemini generateContent REST API."""
    key = api_key.strip()
    if not key:
        raise GeminiError("Не указан Gemini API ключ. Введите ключ в настройках панели AI.")

    user_text = f"{prompt.strip()}\n\n=== Числовые данные с прибора ===\n{metrics_summary.strip()}"
    parts: list[dict] = [{"text": user_text}]

    if image_png_bytes:
        parts.append(
            {
                "inlineData": {
                    "mimeType": "image/png",
                    "data": base64.b64encode(image_png_bytes).decode("ascii"),
                }
            }
        )

    payload = {
        "systemInstruction": {"parts": [{"text": _SYSTEM_INSTRUCTION}]},
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": {"temperature": 0.2, "maxOutputTokens": 1200},
    }

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="ignore")
        raise GeminiError(f"Ошибка Gemini API ({exc.code}): {body[:300]}") from exc
    except Exception as exc:
        raise GeminiError(f"Сетевая ошибка Gemini API: {exc}") from exc

    candidates = data.get("candidates") or []
    if not candidates:
        raise GeminiError(f"Пустой ответ от Gemini API: {data}")

    resp_parts = candidates[0].get("content", {}).get("parts", [])
    texts = [p.get("text", "") for p in resp_parts if "text" in p]
    return "\n".join(texts).strip() or "Модель не вернула текстовый ответ."
