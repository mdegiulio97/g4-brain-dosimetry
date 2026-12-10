#!/usr/bin/env bash
# Lancia la validazione NIST dentro WSL.
#   bash scripts/run_validation.sh liv 8   -> Livermore: 4 sonde x 5 mezzi x 2 lotti
#   bash scripts/run_validation.sh pen 8   -> Penelope (controllo incrociato): acqua e HAp 2.2, 2 lotti
# Ogni lotto ha un seme diverso; 2 thread per simulazione (G4FORCENUMBEROFTHREADS).
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SET="${1:-liv}"; PAR="${2:-8}"
mkdir -p "$HERE/runs"
JOBS="$HERE/runs/jobs_$SET.txt"; : > "$JOBS"
if [ "$SET" = "liv" ]; then seed=1000; else seed=5000; fi
add() {  # tag geometry material density physics probe nprim (salta se il risultato esiste gia')
  if [ -s "$HERE/runs/dumps/${1}_v.txt" ] && [ -s "$HERE/runs/dumps/${1}_ins.txt" ]; then seed=$((seed + 1)); return; fi
  echo "$1 $2 $3 $4 $5 $6 $seed $7" >> "$JOBS"; seed=$((seed + 1))
}
BATCHES="1 2"  # 15/10: dimezzato su richiesta (era 4 lotti per Livermore)
for b in $BATCHES; do
  for probe in p060 p100 p150 kvp; do
    if [ "$SET" = "liv" ]; then
      add "${probe}_water_liv_b$b"  water_box         NONE           -1   livermore "$probe" 6000000
      add "${probe}_fe1_liv_b$b"    water_with_insert FE_LOADED:1.0  -1   livermore "$probe" 6000000
      add "${probe}_hap15_liv_b$b"  water_with_insert HYDROXYAPATITE 1.5  livermore "$probe" 3000000
      add "${probe}_hap22_liv_b$b"  water_with_insert HYDROXYAPATITE 2.2  livermore "$probe" 3000000
      add "${probe}_hap316_liv_b$b" water_with_insert HYDROXYAPATITE 3.16 livermore "$probe" 3000000
    else
      add "${probe}_water_pen_b$b"  water_box         NONE           -1   penelope  "$probe" 3000000
      add "${probe}_hap22_pen_b$b"  water_with_insert HYDROXYAPATITE 2.2  penelope  "$probe" 1500000
    fi
  done
done
echo "$(wc -l < "$JOBS") simulazioni ($SET), $PAR in parallelo, inizio $(date)"
xargs -P "$PAR" -L 1 bash "$HERE/scripts/run_one.sh" < "$JOBS"
echo "fine $(date)"
