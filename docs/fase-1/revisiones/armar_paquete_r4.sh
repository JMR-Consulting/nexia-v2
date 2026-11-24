#!/usr/bin/env bash
# Arma PAQUETE_REVISION_FASE1_R4_v0.5.md con el diseño v0.5 (desde la raíz del repositorio).
set -euo pipefail
F=docs/fase-1; out=$F/PAQUETE_REVISION_FASE1_R4_v0.5.md
md=("$F/RESPUESTA_REVISION_3.md" "$F/AUTOAUDITORIA_v0.5.md" "$F/RESULTADOS_PRUEBAS_v0.5.md" "$F/CASO_INTEGRAL_CONTABLE_v0.5.md"
    "$F/ARQUITECTURA_v0.5.md" "$F/MODELO_DATOS_v0.5.md" "$F/CATALOGO_EVENTOS_v0.5.md" "$F/MATRIZ_CONTABLE_v0.5.md" "$F/DECISIONES_v0.5.md"
    "$F/PENDIENTES_v0.5.md" "$F/PRUEBAS_DISENO_v0.5.md" docs/PLAN.md CLAUDE.md)
codigo=("$F/DDL_FASE2_v0.5.sql:sql" "$F/DICCIONARIO_FASE2_v0.5.md:" "$F/pruebas_diseno/pruebas_ddl_v05.py:python" "$F/pruebas_diseno/pruebas_r3_v05.py:python"
        "$F/pruebas_diseno/caso_integral_v05.py:python" "$F/pruebas_diseno/oraculo_caso_v05.py:python" "$F/pruebas_diseno/autoauditoria_v05.py:python")
{ echo "# NEX.IA v2 · Paquete de revisión externa R4 · Fase 1 · diseño v0.5"; echo
  echo "Generado el $(date +%d/%m/%Y). Responde a la revisión R3 (observaciones 271–366) con la misma numeración. Todo lo que se declara probado se ejecutó en PostgreSQL 16.15 con los scripts incluidos al final; los resultados son su salida real. Rama \`fase1-v0.5\`: sin merge a \`main\` ni desarrollo funcional de la fase 2 hasta la aprobación posterior a R4."
  echo; echo "Alcance pedido para R4: bloqueantes de la fase 2 y regresiones."
  echo; echo "Contenido, en orden: respuesta a R3 · autoauditoría · resultados de pruebas · caso integral · arquitectura · modelo de datos · catálogo de eventos · matriz contable · decisiones · pendientes · pruebas de diseño · plan · reglas del repositorio · DDL · diccionario · scripts de prueba, caso, oráculo y autoauditoría."
  for f in "${md[@]}"; do echo; echo "---"; echo; echo "<!-- Archivo: $f -->"; echo; sed 's/^#/##/' "$f"; done
  for e in "${codigo[@]}"; do f=${e%%:*}; l=${e##*:}; echo; echo "---"; echo; echo "<!-- Archivo: $f -->"; echo
    if [ -n "$l" ]; then echo '```'"$l"; cat "$f"; echo '```'; else sed 's/^#/##/' "$f"; fi; done
} > "$out"
echo "$out"
