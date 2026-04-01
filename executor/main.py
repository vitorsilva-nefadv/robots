"""CLI base do executor central."""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List

from .loader import ConfigValidationError, get_validated_robots, load_robots, validate_robots
from .logger import get_logger
from .progress_store import ProgressStore
from .progress_ui import (
    TerminalProgress,
    ui_loop_cycle_done,
    ui_loop_cycle_start,
    ui_loop_idle,
    ui_single_done,
    ui_single_start,
)
from .runner import run_robot
from .scheduler import get_due_robots, schedule_status_for_all
from .state_store import RuntimeStateStore

logger = get_logger()


# ---------------------------------------------------------------------------
# Helpers de formatacao
# ---------------------------------------------------------------------------

def _format_schedule_summary(schedule: Dict) -> str:
    """Retorna descricao resumida do schedule de um robo."""
    mode = schedule.get("mode", "disabled")
    if mode == "disabled":
        return "desabilitado"

    parts = [f"mode={mode}"]

    if mode == "interval":
        parts.append(f"a cada {schedule.get('interval_minutes', '?')} min")
    elif mode == "fixed_times":
        times = schedule.get("times", [])
        parts.append(f"horarios={', '.join(times) or '?'}")
    elif mode == "one_time":
        parts.append(f"run_at={schedule.get('run_at', '?')}")

    tz = schedule.get("timezone")
    if tz:
        parts.append(f"tz={tz}")

    weekdays = schedule.get("weekdays")
    if weekdays is not None:
        day_names = ["seg", "ter", "qua", "qui", "sex", "sab", "dom"]
        parts.append(f"dias={','.join(day_names[d] for d in weekdays)}")

    window = schedule.get("daily_window")
    if window:
        parts.append(f"janela={window.get('start','?')}-{window.get('end','?')}")

    start_date = schedule.get("start_date")
    end_date = schedule.get("end_date")
    if start_date or end_date:
        parts.append(f"periodo={start_date or 'inicio'} ate {end_date or 'sem fim'}")

    return " | ".join(parts)


# ---------------------------------------------------------------------------
# Execucao de lote com progresso visual
# ---------------------------------------------------------------------------

def _run_batch(
    robots: List[Dict],
    label: str,
    command: str,
    base_dir: Path,
    state_store: RuntimeStateStore,
    run_keys: Dict[str, str] | None = None,
) -> int:
    """Executa lista de robos com barra de progresso visual e progress_store.

    Args:
        robots:      lista de dicts de robos a executar (ja filtrados/devidos).
        label:       label para o cabecalho da barra (ex: 'run-all').
        command:     comando para o progress_store (ex: 'run-all').
        base_dir:    diretorio base do executor.
        state_store: store de estado para atualizar apos cada execucao.
        run_keys:    mapa opcional {robot_id: run_key} para deduplicacao de slots.

    Retorna 0 se todos sucesso, 1 se alguma falha.
    """
    if not robots:
        return 0

    progress_store = ProgressStore(base_dir=base_dir)
    progress_store.init_run(
        command=command,
        robot_ids=[r["id"] for r in robots],
    )

    tp = TerminalProgress(total=len(robots), label=label)
    tp.batch_start()

    for idx, robot in enumerate(robots, start=1):
        robot_id = robot["id"]

        if not robot.get("enabled", False):
            logger.info("Ignorando robo desabilitado id=%s", robot_id)
            progress_store.mark_skipped(robot_id)
            tp.robot_skipped(robot_id, idx)
            continue

        tp.robot_start(robot_id, idx)
        result = run_robot(robot=robot, base_dir=base_dir, progress_store=progress_store)

        run_key = (run_keys or {}).get(robot_id)
        state_store.update_after_execution(
            robot_id=robot_id, result=result, run_key=run_key
        )

        tp.robot_done(
            robot_id=robot_id,
            index=idx,
            success=result["success"],
            duration=result["duration_seconds"],
            error=result.get("error"),
        )

        if result.get("stdout_preview"):
            logger.info("stdout[%s]: %s", robot_id, result["stdout_preview"])
        if result.get("stderr_preview"):
            logger.info("stderr[%s]: %s", robot_id, result["stderr_preview"])

    tp.batch_done()
    progress_store.finish_run()

    return 0 if tp.failed == 0 else 1


# ---------------------------------------------------------------------------
# Comandos
# ---------------------------------------------------------------------------

def _cmd_list() -> int:
    robots = load_robots()
    logger.info("Robos cadastrados: %d", len(robots))
    for idx, robot in enumerate(robots, start=1):
        logger.info(
            "%d. id=%s | name=%s | path=%s | mode=%s | enabled=%s",
            idx,
            robot.get("id"),
            robot.get("name"),
            robot.get("path"),
            robot.get("execution_mode"),
            robot.get("enabled"),
        )
    return 0


def _cmd_validate() -> int:
    robots = load_robots()
    ok, errors = validate_robots(robots)
    if not ok:
        logger.error("Validacao falhou com %d erro(s):", len(errors))
        for error in errors:
            logger.error("  - %s", error)
        return 1
    logger.info("Validacao concluida com sucesso. %d robo(s) validos.", len(robots))
    return 0


def _cmd_dry_run() -> int:
    try:
        robots = get_validated_robots()
    except ConfigValidationError as exc:
        logger.error("Dry-run cancelado. Manifesto invalido:")
        for error in exc.errors:
            logger.error("  - %s", error)
        return 1

    root = Path.cwd()
    logger.info("Dry-run iniciado. Nenhum robo sera executado.")
    for idx, robot in enumerate(robots, start=1):
        robot_dir = (root / robot["path"]).resolve()
        status = "enabled" if robot["enabled"] else "disabled"
        schedule_desc = _format_schedule_summary(robot.get("schedule", {}))
        logger.info(
            "%d) [%s] %s | mode=%s | timeout=%ss | concurrency=%s"
            " | status_json=%s | state_json=%s | path_exists=%s",
            idx,
            status,
            robot["id"],
            robot["execution_mode"],
            robot["timeout_seconds"],
            robot["allow_concurrency"],
            robot["uses_status_json"],
            robot["uses_state_json"],
            robot_dir.exists(),
        )
        logger.info(
            "   would_call=%s.%s() | tags=%s",
            robot["entry_module"],
            robot["entry_function"],
            ",".join(robot["tags"]),
        )
        logger.info("   schedule: %s", schedule_desc)
        env_overrides = robot.get("env_overrides")
        if env_overrides:
            logger.info("   env_overrides: %s", env_overrides)
    logger.info("Dry-run finalizado.")
    return 0


def _find_robot_by_id(robots: List[Dict], robot_id: str) -> Dict | None:
    for robot in robots:
        if robot.get("id") == robot_id:
            return robot
    return None


def _cmd_run(robot_id: str) -> int:
    try:
        robots = get_validated_robots()
    except ConfigValidationError as exc:
        logger.error("Execucao cancelada. Manifesto invalido:")
        for error in exc.errors:
            logger.error("  - %s", error)
        return 1

    robot = _find_robot_by_id(robots, robot_id)
    if robot is None:
        logger.error("Robo nao encontrado: %s", robot_id)
        return 1

    if not robot.get("enabled", False):
        logger.error("Robo esta desabilitado no manifesto: %s", robot_id)
        return 1

    base_dir = Path.cwd()
    state_store = RuntimeStateStore(base_dir=base_dir)
    progress_store = ProgressStore(base_dir=base_dir)
    progress_store.init_run(command="run", robot_ids=[robot_id])

    ui_single_start(robot_id)
    result = run_robot(robot=robot, base_dir=base_dir, progress_store=progress_store)
    ui_single_done(
        robot_id=robot_id,
        success=result["success"],
        duration=result["duration_seconds"],
        error=result.get("error"),
    )

    state_store.update_after_execution(robot_id=robot["id"], result=result)
    progress_store.finish_run()

    if result.get("error"):
        logger.error("Erro id=%s: %s", robot_id, result["error"])
    if result.get("stdout_preview"):
        logger.info("stdout[%s]: %s", robot_id, result["stdout_preview"])
    if result.get("stderr_preview"):
        logger.info("stderr[%s]: %s", robot_id, result["stderr_preview"])

    return 0 if result["success"] else 1


def _cmd_run_all() -> int:
    try:
        robots = get_validated_robots()
    except ConfigValidationError as exc:
        logger.error("Execucao em lote cancelada. Manifesto invalido:")
        for error in exc.errors:
            logger.error("  - %s", error)
        return 1

    enabled = [r for r in robots if r.get("enabled", False)]
    if not enabled:
        logger.info("Nenhum robo habilitado para execucao.")
        return 0

    logger.info("Iniciando lote run-all com %d robo(s) habilitado(s).", len(enabled))
    return _run_batch(
        robots=enabled,
        label="run-all",
        command="run-all",
        base_dir=Path.cwd(),
        state_store=RuntimeStateStore(base_dir=Path.cwd()),
    )


def _cmd_schedule_check() -> int:
    try:
        robots = get_validated_robots()
    except ConfigValidationError as exc:
        logger.error("Schedule-check cancelado. Manifesto invalido:")
        for error in exc.errors:
            logger.error("  - %s", error)
        return 1

    state_store = RuntimeStateStore(base_dir=Path.cwd())
    rows = schedule_status_for_all(robots, state_store)
    due_count = sum(1 for row in rows if row["due"])

    logger.info("Schedule-check: total=%d due=%d", len(rows), due_count)
    for row in rows:
        robot = row["robot"]
        status = "DUE    " if row["due"] else "NOT_DUE"
        schedule_desc = _format_schedule_summary(robot.get("schedule", {}))
        logger.info(
            "  %s | id=%-30s | enabled=%s | %s | motivo: %s",
            status,
            row["robot_id"],
            robot["enabled"],
            schedule_desc,
            row["reason"],
        )
    return 0


def _execute_due_once(
    robots: List[Dict],
    state_store: RuntimeStateStore,
    cycle: int = 0,
    sleep_seconds: int = 0,
) -> int:
    base_dir = Path.cwd()
    due_items = get_due_robots(robots, state_store)

    if not due_items:
        if cycle > 0:
            ui_loop_idle(sleep_seconds)
        else:
            logger.info("Nenhum robo due neste ciclo.")
        return 0

    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if cycle > 0:
        ui_loop_cycle_start(cycle, len(due_items), ts)
    else:
        logger.info("Robos due neste ciclo: %d", len(due_items))

    due_robots = [item["robot"] for item in due_items]
    run_keys = {item["robot_id"]: item.get("run_key") for item in due_items if item.get("run_key")}

    rc = _run_batch(
        robots=due_robots,
        label="run-due",
        command="run-due",
        base_dir=base_dir,
        state_store=state_store,
        run_keys=run_keys,
    )

    if cycle > 0:
        # A batch_done ja mostrou o resumo; adiciona rodape do ciclo.
        n_succeeded = sum(1 for item in due_items if state_store.get_robot_state(item["robot_id"]).get("last_status") == "success")
        n_failed = len(due_items) - n_succeeded
        elapsed = 0.0  # batch ja mostrou duracao
        ui_loop_cycle_done(n_succeeded, n_failed, elapsed, sleep_seconds)

    return rc


def _cmd_run_due() -> int:
    try:
        robots = get_validated_robots()
    except ConfigValidationError as exc:
        logger.error("run-due cancelado. Manifesto invalido:")
        for error in exc.errors:
            logger.error("  - %s", error)
        return 1

    state_store = RuntimeStateStore(base_dir=Path.cwd())
    return _execute_due_once(robots, state_store)


def _cmd_progress() -> int:
    """Inspeciona runtime_progress.json e exibe status atual de forma legivel."""
    progress_path = Path.cwd() / "executor" / "runtime_progress.json"
    if not progress_path.exists():
        print("Nenhum arquivo de progresso encontrado.")
        print(f"  Esperado em: {progress_path}")
        return 0

    try:
        data = json.loads(progress_path.read_text(encoding="utf-8"))
    except Exception as exc:
        logger.error("Erro ao ler %s: %s", progress_path, exc)
        return 1

    from .progress_ui import _bar, _div, _icon

    status = data.get("status", "idle")
    run_id = data.get("run_id") or "-"
    command = data.get("command") or "-"
    total = data.get("total", 0)
    completed = data.get("completed", 0)
    succeeded = data.get("succeeded", 0)
    failed = data.get("failed", 0)
    skipped = data.get("skipped", 0)
    percent = data.get("percent", 0)
    started_at = data.get("started_at") or "-"
    finished_at = data.get("finished_at") or "em andamento"
    message = data.get("message") or ""

    print()
    print(_div("="))
    print(f"  Progresso atual -- {progress_path.name}")
    print(_div("="))
    print(f"  run_id  : {run_id}")
    print(f"  comando : {command}")
    print(f"  status  : {status}")
    print(f"  inicio  : {started_at}")
    print(f"  fim     : {finished_at}")
    print(f"  lote    : {_bar(percent)}  {percent}%")
    print(f"  total={total}  OK={succeeded}  FAIL={failed}  SKIP={skipped}")
    if message:
        print(f"  msg     : {message}")

    robots = data.get("robots", {})
    if robots:
        print()
        print(_div("-"))
        print("  Robos:")
        print(_div("-"))
        for robot_id, rdata in robots.items():
            rstatus = rdata.get("status", "?")
            rpercent = rdata.get("percent", 0)
            rphase = rdata.get("phase", "")
            rmsg = rdata.get("message", "")
            rerror = rdata.get("error")
            rstart = rdata.get("started_at") or "-"
            rfinish = rdata.get("finished_at") or "-"

            success_map = {"success": True, "failure": False}
            icon = _icon(success_map.get(rstatus))

            rbar = _bar(rpercent, width=14)
            print(f"  [{icon}] {robot_id:<38}  {rbar} {rpercent:>3}%  [{rphase}]")
            print(f"         inicio={rstart}  fim={rfinish}")
            if rmsg and rstatus != "success":
                short = (rmsg[:70] + "...") if len(rmsg) > 70 else rmsg
                print(f"         msg={short}")
            if rerror:
                short_err = (rerror[:70] + "...") if len(rerror) > 70 else rerror
                print(f"         erro={short_err}")

    print()
    print(_div("="))
    print()
    return 0


def _cmd_loop(sleep_seconds: int) -> int:
    if sleep_seconds <= 0:
        logger.error("--sleep deve ser inteiro > 0")
        return 2

    try:
        robots = get_validated_robots()
    except ConfigValidationError as exc:
        logger.error("loop cancelado. Manifesto invalido:")
        for error in exc.errors:
            logger.error("  - %s", error)
        return 1

    state_store = RuntimeStateStore(base_dir=Path.cwd())
    logger.info("Loop iniciado. sleep=%ss (Ctrl+C para encerrar)", sleep_seconds)

    cycle = 0
    try:
        while True:
            cycle += 1
            _execute_due_once(robots, state_store, cycle=cycle, sleep_seconds=sleep_seconds)
            time.sleep(sleep_seconds)
    except KeyboardInterrupt:
        logger.info("Loop encerrado pelo usuario (Ctrl+C).")
        return 0


# ---------------------------------------------------------------------------
# Parser CLI
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Executor central de robos",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Comandos:\n"
            "  list            Lista robos cadastrados\n"
            "  validate        Valida o manifesto (config.py)\n"
            "  dry-run         Simula execucao sem rodar nada\n"
            "  run             Executa robo especifico (requer --robot)\n"
            "  run-all         Executa todos os robos habilitados\n"
            "  schedule-check  Mostra status due/not-due de cada robo\n"
            "  run-due         Executa robos devidos por schedule\n"
            "  loop            Loop continuo executando robos due\n"
            "  progress        Inspeciona runtime_progress.json\n"
        ),
    )
    parser.add_argument(
        "command",
        choices=[
            "list",
            "validate",
            "dry-run",
            "run",
            "run-all",
            "schedule-check",
            "run-due",
            "loop",
            "progress",
        ],
        help="Comando a executar",
    )
    parser.add_argument(
        "--robot",
        dest="robot_id",
        help="ID do robo para o comando 'run'",
    )
    parser.add_argument(
        "--sleep",
        dest="sleep_seconds",
        type=int,
        default=60,
        help="Segundos entre ciclos no comando 'loop' (default: 60)",
    )
    return parser


def main(argv: list | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.command == "list":
        return _cmd_list()
    if args.command == "validate":
        return _cmd_validate()
    if args.command == "dry-run":
        return _cmd_dry_run()
    if args.command == "run":
        if not args.robot_id:
            logger.error("O comando 'run' exige --robot <robot_id>.")
            return 2
        return _cmd_run(args.robot_id)
    if args.command == "run-all":
        return _cmd_run_all()
    if args.command == "schedule-check":
        return _cmd_schedule_check()
    if args.command == "run-due":
        return _cmd_run_due()
    if args.command == "loop":
        return _cmd_loop(args.sleep_seconds)
    if args.command == "progress":
        return _cmd_progress()

    logger.error("Comando nao suportado: %s", args.command)
    return 2


if __name__ == "__main__":
    sys.exit(main())
