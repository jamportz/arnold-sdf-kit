// sdf.h -- distances to simple solids, and the operations that make them into parts.
//
// A distance function takes a point and says how far it is from a surface: under 0 inside, over 0 outside.
// It may say less than the true distance. It must never say more: the mesher would step over the surface.
#pragma once
#include "vec.h"
namespace kit {

// ---- solids, centred on the origin -----------------------------------------------------------------------------------

inline float sphere(V3 p, float r) { return length(p) - r; }

// b: half the size along each axis; r: the radius of its edges
inline float box(V3 p, V3 b, float r = 0) {
    const V3 q = vabs(p) - b + V3(r);
    return length(vmax(q, 0.f)) + std::min(std::max(q.x, std::max(q.y, q.z)), 0.f) - r;
}

inline float capsule(V3 p, V3 a, V3 b, float r) {
    const V3 d = b - a, q = p - a;
    return length(q - d * sat(dot(q, d) / dot(d, d))) - r;
}

inline float torus_y(V3 p, float R, float r) { return length(length(p.x, p.z) - R, p.y) - r; }
inline float torus_z(V3 p, float R, float r) { return length(length(p.x, p.y) - R, p.z) - r; }

// ---- joining and cutting, with an edge of radius r --------------------------------------------------------------------

inline float round_union(float a, float b, float r) {            // a weld: a fillet where the two meet
    const float x = std::max(r - a, 0.f), y = std::max(r - b, 0.f);
    return std::max(r, std::min(a, b)) - length(x, y);
}
inline float round_inter(float a, float b, float r) {            // what is in both: a rounded outside edge
    const float x = std::max(r + a, 0.f), y = std::max(r + b, 0.f);
    return std::min(-r, std::max(a, b)) + length(x, y);
}
inline float round_sub(float a, float b, float r) { return round_inter(a, -b, r); }      // a with b cut out of it

inline float smin(float a, float b, float k) {                   // a blend, soft like flesh
    const float h = std::max(k - std::fabs(a - b), 0.f) / k;
    return std::min(a, b) - h * h * h * k * (1.f / 6.f);
}

// Cylinders, along y and along z: radius, half length, edge radius
inline float cylinder_y(V3 p, float R, float h, float r = 0.02f) { return round_inter(length(p.x, p.z) - R, std::fabs(p.y) - h, r); }
inline float cylinder_z(V3 p, float R, float h, float r = 0.02f) { return round_inter(length(p.x, p.y) - R, std::fabs(p.z) - h, r); }

// ---- working a face ---------------------------------------------------------------------------------------------------
// d: the solid.  z: the height above the face.  e: a distance drawn in the face, under 0 where the cut goes.

// Sinks the shape e into the face, h deep. lip and foot: the rounding of its upper edge and of its floor
inline float sink(float d, float z, float e, float h, float lip, float foot) {
    const float floor_ = std::max(std::max(z + h, e), d);
    return round_union(round_inter(d, -e, lip), floor_, std::min(foot, h));
}
// A shut line along e = 0, w to each side and h deep: where two panels meet
inline float line(float d, float z, float e, float w, float h, float lip) { return sink(d, z, std::fabs(e) - w, h, lip, w * 0.6f); }

// ---- repeating --------------------------------------------------------------------------------------------------------
// The nearest of n places round a circle of radius R. x points outwards, y along the circle, i says which of them it is.
struct Around { float x, y; int i; };
inline Around around(float x, float y, float R, int n, float start = 0) {
    const float step = kTau / n; float a = std::atan2(y, x) - start;
    const int i = int(std::round(a / step)); a -= step * i;
    const float l = length(x, y);
    return {l * std::cos(a) - R, l * std::sin(a), ((i % n) + n) % n};
}

// ---- a softer kind of box: between an ellipsoid (m = 0) and a box with round corners (m = 1). A bound, not exact ------
inline float pebble(V3 p, V3 size, float m) {
    const V3 u = p / size, w = u * u;
    const float a = length(u) + 1e-5f, b = std::sqrt(std::sqrt(dot(w, w))) + 1e-5f;
    const V3 g = (u / a * (1 - m) + u * w / (b * b * b) * m) / size;
    return (mix(a, b, m) - 1) / std::max(length(g), 1e-3f);
}
}  // namespace kit
