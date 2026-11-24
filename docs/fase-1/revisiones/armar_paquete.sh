#!/usr/bin/env bash
# Arma el paquete de una ronda de revisión externa con el diseño vigente.
# Uso: docs/fase-1/revisiones/armar_paquete.sh R2 v0.3   (desde la raíz del repositorio)
set -euo pipefail
ronda=$1; ver=$2; fecha=$(date +%F)
F=docs/fase-1; out=$F/revisiones/${ronda}_${fecha}_paquete_${ver}.md
archivos=("$F/revisiones/R1_2026-11-23_respuesta_y_v0.2.md" "$F/PRUEBAS_DISENO_${ver}.md" CLAUDE.md docs/PLAN.md docs/DECISIONES.md docs/PENDIENTES.md
          "$F/ARQUITECTURA_${ver}.md" "$F/MODELO_DATOS_${ver}.md" "$F/CATALOGO_EVENTOS_${ver}.md" "$F/MATRIZ_CONTABLE_${ver}.md" "$F/DICCIONARIO_FASE2_${ver}.md")
{ echo "# NEX.IA v2 · Paquete de revisión externa ${ronda} · Fase 1 · diseño ${ver}"; echo; echo "Generado el ${fecha}.";
  for f in "${archivos[@]}"; do [ -f "$f" ] || continue; echo; echo "---"; echo; echo "<!-- Archivo: $f -->"; echo; sed 's/^#/##/' "$f"; done
  s=$F/pruebas_diseno/simulacion_costos.py
  if [ -f "$s" ]; then echo; echo "---"; echo; echo "<!-- Archivo: $s -->"; echo; echo '```python'; cat "$s"; echo '```'; fi
} > "$out"
echo "$out"
