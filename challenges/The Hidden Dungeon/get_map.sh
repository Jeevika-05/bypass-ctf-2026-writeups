#!/bin/sh
# Generate one challenge in its own session and save its JSON and map. usage: sh get_map.sh <n>
B=http://20.207.193.56:8787; D="work/maps/$1"; mkdir -p "$D"
curl -s -m 30 -c "$D/cookies.txt" -b "$D/cookies.txt" -H 'Content-Type: application/json' -d '{}' $B/api/challenge/start; echo
for i in $(seq 1 120); do
  J=$(curl -s -m 30 -c "$D/cookies.txt" -b "$D/cookies.txt" $B/api/challenge)
  case "$J" in *'"ready"'*|*'"error"'*) break;; esac
  sleep 2
done
echo "$J" | tee "$D/challenge.json"; echo
curl -s -m 30 -b "$D/cookies.txt" -o "$D/map.png" $B/api/challenge/image
