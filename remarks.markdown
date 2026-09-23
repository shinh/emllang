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
* `A = NaN`: output `b` as a floating-point number; do not modify `mem[ip]`.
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
* **Mandelbrot** — a parameterized ASCII renderer implemented as a reusable numeric state machine.
* **8 queens** — actual backtracking search expressed through fixed cyclic execution and data-dependent writes; it counts all 92 solutions.
* **Brainfuck interpreter** — reads Brainfuck source at runtime and reconstructs loops inside a language with no jumps.
* **1000 digits of pi** — uses the same language with an arbitrary-precision numerical backend; see its directory for details.

Most nontrivial emllang programs end up looking more like synchronous circuits than ordinary software.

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
