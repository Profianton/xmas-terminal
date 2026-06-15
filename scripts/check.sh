source .venv/bin/activate
clear
mypy --check-untyped-defs --follow-untyped-imports --install-types main.py
