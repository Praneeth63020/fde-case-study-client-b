"""
Profile (linear) nesting benchmark on SYNTHETIC data.

Point it proves (and only this point):
  A nesting benchmark can separate two different levers using data a fabrication
  ERP already holds (part lists, stock lengths, offcut register):
    1. algorithm gain  - better nesting of each project on its own
    2. pooling gain    - letting a project consume offcuts left by other projects
  and it shows that the headline "waste %" changes a lot depending on whether
  offcuts sitting in stock are counted as waste.

It says NOTHING about the size of either lever at any real fabricator. The
part-length distributions below are invented. Real magnitudes come from
re-running this harness on real ERP exports.

Run:  python3 -I profile_nesting_benchmark.py
"""
import random
from collections import defaultdict

RES = 10            # length resolution, mm
KERF = 5            # saw kerf per cut, mm
MIN_OFFCUT = 1000   # below this a remainder is scrap, at or above it goes to stock (mm)
STOCK_A = [12000]                     # scenario A: one standard bar length
STOCK_BC = [6000, 12000]  # scenarios B/C: right-size each bar to 6 m or 12 m (if supplier stocks both)
SECTIONS = {        # name: kg per metre (typical published section weights)
    "UB533x210x92": 92.1, "UB457x191x67": 67.1, "UB406x178x54": 54.1,
    "UB305x165x40": 40.3, "UB254x146x31": 31.1, "UC305x305x97": 96.9,
    "UC254x254x73": 73.1, "UC203x203x46": 46.1, "PFC200x90x30": 29.7,
    "L100x100x10": 15.0, "L80x80x8": 9.63, "SHS100x100x6": 17.0,
}
N_PROJECTS = 8
SEED = 7


def make_projects(seed=SEED):
    """Synthetic part lists: per project, per section, a list of part lengths (mm).
    Many section sizes with few parts each, as on real structural jobs."""
    rng = random.Random(seed)
    projects = []
    for p in range(N_PROJECTS):
        parts = {}
        for s in SECTIONS:
            if rng.random() < 0.3:          # not every project uses every section
                continue
            n = rng.randint(4, 25)
            lens = []
            for _ in range(n):
                kind = rng.random()
                if kind < 0.5:      # main members
                    L = rng.uniform(4000, 10500)
                elif kind < 0.85:   # secondary members / braces
                    L = rng.uniform(1200, 4000)
                else:               # short pieces
                    L = rng.uniform(300, 1200)
                lens.append(int(round(L / RES)) * RES)
            parts[s] = lens
        projects.append(parts)
    return projects


def _ffd(parts, bins, new_len):
    """First-fit decreasing. bins: list of [capacity_left, original_len, parts, source].
    Existing bins (offcuts) are tried first, then new bars of new_len are opened."""
    for p in parts:
        need = p + KERF
        for b in bins:
            if b[0] >= need:
                b[0] -= need; b[2].append(p)
                break
        else:
            bins.append([new_len - need, new_len, [p], "new"])
    return bins


def _right_size(bins, stock):
    """Swap each new bar for the shortest stock length its contents fit in."""
    out = []
    for cap, L, ps, src in bins:
        if src == "new":
            used = sum(ps) + KERF * len(ps)
            L = min(x for x in stock if x >= used)
        out.append((L, ps, src))
    return out


def nest_ffd(parts, stock):
    """Scenario A: first-fit decreasing onto one standard bar length."""
    return _right_size(_ffd(sorted(parts, reverse=True), [], stock[-1]), stock[-1:])


def nest_better(parts, stock, offcuts=(), tries=200, seed=0):
    """Scenarios B/C: multi-start FFD (decreasing order + random perturbations),
    bars right-sized to the available stock lengths; optional offcuts tried first.
    Keeps the plan that buys the least new steel. Always at least as good as A."""
    rng = random.Random(seed)
    best = None
    base = sorted(parts, reverse=True)
    for t in range(tries):
        order = base[:] if t == 0 else sorted(base, key=lambda x: x * rng.uniform(0.85, 1.15), reverse=True)
        bins = [[oc - 0, oc, [], "offcut"] for oc in sorted(offcuts)]   # smallest offcut first = best-fit-ish
        bins = _ffd(order, bins, stock[-1])
        plan = [b for b in _right_size(bins, stock) if b[1]]          # drop untouched offcuts
        bought = sum(L for L, ps, src in plan if src == "new")
        if best is None or bought < best[0]:
            best = (bought, plan)
    return best[1]


def ledger_from_bars(bars, kgm, new_only=True):
    """Mass balance (kg) for a list of bars. bars: (bar_len, parts, source)."""
    led = defaultdict(float)
    new_offcuts = []
    for bar in bars:
        L, parts = bar[0], bar[1]
        src = bar[2] if len(bar) > 2 else "new"
        net = sum(parts)
        kerf = KERF * len(parts)
        rem = L - net - kerf
        if src == "new":
            led["purchased"] += L * kgm / 1000
        else:
            led["offcut_consumed"] += L * kgm / 1000
        led["net_parts"] += net * kgm / 1000
        led["kerf"] += kerf * kgm / 1000
        if rem >= MIN_OFFCUT:
            led["offcut_to_stock"] += rem * kgm / 1000
            new_offcuts.append(rem)
        else:
            led["scrap"] += rem * kgm / 1000
    return led, new_offcuts


def run():
    projects = make_projects()
    results = {}
    for scen in ["A", "B", "C"]:
        tot = defaultdict(float)
        pool = {s: [] for s in SECTIONS}       # offcut register by section (scenario C only)
        for proj in projects:
            for s, kgm in SECTIONS.items():
                if s not in proj:
                    continue
                parts = proj[s]
                if scen == "A":
                    bars = nest_ffd(parts, STOCK_A)
                elif scen == "B":
                    bars = nest_better(parts, STOCK_BC)
                else:
                    bars = nest_better(parts, STOCK_BC, offcuts=pool[s])
                    for L, ps, src in bars:
                        if src == "offcut":
                            pool[s].remove(L)
                led, new_oc = ledger_from_bars(bars, kgm)
                if scen == "C":
                    pool[s].extend(new_oc)
                for k, v in led.items():
                    tot[k] += v
        results[scen] = tot

    names = {"A": "A  per project, FFD, 12 m bars only (stand-in for today)",
             "B": "B  per project, multi-start + 6 m / 12 m right-sizing",
             "C": "C  as B + consume offcuts left by earlier projects"}
    print("Synthetic data: %d projects x %d sections. All figures in tonnes.\n" % (N_PROJECTS, len(SECTIONS)))
    hdr = "%-58s %9s %8s %7s %9s %8s %9s | %10s %10s" % (
        "scenario", "purchased", "net", "kerf", "offcut->", "scrap", "offcut<-",
        "waste%(1)", "waste%(2)")
    print(hdr); print("-" * len(hdr))
    for scen, t in results.items():
        pur = t["purchased"]
        # (1) everything bought that is not in a part, offcuts in stock counted as waste
        w1 = (pur - t["net_parts"]) / pur * 100
        # (2) only true loss: kerf + scrap, offcuts in stock treated as inventory
        w2 = (t["kerf"] + t["scrap"]) / (t["net_parts"] + t["kerf"] + t["scrap"]) * 100
        print("%-58s %9.1f %8.1f %7.2f %9.1f %8.2f %9.1f | %9.1f%% %9.1f%%" % (
            names[scen], pur / 1000, t["net_parts"] / 1000, t["kerf"] / 1000,
            t["offcut_to_stock"] / 1000, t["scrap"] / 1000, t["offcut_consumed"] / 1000, w1, w2))
    a, b, c = (results[k]["purchased"] for k in "ABC")
    print("\nTonnes bought for the same parts:  A %.1f  B %.1f  C %.1f" % (a / 1000, b / 1000, c / 1000))
    print("Algorithm + stock-length gain (A->B): %.1f%% less steel bought" % ((a - b) / a * 100))
    print("Cross-project pooling gain    (B->C): %.1f%% less steel bought" % ((b - c) / b * 100))
    print("\nwaste%(1) = (purchased - net parts) / purchased   -> offcuts still in stock count as waste")
    print("waste%(2) = (kerf + scrap) / material consumed     -> offcuts treated as stock")
    print("Same nests, two definitions: the gap is why Question 1 on the next call is 'how is waste measured?'")
    print("\nSYNTHETIC DATA. These magnitudes are not evidence about the client.")


if __name__ == "__main__":
    run()
