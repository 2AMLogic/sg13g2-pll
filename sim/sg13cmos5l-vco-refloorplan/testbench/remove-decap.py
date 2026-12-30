import sys, klayout.db as kdb
ly = kdb.Layout(); ly.read(sys.argv[1])
top = ly.cell("pll_vco")
dead = [i for i in top.each_inst() if i.cell.name == "vco_XCDECAP"]
assert len(dead) == 1
for i in dead: i.delete()
ly.write(sys.argv[2])
