from dataclasses import dataclass
from collections import Counter
from typing import List, Dict

from services.config import AGENT_EVENT_LIMIT, OLLAMA_MODEL

MAX_HISTORY_MESSAGES = 8


@dataclass(frozen=True)
class AgentProfile:
    name: str
    role: str
    goal: str


AGENT_PROFILE = AgentProfile(
    name="Agente AgroVision",
    role="triagem operacional de eventos",
    goal="Analisar detecções recentes, explicar riscos e sugerir a próxima ação.",
)


def _build_system_prompt() -> str:
    return (
        f"Você é o {AGENT_PROFILE.name}, um agente de {AGENT_PROFILE.role}. "
        f"Objetivo: {AGENT_PROFILE.goal} "
        "Trate os dados como monitoramento operacional autorizado de ambiente real. "
        "Responda em português do Brasil, de forma direta e útil. "
        "Use os eventos fornecidos como fonte principal. "
        "Não invente dados que não aparecem no contexto. "
        "Não tente identificar pessoas; fale apenas sobre eventos, riscos e próximas ações. "
        "Quando fizer sentido, organize a resposta em: leitura, risco e recomendação."
    )


def build_event_context(events: List[Dict]) -> str:
    """Convert raw event records into a structured operational summary."""
    if not events:
        return "Contexto operacional: nenhum evento registrado até o momento."

    labels = [e["label"] for e in events]
    distribution = Counter(labels)
    confidences = [float(e["confidence"]) for e in events]
    avg_conf = sum(confidences) / len(confidences) if confidences else 0.0
    most_recent = events[0]["event_time"]

    lines = [
        "Contexto operacional para o agente:",
        f"- Eventos considerados: {len(events)}",
        f"- Evento mais recente: {events[0]['label']} em {most_recent}",
        f"- Distribuição recente: {', '.join(f'{k}: {v}' for k, v in distribution.most_common())}",
        f"- Confiança média: {avg_conf:.2f}",
        "Eventos recentes:",
    ]

    for e in events[:AGENT_EVENT_LIMIT]:
        lines.append(
            f"- #{e['id']} | {e['event_time']} | {e['label']} | conf {float(e['confidence']):.2f}"
        )

    return "\n".join(lines)


def normalize_history(history: List[Dict]) -> List[Dict]:
    """Filter and trim conversation history to valid recent messages."""
    valid_roles = {"user", "assistant"}
    filtered = [
        m for m in history
        if m.get("role") in valid_roles and m.get("content", "").strip()
    ]
    return filtered[-MAX_HISTORY_MESSAGES:]


def build_agent_messages(question: str, history: List[Dict], events: List[Dict]) -> List[Dict]:
    """Assemble the full message list to send to Ollama."""
    return [
        {"role": "system", "content": _build_system_prompt()},
        {"role": "system", "content": build_event_context(events)},
        *normalize_history(history),
        {"role": "user", "content": question},
    ]


def get_agent_status(events: List[Dict]) -> Dict:
    """Return a diagnostic snapshot of the agent's current state."""
    return {
        "name": AGENT_PROFILE.name,
        "role": AGENT_PROFILE.role,
        "goal": AGENT_PROFILE.goal,
        "model": OLLAMA_MODEL,
        "event_limit": AGENT_EVENT_LIMIT,
        "events_in_context": len(events),
        "context_preview": build_event_context(events),
    }
