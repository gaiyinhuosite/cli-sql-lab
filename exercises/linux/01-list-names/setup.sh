#!/bin/bash
set -euo pipefail
printf 'hello\n' > notes.txt
printf 'a,b\n' > data.csv
mkdir -p archive
printf 'old\n' > archive/old.txt
printf 'x\n' > todo.txt
printf 'hidden\n' > .secret
