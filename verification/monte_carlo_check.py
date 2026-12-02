"""Independent Monte Carlo check of the MRITwin AnyLogic model (accuracy vector).

Same spec as the AnyLogic model, written from scratch in plain Python:
  - regular scans arrive every uniform(45, 65) min
  - early re-scans arrive every uniform(150, 250) min at 15% flagged,
    uniform(75, 125) min at 30% flagged
  - one scanner, FIFO, scan time uniform(40, 50) min, 600-min day
  - first arrival of each source comes one interarrival time after t = 0
  - "line" = everyone waiting for the scanner (not the one being scanned)

Runs 2,000 days per scenario and prints the averages plus the share of days
where the line goes above 3.

Run:  python3 monte_carlo_check.py
"""
import random
import statistics as st

DAY = 600.0
DAYS = 2000
SEED = 1
SCENARIOS = {"Baseline (15% flagged)": (150, 250), "Surge (30% flagged)": (75, 125)}


def simulate_day(rng, early):
    arrivals = []
    for lo, hi in [(45, 65), early]:
        t = rng.uniform(lo, hi)
        while t < DAY:
            arrivals.append(t)
            t += rng.uniform(lo, hi)
    arrivals.sort()

    free_at, busy, times_in_system, events = 0.0, 0.0, [], []
    for a in arrivals:
        start = max(a, free_at)
        free_at = start + rng.uniform(40, 50)
        if start < DAY:
            busy += min(free_at, DAY) - start
        if free_at <= DAY:
            times_in_system.append(free_at - a)
        if start > a:  # this patient waited in line from a to start
            events += [(a, +1), (min(start, DAY), -1)]

    events.sort(key=lambda e: (e[0], e[1]))
    line = max_line = 0
    area = last = 0.0
    for t, d in events:
        area += line * (t - last)
        last = t
        line += d
        max_line = max(max_line, line)
    area += line * (DAY - last)
    return {
        "avg_line": area / DAY,
        "max_line": max_line,
        "utilization": busy / DAY,
        "time_in_system": st.mean(times_in_system) if times_in_system else 0.0,
    }


def main():
    print(f"{DAYS} simulated days per scenario, seed {SEED}\n")
    print(f"{'Scenario':<24}{'avg line':>10}{'util':>8}{'time in sys':>13}{'days max>3':>12}")
    for name, early in SCENARIOS.items():
        rng = random.Random(SEED)
        days = [simulate_day(rng, early) for _ in range(DAYS)]
        print(f"{name:<24}"
              f"{st.mean(d['avg_line'] for d in days):>10.2f}"
              f"{st.mean(d['utilization'] for d in days):>8.0%}"
              f"{st.mean(d['time_in_system'] for d in days):>9.1f} min"
              f"{sum(d['max_line'] > 3 for d in days) / DAYS:>12.0%}")


if __name__ == "__main__":
    main()
