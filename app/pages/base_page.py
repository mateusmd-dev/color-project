"""Classe mãe de todas as páginas."""

from __future__ import annotations

from tkinter import ttk
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.root import Root


class BasePage(ttk.Frame):
    """Página base. Subclasses definem `name` e implementam `build()`.

    Ciclo de vida:
        build()    -> chamado uma vez, cria os widgets
        on_show()  -> chamado toda vez que a página é exibida (recebe dados)
        on_hide()  -> chamado quando outra página assume a tela
    """

    name: str = ""

    def __init__(self, parent: ttk.Frame, controller: "Root") -> None:
        super().__init__(parent, padding=24)
        self.controller = controller
        self.build()

    def build(self) -> None:
        raise NotImplementedError

    def on_show(self, **kwargs) -> None:
        """Hook opcional: recebe os dados enviados por `Root.show_page`."""

    def on_hide(self) -> None:
        """Hook opcional."""
