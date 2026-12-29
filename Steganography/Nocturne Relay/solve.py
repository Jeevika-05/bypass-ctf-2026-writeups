#!/usr/bin/env python3
"""
Nocturne Relay solver.

Pipeline (see NOTES.md for full writeup):
  1. riff_dump.py   - parse RIFF chunks from Nocturne_Relay.wav (fmt/data/nrly/nIDX/nARC)
  2. make_D.py       - build x.npy (stereo int16 samples) from the `data` chunk
  3. tones.py        - DTMF/Goertzel tone tracker over the L-R differential channel
  4. (pilot fit)      - learn the scrambled tone->hex map from the 16-symbol pilot burst
                        (hardcoded below: rho=1.024, t0=172, already solved for this file)
  5. grid2.py        - decode the full DTMF symbol stream to text using the pilot map
  6. fec.py          - find `DABCA1` sync markers, pull out Hamming(7,4)/column/MSB codewords
  7. decode_packets.py - Hamming-decode codewords to bytes, reassemble by packet idx+CRC,
                        zlib-inflate -> dispatch.txt (the "DISPATCH-..." string)
  8. decode_narc.py  - unpack the nARC chunk's nibble-per-sample encoding into 61
                        length-prefixed ciphertext records (narc_records.pkl)
  9. chain.py        - decrypt record N: XOR SHAKE256(domain="NR" + seq_u32be + previous)
                        keystream, then zlib.decompress -> "NRC4" + repeated (u32le len|JSON)
 10. auto2.py/loop2.py - each record holds 1-2 named puzzles; solved by importing the
                        reusable solver registries from sibling challenge folders in this
                        same CTF (Aster Meridian's solvers.py, Feral Circuit's solvers/),
                        which already implement ~100 of these puzzle types. Falls back to
                        fix_spectrum.py's majority-vote fix for one ambiguous decode
                        (record 33's "Spectrum Card", whose stock solver picked an
                        unvalidated candidate).
 11. record 61 is the terminal record: it decrypts directly to the flag (no NRC4 wrapper).

Run this file to replay the whole chain from the already-decoded intermediate files
(dispatch.txt, narc_records.pkl, rec/a*_*.txt caches) straight through to the flag.
To redo the audio decode from scratch, run riff_dump.py -> make_D.py -> grid2.py -> fec.py
-> decode_packets.py -> decode_narc.py first (in this folder).
"""
import auto2

if __name__ == '__main__':
    N = 61
    previous = auto2.load_previous(N)
    pt = auto2.chain.decrypt(N, previous)
    print(pt.decode())
