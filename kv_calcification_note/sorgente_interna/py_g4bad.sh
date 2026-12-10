#!/usr/bin/env bash
# Esegue python nell'ambiente WSL g4bad (SpekPy). Uso: bash py_g4bad.sh script.py [argomenti]
case "${HOME:-}" in /*) : ;; *) HOME="$(getent passwd "$(id -un)" | cut -d: -f6)"; export HOME ;; esac
export PATH="$HOME/.local/bin:$PATH"
eval "$(micromamba shell hook -s bash)"
micromamba activate g4bad
python -I "$@"
