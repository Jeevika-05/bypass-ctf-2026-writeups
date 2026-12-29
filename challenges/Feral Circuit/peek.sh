#!/bin/bash
# usage: peek.sh N  -> dump record N and show specs + data summaries
cd "$(dirname "$0")"
python3 -I dump.py $1
for f in work/rec$1/*.spec.txt; do echo "=== $f"; cat "$f"; echo; done
for f in work/rec$1/t*.json; do echo "## $f"; python3 -I -c "
import json,sys
d=json.load(open(sys.argv[1]))
for k,v in d.items(): print(' ',k,type(v).__name__,len(v) if hasattr(v,'__len__') else '',json.dumps(v)[:350])" "$f"; done
