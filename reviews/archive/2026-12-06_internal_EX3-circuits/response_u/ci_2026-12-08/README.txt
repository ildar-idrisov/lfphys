u45 «steady» check made machine-independent (2026-12-08). CI's record of 4f0a988 failed «steady» on point p1 (P7, 10 %):
the old rule took the last period's slow-state flag, which a 1e-12 perturbation flips. old_*.txt: the old rule;
new_*.txt: the new rule (the period at which the slow states held best), three variants per set-up (threads 1/4, start
state perturbed by 1e-12, seeds 1/2); atlas_10_*.txt: the three 10 % points through site/atlas.py's run_point.
Scripts ss_probe.py, atlas_point.py, ratios.py; they ran in the lfphys-viz image with the repository at /lf.
STATUS.md V55 (y).

patience_run_point.txt: FAST_PATIENCE = 10 (CI run of 1b8083c timed out on u45 «Soft switching» on a slow runner): the three 10 % points and P7 at 100 % through run_point, every check ✓ (steady margins 0.36–0.71), 2026-12-08.
