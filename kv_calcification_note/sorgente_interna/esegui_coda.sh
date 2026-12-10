#!/usr/bin/env bash
# Esegue in ordine i run di runs/fase2/coda.tsv (dentro WSL). Riprendibile: salta i run
# il cui dump finale esiste già. Uso: bash esegui_coda.sh <coda.tsv>
set -uo pipefail
QUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CODA="$1"
TOT=$(wc -l < "$CODA"); I=0
while IFS=$'\t' read -r CASO NPRIM S1 S2 NOME; do
  I=$((I+1))
  if [ -s "$CASO/$NOME" ]; then echo "[$I/$TOT] gia' fatto: $(basename "$CASO") $NOME"; continue; fi
  echo "[$I/$TOT] $(date '+%F %T') $(basename "$CASO") $NOME nprim=$NPRIM"
  bash "$QUI/lancia_caso.sh" "$CASO" "$NPRIM" "$S1" "$S2" "$NOME" || echo "[$I/$TOT] ERRORE $(basename "$CASO") $NOME"
done < "$CODA"
echo "coda finita $(date '+%F %T')"
