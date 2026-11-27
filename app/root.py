"""Controlador Root."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Dict, Optional, Type

from app.config import APP_TITLE, PAGE_INPUT
from app.pages.base_page import BasePage
from app.pages.input_page import InputPage
from app.pages.result_page import ResultPage
from app.services.llm_service import LLMService


class Root(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("860x520")
        self.minsize(760, 460)

        self.llm = LLMService()

        self._container = ttk.Frame(self)
        self._container.pack(fill="both", expand=True)
        self._container.rowconfigure(0, weight=1)
        self._container.columnconfigure(0, weight=1)

        self._pages: Dict[str, BasePage] = {}
        self._current: Optional[BasePage] = None

        for page_cls in (InputPage, ResultPage):
            self.register_page(page_cls)

        self.show_page(PAGE_INPUT)

    def register_page(self, page_cls: Type[BasePage]) -> None:
        page = page_cls(parent=self._container, controller=self)
        page.grid(row=0, column=0, sticky="nsew")
        self._pages[page_cls.name] = page

    def show_page(self, name: str, **kwargs) -> None:
        """Exibe a página `name`, repassando `kwargs` para `page.on_show`."""
        try:
            page = self._pages[name]
        except KeyError:
            raise KeyError(f"Página não registrada: {name!r}") from None

        if self._current is not None and self._current is not page:
            self._current.on_hide()
        page.on_show(**kwargs)
        page.tkraise()
        self._current = page
