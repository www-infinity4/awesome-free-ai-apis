"""Gamma locator registry. Levels as Kris taught: p surface, 0 locate, delta deeper."""
LEVELS = {"p": "surface", "0": "locate", "∆": "deeper"}
_registry = {}

def program_to_be_there(name, level):
    """Locate something by programming it to be there: write its registry entry."""
    if level not in LEVELS:
        raise ValueError("level must be p, 0, or ∆")
    _registry[(level, name)] = {"name": name, "level": level, "depth": LEVELS[level]}
    return _registry[(level, name)]

def locate(name, level=None):
    if level is not None:
        return _registry.get((level, name))
    return [v for (lv, n), v in _registry.items() if n == name]

def thousandth_of_gamma(energy_ev):
    """Measured layer: 1/1000th the energy, wavelength x1000."""
    return energy_ev / 1000.0

if __name__ == "__main__":
    program_to_be_there("church", "p")
    program_to_be_there("be-good", "0")
    program_to_be_there("full-gamma-measurements", "∆")
    for entry in _registry.values():
        print(entry["level"], entry["depth"], entry["name"])
    print("100 keV gamma / 1000 =", thousandth_of_gamma(100_000), "eV")
