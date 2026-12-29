from fpylll import LLL, BKZ
print(LLL.DEFAULT)
print(LLL.reduction.__doc__)
print([x for x in dir(LLL) if not x.startswith("_")])
print(BKZ.reduction.__doc__)
print([x for x in dir(BKZ) if not x.startswith("_")])
print([x for x in dir(BKZ.Param) if not x.startswith("_")])
