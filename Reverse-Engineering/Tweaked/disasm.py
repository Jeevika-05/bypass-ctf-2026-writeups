import sys, io
from elftools.elf.elffile import ELFFile
from capstone import Cs, CS_ARCH_X86, CS_MODE_64
e = ELFFile(io.BytesIO(open(sys.argv[1], 'rb').read()))
syms = {s['st_value']: (s.name, s['st_size']) for s in e.get_section_by_name('.symtab').iter_symbols() if s.name and s['st_value']}
plt = e.get_section_by_name('.plt.sec')
relas = e.get_section_by_name('.rela.plt'); dyn = e.get_section(relas['sh_link'])
for i, r in enumerate(relas.iter_relocations()):
    syms[plt['sh_addr'] + 16 * i] = (dyn.get_symbol(r['r_info_sym']).name + '@plt', 16)
for a, (n, sz) in sorted(syms.items()):
    print('SYM %#x %d %s' % (a, sz, n))
md = Cs(CS_ARCH_X86, CS_MODE_64)
for sn in ('.text', '.init_array', '.fini_array'):
    s = e.get_section_by_name(sn)
    print('=====', sn, hex(s['sh_addr']))
    if sn != '.text':
        print(s.data().hex()); continue
    for i in md.disasm(s.data(), s['sh_addr']):
        if i.address in syms: print('\n<%s>:' % syms[i.address][0])
        print('%x: %s %s' % (i.address, i.mnemonic, i.op_str))
for r in e.get_section_by_name('.rela.dyn').iter_relocations():
    print('RELA %#x %#x' % (r['r_offset'], r['r_addend']))
for sn in ('.rodata', '.data', '.bss'):
    s = e.get_section_by_name(sn)
    print('=====', sn, hex(s['sh_addr']), hex(s['sh_size']))
    d = s.data() if sn != '.bss' else b''
    for o in range(0, len(d), 16): print('%x: %s' % (s['sh_addr'] + o, d[o:o+16].hex(' ')))
