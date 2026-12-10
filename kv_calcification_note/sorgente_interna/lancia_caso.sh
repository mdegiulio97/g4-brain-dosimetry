#!/usr/bin/env bash
# Lancia un caso preparato da caso.py (dentro WSL). Usa il binario di G4BrainAtlasDose
# in sola lettura; scrive solo in runs/<tag>/ di questa cartella.
# Argomenti: cartella_caso nprim seed1 seed2 [nome_dump]
set -uo pipefail
CASO="$1"; NPRIM="$2"; S1="$3"; S2="$4"; NOME="${5:-dose.txt}"

case "${HOME:-}" in
  /*) : ;;
  *) HOME="$(getent passwd "$(id -un)" | cut -d: -f6)"; export HOME ;;
esac
export PATH="$HOME/.local/bin:$PATH"
set +u
eval "$(micromamba shell hook -s bash)"
micromamba activate g4bad
set -u

BIN="${G4BAD_BIN:?set G4BAD_BIN to the g4brainatlasdose binary}"
[ -x "$BIN" ] || { echo "binario non trovato: $BIN"; exit 1; }

cd "$CASO"
export G4BAD_RUNCONFIG="$CASO/run.config" G4BAD_NPRIM="$NPRIM" G4BAD_OUT="${NOME%.txt}.parziale"
export G4BAD_SEED1="$S1" G4BAD_SEED2="$S2"
INIZIO=$(date +%s)
"$BIN" run.mac > "$CASO/${NOME%.txt}.log" 2>&1
RC=$?
if [ $RC -eq 0 ] && [ -s "${NOME%.txt}.parziale" ]; then mv -f "${NOME%.txt}.parziale" "$NOME"; else RC=1; fi
echo "$NOME nprim=$NPRIM semi=$S1,$S2 rc=$RC secondi=$(( $(date +%s) - INIZIO ))" | tee -a "$CASO/tempi.log"
exit $RC
