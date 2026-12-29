import sys, json, struct, os
b = open(sys.argv[1], 'rb').read()
i = 12
while i + 8 <= len(b):
    cid = b[i:i+4]; n = int.from_bytes(b[i+4:i+8], 'little')
    open(os.path.join(sys.argv[2], cid.decode().strip() + '.bin'), 'wb').write(b[i+8:i+8+n])
    i += 8 + n + (n & 1)
cfg = json.load(open(os.path.join(sys.argv[2], 'bCFG.bin')))
json.dump(cfg, open(os.path.join(sys.argv[2], 'cfg.json'), 'w'), indent=1)
