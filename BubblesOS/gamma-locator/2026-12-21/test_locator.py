import sys
sys.path.insert(0, ".")
from locator import LEVELS, program_to_be_there, locate, thousandth_of_gamma
n = 0
def ok(cond, label):
    global n
    assert cond, label
    n += 1
    print("ok", n, label)
ok(LEVELS["p"] == "surface", "p is surface locator")
ok(LEVELS["0"] == "locate", "0 locates")
ok(LEVELS["∆"] == "deeper", "delta is deeper locator")
e = program_to_be_there("church", "p")
ok(e["depth"] == "surface", "programming it to be there writes the entry")
ok(locate("church", "p")["name"] == "church", "locate finds it at its level")
ok(locate("church", "∆") is None, "not found at a level it was not put")
program_to_be_there("church", "∆")
ok(len(locate("church")) == 2, "same thing can sit at surface and deeper")
ok(thousandth_of_gamma(100_000) == 100.0, "100 keV / 1000 = 100 eV measured")
ok(thousandth_of_gamma(1_000_000) == 1000.0, "1 MeV / 1000 = 1 keV measured")
try:
    program_to_be_there("x", "q"); ok(False, "bad level rejected")
except ValueError:
    ok(True, "bad level rejected")
print("TESTS", n, "passed")
