"""Regras de agendamento por robo.

Suporta os modos:
  - disabled    : nunca executa automaticamente
  - interval    : executa a cada N minutos
  - fixed_times : executa em horarios fixos (HH:MM)
  - one_time    : executa uma unica vez no instante run_at

Campos opcionais comuns (interval e fixed_times):
  - timezone    : string IANA, ex 'America/Campo_Grande'
  - weekdays    : lista de ints 0-6 (0=segunda, 6=domingo)
  - daily_window: {'start': 'HH:MM', 'end': 'HH:MM'}
  - start_date  : 'YYYY-MM-DD' -- data inicial
  - end_date    : 'YYYY-MM-DD' -- data final
"""

from __future__ import annotations

from datetime import datetime
from typing import Dict, List, Optional, Tuple

from .state_store import RuntimeStateStore


# ---------------------------------------------------------------------------
# Helpers de data/hora
# ---------------------------------------------------------------------------

def _get_now_for_schedule(schedule: Dict, fallback_now: Optional[datetime]) -> datetime:
    """Retorna datetime no timezone do schedule (sem tzinfo, wall-clock).

    Se timezone nao especificado ou invalido, retorna fallback_now ou datetime.now().
    """
    tz_str = schedule.get("timezone")
    if tz_str:
        try:
            from zoneinfo import ZoneInfo  # Python 3.9+

            tz = ZoneInfo(tz_str)
            if fallback_now is not None:
                if fallback_now.tzinfo is None:
                    # Trata naive como UTC para conversao consistente.
                    from datetime import timezone as dt_tz

                    aware = fallback_now.replace(tzinfo=dt_tz.utc)
                    return aware.astimezone(tz).replace(tzinfo=None)
                return fallback_now.astimezone(tz).replace(tzinfo=None)
            return datetime.now(tz=tz).replace(tzinfo=None)
        except Exception:
            pass
    return fallback_now if fallback_now is not None else datetime.now()


def _parse_iso(value: Optional[str]) -> Optional[datetime]:
    """Parseia string ISO8601 para datetime naive local."""
    if not value:
        return None
    try:
        normalized = value.replace("Z", "+00:00")
        parsed = datetime.fromisoformat(normalized)
        if parsed.tzinfo is not None:
            return parsed.astimezone().replace(tzinfo=None)
        return parsed
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Verificacoes de janela
# ---------------------------------------------------------------------------

def _weekday_allowed(schedule: Dict, now: datetime) -> bool:
    weekdays = schedule.get("weekdays")
    if weekdays is None:
        return True
    return now.weekday() in weekdays


def _in_daily_window(schedule: Dict, now: datetime) -> bool:
    """Verifica se o horario atual esta dentro da daily_window."""
    window = schedule.get("daily_window")
    if not window:
        return True
    start = window.get("start", "00:00")
    end = window.get("end", "23:59")
    current = now.strftime("%H:%M")
    return start <= current <= end


def _in_date_range(schedule: Dict, now: datetime) -> bool:
    """Verifica se a data atual esta dentro do range start_date/end_date."""
    start_date = schedule.get("start_date")
    end_date = schedule.get("end_date")
    current_date = now.strftime("%Y-%m-%d")
    if start_date and current_date < start_date:
        return False
    if end_date and current_date > end_date:
        return False
    return True


# ---------------------------------------------------------------------------
# Avaliadores por modo
# ---------------------------------------------------------------------------

def _evaluate_interval(
    schedule: Dict, robot_state: Dict, now: datetime
) -> Tuple[bool, str, Optional[str]]:
    interval_minutes = int(schedule["interval_minutes"])
    last_attempt = _parse_iso(robot_state.get("last_attempt_at"))
    if last_attempt is None:
        return True, "due by interval (primeira execucao)", None

    elapsed = (now - last_attempt).total_seconds()
    if elapsed >= interval_minutes * 60:
        return True, f"due by interval ({int(elapsed)}s >= {interval_minutes * 60}s)", None
    remaining = int(interval_minutes * 60 - elapsed)
    return False, f"interval nao atingido (faltam {remaining}s)", None


def _evaluate_fixed_times(
    schedule: Dict, robot_state: Dict, now: datetime
) -> Tuple[bool, str, Optional[str]]:
    current_slot = now.strftime("%H:%M")
    times = schedule.get("times", [])

    if current_slot not in times:
        # Encontra proximo horario para mensagem amigavel.
        future = [t for t in sorted(times) if t > current_slot]
        next_slot = future[0] if future else (sorted(times)[0] if times else "?")
        return False, f"fora dos horarios fixos (proximo: {next_slot})", None

    run_key = f"{now.strftime('%Y-%m-%d')} {current_slot}"
    if robot_state.get("last_run_key") == run_key:
        return False, f"slot '{run_key}' ja executado", run_key
    return True, f"due by fixed time ({current_slot})", run_key


def _evaluate_one_time(
    schedule: Dict, robot_state: Dict, now: datetime
) -> Tuple[bool, str, Optional[str]]:
    run_at_str = schedule.get("run_at")
    if not run_at_str:
        return False, "one_time sem run_at configurado", None

    # Verifica se ja executou.
    if robot_state.get("last_run_key") == "one_time":
        return False, "one_time ja executado anteriormente", "one_time"

    run_at = _parse_iso(run_at_str)
    if run_at is None:
        return False, f"one_time run_at invalido: '{run_at_str}'", None

    if now >= run_at:
        return True, f"due by one_time (run_at={run_at_str})", "one_time"

    delta = int((run_at - now).total_seconds())
    return False, f"one_time agendado para o futuro (em {delta}s)", None


# ---------------------------------------------------------------------------
# Avaliador principal
# ---------------------------------------------------------------------------

def evaluate_robot_due(
    robot: Dict,
    robot_state: Dict,
    now: Optional[datetime] = None,
) -> Tuple[bool, str, Optional[str]]:
    """Retorna (due, reason, run_key).

    - due: True se o robo deve ser executado agora.
    - reason: descricao legivel do motivo.
    - run_key: chave de deduplicacao (pode ser None).
    """
    if not robot.get("enabled", False):
        return False, "robo desabilitado no manifesto", None

    schedule = robot.get("schedule", {})
    mode = schedule.get("mode", "disabled")

    if mode == "disabled":
        return False, "schedule desabilitado", None

    # Obtem horario de referencia no timezone do schedule.
    ref_now = _get_now_for_schedule(schedule, now)

    # one_time: nao tem janelas/weekdays, avalia direto.
    if mode == "one_time":
        return _evaluate_one_time(schedule, robot_state, ref_now)

    # Verificacoes comuns a interval e fixed_times.
    if not _in_date_range(schedule, ref_now):
        start = schedule.get("start_date", "")
        end = schedule.get("end_date", "")
        return False, f"fora do periodo configurado (start={start or '-'} end={end or '-'})", None

    if not _weekday_allowed(schedule, ref_now):
        day_names = ["seg", "ter", "qua", "qui", "sex", "sab", "dom"]
        allowed = [day_names[d] for d in schedule.get("weekdays", [])]
        return False, f"dia da semana nao permitido (permitidos: {', '.join(allowed)})", None

    if not _in_daily_window(schedule, ref_now):
        window = schedule.get("daily_window", {})
        return (
            False,
            f"fora da janela diaria ({window.get('start', '?')}-{window.get('end', '?')})",
            None,
        )

    if mode == "interval":
        return _evaluate_interval(schedule, robot_state, ref_now)
    if mode == "fixed_times":
        return _evaluate_fixed_times(schedule, robot_state, ref_now)

    # Fallback conservador para modo desconhecido.
    return False, f"mode desconhecido: '{mode}'", None


# ---------------------------------------------------------------------------
# Utilitarios para comandos CLI
# ---------------------------------------------------------------------------

def schedule_status_for_all(
    robots: List[Dict],
    state_store: RuntimeStateStore,
    now: Optional[datetime] = None,
) -> List[Dict]:
    """Retorna status due/not-due de todos os robos."""
    rows: List[Dict] = []
    for robot in robots:
        robot_state = state_store.get_robot_state(robot["id"])
        due, reason, run_key = evaluate_robot_due(robot, robot_state, now=now)
        rows.append(
            {
                "robot": robot,
                "robot_id": robot["id"],
                "due": due,
                "reason": reason,
                "run_key": run_key,
            }
        )
    return rows


def get_due_robots(
    robots: List[Dict],
    state_store: RuntimeStateStore,
    now: Optional[datetime] = None,
) -> List[Dict]:
    """Retorna apenas robos due, com run_key calculado."""
    return [
        item
        for item in schedule_status_for_all(robots, state_store, now=now)
        if item["due"]
    ]
