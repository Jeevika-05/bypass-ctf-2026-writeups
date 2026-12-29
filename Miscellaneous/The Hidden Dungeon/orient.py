"""Write the 7 other rotations/mirrorings of work/template.txt."""
g = [list(r) for r in open("work/template.txt").read().split()]
rot = lambda m: [list(r) for r in zip(*m[::-1])]
mir = lambda m: [r[::-1] for r in m]
names = {"rot90": rot(g), "rot180": rot(rot(g)), "rot270": rot(rot(rot(g))),
         "mir": mir(g), "mir90": rot(mir(g)), "mir180": rot(rot(mir(g))),
         "mir270": rot(rot(rot(mir(g))))}
for k, m in names.items():
    open(f"work/template_{k}.txt", "w", newline="\n").write("\n".join("".join(r) for r in m) + "\n")
