"""Página 2: exibe a paleta gerada."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import List

from app.config import MAX_COLORS, PAGE_INPUT, PAGE_RESULT
from app.pages.base_page import BasePage
from app.services.color_utils import readable_text_color
from app.services.llm_service import PaletteColor


class ResultPage(BasePage):
    name = PAGE_RESULT

    def build(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        ttk.Label(self, text="Sua paleta", font=("TkDefaultFont", 18, "bold")).grid(
            row=0, column=0, sticky="w"
        )
        self.description_label = ttk.Label(self, wraplength=760)
        self.description_label.grid(row=1, column=0, sticky="w", pady=(4, 12))

        self.swatches = tk.Frame(self)
        self.swatches.grid(row=2, column=0, sticky="nsew")
        self.swatches.rowconfigure(0, weight=1)

        footer = ttk.Frame(self)
        footer.grid(row=3, column=0, sticky="ew", pady=(16, 0))

        ttk.Button(footer, text="← Nova descrição", command=self._go_back).pack(
            side="left"
        )
        ttk.Button(footer, text="Copiar todos os hex", command=self._copy_all).pack(
            side="right"
        )
        self.status_var = tk.StringVar()
        ttk.Label(footer, textvariable=self.status_var).pack(side="left", padx=16)

        self._palette: List[PaletteColor] = []

    def on_show(
        self, description: str = "", palette: List[PaletteColor] | None = None, **_
    ) -> None:
        self._palette = list(palette or [])
        self.description_label.config(text=f"“{description}”")
        self.status_var.set("Clique em uma cor para copiar o código hex.")
        self._render_swatches()

    def _render_swatches(self) -> None:
        for child in self.swatches.winfo_children():
            child.destroy()

        total = len(self._palette)
        for col in range(MAX_COLORS):
            self.swatches.columnconfigure(
                col, weight=1 if col < total else 0, uniform="swatch"
            )

        for col, color in enumerate(self._palette):
            fg = readable_text_color(color.hex)
            card = tk.Frame(
                self.swatches,
                bg=color.hex,
                cursor="hand2",
                highlightthickness=1,
                highlightbackground="#CCCCCC",
            )
            card.grid(row=0, column=col, sticky="nsew", padx=3)

            name = tk.Label(
                card,
                text=color.name,
                bg=color.hex,
                fg=fg,
                wraplength=90,
                font=("TkDefaultFont", 10),
            )
            name.pack(side="bottom", pady=(0, 14))
            code = tk.Label(
                card,
                text=color.hex,
                bg=color.hex,
                fg=fg,
                font=("TkFixedFont", 11, "bold"),
            )
            code.pack(side="bottom")

            for widget in (card, name, code):
                widget.bind("<Button-1>", lambda _e, c=color.hex: self._copy(c))

    def _copy(self, text: str) -> None:
        self.clipboard_clear()
        self.clipboard_append(text)
        self.status_var.set(f"Copiado: {text}")

    def _copy_all(self) -> None:
        self._copy("\n".join(c.hex for c in self._palette))
        self.status_var.set("Todos os códigos hex foram copiados.")

    def _go_back(self) -> None:
        self.controller.show_page(PAGE_INPUT)
