#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>
#include <charconv>

#if defined(__GNUC__) || defined(__clang__)
#  define LIKELY(x)   __builtin_expect(!!(x), 1)
#  define UNLIKELY(x) __builtin_expect(!!(x), 0)
#else
#  define LIKELY(x) (x)
#  define UNLIKELY(x) (x)
#endif

struct Instr {
    uint32_t a;
    uint32_t b;
};

[[noreturn]] static void die(const char* msg) {
    std::fprintf(stderr, "%s\n", msg);
    std::exit(1);
}

static bool parse_uint_dec(const char*& s, uint32_t& out) {
    if (*s < '0' || *s > '9') return false;
    uint64_t v = 0;
    do {
        v = v * 10 + static_cast<unsigned>(*s - '0');
        if (v > UINT32_MAX) return false;
        ++s;
    } while (*s >= '0' && *s <= '9');
    out = static_cast<uint32_t>(v);
    return true;
}

static std::vector<Instr> load_program(const char* path) {
    FILE* f = std::fopen(path, "rb");
    if (!f) {
        std::perror(path);
        std::exit(1);
    }

    std::vector<Instr> p;
    p.reserve(65536);
    char line[4096];
    unsigned long lineno = 0;
    while (std::fgets(line, sizeof(line), f)) {
        ++lineno;
        if (char* hash = std::strchr(line, '#')) *hash = '\0';
        const char* s = line;
        while (*s == ' ' || *s == '\t' || *s == '\r' || *s == '\n') ++s;
        if (!*s) continue;

        uint32_t a, b;
        if (!parse_uint_dec(s, a)) {
            std::fprintf(stderr, "syntax error at line %lu\n", lineno);
            std::exit(1);
        }
        if (*s != ' ' && *s != '\t') {
            std::fprintf(stderr, "syntax error at line %lu\n", lineno);
            std::exit(1);
        }
        while (*s == ' ' || *s == '\t') ++s;
        if (!parse_uint_dec(s, b)) {
            std::fprintf(stderr, "syntax error at line %lu\n", lineno);
            std::exit(1);
        }
        while (*s == ' ' || *s == '\t' || *s == '\r' || *s == '\n') ++s;
        if (*s) {
            std::fprintf(stderr, "syntax error at line %lu\n", lineno);
            std::exit(1);
        }
        p.push_back({a, b});
    }
    std::fclose(f);
    if (p.empty()) die("empty program");

    const uint32_t n = static_cast<uint32_t>(p.size());
    for (uint32_t i = 0; i < n; ++i) {
        if (p[i].a >= n || p[i].b >= n) {
            std::fprintf(stderr, "OOB read in instruction %u: %u %u (size=%u)\n",
                         i, p[i].a, p[i].b, n);
            std::exit(1);
        }
    }
    return p;
}

static inline double read_float_line() {
    char buf[256];
    if (!std::fgets(buf, sizeof(buf), stdin)) {
        die("EOF while reading float");
    }
    // Ruby String#to_f returns 0.0 on a nonnumeric string.
    char* end;
    double x = std::strtod(buf, &end);
    return end == buf ? 0.0 : x;
}

int main(int argc, char** argv) {
    if (argc != 2) {
        std::fprintf(stderr, "usage: %s program.eml\n", argv[0]);
        return 2;
    }

    // Large stdio buffers matter for programs doing lots of byte I/O.
    static char inbuf[1 << 20];
    static char outbuf[1 << 20];
    std::setvbuf(stdin,  inbuf,  _IOFBF, sizeof(inbuf));
    std::setvbuf(stdout, outbuf, _IOFBF, sizeof(outbuf));

    const std::vector<Instr> prog = load_program(argv[1]);
    const uint32_t n = static_cast<uint32_t>(prog.size());
    std::vector<double> mem(n, 1.0);

    const Instr* const code = prog.data();
    double* const m = mem.data();

    uint32_t ip = 0;
    for (;;) {
        const Instr ins = code[ip];
        const double a = m[ins.a];
        double b = m[ins.b];

        // Match Ruby's a.nan? branch first.
        if (UNLIKELY(a != a)) {
            if (UNLIKELY(b != b)) break;
            std::printf("%f\n", b);
            if (++ip == n) ip = 0;
            continue;
        }

        if (UNLIKELY(b != b)) {
            b = read_float_line();
        }

        if (UNLIKELY(b < 0.0)) {
            if (UNLIKELY(!std::isfinite(b))) {
                const int c = getc_unlocked(stdin);
                b = (c == EOF) ? 0.0 : static_cast<unsigned char>(c);
            } else if (b >= -256.0) {
                // Ruby putc(Float): truncate toward zero, then emit low 8 bits.
                const int64_t v = static_cast<int64_t>(b);
                putc_unlocked(static_cast<unsigned char>(v), stdout);
            }
            // finite b < 0 is a no-write; -inf becomes a byte and continues below.
        }

        if (LIKELY(b >= 0.0)) {
            // Do NOT compile with -ffast-math: NaN/Inf are language semantics.
            m[ip] = std::exp(a) - std::log(b);
        }

        if (++ip == n) ip = 0;
    }

    return 0;
}
