# Gerador de Paleta de Cores (PoC)

Descreva um tema, escolha de 1 a 8 cores e receba uma paleta harmônica gerada
por um LLM local (GGUF).

## Executar

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python main.py
```

No Linux, o Tkinter pode exigir `sudo apt install python3-tk`.

## Estrutura

```
main.py                     # entrada
models/                     # *.gguf
app/
  config.py                 # constantes e caminhos
  root.py                   # Root: navegação entre páginas
  pages/
    base_page.py            # BasePage (classe mãe)
    input_page.py           # descrição + quantidade
    result_page.py          # paleta (clique copia o hex)
  services/
    llm_service.py          # llama-cpp-python + JSON Schema
    color_utils.py          # validação de hex e contraste
```

Para adicionar uma página: herde de `BasePage`, defina `name`, implemente
`build()` e registre em `Root.__init__`.
