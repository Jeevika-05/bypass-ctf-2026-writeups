from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB
fw = open('work/handout/firefly_pager.bin', 'rb').read()
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
md.skipdata = True
for i in md.disasm(fw[8:0x164], 8):
    print(f'{i.address:04x}: {i.bytes.hex():10} {i.mnemonic:6} {i.op_str}')
print('data 0x164+:', fw[0x164:].hex())
