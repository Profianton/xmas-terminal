#!/usr/bin/env bash

clear
echo "mypy"
uv run mypy --check-untyped-defs --follow-untyped-imports --install-types main.py

if ! uv run deptry . 2>/dev/null; then
	echo "deptry"
	uv run deptry .
fi
if ! uv run ruff check . --fix >/dev/null; then
	echo "ruff"
	uv run ruff check . --fix
fi