"""Carregamento e validacao do manifesto central."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Tuple

from .config import ROBOTS

REQUIRED_FIELDS = {
    "id",
    "name",
    "path",
    "entry_module",
    "entry_function",
    "execution_mode",
    "enabled",
    "timeout_seconds",
    "uses_status_json",
    "uses_state_json",
    "allow_concurrency",
    "tags",
    "schedule",
}

VALID_EXECUTION_MODES = {"direct", "subprocess"}
VALID_SCHEDULE_MODES = {"disabled", "interval", "fixed_times", "one_time"}

# Modos que suportam daily_window e weekdays.
_WINDOWED_MODES = {"interval", "fixed_times"}


class ConfigValidationError(ValueError):
    """Erro de validacao do manifesto."""

    def __init__(self, errors: List[str]):
        self.errors = errors
        super().__init__("\n".join(errors))


def load_robots() -> List[Dict]:
    """Retorna a lista bruta de robos cadastrados."""
    return list(ROBOTS)


def _normalize_path(value: str) -> str:
    # Normalizacao simples para detectar duplicidade em ambiente Windows.
    return str(Path(value)).replace("\\", "/").rstrip("/").lower()


def _validate_hhmm(value: str) -> bool:
    """Retorna True se value esta no formato HH:MM valido."""
    parts = value.split(":")
    if len(parts) != 2 or not parts[0].isdigit() or not parts[1].isdigit():
        return False
    hour, minute = int(parts[0]), int(parts[1])
    return 0 <= hour <= 23 and 0 <= minute <= 59


def _validate_yyyymmdd(value: str) -> bool:
    """Retorna True se value esta no formato YYYY-MM-DD valido."""
    parts = value.split("-")
    if len(parts) != 3:
        return False
    year_s, month_s, day_s = parts
    if not (year_s.isdigit() and month_s.isdigit() and day_s.isdigit()):
        return False
    month, day = int(month_s), int(day_s)
    return 1 <= month <= 12 and 1 <= day <= 31


def _validate_timezone(tz_str: str) -> bool:
    """Verifica se o nome de timezone e reconhecido pelo zoneinfo."""
    try:
        from zoneinfo import ZoneInfo, ZoneInfoNotFoundError  # Python 3.9+

        ZoneInfo(tz_str)
        return True
    except Exception:
        return False


def _validate_schedule(ctx: str, schedule: Dict, errors: List[str]) -> None:
    """Valida bloco schedule completo de um robo."""
    mode = str(schedule.get("mode", "")).strip().lower()
    if mode not in VALID_SCHEDULE_MODES:
        errors.append(
            f"{ctx}: schedule.mode invalido '{schedule.get('mode')}' "
            f"(valores aceitos: {', '.join(sorted(VALID_SCHEDULE_MODES))})"
        )
        return  # Sem mode valido nao ha como validar o restante.

    if mode == "disabled":
        return  # Nenhum campo adicional esperado.

    # ---- timezone (opcional, valido para todos os modos ativos) ----
    timezone = schedule.get("timezone")
    if timezone is not None:
        if not isinstance(timezone, str) or not timezone.strip():
            errors.append(f"{ctx}: schedule.timezone deve ser string nao vazia (ex: 'America/Campo_Grande')")
        elif not _validate_timezone(timezone.strip()):
            errors.append(
                f"{ctx}: schedule.timezone '{timezone}' nao reconhecido. "
                "Instale tzdata com: pip install tzdata"
            )

    # ---- weekdays (opcional, valido para interval e fixed_times) ----
    weekdays = schedule.get("weekdays")
    if weekdays is not None:
        if mode not in _WINDOWED_MODES:
            errors.append(f"{ctx}: schedule.weekdays nao e aplicavel para mode={mode}")
        elif not isinstance(weekdays, list) or not all(
            isinstance(d, int) and 0 <= d <= 6 for d in weekdays
        ):
            errors.append(
                f"{ctx}: schedule.weekdays deve ser lista de inteiros entre 0 (seg) e 6 (dom)"
            )

    # ---- daily_window (opcional, valido para interval e fixed_times) ----
    daily_window = schedule.get("daily_window")
    if daily_window is not None:
        if mode not in _WINDOWED_MODES:
            errors.append(f"{ctx}: schedule.daily_window nao e aplicavel para mode={mode}")
        elif not isinstance(daily_window, dict):
            errors.append(f"{ctx}: schedule.daily_window deve ser dict com chaves 'start' e 'end'")
        else:
            for key in ("start", "end"):
                val = daily_window.get(key)
                if val is None:
                    errors.append(f"{ctx}: schedule.daily_window.{key} e obrigatorio")
                elif not isinstance(val, str) or not _validate_hhmm(val):
                    errors.append(
                        f"{ctx}: schedule.daily_window.{key} invalido '{val}' (esperado HH:MM)"
                    )
            start = daily_window.get("start", "")
            end = daily_window.get("end", "")
            if _validate_hhmm(start) and _validate_hhmm(end) and start >= end:
                errors.append(
                    f"{ctx}: schedule.daily_window.start '{start}' deve ser menor que end '{end}'"
                )

    # ---- start_date / end_date (opcionais) ----
    for field in ("start_date", "end_date"):
        val = schedule.get(field)
        if val is not None:
            if mode not in _WINDOWED_MODES:
                errors.append(f"{ctx}: schedule.{field} nao e aplicavel para mode={mode}")
            elif not isinstance(val, str) or not _validate_yyyymmdd(val):
                errors.append(
                    f"{ctx}: schedule.{field} invalido '{val}' (esperado YYYY-MM-DD)"
                )

    start_date = schedule.get("start_date", "")
    end_date = schedule.get("end_date", "")
    if (
        start_date
        and end_date
        and _validate_yyyymmdd(start_date)
        and _validate_yyyymmdd(end_date)
        and start_date > end_date
    ):
        errors.append(
            f"{ctx}: schedule.start_date '{start_date}' nao pode ser posterior a end_date '{end_date}'"
        )

    # ---- validacoes especificas por mode ----
    if mode == "interval":
        interval = schedule.get("interval_minutes")
        if not isinstance(interval, int) or interval <= 0:
            errors.append(
                f"{ctx}: schedule.interval_minutes deve ser inteiro > 0 para mode=interval"
            )

    if mode == "fixed_times":
        times = schedule.get("times")
        if not isinstance(times, list) or not times:
            errors.append(
                f"{ctx}: schedule.times deve ser lista nao vazia para mode=fixed_times"
            )
        else:
            for value in times:
                if not isinstance(value, str):
                    errors.append(
                        f"{ctx}: schedule.times contem valor nao-string: {value!r}"
                    )
                    continue
                if not _validate_hhmm(value):
                    errors.append(
                        f"{ctx}: horario invalido em schedule.times: '{value}' (esperado HH:MM)"
                    )

    if mode == "one_time":
        run_at = schedule.get("run_at")
        if not run_at:
            errors.append(
                f"{ctx}: schedule.run_at e obrigatorio para mode=one_time "
                "(ex: '2026-03-28T09:30:00' ou '2026-03-28T09:30:00-04:00')"
            )
        elif not isinstance(run_at, str):
            errors.append(f"{ctx}: schedule.run_at deve ser string ISO8601")
        else:
            # Validacao leve: tenta parsear.
            try:
                from datetime import datetime

                normalized = run_at.replace("Z", "+00:00")
                datetime.fromisoformat(normalized)
            except Exception:
                errors.append(
                    f"{ctx}: schedule.run_at '{run_at}' nao e uma data ISO8601 valida"
                )


def validate_robots(robots: List[Dict]) -> Tuple[bool, List[str]]:
    """Valida campos obrigatorios e regras basicas do manifesto."""
    errors: List[str] = []
    seen_ids = set()
    seen_paths = set()

    for index, robot in enumerate(robots):
        ctx = f"ROBOTS[{index}]"

        # Campos obrigatorios
        missing = [field for field in REQUIRED_FIELDS if field not in robot]
        if missing:
            errors.append(
                f"{ctx}: campos obrigatorios ausentes: {', '.join(sorted(missing))}"
            )
            # Sem campos basicos nao da para continuar validacao segura desse item.
            continue

        # Id unico
        robot_id = str(robot["id"]).strip()
        if not robot_id:
            errors.append(f"{ctx}: id vazio")
        elif robot_id in seen_ids:
            errors.append(f"{ctx}: id duplicado: {robot_id}")
        else:
            seen_ids.add(robot_id)

        # Path unico
        robot_path = str(robot["path"]).strip()
        if not robot_path:
            errors.append(f"{ctx}: path vazio")
        else:
            normalized = _normalize_path(robot_path)
            if normalized in seen_paths:
                errors.append(f"{ctx}: path duplicado: {robot_path}")
            else:
                seen_paths.add(normalized)

        # Modo de execucao
        execution_mode = str(robot["execution_mode"]).strip().lower()
        if execution_mode not in VALID_EXECUTION_MODES:
            errors.append(
                f"{ctx}: execution_mode invalido '{robot['execution_mode']}' "
                f"(valores aceitos: direct, subprocess)"
            )

        # Overrides de ambiente (opcional)
        env_overrides = robot.get("env_overrides")
        if env_overrides is not None:
            if not isinstance(env_overrides, dict):
                errors.append(
                    f"{ctx}: env_overrides deve ser dict quando informado"
                )
            else:
                for key, value in env_overrides.items():
                    if not isinstance(key, str) or not key.strip():
                        errors.append(
                            f"{ctx}: env_overrides contem chave invalida: {key!r}"
                        )
                    if not isinstance(value, (str, int, float, bool)):
                        errors.append(
                            f"{ctx}: env_overrides['{key}'] deve ser valor escalar (str/int/float/bool)"
                        )

        # Schedule
        schedule = robot.get("schedule")
        if not isinstance(schedule, dict):
            errors.append(f"{ctx}: schedule deve ser dict")
            continue

        _validate_schedule(ctx, schedule, errors)

    return (len(errors) == 0, errors)


def get_validated_robots() -> List[Dict]:
    """Retorna robos validados ou levanta erro com detalhes."""
    robots = load_robots()
    ok, errors = validate_robots(robots)
    if not ok:
        raise ConfigValidationError(errors)
    return robots
