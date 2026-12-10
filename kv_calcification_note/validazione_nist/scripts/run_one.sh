#!/usr/bin/env bash
# Una simulazione della validazione NIST (da lanciare dentro WSL).
# Usa il binario di G4BrainAtlasDose in sola lettura e lavora in runs/ di questa cartella:
# nessun file viene scritto nel repository.
#
# Argomenti: tag geometry material density physics probe seed nprim
#   geometry: water_box | water_with_insert
#   probe:    "0.060 MeV" | "0.100 MeV" | "0.150 MeV" | kvp120
set -uo pipefail
TAG="$1"; GEOM="$2"; MAT="$3"; DENS="$4"; PHYS="$5"; PROBE="$6"; SEED="$7"; NPRIM="$8"

case "${HOME:-}" in
  /*) : ;;
  *) HOME="$(getent passwd "$(id -un)" | cut -d: -f6)"; export HOME ;;
esac
export PATH="$HOME/.local/bin:$PATH"
set +u
eval "$(micromamba shell hook -s bash)"
micromamba activate g4bad
set -u

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BIN="${G4BAD_BIN:?set G4BAD_BIN to the g4brainatlasdose binary}"
[ -x "$BIN" ] || { echo "binario non trovato: $BIN"; exit 1; }

mkdir -p "$HERE/runs/configs" "$HERE/runs/dumps" "$HERE/runs/logs" "$HERE/runs/work/$TAG"
CFG="$HERE/runs/configs/$TAG.config"
{
  echo "geometry = $GEOM"
  echo "phantom_size_cm = 30 30 30"
  echo "em_physics = $PHYS"
  echo "production_cut_mm = 0.1"
  if [ "$GEOM" = "water_with_insert" ]; then
    echo "insert_material = $MAT"
    echo "insert_size_cm = 4 4 2"
    echo "insert_depth_cm = 10"
    echo "insert_density_g_cm3 = $DENS"
  fi
} > "$CFG"

case "$PROBE" in
  kvp|kvp120) MAC="$HERE/macros/val_kvp120.mac"; export G4BAD_ENERGY="0.1 MeV" ;;  # non usata: spettro nella macro
  p060) MAC="$HERE/macros/val_mono.mac"; export G4BAD_ENERGY="0.060 MeV" ;;
  p100) MAC="$HERE/macros/val_mono.mac"; export G4BAD_ENERGY="0.100 MeV" ;;
  p150) MAC="$HERE/macros/val_mono.mac"; export G4BAD_ENERGY="0.150 MeV" ;;
  *)    MAC="$HERE/macros/val_mono.mac"; export G4BAD_ENERGY="$PROBE" ;;
esac
export G4BAD_RUNCONFIG="$CFG" G4BAD_NPRIM="$NPRIM" G4BAD_SEED="$SEED"
# percorsi relativi: i comandi /score di Geant4 spezzano i percorsi con spazi
export G4BAD_OUT="../../dumps/${TAG}_v.txt" G4BAD_OUT_INS="../../dumps/${TAG}_ins.txt"
export G4FORCENUMBEROFTHREADS="${G4FORCENUMBEROFTHREADS:-2}"

cd "$HERE/runs/work/$TAG"
START=$(date +%s)
"$BIN" "$MAC" > "$HERE/runs/logs/$TAG.log" 2>&1
RC=$?
echo "$TAG rc=$RC secondi=$(( $(date +%s) - START ))" | tee -a "$HERE/runs/logs/_tempi.txt"
exit $RC
