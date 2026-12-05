#!/bin/bash
set -euo pipefail
i=1
while [ "$i" -le 20 ]; do
  printf 'L%02d\n' "$i"
  i=$((i + 1))
done > log.txt
