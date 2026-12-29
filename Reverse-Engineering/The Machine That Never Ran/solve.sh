#!/bin/sh
# usage (Linux/WSL, from the challenge folder): sudo sh solve.sh
# (root is needed to read /proc/PID/mem when kernel.yama.ptrace_scope=1)
# The binary simulates the machine before it asks for the answer, so read the
# resting phases from its memory (0x10085b0, 30 int32) and type them back.
d=$(mktemp -d)
cp ./the-machine "$d/m" && chmod +x "$d/m"
mkfifo "$d/in"
# first run with a blank answer just to get the starting tray (tells us the empty cells)
echo | "$d/m" > "$d/first"
"$d/m" < "$d/in" > "$d/out" &
pid=$!
exec 3> "$d/in"
sleep 1
# 0x10085b0 = 16811440
set -- $(dd if=/proc/$pid/mem bs=1 skip=16811440 count=120 2>/dev/null | od -An -v -td4)
echo "phases: $*"
# rows of the printed starting tray tell which cells are empty
i=0
for row in $(grep -E '^[0-3.]{6}$' "$d/first"); do
  line=""
  c=1
  while [ $c -le 6 ]; do
    ch=$(echo "$row" | cut -c$c)
    if [ "$ch" = "." ]; then line="$line."; else line="$line$1"; fi
    shift
    c=$((c+1))
  done
  echo "$line" >> "$d/answer"
done
echo "answer:"; cat "$d/answer"
cat "$d/answer" >&3
exec 3>&-
wait $pid
cat "$d/out"
rm -rf "$d"
