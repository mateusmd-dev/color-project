"""Página 1: descrição do tema + quantidade de cores."""

from __future__ import annotations

import queue
import threading
import tkinter as tk
from tkinter import ttk
from typing import List, Tuple

from app.config import (
    DEFAULT_COLORS,
    MAX_COLORS,
    MIN_COLORS,
    PAGE_INPUT,
    PAGE_RESULT,
)
from app.pages.base_page import BasePage
from app.services.llm_service import ModelNotFoundError, PaletteColor

POLL_INTERVAL_MS = 100


class InputPage(BasePage):
    name = PAGE_INPUT

    def build(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)

        ttk.Label(
            self,
            text="Paleta de cores por descrição",
            font=("TkDefaultFont", 18, "bold"),
        ).grid(row=0, column=0, sticky="w")

        ttk.Label(
            self,
            text="Descreva o tema ou a sensação desejada (ex.: “café da manhã em uma "
            "cabana na montanha”).",
            wraplength=760,
        ).grid(row=1, column=0, sticky="w", pady=(4, 12))

        ttk.Label(self, text="Descrição").grid(row=2, column=0, sticky="w")

        self.text = tk.Text(
            self,
            height=5,
            wrap="word",
            font=("TkDefaultFont", 12),
            relief="solid",
            borderwidth=1,
            padx=8,
            pady=8,
        )
        self.text.grid(row=3, column=0, sticky="nsew", pady=(4, 12))
        self.text.bind("<Control-Return>", self._on_ctrl_return)

        controls = ttk.Frame(self)
        controls.grid(row=4, column=0, sticky="ew")

        ttk.Label(
            controls, text=f"Quantidade de cores ({MIN_COLORS}-{MAX_COLORS}):"
        ).pack(side="left")
        self.count_var = tk.StringVar(value=str(DEFAULT_COLORS))
        self.spin = ttk.Spinbox(
            controls,
            from_=MIN_COLORS,
            to=MAX_COLORS,
            width=4,
            textvariable=self.count_var,
            state="readonly",
        )
        self.spin.pack(side="left", padx=(8, 0))

        self.generate_btn = ttk.Button(
            controls, text="Gerar paleta", command=self._on_generate
        )
        self.generate_btn.pack(side="right")

        self.progress = ttk.Progressbar(self, mode="indeterminate")
        self.progress.grid(row=5, column=0, sticky="ew", pady=(16, 0))

        self.status_var = tk.StringVar()
        self.status_label = ttk.Label(
            self, textvariable=self.status_var, wraplength=760
        )
        self.status_label.grid(row=6, column=0, sticky="w", pady=(8, 0))

        self._results: "queue.Queue[Tuple[str, object]]" = queue.Queue()
        self._pending_description = ""

    def on_show(self, **kwargs) -> None:
        self.text.focus_set()

    def _on_ctrl_return(self, _event: tk.Event) -> str:
        self._on_generate()
        return "break"

    def _read_inputs(self) -> Tuple[str, int]:
        description = self.text.get("1.0", "end").strip()
        if not description:
            raise ValueError("Escreva uma breve descrição do tema.")
        try:
            count = int(self.count_var.get())
        except ValueError:
            raise ValueError("Quantidade de cores inválida.") from None
        if not MIN_COLORS <= count <= MAX_COLORS:
            raise ValueError(f"Escolha entre {MIN_COLORS} e {MAX_COLORS} cores.")
        return description, count

    def _on_generate(self) -> None:
        if str(self.generate_btn["state"]) == "disabled":
            return
        try:
            description, count = self._read_inputs()
        except ValueError as exc:
            self._set_status(str(exc), error=True)
            return

        self._pending_description = description
        loading = not self.controller.llm.is_loaded
        self._set_busy(True)
        self._set_status(
            "Carregando o modelo e gerando a paleta…"
            if loading
            else "Gerando a paleta…"
        )
        threading.Thread(
            target=self._worker, args=(description, count), daemon=True
        ).start()
        self.after(POLL_INTERVAL_MS, self._poll)

    def _worker(self, description: str, count: int) -> None:
        """Roda fora da thread da interface; só comunica via fila."""
        try:
            palette = self.controller.llm.generate_palette(description, count)
            self._results.put(("ok", palette))
        except Exception as exc:  # noqa: BLE001 - repassado para a UI
            self._results.put(("error", exc))

    def _poll(self) -> None:
        try:
            kind, payload = self._results.get_nowait()
        except queue.Empty:
            self.after(POLL_INTERVAL_MS, self._poll)
            return

        self._set_busy(False)
        if kind == "ok":
            palette: List[PaletteColor] = payload  # type: ignore[assignment]
            self._set_status("")
            self.controller.show_page(
                PAGE_RESULT, description=self._pending_description, palette=palette
            )
        else:
            self._set_status(self._friendly_error(payload), error=True)  # type: ignore[arg-type]

    @staticmethod
    def _friendly_error(exc: Exception) -> str:
        if isinstance(exc, ModelNotFoundError):
            return f"{exc}\nCopie um modelo .gguf para a pasta ./models/ e tente novamente."
        return f"Erro ao gerar a paleta: {exc}"

    def _set_busy(self, busy: bool) -> None:
        if busy:
            self.generate_btn.state(["disabled"])
            self.spin.state(["disabled"])
            self.text.config(state="disabled")
            self.progress.start(12)
        else:
            self.generate_btn.state(["!disabled"])
            self.spin.state(["!disabled"])
            self.text.config(state="normal")
            self.progress.stop()

    def _set_status(self, message: str, error: bool = False) -> None:
        self.status_var.set(message)
        self.status_label.configure(foreground="#B00020" if error else "")
