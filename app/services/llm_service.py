"""Geração de paletas com um LLM local (GGUF via llama-cpp-python).

A saída é restrita por JSON Schema (gramática do llama.cpp), o que garante
um JSON bem formado e códigos hex válidos mesmo em modelos pequenos.
"""

from __future__ import annotations

import json
import random
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.config import MAX_COLORS, MIN_COLORS, MODELS_DIR
from app.services.color_utils import normalize_hex


class ModelNotFoundError(RuntimeError):
    """Nenhum arquivo .gguf encontrado na pasta de modelos."""


class PaletteGenerationError(RuntimeError):
    """O modelo não retornou uma paleta utilizável."""


@dataclass(frozen=True)
class PaletteColor:
    name: str
    hex: str


INSTRUCTIONS = (
    "You are an expert color designer. Create a harmonious color palette for the "
    "theme below. The colors must work well together: coherent hues, balanced "
    "contrast and, when there is more than one color, a mix of light, dark and "
    "accent tones. Write each color name in the same language as the theme. "
    "Answer ONLY with JSON."
)


def build_schema(count: int) -> Dict[str, Any]:
    """JSON Schema que força exatamente `count` cores com hex válido."""
    return {
        "type": "object",
        "properties": {
            "colors": {
                "type": "array",
                "minItems": count,
                "maxItems": count,
                "items": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string", "maxLength": 32},
                        "hex": {"type": "string", "pattern": "^#[0-9A-Fa-f]{6}$"},
                    },
                    "required": ["name", "hex"],
                },
            }
        },
        "required": ["colors"],
    }


def build_messages(description: str, count: int) -> List[Dict[str, str]]:
    content = f'{INSTRUCTIONS}\n\nTheme: "{description}"\nNumber of colors: {count}'
    return [{"role": "user", "content": content}]


def parse_palette(raw: str, count: int) -> List[PaletteColor]:
    """Valida a resposta do modelo e devolve exatamente `count` cores únicas."""
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise PaletteGenerationError(f"JSON inválido: {exc}") from exc

    items = data.get("colors") if isinstance(data, dict) else data
    if not isinstance(items, list):
        raise PaletteGenerationError("Formato de resposta inesperado.")

    palette: List[PaletteColor] = []
    seen = set()
    for item in items:
        if not isinstance(item, dict):
            continue
        hex_value = normalize_hex(item.get("hex"))
        if hex_value is None or hex_value in seen:
            continue
        seen.add(hex_value)
        name = str(item.get("name") or hex_value).strip()[:32]
        palette.append(PaletteColor(name=name, hex=hex_value))

    if len(palette) < count:
        raise PaletteGenerationError(
            f"O modelo retornou {len(palette)} de {count} cores válidas."
        )
    return palette[:count]


class LLMService:
    """Carrega o modelo sob demanda e gera paletas (thread-safe)."""

    def __init__(
        self,
        models_dir: Path = MODELS_DIR,
        n_ctx: int = 2048,
        n_gpu_layers: int = 0,
        n_threads: Optional[int] = None,
        max_attempts: int = 3,
    ) -> None:
        self._models_dir = Path(models_dir)
        self._n_ctx = n_ctx
        self._n_gpu_layers = n_gpu_layers
        self._n_threads = n_threads
        self._max_attempts = max_attempts
        self._llm: Any = None
        self._lock = threading.Lock()

    @property
    def is_loaded(self) -> bool:
        return self._llm is not None

    def find_model(self) -> Path:
        candidates = sorted(self._models_dir.glob("*.gguf"))
        if not candidates:
            raise ModelNotFoundError(
                f"Nenhum arquivo .gguf encontrado em: {self._models_dir}"
            )
        return candidates[0]

    def _load(self) -> Any:
        """Carrega o modelo na primeira chamada. Deve ser chamado com o lock."""
        if self._llm is None:
            model_path = self.find_model()
            try:
                from llama_cpp import Llama
            except ImportError as exc:
                raise RuntimeError(
                    "llama-cpp-python não instalado. Rode: pip install -r requirements.txt"
                ) from exc
            self._llm = Llama(
                model_path=str(model_path),
                n_ctx=self._n_ctx,
                n_gpu_layers=self._n_gpu_layers,
                n_threads=self._n_threads,
                verbose=False,
            )
        return self._llm

    def generate_palette(self, description: str, count: int) -> List[PaletteColor]:
        description = description.strip()
        if not description:
            raise ValueError("A descrição não pode ser vazia.")
        if not MIN_COLORS <= count <= MAX_COLORS:
            raise ValueError(
                f"A quantidade de cores deve estar entre {MIN_COLORS} e {MAX_COLORS}."
            )

        with self._lock:
            llm = self._load()
            last_error: Optional[Exception] = None
            for _ in range(self._max_attempts):
                output = llm.create_chat_completion(
                    messages=build_messages(description, count),
                    response_format={
                        "type": "json_object",
                        "schema": build_schema(count),
                    },
                    temperature=0.7,
                    max_tokens=80 * count + 80,
                    seed=random.randint(0, 2**31 - 1),
                )
                raw = output["choices"][0]["message"]["content"]
                try:
                    return parse_palette(raw, count)
                except PaletteGenerationError as exc:
                    last_error = exc

        raise PaletteGenerationError(
            f"Falha após {self._max_attempts} tentativas: {last_error}"
        ) from last_error
