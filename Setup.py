import os
import subprocess
import sys
import venv
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
VENV_DIR = BASE_DIR / "venv"
REQUIREMENTS_FILE = BASE_DIR / "requirements.txt"
MODELOS_ESPERADOS = ["gemma4:e4b", "gpt-oss:latest"]


def obter_python_venv(venv_path: Path) -> Path:
    """Retorna o caminho do executável Python dentro da venv (Windows/Linux/macOS)."""
    if os.name == "nt":
        return venv_path / "Scripts" / "python.exe"
    return venv_path / "bin" / "python"


def criar_venv() -> Path:
    if not VENV_DIR.exists():
        print(f"[1/3] Criando ambiente virtual em: {VENV_DIR}")
        venv.create(VENV_DIR, with_pip=True)
    else:
        print(f"[1/3] Ambiente virtual já existe em: {VENV_DIR}")

    python_venv = obter_python_venv(VENV_DIR)
    if not python_venv.exists():
        raise FileNotFoundError(f"Executável Python não encontrado em {python_venv}")
    return python_venv


def instalar_dependencias(python_venv: Path) -> None:
    if not REQUIREMENTS_FILE.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {REQUIREMENTS_FILE}")

    print("[2/3] Atualizando pip e instalando dependências do requirements.txt...")
    subprocess.run(
        [str(python_venv), "-m", "pip", "install", "--upgrade", "pip"],
        check=True,
    )
    subprocess.run(
        [str(python_venv), "-m", "pip", "install", "-r", str(REQUIREMENTS_FILE)],
        check=True,
    )


def verificar_modelos_ollama() -> None:
    print("[3/3] Verificando modelos locais no Ollama...")
    try:
        resultado = subprocess.run(
            ["ollama", "list"],
            capture_output=True,
            text=True,
            check=True,
        )
        saida = resultado.stdout
        for modelo in MODELOS_ESPERADOS:
            status = "OK" if modelo in saida else "NÃO ENCONTRADO (rode: ollama pull " + modelo + ")"
            print(f"  - {modelo}: {status}")
    except FileNotFoundError:
        print("  - Aviso: comando 'ollama' não encontrado no PATH. Verifique sua instalação do Ollama.")
    except subprocess.CalledProcessError:
        print("  - Aviso: não foi possível consultar 'ollama list'. Certifique-se de que o Ollama está aberto.")


if __name__ == "__main__":
    try:
        py_venv = criar_venv()
        instalar_dependencias(py_venv)
        verificar_modelos_ollama()

        print("\nSetup concluído com sucesso!")
        if os.name == "nt":
            print(r"Para executar o script: .\venv\Scripts\python.exe IA.py")
        else:
            print("Para executar o script: ./venv/bin/python IA.py")
    except Exception as erro:
        print(f"\nErro durante o setup: {erro}", file=sys.stderr)
        sys.exit(1)