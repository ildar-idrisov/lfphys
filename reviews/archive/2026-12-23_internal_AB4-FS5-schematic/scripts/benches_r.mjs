// SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
// SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
// R-FS5 review benches (not for the repository): cases the author's benches did not draw.
const coilV = { id: "L", kind: "coil", from: "t1", to: "t2", at: "c", axis: 90, length_m: 0.07, bore_m: 0.04582, outer_m: 0.09, sense: 1, label: "L", value: "562 15" };
const dyn = { kind: "dynamometer", range_N: 4, division_N: 0.1, length_m: 0.16, width_m: 0.025, scale_m: 0.1, rod_m: 0.03 };
export const BENCHES = {
  // A: the magnet dropped from 20 cm above the centre of a vertical coil (z at the start of the drop): N down, falling
  dropA: { layout: { points: { c: [0, 0], t1: [-2, 1.2], t2: [2, 1.2], q: [2, 2.5], r: [-2, 2.5] },
                     parts: [coilV, { id: "M", kind: "magnet", in: "L", length_m: 0.03, diameter_m: 0.015, north: -1, label: "M" },
                             { id: "A", kind: "ammeter", from: "t2", to: "q", label: "87V" }],
                     wires: [{ path: ["q", "r", "t1"] }], scale: { I: 0.1, m: 20 } },
           net: { L: ["a", "b"], A: ["b", "a"] }, state: { i: { L: -0.02, A: -0.02 }, bodies: { M: { z: 0.2, v: -0.4 } } } },
  // B: a hanging dynamometer held by its handle, a 500 g load on its hook: over its range (hook pulled out to the stop)
  hangB: { layout: { points: { h: [0, 0] },
                     parts: [{ id: "D", ...dyn, handle: "h", axis: 90, label: "F" },
                             { id: "W", kind: "masses", hang: { part: "D", anchor: "hook" }, n: 5, mass_g: 100, hanger_g: 0, disc_d_m: 0.03, disc_t_m: 0.008, rod_m: 0.06 }],
                     scale: { m: 20 } },
           state: { bodies: { D: { F: 4.905 } } } },
  // C: a 2 + 2 block and tackle (engine order m1 f1 m2 f2), the free end on a dynamometer
  tackleC: { layout: { points: { ceil: [-1.5, -3], top: [0, -3], f1: [-0.5, -2], f2: [0.5, -2], m1: [-0.5, 1], m2: [0.5, 1], hand: [1.5, 3] },
                       parts: [{ id: "F1", kind: "pulley", at: "f1", radius_m: 0.02, mount: "top" }, { id: "F2", kind: "pulley", at: "f2", radius_m: 0.02, mount: "top" },
                               { id: "M1", kind: "pulley", at: "m1", radius_m: 0.02 }, { id: "M2", kind: "pulley", at: "m2", radius_m: 0.02 },
                               { id: "W", kind: "masses", hang: { part: "M1", anchor: "hook" }, n: 4, mass_g: 50, hanger_g: 10, disc_d_m: 0.03, disc_t_m: 0.008, rod_m: 0.06 },
                               { id: "D", ...dyn, handle: "hand", axis: -90, label: "F" },
                               { id: "R", kind: "rope", path: ["ceil", { pulley: "M1", turn: "ccw" }, { pulley: "F1", turn: "cw" }, { pulley: "M2", turn: "ccw" }, { pulley: "F2", turn: "cw" }, { part: "D", anchor: "hook" }] }],
                       scale: { m: 20 } },
             state: { bodies: { D: { F: 0.6 } } } },
  // D: a lever tilted 0.3 rad, a dynamometer at 30° from the vertical on a hole, the centre of mass off the pivot
  leverD: { layout: { points: { o: [0, 0], s0: [0, 2.5] },
                      parts: [{ id: "Lv", kind: "lever", at: "o", stand: "s0", length_m: 0.4, height_m: 0.015, pivot_m: 0.05, pin_r_m: 0.002, hole_d_m: 0.005,
                                holes_m: [-0.15, -0.1, -0.05, 0, 0.05, 0.1, 0.15], com: true, label: "Lv" },
                              { id: "W", kind: "masses", hang: { part: "Lv", anchor: "h0" }, n: 4, mass_g: 50, hanger_g: 10, disc_d_m: 0.025, disc_t_m: 0.006, rod_m: 0.05, line_m: 0.02 },
                              { id: "D", ...dyn, hook: { part: "Lv", anchor: "h6" }, axis: 60, label: "F" }],
                      scale: { m: 12 } },
            state: { bodies: { Lv: { theta: 0.3 }, D: { F: 1.53 } } } },
  // F: Lenz's rings with the magnet inside ring 0 (z 0), its name and the arrows on the other side
  ringsF: { layout: { points: { o: [0, 0], r0: [3, -0.0] },
                      parts: [{ id: "Rb", kind: "ring_bar", at: "o", arm_m: 0.15, bar_w_m: 0.01, ring_d_m: 0.06, band_m: 0.015, wall_m: 0.002, side: -1,
                                rings: [{ cut: false }, { cut: true, gap_m: 0.004 }], label: "Lenz" },
                              { id: "M", kind: "magnet", at: "r0", axis: 90, length_m: 0.03, diameter_m: 0.015, north: 1, label: "M" }],
                      scale: { m: 20 } },
            state: { bodies: { Rb: { theta: 0.0, i: [-0.9, 0] }, M: { z: 0.0, v: 0.5 } } } },
  // I: shallow incline 5°, a block at its top end, the dynamometer pulling 20° above the plane
  inclI: { layout: { points: { o: [0, 0] },
                     parts: [{ id: "I", kind: "incline", at: "o", angle_deg: 5, length_m: 0.8, thick_m: 0.02, label: "board" },
                             { id: "B", kind: "block", on: "I", length_m: 0.1, height_m: 0.05, label: "block" },
                             { id: "D", ...dyn, hook: { part: "B", anchor: "front" }, axis: 25, label: "F" }],
                     scale: { m: 10 } },
           state: { bodies: { B: { s: 0.65, v: 0.0 }, D: { F: 0.8 } } } },
  // P: the slow fall's two tubes at a phone's width, copper 15 × 1 and aluminium, Ø12 × 12 magnets
  pipesP: { layout: { points: { a: [0, 0], b: [2, 0] },
                      parts: [{ id: "Tc", kind: "tube", at: "a", length_m: 1, bore_m: 0.013, wall_m: 0.001, material: "copper", label: "Cu" },
                              { id: "Ta", kind: "tube", at: "b", length_m: 1, bore_m: 0.013, wall_m: 0.001, material: "aluminium", label: "Al" },
                              { id: "M1", kind: "magnet", in: "Tc", length_m: 0.012, diameter_m: 0.012, north: 1, label: "M1" },
                              { id: "M2", kind: "magnet", in: "Ta", length_m: 0.012, diameter_m: 0.012, north: 1, label: "M2" }],
                      scale: { m: 8 } },
            state: { bodies: { M1: { z: -0.3, v: 0.05 }, M2: { z: 0.1, v: 0.1 } } } },
};
