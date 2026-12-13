"""Compare measured or hypothetical water-to-wire power. Standard library only."""
import argparse
import csv
import math

RHO_G = 9.80665  # W per (L/s * m), nominal fresh water

def watts(flow, head):
    if not (math.isfinite(flow) and math.isfinite(head) and flow >= 0 and head >= 0):
        raise ValueError("flow and head must be finite and nonnegative")
    return RHO_G * flow * head

def trial(flow, gross, loss, aux, stages):
    available = watts(flow, gross)
    if not math.isfinite(loss) or not 0 <= loss <= gross:
        raise ValueError("loss must be between zero and gross head")
    if not math.isfinite(aux) or aux < 0:
        raise ValueError("auxiliary watts must be finite and nonnegative")
    for head, eta in stages:
        watts(flow, head)
        if not math.isfinite(eta) or not 0 <= eta <= 1:
            raise ValueError("stage efficiency must be between 0 and 1")
    used_head = sum(head for head, _ in stages)
    if used_head > gross - loss + 1e-9:
        raise ValueError("stage heads exceed the remaining head; check for double counting")
    output = sum(watts(flow, head) * eta for head, eta in stages)
    return available, output, output - aux

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_file", help="See example.csv for units and columns.")
    a = parser.parse_args()
    print(f"{'Trial':<18} {'Water W':>9} {'Electric W':>11} {'Net W':>9}")
    first = None
    try:
        with open(a.csv_file, newline="", encoding="utf-8") as f:
            for i, row in enumerate(csv.DictReader(f), 2):
                stages = [(float(row[f"stage{n}_head_m"]), float(row[f"stage{n}_eff"])) for n in (1, 2)]
                water, electric, net = trial(float(row["flow_l_s"]), float(row["gross_head_m"]), float(row["other_loss_m"]), float(row["aux_w"]), stages)
                print(f"{row['trial']:<18} {water:9.2f} {electric:11.2f} {net:9.2f}")
                if first is None:
                    first = net
                else:
                    print(f"  Net vs. first row: {net-first:+.2f} W")
            if first is None:
                raise ValueError("no trials found")
    except (OSError, ValueError, KeyError) as e:
        parser.exit(2, f"{a.csv_file}, row {locals().get('i', 1)}: {e}\n")
if __name__ == "__main__":
    main()
