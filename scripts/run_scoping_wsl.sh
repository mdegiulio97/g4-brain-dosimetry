#!/usr/bin/env bash
# Stage-2 MC sensitivity sweep: confirm the Stage-0 analytic scoping with real MC.
# 3 energies x {water baseline, bone, air cavity, iron-loaded tissue}.
# Run inside WSL with the g4bad conda env active (micromamba run -n g4bad ...).
# Outputs dose dumps to reports/scoping_mc/ for analysis on the Windows side.
set -euo pipefail

NPRIM="${1:-2000000}"
BIN=./build/geant4/g4brainatlasdose
MACRO=geant4/macros/run_score.mac
OUT=reports/scoping_mc
CFG="$(mktemp -d)"
mkdir -p "$OUT"

write_cfg() {  # $1=file $2=geometry $3=insert_material(optional)
  {
    echo "geometry = $2"
    echo "phantom_size_cm = 30 30 30"
    echo "em_physics = option4"
    echo "production_cut_mm = 0.1"
    if [ "$2" = "water_with_insert" ]; then
      echo "insert_material = $3"
      echo "insert_size_cm = 4 4 2"
      echo "insert_depth_cm = 10"
      echo "insert_density_g_cm3 = -1"
    fi
  } > "$1"
}

run_one() {  # $1=energy $2=nprim $3=out $4=config
  G4BAD_RUNCONFIG="$4" G4BAD_ENERGY="$1" G4BAD_NPRIM="$2" G4BAD_OUT="$3" \
    "$BIN" "$MACRO" > "${3%.txt}.log" 2>&1
}

write_cfg "$CFG/water.cfg" water_box
write_cfg "$CFG/bone.cfg"  water_with_insert G4_BONE_CORTICAL_ICRP
write_cfg "$CFG/air.cfg"   water_with_insert G4_AIR
write_cfg "$CFG/iron.cfg"  water_with_insert FE_LOADED:1.0

for E in "0.060 MeV" "0.100 MeV" "6 MeV"; do
  TAG="$(echo "$E" | tr -d ' ')"
  echo ">>> energy $E  (nprim $NPRIM)"
  run_one "$E" "$NPRIM" "$OUT/dose_${TAG}_water.txt" "$CFG/water.cfg"
  run_one "$E" "$NPRIM" "$OUT/dose_${TAG}_bone.txt"  "$CFG/bone.cfg"
  run_one "$E" "$NPRIM" "$OUT/dose_${TAG}_air.txt"   "$CFG/air.cfg"
  run_one "$E" "$NPRIM" "$OUT/dose_${TAG}_iron.txt"  "$CFG/iron.cfg"
done
echo ">>> ALL_DONE"
ls -la "$OUT"/dose_*.txt
