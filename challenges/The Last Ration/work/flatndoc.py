import flatn, inspect
print(dir(flatn))
print(flatn.__doc__)
for name in dir(flatn):
    if not name.startswith("_"):
        obj = getattr(flatn, name)
        print(name, type(obj), getattr(obj, "__doc__", None))
