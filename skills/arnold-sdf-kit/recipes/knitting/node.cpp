// knitting: a piece of stocking stitch, wrapped round a cylinder like the arm of a jumper. Every stitch is a loop through the one below,
// every yarn is three plies twisted together, and every ply is a bundle of fibres twisted the other way. All of it is curves.
#include "../../lib/arnold_kit.h"
using namespace kit;

struct Knit {
    int across = 44, rows = 50, fibres = 45, steps = 16, stripe = 5; uint32_t seed = 1;
    float gauge = 0.50f, row = 0.40f, yarn = 0.118f, twist = 1.0f, fibre = 0.0035f, round = 14;      // centimetres; twist in turns a centimetre

    // The middle of the yarn in one stitch, for t from 0 to 1. x: across, in stitches. y: up, in rows. z: out, in yarn radii
    static V3 loop(float t) {
        const float a = kTau * t;
        return {t + 0.20f * std::sin(2 * a), -0.86f * std::cos(a) + 0.06f * std::cos(3 * a), -0.65f * std::cos(2 * a) + 0.10f * std::cos(4 * a)};
    }
    // From the flat pattern to where it lies: round a cylinder that stands upright
    V3 wrap(float x, float y, float z) const { const float a = x / round; return {(round + z) * std::sin(a), y, (round + z) * std::cos(a) - round}; }

    Strands knit_row(int j) const {
        // 1. the middle of the yarn along the row
        const int n = across * steps + 1; std::vector<V3> C(n), T(n), U(n), W(n); std::vector<float> S(n, 0.f);
        for (int q = 0; q < n; q++) {
            const int i = std::min(q / steps, across - 1); const float t = float(q - i * steps) / steps; Rng R(seed, j, i);
            const V3 l = loop(t); const float loose = std::sin(kPi * t);      // no two stitches quite alike, but they meet at their ends
            const float x = (i + l.x + 0.025f * R.n() * loose - 0.5f * across) * gauge, y = (j + l.y + 0.025f * R.n() * loose - 0.5f * rows) * row;
            C[q] = wrap(x, y, l.z * yarn);
        }
        // 2. a frame that travels along it without turning, and how far along we are
        for (int q = 0; q < n; q++) T[q] = normalize(C[std::min(q + 1, n - 1)] - C[std::max(q - 1, 0)]);
        U[0] = any_perp(T[0]);
        for (int q = 1; q < n; q++) { U[q] = normalize(U[q - 1] - T[q] * dot(U[q - 1], T[q])); S[q] = S[q - 1] + length(C[q] - C[q - 1]); }
        for (int q = 0; q < n; q++) W[q] = cross(T[q], U[q]);

        // 3. spin it: each fibre circles the middle of its ply, and each ply circles the middle of the yarn
        Strands out; const float colour = float((j / stripe) % 3), ply_at = 0.50f * yarn, ply_r = 0.52f * yarn;
        for (int p = 0; p < 3; p++) for (int f = 0; f < fibres; f++) {
            Rng R(seed + 1, j * 3 + p, f); const float r0 = std::sqrt((f + 0.5f) / fibres), a0 = f * 2.39996f, wave = R(1.5f, 3.5f), phase = R(0, kTau);
            out.begin(colour + 0.98f * R());      // the whole number says which wool; the rest is this fibre's own shade
            for (int q = 0; q < n; q++) {
                const float A = kTau * (p / 3.f + S[q] * twist), B = a0 - kTau * S[q] * twist * 1.6f;
                const float r = ply_r * clamp(r0 + 0.25f * std::sin(kTau * S[q] / wave + phase), 0.02f, 1.12f);      // it wanders from the middle to the outside
                out.add(C[q] + U[q] * (ply_at * std::cos(A) + r * std::cos(B)) + W[q] * (ply_at * std::sin(A) + r * std::sin(B)), fibre);
            }
        }
        // 4. the ends that work loose, and make it look soft
        for (int f = 0; f < across * fibres / 3; f++) {
            Rng R(seed + 2, j, f); int q = int(R(2, n - 14)); const int len = 6 + int(R(0, 7)); const float a = R(0, kTau), turn_ = R(-0.25f, 0.25f), lift = R(0.05f, 0.17f);
            out.begin(colour + 0.98f * R());
            for (int k = 0; k <= len; k++) { const float t = float(k) / len, b = a + turn_ * k, h = yarn * 0.9f + lift * t * t; out.add(C[q + k] + U[q + k] * (h * std::cos(b)) + W[q + k] * (h * std::sin(b)), fibre * (1 - 0.6f * t)); }
        }
        return out;
    }
};

AI_PROCEDURAL_NODE_EXPORT_METHODS(Knitted);
node_parameters { KIT_PARALLEL AiParameterInt("across", 44); AiParameterInt("rows", 50); AiParameterInt("fibres", 45); AiParameterFlt("fibre", 0.0035f); AiParameterInt("stripe", 5); }
procedural_init {
    KIT_BEGIN
    Knit k; k.across = num(node, "across"); k.rows = num(node, "rows"); k.fibres = num(node, "fibres"); k.fibre = flt(node, "fibre"); k.stripe = std::max(1, num(node, "stripe"));
    std::vector<Strands> rows(k.rows); parallel(k.rows, [&](int j) { rows[j] = k.knit_row(j); });
    Strands all; for (auto& r : rows) all.append(r);
    add_strands(kids, node, "wool", all, "ribbon"); return 1;
}
KIT_METHODS

node_loader { return i == 0 && describe(node, Knitted, "knitted"); }
