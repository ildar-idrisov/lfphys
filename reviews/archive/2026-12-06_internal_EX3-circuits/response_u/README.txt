The U part of the response to the internal review EX3-circuits (2026-12-06): checks and their outputs.
Every script runs in lfphys-viz through drun.sh (containers lf-ex3-pcu-<n>, --memory 8g --cpus 4, LFPHYS_NO_GPU=1);
the code is the working tree after 7eaa6d6 with this response's changes (the engine as the E/S processing left it on
that day: ENGINE_NOTES.md). No source document is kept here (copyright); each is named with its sha256.

U1, the clamp diodes and the secondary's ringing
  u1_baseline.py   -> u1_baseline_040.txt     the code under review (no clamps) at 40 %: SR drains 138.3/140.1 V, the
                                              turn-off currents A +1.477, B -1.221, D +2.122, C -0.868 A (the review's)
                      u1_clamped_040.txt      the same script with the clamps: SR drains 69.9/65.8 V; A +0.912, B -0.767, D +0.926, C -2.144 A
                                              (10 ns samples, the second period after Broyden's step)
  u1_decay.py      -> u1_decay_040_rt1e-3.txt, _rt1e-4.txt, _rt1e-5.txt
                                              periods run on from the steady state at three tolerances: the leading
                                              leg's turn-off 0.78-0.83 A in every period and tolerance (0.77-0.91 A
                                              over every run here); the lagging
                                              leg's D 1.38-2.21 A, C -1.65 to -2.15 A (the ringing's phase)
  u1_ss.py         -> u1_ss_040_rt1e-3.txt, u1_ss_040_h5e-10.txt
                                              the new steady state (every state's periodicity) at 40 %, and with every
                                              step at most 0.5 ns: A +0.808 B -0.783 D +1.691 C -2.142 A, SR 64-67 V
  stth3r06_fit.py  -> stth3r06_fit.txt        the clamp diode's SPICE fit to ST DS3697 Rev 4 (sha256 4d96e1479e266342...)
  u1_schematic_check.mjs -> u1_schematic_check.txt (u1_netlists.json)
                                              the converter's drawing against the computed netlist, every bridge
                                              (run in mcr.microsoft.com/playwright:v1.58.2-jammy)
U2, the ZVS criterion, and the soft-switching points
  u2_point.py      -> soft_<bridge>/p<load>.txt, .json   one «Soft switching» point through the world (headless),
                                              every point of the three bridges on the final code (soft_cfd7_lr,
                                              soft_p7_lr, soft_cfd7_none); soft_cfd7_lr_3legs_2ns: five points of an
                                              earlier state (three transitions, 2 ns samples), superseded
  u2_table.py      -> u2_table.txt             the thresholds by criterion (V_DS at V_GS(th) <= 0, 4, 10, 40 V; the
                                              old V_DS <= 4 V at the gate's command; the valley)
U4  u4_commutation.py -> u4_commutation.txt    the device-level commutation the world now runs
                      u4_commutation_signs.txt both signs of the load's current: Tellegen's excess <= 1.5e-5
U5  u5_choke.txt                               Fig. 22 and the Magnetics sheets read (2014 and 2022 revisions)
U6  u6_window.py   -> u6_window_100_sub1.txt, _sub8.txt   the switching MOSFET's ledger on 2 ns and on 0.25 ns samples
i18n_missing.py                                the u45/u46 msgids without a Russian translation and unused entries
tests_u45.txt, tests_u45_slow.txt, tests_u46.txt, tests_i18n.txt, tests_i18n_static_final.txt,
tests_i18n_timeout_full.txt                    the worlds' tests and tests/test_i18n.py on this code
