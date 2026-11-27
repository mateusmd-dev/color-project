"""Configurações globais da aplicação."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = PROJECT_ROOT / "models"

APP_TITLE = "Gerador de Paleta de Cores"

MIN_COLORS = 1
MAX_COLORS = 8
DEFAULT_COLORS = 5

PAGE_INPUT = "input"
PAGE_RESULT = "result"
