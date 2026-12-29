import sys, struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_64
d = open(sys.argv[1], 'rb').read()
shoff = struct.unpack_from('<Q', d, 0x28)[0]
shentsize, shnum, shstrndx = struct.unpack_from('<HHH', d, 0x3a)
secs = [struct.unpack_from('<IIQQQQIIQQ', d, shoff + i*shentsize) for i in range(shnum)]
stro = secs[shstrndx][4]
for s in secs:
    name = d[stro+s[0]:d.index(b'\0', stro+s[0])].decode()
    print('#', name, hex(s[3]), hex(s[4]), hex(s[5]), file=sys.stderr)
    if name == '.text':
        md = Cs(CS_ARCH_X86, CS_MODE_64)
        md.skipdata = True
        for i in md.disasm(d[s[4]:s[4]+s[5]], s[3]):
            print(f'{i.address:x}: {i.mnemonic} {i.op_str}')
