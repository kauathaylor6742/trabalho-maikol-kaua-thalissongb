"""Atualiza somente os recursos públicos da Vercel."""
from pathlib import Path
from shutil import copytree

if __name__ == "__main__":
    raiz = Path(__file__).resolve().parent
    for nome in ("css", "images", "js"):
        copytree(raiz / "static" / nome, raiz / "public/static" / nome, dirs_exist_ok=True)
