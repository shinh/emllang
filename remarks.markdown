# emllang

emllang is an esoteric programming language with almost everything you would want from a needlessly difficult programming language:

* **Too few primitives.** There is essentially one operation.
* **No jumps.** Not even conditional jumps. The instruction pointer simply goes around in circles forever.
* **A mathematically interesting but hard-to-use primitive.** The computation is `exp(a) - log(b)`.
* **Self-overwriting state.** Every instruction stores its result into its own memory cell, destroying the previous value.

But somehow, you can still write programs in it.

## Specification

A program is a list of pairs of non-negative decimal integer addresses:

```text
a b
```

Comments start with `#`. If the program has `N` instructions, it also has `N` memory cells, all initialized to `1.0`.

At instruction `ip`, let `A=mem[a]` and `B=mem[b]` be the values read from the two addressed memory cells. Then:

* `A = NaN` and `B = NaN`: halt.
* `A = NaN`: output `B` as a floating-point number; do not modify `mem[ip]`.
* `B = NaN`: read a floating-point number into `B`, then continue with the ordinary operation.
* `B = -inf`: read one byte into `B`, then continue with the ordinary operation.
* `-256 <= B < 0`: output `B` as a byte; do not modify `mem[ip]`.
* `B < -256`: do nothing.
* Otherwise: `mem[ip] = exp(A) - log(B)`.

Finally, `ip = (ip + 1) mod N`.

The negative-`B` cases deliberately abuse the domain error of `log` to provide byte I/O and no-op behavior. NaN and infinity are language features, not errors.

## Usage

The small Python implementation is the reference interpreter:

```sh
python3 emllang.py program.eml
```

A much faster C++ implementation is also included:

```sh
g++ -O3 -march=native -std=c++20 emllang.cpp -o emllang
./emllang program.eml
```

Do **not** use `-ffast-math`: emllang intentionally depends on IEEE-754 NaN and infinity behavior.

## Examples

The `examples/` directory contains several programs. Notable ones are:

* **FizzBuzz** — counters, periodic state, conditional execution, decimal conversion, and ASCII output, all without jumps.
* **Mandelbrot** — a runtime-parameterized ASCII renderer implemented as a reusable numeric state machine.
* **8 queens** — actual backtracking search expressed through fixed cyclic execution and data-dependent writes; it counts all 92 solutions.
* **Sudoku** — reads a puzzle at runtime, then backtracks with row, column, and 3x3-box constraint checks; it prints the first solution and halts.
* **Brainfuck interpreter** — reads Brainfuck source at runtime and reconstructs loops inside a language with no jumps.
* **100 digits of pi** — a decimal spigot that emits digits one at a time using only the ordinary binary64 emllang semantics.

Most nontrivial emllang programs end up looking more like synchronous circuits than ordinary software.

### Runtime-input Mandelbrot

`examples/mandelbrot/mandelbrot.eml` is a fixed 48x24, 3-iteration renderer, but the viewport is read at runtime. Because negative floating-point input is reserved by emllang's byte-I/O semantics, coordinates are supplied in shifted form: `sx = x + 12`, `sy = y + 12`. The four values are `sxmin`, `sxmax`, `symin`, `symax`, one per line.

For the ordinary `[-2, 1] x [-1, 1]` view:

```sh
./emllang examples/mandelbrot/mandelbrot.eml < examples/mandelbrot/viewport.txt
```

`examples/mandelbrot/zoom.txt` gives a different runtime viewport to the same `.eml` program.

### Runtime-input Sudoku

`examples/sudoku/sudoku.eml` reads 81 ASCII digits (`0` means blank), ignoring line breaks, then solves the puzzle, prints the first solution, and halts. Both a single 81-digit line and the usual 9 lines of 9 digits are accepted. For example:

```sh
./emllang examples/sudoku/sudoku.eml < examples/sudoku/puzzle.txt
```

The puzzle is input data; it is not compiled into the generated solver.

### Pi

`examples/pi100/pi100.eml` computes 100 decimal digits of pi with the normal binary64 interpreter. It never stores a 100-digit approximation in one floating-point value; a decimal spigot keeps bounded state and emits confirmed digits incrementally.

### Brainfuck interpreter

`examples/bf/bf.eml` is generated for a **256-character Brainfuck program ROM** and **16 tape cells**. These are compile-time limits of this sample interpreter, not limits of emllang itself. The current sample supports `+ - < > . [ ]`; input instruction `,` and 8-bit cell wrapping are not implemented.

Run the included sample with:

```sh
./emllang examples/bf/bf.eml < examples/bf/hello.bf
```

which prints:

```text
Hello world!
```

To choose different limits, regenerate it with:

```sh
python3 examples/bf/generate.py --prog-size 512 --tape-size 32 > examples/bf/bf.eml
```

Larger limits currently make the generated interpreter larger because indirect addressing has to be synthesized.

## Reference

The core operator comes from Andrzej Odrzywolek's paper [*All elementary functions from a single binary operator*](https://arxiv.org/abs/2603.21852):

```text
eml(a, b) = exp(a) - log(b)
```

The paper shows that, together with the constant `1`, this single operator can generate elementary functions.

emllang adds mutable state and abuses floating-point edge cases just enough to turn that operator into a programming language.
