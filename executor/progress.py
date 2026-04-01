"""Helper oficial para robos reportarem progresso granular ao executor.

Projetado para uso em qualquer robo cadastrado no executor central.
Funciona tanto em modo subprocess quanto direct.

--- USO RAPIDO ---

    from executor.progress import RobotProgressReporter

    reporter = RobotProgressReporter.from_env()

    reporter.update(percent=10, phase="init",         message="Iniciando...")
    reporter.update(percent=30, phase="login",        message="Login realizado.")
    reporter.update(percent=60, phase="processamento",message="Processando lote...")
    reporter.update(percent=90, phase="salvando",     message="Gravando arquivo final...")
    reporter.done("Concluido com sucesso.")

Em caso de erro:
    reporter.fail("Mensagem de erro aqui")

--- COMPORTAMENTO ---

Se as variaveis de ambiente EXECUTOR_PROGRESS_FILE e EXECUTOR_ROBOT_ID
nao estiverem definidas, todos os metodos sao no-ops silenciosos.
O robo pode usar o reporter sem verificar se esta rodando dentro do executor.

--- USO STANDALONE (sem o executor) ---

    path = Path("meu_progress.json")
    reporter = RobotProgressReporter(
        progress_file=path,
        robot_id="meu_robo",
    )
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Optional


class RobotProgressReporter:
    """Reporta progresso de um robo para o arquivo de progresso do executor."""

    def __init__(
        self,
        progress_file: Optional[Path],
        robot_id: Optional[str],
        run_id: Optional[str] = None,
    ):
        self._file = progress_file
        self._robot_id = robot_id
        self._run_id = run_id
        self._last_percent: int = 0

    # ---- Construtor de ambiente ----

    @classmethod
    def from_env(cls) -> "RobotProgressReporter":
        """Cria reporter a partir das variaveis de ambiente injetadas pelo executor.

        Variaveis lidas:
            EXECUTOR_PROGRESS_FILE  -- caminho do runtime_progress.json
            EXECUTOR_ROBOT_ID       -- id do robo em execucao
            EXECUTOR_RUN_ID         -- identificador da execucao (opcional)

        Retorna instancia inativa se as variaveis nao estiverem definidas.
        """
        file_str = os.environ.get("EXECUTOR_PROGRESS_FILE")
        robot_id = os.environ.get("EXECUTOR_ROBOT_ID")
        run_id = os.environ.get("EXECUTOR_RUN_ID")
        progress_file = Path(file_str) if file_str else None
        return cls(progress_file=progress_file, robot_id=robot_id, run_id=run_id)

    # ---- Propriedades ----

    @property
    def active(self) -> bool:
        """True se o reporter esta conectado ao arquivo de progresso."""
        return bool(self._file and self._robot_id)

    # ---- API publica ----

    def update(
        self,
        percent: int,
        phase: str = "",
        message: str = "",
    ) -> None:
        """Atualiza percentual, fase e mensagem do robo.

        Args:
            percent: 0-100. Valores fora do intervalo sao truncados.
            phase:   nome da fase atual (ex: 'login', 'fetch', 'processamento').
            message: mensagem amigavel (ex: 'Processando pagina 3 de 10').
        """
        if not self.active:
            return
        pct = max(0, min(100, percent))
        self._last_percent = pct
        self._write(
            status="running",
            percent=pct,
            phase=phase or "running",
            message=message or f"{pct}% concluido",
            error=None,
        )

    def report_progress(
        self,
        stage: str,
        message: str = "",
        percent: Optional[int] = None,
    ) -> None:
        """API padrao amigavel para reportar etapa atual.

        Mantem compatibilidade com update() e permite adocao gradual nos robos.
        """
        pct = self._last_percent if percent is None else percent
        msg = message or f"Etapa: {stage}"
        self.update(percent=pct, phase=stage, message=msg)

    def done(self, message: str = "Concluido com sucesso.") -> None:
        """Marca o robo como concluido com sucesso (percent=100)."""
        if not self.active:
            return
        self._write(
            status="success",
            percent=100,
            phase="done",
            message=message,
            error=None,
        )

    def fail(self, error: str) -> None:
        """Marca o robo como falhou com a mensagem de erro."""
        if not self.active:
            return
        self._write(
            status="failure",
            percent=100,
            phase="error",
            message=f"Falhou: {error}",
            error=error,
        )

    # ---- Escrita atomica ----

    def _write(
        self,
        status: str,
        percent: int,
        phase: str,
        message: str,
        error: Optional[str],
    ) -> None:
        """Atualiza entrada do robo no JSON de forma atomica (best-effort)."""
        assert self._file is not None
        assert self._robot_id is not None
        try:
            path = Path(self._file)
            if not path.exists():
                return

            raw = path.read_text(encoding="utf-8").strip()
            data = json.loads(raw) if raw else {}
            if not isinstance(data, dict):
                return

            entry = data.setdefault("robots", {}).setdefault(self._robot_id, {})
            entry["status"] = status
            entry["percent"] = percent
            entry["phase"] = phase
            entry["message"] = message
            if error is not None:
                entry["error"] = error

            tmp = path.with_suffix(".tmp")
            tmp.write_text(
                json.dumps(data, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
            tmp.replace(path)
        except Exception:
            # Progresso e melhor-esforco. Nao deve jamais quebrar o robo.
            pass
