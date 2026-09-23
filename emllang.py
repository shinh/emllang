#!/usr/bin/env python3
import math
import re
import sys

LINE_RE = re.compile(r"^([0-9]+)[ \t]+([0-9]+)$")


def load_program(path):
    prog = []
    with open(path, encoding="utf-8") as f:
        for lineno, raw in enumerate(f, 1):
            line = raw.split("#", 1)[0].strip()
            if not line:
                continue
            m = LINE_RE.fullmatch(line)
            if not m:
                raise SystemExit(f"syntax error at line {lineno}")
            prog.append((int(m.group(1)), int(m.group(2))))
    if not prog:
        raise SystemExit("empty program")
    n = len(prog)
    for ip, (a, b) in enumerate(prog):
        if not (0 <= a < n and 0 <= b < n):
            raise SystemExit(f"OOB read in instruction {ip}: {a} {b} (size={n})")
    return prog


def exp_ieee(x):
    try:
        return math.exp(x)
    except OverflowError:
        return math.inf


def log_ieee(x):
    if x == 0.0:
        return -math.inf
    return math.log(x)


def read_float():
    line = sys.stdin.buffer.readline()
    if not line:
        raise SystemExit("EOF while reading float")
    try:
        return float(line)
    except ValueError:
        return 0.0


def main():
    if len(sys.argv) != 2:
        raise SystemExit(f"usage: {sys.argv[0]} program.eml")
    prog = load_program(sys.argv[1])
    mem = [1.0] * len(prog)
    ip = 0
    stdin = sys.stdin.buffer
    stdout = sys.stdout.buffer

    while True:
        ai, bi = prog[ip]
        a = mem[ai]
        b = mem[bi]

        if math.isnan(a):
            if math.isnan(b):
                break
            sys.stdout.write(f"{b:f}\n")
            sys.stdout.flush()
            ip = (ip + 1) % len(prog)
            continue

        if math.isnan(b):
            b = read_float()

        if b < 0.0:
            if not math.isfinite(b):
                c = stdin.read(1)
                b = c[0] if c else 0.0
            elif b >= -256.0:
                stdout.write(bytes([int(b) & 0xff]))
                stdout.flush()

        if b >= 0.0:
            mem[ip] = exp_ieee(a) - log_ieee(b)

        ip = (ip + 1) % len(prog)


if __name__ == "__main__":
    main()
