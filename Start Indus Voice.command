#!/bin/zsh
cd "${0:A:h}"
if [[ ! -x .venv/bin/python ]]; then
  echo 'The Python environment is missing. Please reopen this project in Codex for setup.'
  read '?Press Enter to close.'
  exit 1
fi
.venv/bin/python launch.py
