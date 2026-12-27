# lfphys

**English** | [Русский](README.ru.md)

[![Demo: ildar-idrisov.github.io/lfphys](https://img.shields.io/badge/demo-ildar--idrisov.github.io%2Flfphys-success)](https://ildar-idrisov.github.io/lfphys/)
[![Licence: lfphys Research Licence 1.0, noncommercial](https://img.shields.io/badge/licence-lfphys%20Research%201.0%20%C2%B7%20noncommercial-informational)](#licence-and-citation)

**Physics you can watch being computed.** lfphys is a physics engine with interactive visualizations built on it.
Nothing you see is an animation: a double-slit pattern builds up particle by particle, an orbit precesses, a rainbow
forms, because the engine solved the equations of that very run. Next to every result the run shows its own checks
against independent references: exact solutions, published tables, a second numerical method. You see how far each
number can be trusted.

**[▶ Open the demos](https://ildar-idrisov.github.io/lfphys/)**: recordings of real runs in the browser, in English
and Russian, nothing to install. To compute live and change everything, run lfphys on your own computer
([quick start](#quick-start)).

**Why you can teach and do research with it**
* **Established physics in the core.** Every function of the engine's core is tested against an exact solution or an
  independent second method; more than 3,000 automated tests run on every change.
* **Nothing hidden.** Approximations and "what if" worlds with a changed law are always marked as such, in the
  interface and in the documentation.
* **Every run checks itself.** Computed value ↔ reference, with the tolerance, on the screen.
* **Reproducible.** Every run and every recording names its version and code identifier, so a result can be cited and
  repeated.
* **For every level.** Material for school students along the curriculum (the first demonstration is ready, the
  rest in preparation), demonstrations from university courses, research set-ups not studied before, and free
  laboratories where you build the experiment.

The engine, a Python package, keeps three kinds of physics apart: a **core** of established physics, where every
function is tested against a closed form or an independent second method; the **approximations, interpretations and
phenomenological models** that physicists use widely, each stating where it departs from the core; and **declared
alternatives** for "what if" worlds. The visualizations run in a browser. There are 18 prepared **demonstrations**, from
a thrown ball, Young's experiment and the rainbow to the shadow of a spinning black hole, and 4 **laboratories**, where
you build a scene by hand and the world computes it live. School and university demonstrations now get three screens:
**Watch** (a recording with captions on what to look at), **Explore** (sliders over points the engine computed in
advance, so it works on the public site) and **Lab work** (measure with instruments, fill a table, fit a line and check
it against the law, with a printable worksheet). The first are the school's projectile motion (s03, all three) and
the double slit (u32, Watch and Explore).

> The player speaks English (the default) and Russian: the switch **EN | RU** in the top bar of every page changes the
> language of the interface, its help, the preset names and every message of the run. Each visualization's README
> (linked in the tables below) and the guide to the server and the player
> ([`visualizations/README.md`](visualizations/README.md)) exist in both languages.

<a href="docs/images/u42-m87.jpg"><img src="docs/images/u42-m87.jpg" width="49%" alt="u42: the shadow of a Kerr black hole computed ray by ray"></a>
<a href="docs/images/u44-rainbow.jpg"><img src="docs/images/u44-rainbow.jpg" width="49%" alt="u44: the rainbow and Alexander's band from the exact Mie series"></a>

## Contents

* [Quick start](#quick-start)
* [Demonstrations by audience](#demonstrations-by-audience): [School](#school) · [University](#university) · [Research](#research) · [Laboratories](#laboratories)
* [What is computed and how it is checked](#what-is-computed-and-how-it-is-checked)
* [Coverage and roadmap](#coverage-and-roadmap)
* [Documentation](#documentation)
* [Licence and citation](#licence-and-citation)

## Quick start

```bash
git clone https://github.com/ildar-idrisov/lfphys.git
cd lfphys

# with an NVIDIA GPU and the NVIDIA Container Toolkit
docker compose -f visualizations/docker/docker-compose.yml up -d --build viz

# without a GPU
docker compose -f visualizations/docker/docker-compose.yml --profile cpu up -d --build viz-cpu
```

Open <http://localhost:8479>. The start page offers four audiences: **School**, **University**, **Research** and
**Laboratories**. Open one, choose a scenario on a demonstration's card and press **▶ Compute live**: the player opens
and computes the world as you watch; **⏺** computes it further, and the slider goes back through the history. Where a
scenario has a saved recording, **▷ Recording** plays it at once, with nothing computed. A laboratory starts with
**▶ Begin**. Your runs are listed on the page **My runs** in the top bar.

| requirement | |
|---|---|
| Docker | Docker Engine with the Compose plugin v2 (`docker compose`) |
| disk | about 3.3 GB for the image; most of it is NVIDIA's CUDA libraries from PyPI, which only the GPU path uses. Run records go to `visualizations/runs/`, up to a quota of 5 GB; a run nobody opened for 3 days is removed unless marked ☆ (the period is set on the page **My runs**) |
| memory | the server's container is limited to 6 GB; each running world gets at most 60 % of it. A machine with 8 GB of RAM or more is advisable |
| CPU | each run computes in its own process with 2 threads; at most 3 runs compute at once |
| GPU (optional) | an NVIDIA GPU with a driver for CUDA 12 (version 525 or newer) and the [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html); the server uses one GPU, device 0 |

**With or without a GPU.** The same code runs in both cases and gives the same checks; only the speed differs. With a
GPU, the heavy kernels move to it where measurement shows a gain: wave propagation by the angular spectrum, the ray
tracers of u39 and u42, the 2-D/3-D Schrödinger solver, lattice Boltzmann flow, molecular-dynamics pair forces and the
FDTD solver (measured, for example, ×26–29 for the Schrödinger solver on 1024²–2048² grids and ×8–155 for lattice
Boltzmann flow: `lfphys/README.md`, "CPU and GPU"). Checks are always computed in double precision. Without a GPU most
worlds still run at their default speed. The clearest exception is the flow of p04: in the Kármán-street scenario a
step took 13 ms on an 8-core desktop CPU and 0.19 ms on an RTX 2080 Ti, so without a GPU the street forms about 30 times
slower than the default speed. The exact two-slit world r12 computes slower than its default speed on either device,
and its pattern takes several minutes to form. The page **⚙ Devices** (`/settings`) shows what runs where and lets
you choose the device and the precision per kernel.

**Settings.** Optional; a fresh clone works without them. Copy the template and edit it:

```bash
cp visualizations/docker/.env.example visualizations/docker/.env
```

* `UID`, `GID`: the owner of the clone (`id -u`, `id -g`) when it is not 1000:1000. The server writes the run
  records into `visualizations/runs/` as this user.
* `VIZ_PORT`: another port (8479 by default). `VIZ_PORT=127.0.0.1:8479` keeps the server reachable from this machine
  only.
* `VIZ_CPUS`: a CPU limit for the container (0, the default, means none).
* `LFPHYS_GPU_PCI`: on a host with several GPUs, paste GPU 0's bus id from
  `nvidia-smi --query-gpu=pci.bus_id --format=csv`; the engine then refuses any other device.

The server listens on all of the machine's addresses, so other computers on the local network can open
`http://<this machine's address>:8479`. It has no login: anyone who can reach the port can start runs. Keep it on a
trusted network, or bind it to `127.0.0.1` as above.

**Stop and start again.**

```bash
docker compose -f visualizations/docker/docker-compose.yml stop viz         # or: stop viz-cpu
docker compose -f visualizations/docker/docker-compose.yml start viz        # or: start viz-cpu
docker compose -f visualizations/docker/docker-compose.yml --profile cpu down   # remove the container
```

On stop the server suspends its runs and each world saves its state; a suspended run continues from it when you open
it and press ⏺. The records stay in `visualizations/runs/` after `down`. The server restarts with Docker unless you
stopped it.

**Tests and the engine as a library.**

```bash
docker compose -f visualizations/docker/docker-compose.yml run --rm viz-test   # visualizations and server
docker run --rm --user "$(id -u):$(id -g)" -v "$PWD":/lf -w /lf/lfphys lfphys-viz \
    python3 -m pytest -q -p no:cacheprovider                                  # the engine
docker run --rm --user "$(id -u):$(id -g)" -v "$PWD":/lf -e PYTHONPATH=/lf/lfphys lfphys-viz \
    python3 -c "from lfphys import registry; print(len(registry.catalogue()), 'modules')"
```

A research project uses the engine as an external library: `import lfphys` with `lfphys/` of this repository on
`PYTHONPATH`.

**Recordings and the public site.** A recording is a run of a demonstration's scenario saved once, so that it plays
back and forth without computing. To make them on your machine (on the CPU; most worlds take seconds to two minutes,
the exact two-slit world r12 about 20 minutes):

```bash
docker run --rm --memory=12g -e LFPHYS_NO_GPU=1 --user "$(id -u):$(id -g)" -v "$PWD":/lf -w /lf/visualizations \
    lfphys-viz python3 site/record.py --stale
```

The server serves `visualizations/recordings/` (not in git): a card then offers **▷ Recording**, and
`http://localhost:8479/run?rec=<world>/<recording>` opens one directly. `--stale` records only what is missing or was
made by other code. Once the public site is published, the server plays its recording when there is no local copy, but
only one made from the same version of the world. The public site (GitHub Pages, `https://ildar-idrisov.github.io/lfphys/`)
is the same player with these recordings and nothing computed: it is built by `visualizations/site/build.py` and goes
online only when the author publishes it. Until then the catalogue below names each world's recordings without links,
and they play on a local server; publishing switches `visualizations/site/site.json` to `"published": true` and
`site/readme.py` adds the links "Watch on the site". The same command also builds the **atlases** of the screens
Explore and Lab work (the precomputed points; s03 and u32 take about a minute each). Details:
[`visualizations/site/README.md`](visualizations/site/README.md).

## Demonstrations by audience

Each world belongs to exactly one audience (`AGENTS.md` §3 rule 14). Each card gives a picture of a recorded run, the
visualization's name (linked to its README with the model, the checks and the approximations), what you will see, its
anchors (the university courses; for research, the question it studies, marked as a hypothesis until it is reproduced,
and the prior art), its recordings and its screens Watch, Explore and Lab work (with links to the public site once it is
published), the number of its scenarios and the same topic at other levels. Each audience also lists what is planned for it: the school course by section, the university and research
items folded under their worlds. A local server computes every scenario live. A recording marked *(modified physics)*
shows a world with a deliberately changed law; the player's top bar flags such a world with the badge **MODIFIED
PHYSICS: …**. The section below is generated from the registry by `visualizations/site/readme.py`; edit the worlds'
`VIZ`, not this text.

<!-- BEGIN generated: catalogue (visualizations/site/readme.py); do not edit -->

### School

Grades 7–11: the ordinary lab experiment, computed and guided step by step.

**Ready: 19 of 46**

**Mechanics** · 5

| | |
|---|---|
| <a href="docs/images/s03_projectile.jpg"><img src="docs/images/s03_projectile.jpg" width="300" alt="s03: Projectile motion: thrown horizontally and at an angle"></a> | **[s03 · Projectile motion: thrown horizontally and at an angle](visualizations/s03_projectile/README.md)**<br>A dropped ball and a ball thrown sideways land at the same moment.<br>▷ Watch on the site: [Two balls at the same moment: one dropped, one thrown sideways](https://ildar-idrisov.github.io/lfphys/run.html?rec=s03_projectile/independence) · [A light ball at 20 m/s in air, and the same throw in vacuum](https://ildar-idrisov.github.io/lfphys/run.html?rec=s03_projectile/air)<br>◎ On the site: [Watch](https://ildar-idrisov.github.io/lfphys/run.html?demo=s03_projectile&screen=watch) · [Explore](https://ildar-idrisov.github.io/lfphys/run.html?demo=s03_projectile&screen=explore) · [Lab work](https://ildar-idrisov.github.io/lfphys/run.html?demo=s03_projectile&screen=lab)<br>Scenarios in the player: 5 |
| <a href="docs/images/s04_circular_motion.jpg"><img src="docs/images/s04_circular_motion.jpg" width="300" alt="s04: Motion in a circle: the conical pendulum"></a> | **[s04 · Motion in a circle: the conical pendulum](visualizations/s04_circular_motion/README.md)**<br>Cut the thread and the ball flies off along the tangent, not outwards.<br>▷ Watch on the site: [Twenty turns of the steel ball at r = 0.20 m](https://ildar-idrisov.github.io/lfphys/run.html?rec=s04_circular_motion/turns) · [Twenty turns of the wooden ball at r = 0.20 m](https://ildar-idrisov.github.io/lfphys/run.html?rec=s04_circular_motion/wood) · [The thread is cut at the 90° mark](https://ildar-idrisov.github.io/lfphys/run.html?rec=s04_circular_motion/cut)<br>◎ On the site: [Watch](https://ildar-idrisov.github.io/lfphys/run.html?demo=s04_circular_motion&screen=watch) · [Conical pendulum](https://ildar-idrisov.github.io/lfphys/run.html?demo=s04_circular_motion&screen=cone) · [Cut the thread](https://ildar-idrisov.github.io/lfphys/run.html?demo=s04_circular_motion&screen=cut) · [Lab work](https://ildar-idrisov.github.io/lfphys/run.html?demo=s04_circular_motion&screen=lab)<br>Scenarios in the player: 5<br>Same topic at other levels: [s12 · The pendulum and the spring: damping, forced oscillations, resonance](visualizations/s12_oscillations/README.md) (School); [s30 · The Ampère force, the electric motor, the Lorentz force](visualizations/s30_ampere_force/README.md) (School) |
| <a href="docs/images/s08_simple_machines.jpg"><img src="docs/images/s08_simple_machines.jpg" width="300" alt="s08: Simple machines: the lever, pulleys and the inclined plane"></a> | **[s08 · Simple machines: the lever, pulleys and the inclined plane](visualizations/s08_simple_machines/README.md)**<br>The dynamometer jerks up as the block starts, then wavers as it sticks and slips.<br>▷ Watch on the site: [Pulled up the incline: wood on wood](https://ildar-idrisov.github.io/lfphys/run.html?rec=s08_simple_machines/pulled) · [Pulled up the incline: wood on felt](https://ildar-idrisov.github.io/lfphys/run.html?rec=s08_simple_machines/pulled_felt)<br>◎ On the site: [Watch](https://ildar-idrisov.github.io/lfphys/run.html?demo=s08_simple_machines&screen=watch) · [Lever](https://ildar-idrisov.github.io/lfphys/run.html?demo=s08_simple_machines&screen=lever) · [Pulleys](https://ildar-idrisov.github.io/lfphys/run.html?demo=s08_simple_machines&screen=pulleys) · [Incline](https://ildar-idrisov.github.io/lfphys/run.html?demo=s08_simple_machines&screen=incline) · [Lab work](https://ildar-idrisov.github.io/lfphys/run.html?demo=s08_simple_machines&screen=lab)<br>Scenarios in the player: 8 |
| <a href="docs/images/s11_satellites.jpg"><img src="docs/images/s11_satellites.jpg" width="300" alt="s11: Gravitation and satellites: Newton's cannon and the first cosmic velocity"></a> | **[s11 · Gravitation and satellites: Newton's cannon and the first cosmic velocity](visualizations/s11_satellites/README.md)**<br>From a mountain at the North Pole, a ball fired at 7.9 km/s falls round the Earth and never lands.<br>▷ Watch on the site: [Newton's cannon at the North Pole: 4 km/s](https://ildar-idrisov.github.io/lfphys/run.html?rec=s11_satellites/cannon) · [The cannon at the equator, fired east at 7.6 km/s](https://ildar-idrisov.github.io/lfphys/run.html?rec=s11_satellites/equator)<br>◎ On the site: [Watch](https://ildar-idrisov.github.io/lfphys/run.html?demo=s11_satellites&screen=watch) · [Explore](https://ildar-idrisov.github.io/lfphys/run.html?demo=s11_satellites&screen=explore) · [Lab work](https://ildar-idrisov.github.io/lfphys/run.html?demo=s11_satellites&screen=lab)<br>Scenarios in the player: 13<br>Same topic at other levels: [u34 · Orbits and clocks: general relativity and Newton](visualizations/u34_orbits/README.md) (University); [p01 · Space and gravity](visualizations/p01_gravity/README.md) (Laboratories) |
| <a href="docs/images/s12_oscillations.jpg"><img src="docs/images/s12_oscillations.jpg" width="300" alt="s12: The pendulum and the spring: damping, forced oscillations, resonance"></a> | **[s12 · The pendulum and the spring: damping, forced oscillations, resonance](visualizations/s12_oscillations/README.md)**<br>Two bobs swing side by side, and the lighter one dies down first.<br>▷ Watch on the site: [A steel and a wooden bob released from 30° side by side](https://ildar-idrisov.github.io/lfphys/run.html?rec=s12_oscillations/decay) · [The same bob released from 5°, 45° and 90° side by side](https://ildar-idrisov.github.io/lfphys/run.html?rec=s12_oscillations/amplitudes) · [Forced oscillations in time](https://ildar-idrisov.github.io/lfphys/run.html?rec=s12_oscillations/resonance)<br>◎ On the site: [Watch](https://ildar-idrisov.github.io/lfphys/run.html?demo=s12_oscillations&screen=watch) · [Pendulum](https://ildar-idrisov.github.io/lfphys/run.html?demo=s12_oscillations&screen=pendulum) · [Spring](https://ildar-idrisov.github.io/lfphys/run.html?demo=s12_oscillations&screen=spring) · [Resonance](https://ildar-idrisov.github.io/lfphys/run.html?demo=s12_oscillations&screen=resonance) · [Lab work](https://ildar-idrisov.github.io/lfphys/run.html?demo=s12_oscillations&screen=lab)<br>Scenarios in the player: 9<br>Same topic at other levels: [s04 · Motion in a circle: the conical pendulum](visualizations/s04_circular_motion/README.md) (School); [s31 · Electromagnetic induction: Faraday's experiments, Lenz's rule, the generator](visualizations/s31_induction/README.md) (School) |

**Electricity and magnetism** · 9

| | |
|---|---|
| <a href="docs/images/s24_ohms_law.jpg"><img src="docs/images/s24_ohms_law.jpg" width="300" alt="s24: Ohm's law and the resistance of a wire"></a> | **[s24 · Ohm's law and the resistance of a wire](visualizations/s24_ohms_law/README.md)**<br>Twice the voltage, twice the current — until the wire warms.<br>▷ Watch on the site: [A constantan wire at four voltages](https://ildar-idrisov.github.io/lfphys/run.html?rec=s24_ohms_law/ohm) · [The brass wire warms](https://ildar-idrisov.github.io/lfphys/run.html?rec=s24_ohms_law/warm) · [One 0.7 mm wire, two in series, two in parallel](https://ildar-idrisov.github.io/lfphys/run.html?rec=s24_ohms_law/pair)<br>◎ On the site: [Watch](https://ildar-idrisov.github.io/lfphys/run.html?demo=s24_ohms_law&screen=watch) · [Current and voltage](https://ildar-idrisov.github.io/lfphys/run.html?demo=s24_ohms_law&screen=explore) · [Lab work](https://ildar-idrisov.github.io/lfphys/run.html?demo=s24_ohms_law&screen=lab)<br>Scenarios in the player: 8<br>Same topic at other levels: [s25 · Series, parallel and mixed connections](visualizations/s25_connections/README.md) (School); [s27 · EMF and internal resistance of a cell](visualizations/s27_emf_internal_resistance/README.md) (School); [s46 · The oscillating circuit, resonance and the transformer](visualizations/s46_oscillating_circuit/README.md) (School); [s26 · A lamp in a circuit](visualizations/s26_lamp_circuit/README.md) (School); [u46 · Electrons in a wire: I = nqvA](visualizations/u46_electrons_in_wire/README.md) (University); [r14 · The light-second circuit: where the lamp's energy comes from](visualizations/r14_long_circuit/README.md) (Research) |
| <a href="docs/images/s25_connections.jpg"><img src="docs/images/s25_connections.jpg" width="300" alt="s25: Series, parallel and mixed connections"></a> | **[s25 · Series, parallel and mixed connections](visualizations/s25_connections/README.md)**<br>Two 1 MΩ resistors on 6 V: the voltmeter reads less than 3 V across each.<br>▷ Watch on the site: [Series, then parallel: the meters moved](https://ildar-idrisov.github.io/lfphys/run.html?rec=s25_connections/story)<br>◎ On the site: [Watch](https://ildar-idrisov.github.io/lfphys/run.html?demo=s25_connections&screen=watch) · [Connections](https://ildar-idrisov.github.io/lfphys/run.html?demo=s25_connections&screen=explore) · [Lab work](https://ildar-idrisov.github.io/lfphys/run.html?demo=s25_connections&screen=lab)<br>Scenarios in the player: 5<br>Same topic at other levels: [s24 · Ohm's law and the resistance of a wire](visualizations/s24_ohms_law/README.md) (School); [s27 · EMF and internal resistance of a cell](visualizations/s27_emf_internal_resistance/README.md) (School); [s46 · The oscillating circuit, resonance and the transformer](visualizations/s46_oscillating_circuit/README.md) (School); [s26 · A lamp in a circuit](visualizations/s26_lamp_circuit/README.md) (School); [u46 · Electrons in a wire: I = nqvA](visualizations/u46_electrons_in_wire/README.md) (University); [r14 · The light-second circuit: where the lamp's energy comes from](visualizations/r14_long_circuit/README.md) (Research) |
| <a href="docs/images/s26_lamp_circuit.jpg"><img src="docs/images/s26_lamp_circuit.jpg" width="300" alt="s26: A lamp in a circuit"></a> | **[s26 · A lamp in a circuit](visualizations/s26_lamp_circuit/README.md)**<br>A cold lamp takes fourteen times its current for the first milliseconds.<br>▷ Watch on the site: [The lamp switched on, with an ammeter and a voltmeter](https://ildar-idrisov.github.io/lfphys/run.html?rec=s26_lamp_circuit/warmup) · [One minute of the lamp lit: the electrons in the lead](https://ildar-idrisov.github.io/lfphys/run.html?rec=s26_lamp_circuit/drift)<br>◎ On the site: [Watch](https://ildar-idrisov.github.io/lfphys/run.html?demo=s26_lamp_circuit&screen=watch) · [The circuit](https://ildar-idrisov.github.io/lfphys/run.html?demo=s26_lamp_circuit&screen=explore) · [Lab work](https://ildar-idrisov.github.io/lfphys/run.html?demo=s26_lamp_circuit&screen=lab)<br>Scenarios in the player: 6<br>Same topic at other levels: [s24 · Ohm's law and the resistance of a wire](visualizations/s24_ohms_law/README.md) (School); [s25 · Series, parallel and mixed connections](visualizations/s25_connections/README.md) (School); [s27 · EMF and internal resistance of a cell](visualizations/s27_emf_internal_resistance/README.md) (School); S28 · Current in various media: metals, the semiconductor diode, an electrolyte (School, planned); [s46 · The oscillating circuit, resonance and the transformer](visualizations/s46_oscillating_circuit/README.md) (School); [s32 · Alternating current, a diode and a capacitor](visualizations/s32_ac_filter/README.md) (School); [u45 · Transformer, inverter and soft switching](visualizations/u45_power_electronics/README.md) (University); [u46 · Electrons in a wire: I = nqvA](visualizations/u46_electrons_in_wire/README.md) (University); [r14 · The light-second circuit: where the lamp's energy comes from](visualizations/r14_long_circuit/README.md) (Research) |
| <a href="docs/images/s27_emf_internal_resistance.jpg"><img src="docs/images/s27_emf_internal_resistance.jpg" width="300" alt="s27: EMF and internal resistance of a cell"></a> | **[s27 · EMF and internal resistance of a cell](visualizations/s27_emf_internal_resistance/README.md)**<br>A cell's voltage falls when it works: part at once, part over seconds.<br>▷ Watch on the site: [A fresh cell on 1 Ω, the switch opened after 20 s](https://ildar-idrisov.github.io/lfphys/run.html?rec=s27_emf_internal_resistance/story)<br>◎ On the site: [Watch](https://ildar-idrisov.github.io/lfphys/run.html?demo=s27_emf_internal_resistance&screen=watch) · [A complete circuit](https://ildar-idrisov.github.io/lfphys/run.html?demo=s27_emf_internal_resistance&screen=explore) · [Lab work](https://ildar-idrisov.github.io/lfphys/run.html?demo=s27_emf_internal_resistance&screen=lab)<br>Scenarios in the player: 6<br>Same topic at other levels: [s24 · Ohm's law and the resistance of a wire](visualizations/s24_ohms_law/README.md) (School); [s25 · Series, parallel and mixed connections](visualizations/s25_connections/README.md) (School); [s46 · The oscillating circuit, resonance and the transformer](visualizations/s46_oscillating_circuit/README.md) (School); [s26 · A lamp in a circuit](visualizations/s26_lamp_circuit/README.md) (School); [u46 · Electrons in a wire: I = nqvA](visualizations/u46_electrons_in_wire/README.md) (University); [r14 · The light-second circuit: where the lamp's energy comes from](visualizations/r14_long_circuit/README.md) (Research); [s30 · The Ampère force, the electric motor, the Lorentz force](visualizations/s30_ampere_force/README.md) (School) |
| <a href="docs/images/s29_magnetic_field.jpg"><img src="docs/images/s29_magnetic_field.jpg" width="300" alt="s29: The magnetic field of magnets and currents: Oersted's experiment, the electromagnet"></a> | **[s29 · The magnetic field of magnets and currents: Oersted's experiment, the electromagnet](visualizations/s29_magnetic_field/README.md)**<br>Switch on a wire over a compass and the needle swings aside. Then build the picture with filings, magnets and an electromagnet that does not let go.<br>▷ Watch on the site: [Oersted's needle](https://ildar-idrisov.github.io/lfphys/run.html?rec=s29_magnetic_field/oersted) · [The electromagnet lets go](https://ildar-idrisov.github.io/lfphys/run.html?rec=s29_magnetic_field/lets_go)<br>◎ On the site: [Watch](https://ildar-idrisov.github.io/lfphys/run.html?demo=s29_magnetic_field&screen=watch) · [Wire and needle](https://ildar-idrisov.github.io/lfphys/run.html?demo=s29_magnetic_field&screen=needle) · [Field pictures](https://ildar-idrisov.github.io/lfphys/run.html?demo=s29_magnetic_field&screen=card) · [Magnets](https://ildar-idrisov.github.io/lfphys/run.html?demo=s29_magnetic_field&screen=magnets) · [Coil](https://ildar-idrisov.github.io/lfphys/run.html?demo=s29_magnetic_field&screen=coil) · [Electromagnet](https://ildar-idrisov.github.io/lfphys/run.html?demo=s29_magnetic_field&screen=core) · [Lab work](https://ildar-idrisov.github.io/lfphys/run.html?demo=s29_magnetic_field&screen=lab)<br>Scenarios in the player: 11<br>Same topic at other levels: [s31 · Electromagnetic induction: Faraday's experiments, Lenz's rule, the generator](visualizations/s31_induction/README.md) (School); [s30 · The Ampère force, the electric motor, the Lorentz force](visualizations/s30_ampere_force/README.md) (School); [s46 · The oscillating circuit, resonance and the transformer](visualizations/s46_oscillating_circuit/README.md) (School) |
| <a href="docs/images/s30_ampere_force.jpg"><img src="docs/images/s30_ampere_force.jpg" width="300" alt="s30: The Ampère force, the electric motor, the Lorentz force"></a> | **[s30 · The Ampère force, the electric motor, the Lorentz force](visualizations/s30_ampere_force/README.md)**<br>Send a current through a wire between magnets: the wire is pushed up, and the balance shows the magnets pushed down. Then make a motor of it.<br>▷ Watch on the site: [The wire swings](https://ildar-idrisov.github.io/lfphys/run.html?rec=s30_ampere_force/swing) · [The model motor starts](https://ildar-idrisov.github.io/lfphys/run.html?rec=s30_ampere_force/start) · [The coil current is raised](https://ildar-idrisov.github.io/lfphys/run.html?rec=s30_ampere_force/sweep)<br>◎ On the site: [Watch](https://ildar-idrisov.github.io/lfphys/run.html?demo=s30_ampere_force&screen=watch) · [Force on a wire](https://ildar-idrisov.github.io/lfphys/run.html?demo=s30_ampere_force&screen=force) · [Coil between poles](https://ildar-idrisov.github.io/lfphys/run.html?demo=s30_ampere_force&screen=coil) · [Motor lifts a weight](https://ildar-idrisov.github.io/lfphys/run.html?demo=s30_ampere_force&screen=hoist) · [Electron beam](https://ildar-idrisov.github.io/lfphys/run.html?demo=s30_ampere_force&screen=beam) · [Two wires](https://ildar-idrisov.github.io/lfphys/run.html?demo=s30_ampere_force&screen=wires) · [Lab work](https://ildar-idrisov.github.io/lfphys/run.html?demo=s30_ampere_force&screen=lab)<br>Scenarios in the player: 13<br>Same topic at other levels: [s31 · Electromagnetic induction: Faraday's experiments, Lenz's rule, the generator](visualizations/s31_induction/README.md) (School); [s29 · The magnetic field of magnets and currents: Oersted's experiment, the electromagnet](visualizations/s29_magnetic_field/README.md) (School); [s27 · EMF and internal resistance of a cell](visualizations/s27_emf_internal_resistance/README.md) (School); [s04 · Motion in a circle: the conical pendulum](visualizations/s04_circular_motion/README.md) (School) |
| <a href="docs/images/s31_induction.jpg"><img src="docs/images/s31_induction.jpg" width="300" alt="s31: Electromagnetic induction: Faraday's experiments, Lenz's rule, the generator"></a> | **[s31 · Electromagnetic induction: Faraday's experiments, Lenz's rule, the generator](visualizations/s31_induction/README.md)**<br>A magnet takes nineteen seconds to fall through a metre of copper tube.<br>▷ Watch on the site: [The magnet pushed into LD 562 15 and pulled out, at 0.3 m/s](https://ildar-idrisov.github.io/lfphys/run.html?rec=s31_induction/faraday) · [The slow fall: copper and acrylic tubes side by side](https://ildar-idrisov.github.io/lfphys/run.html?rec=s31_induction/slow_fall)<br>◎ On the site: [Watch](https://ildar-idrisov.github.io/lfphys/run.html?demo=s31_induction&screen=watch) · [Magnet and coil](https://ildar-idrisov.github.io/lfphys/run.html?demo=s31_induction&screen=coil) · [Lenz's rings](https://ildar-idrisov.github.io/lfphys/run.html?demo=s31_induction&screen=rings) · [Pipe](https://ildar-idrisov.github.io/lfphys/run.html?demo=s31_induction&screen=pipe) · [Generator](https://ildar-idrisov.github.io/lfphys/run.html?demo=s31_induction&screen=generator) · [Lab work](https://ildar-idrisov.github.io/lfphys/run.html?demo=s31_induction&screen=lab)<br>Scenarios in the player: 9<br>Same topic at other levels: [s46 · The oscillating circuit, resonance and the transformer](visualizations/s46_oscillating_circuit/README.md) (School); [s12 · The pendulum and the spring: damping, forced oscillations, resonance](visualizations/s12_oscillations/README.md) (School); [s29 · The magnetic field of magnets and currents: Oersted's experiment, the electromagnet](visualizations/s29_magnetic_field/README.md) (School); [s30 · The Ampère force, the electric motor, the Lorentz force](visualizations/s30_ampere_force/README.md) (School) |
| <a href="docs/images/s32_ac_filter.jpg"><img src="docs/images/s32_ac_filter.jpg" width="300" alt="s32: Alternating current, a diode and a capacitor"></a> | **[s32 · Alternating current, a diode and a capacitor](visualizations/s32_ac_filter/README.md)**<br>A diode lets the current through one way; a capacitor fills the gaps.<br>▷ Watch on the site: [A lamp on the AC supply](https://ildar-idrisov.github.io/lfphys/run.html?rec=s32_ac_filter/lamp_ac) · [A lamp behind a diode](https://ildar-idrisov.github.io/lfphys/run.html?rec=s32_ac_filter/half_wave) · [A lamp behind a bridge and a capacitor](https://ildar-idrisov.github.io/lfphys/run.html?rec=s32_ac_filter/smoothed)<br>◎ On the site: [Watch](https://ildar-idrisov.github.io/lfphys/run.html?demo=s32_ac_filter&screen=watch) · [Filter](https://ildar-idrisov.github.io/lfphys/run.html?demo=s32_ac_filter&screen=explore) · [Lab work](https://ildar-idrisov.github.io/lfphys/run.html?demo=s32_ac_filter&screen=lab)<br>Scenarios in the player: 6<br>Same topic at other levels: S28 · Current in various media: metals, the semiconductor diode, an electrolyte (School, planned); [s46 · The oscillating circuit, resonance and the transformer](visualizations/s46_oscillating_circuit/README.md) (School); U12 · Circuits: RLC transients, phasor diagrams, resonance, filters, the transmission line (University, planned); [s26 · A lamp in a circuit](visualizations/s26_lamp_circuit/README.md) (School); [u45 · Transformer, inverter and soft switching](visualizations/u45_power_electronics/README.md) (University); [u46 · Electrons in a wire: I = nqvA](visualizations/u46_electrons_in_wire/README.md) (University) |
| <a href="docs/images/s46_oscillating_circuit.jpg"><img src="docs/images/s46_oscillating_circuit.jpg" width="300" alt="s46: The oscillating circuit, resonance and the transformer"></a> | **[s46 · The oscillating circuit, resonance and the transformer](visualizations/s46_oscillating_circuit/README.md)**<br>Energy swings between a capacitor and a coil; iron changes the swing.<br>▷ Watch on the site: [A capacitor discharges into the air coil](https://ildar-idrisov.github.io/lfphys/run.html?rec=s46_oscillating_circuit/free) · [The same coil on the closed U-core](https://ildar-idrisov.github.io/lfphys/run.html?rec=s46_oscillating_circuit/iron) · [A transformer, the secondary open](https://ildar-idrisov.github.io/lfphys/run.html?rec=s46_oscillating_circuit/transformer)<br>◎ On the site: [Watch](https://ildar-idrisov.github.io/lfphys/run.html?demo=s46_oscillating_circuit&screen=watch) · [Free oscillations](https://ildar-idrisov.github.io/lfphys/run.html?demo=s46_oscillating_circuit&screen=explore) · [Resonance](https://ildar-idrisov.github.io/lfphys/run.html?demo=s46_oscillating_circuit&screen=resonance) · [Transformer](https://ildar-idrisov.github.io/lfphys/run.html?demo=s46_oscillating_circuit&screen=transformer) · [Power line](https://ildar-idrisov.github.io/lfphys/run.html?demo=s46_oscillating_circuit&screen=line) · [Lab work](https://ildar-idrisov.github.io/lfphys/run.html?demo=s46_oscillating_circuit&screen=lab)<br>Scenarios in the player: 11<br>Same topic at other levels: [s24 · Ohm's law and the resistance of a wire](visualizations/s24_ohms_law/README.md) (School); [s25 · Series, parallel and mixed connections](visualizations/s25_connections/README.md) (School); [s27 · EMF and internal resistance of a cell](visualizations/s27_emf_internal_resistance/README.md) (School); [s32 · Alternating current, a diode and a capacitor](visualizations/s32_ac_filter/README.md) (School); [s26 · A lamp in a circuit](visualizations/s26_lamp_circuit/README.md) (School); [u45 · Transformer, inverter and soft switching](visualizations/u45_power_electronics/README.md) (University); [u46 · Electrons in a wire: I = nqvA](visualizations/u46_electrons_in_wire/README.md) (University); [s31 · Electromagnetic induction: Faraday's experiments, Lenz's rule, the generator](visualizations/s31_induction/README.md) (School); [s29 · The magnetic field of magnets and currents: Oersted's experiment, the electromagnet](visualizations/s29_magnetic_field/README.md) (School) |

**Optics** · 5

| | |
|---|---|
| <a href="docs/images/s34_mirrors.jpg"><img src="docs/images/s34_mirrors.jpg" width="300" alt="s34: Mirrors: the law of reflection, plane and curved mirrors"></a> | **[s34 · Mirrors: the law of reflection, plane and curved mirrors](visualizations/s34_mirrors/README.md)**<br>A ray on a mirror, a candle in a glass plate and a picture before a concave mirror: the reflected light computed, its angle, its brightness and its images.<br>▷ Watch on the site: [A flash on the back-silvered mirror](https://ildar-idrisov.github.io/lfphys/run.html?rec=s34_mirrors/flash)<br>◎ On the site: [Watch](https://ildar-idrisov.github.io/lfphys/run.html?demo=s34_mirrors&screen=watch) · [Law of reflection](https://ildar-idrisov.github.io/lfphys/run.html?demo=s34_mirrors&screen=disc) · [Plane mirror](https://ildar-idrisov.github.io/lfphys/run.html?demo=s34_mirrors&screen=plane) · [Concave and convex](https://ildar-idrisov.github.io/lfphys/run.html?demo=s34_mirrors&screen=curved) · [Lab work](https://ildar-idrisov.github.io/lfphys/run.html?demo=s34_mirrors&screen=lab)<br>Scenarios in the player: 6<br>Same topic at other levels: [s37 · Dispersion: the prism, the spectrum, colour and the rainbow](visualizations/s37_dispersion/README.md) (School); [s38 · Interference, diffraction and polarisation of light](visualizations/s38_wave_optics/README.md) (School); [s36 · Lenses: the image on a screen and in the eye](visualizations/s36_lenses/README.md) (School); [s35 · Refraction of light, total internal reflection, the light guide](visualizations/s35_refraction/README.md) (School) |
| <a href="docs/images/s35_refraction.jpg"><img src="docs/images/s35_refraction.jpg" width="300" alt="s35: Refraction of light, total internal reflection, the light guide"></a> | **[s35 · Refraction of light, total internal reflection, the light guide](visualizations/s35_refraction/README.md)**<br>Turn a block of glass in a light: the refracted ray bends, fades and vanishes at the critical angle. Then send light round the bends of a light guide.<br>▷ Watch on the site: [The disc turns](https://ildar-idrisov.github.io/lfphys/run.html?rec=s35_refraction/turning) · [A flash in the S-shaped bar](https://ildar-idrisov.github.io/lfphys/run.html?rec=s35_refraction/flash)<br>◎ On the site: [Watch](https://ildar-idrisov.github.io/lfphys/run.html?demo=s35_refraction&screen=watch) · [On the disc](https://ildar-idrisov.github.io/lfphys/run.html?demo=s35_refraction&screen=disc) · [Plate and prism](https://ildar-idrisov.github.io/lfphys/run.html?demo=s35_refraction&screen=faces) · [Into water and glass](https://ildar-idrisov.github.io/lfphys/run.html?demo=s35_refraction&screen=water) · [Light guide](https://ildar-idrisov.github.io/lfphys/run.html?demo=s35_refraction&screen=guide) · [Bent fibre](https://ildar-idrisov.github.io/lfphys/run.html?demo=s35_refraction&screen=bend) · [Lab work](https://ildar-idrisov.github.io/lfphys/run.html?demo=s35_refraction&screen=lab)<br>Scenarios in the player: 13<br>Same topic at other levels: [u35 · Optical bench: boundaries, coatings, polarisation](visualizations/u35_optics_bench/README.md) (University); [s34 · Mirrors: the law of reflection, plane and curved mirrors](visualizations/s34_mirrors/README.md) (School); [s37 · Dispersion: the prism, the spectrum, colour and the rainbow](visualizations/s37_dispersion/README.md) (School); [s36 · Lenses: the image on a screen and in the eye](visualizations/s36_lenses/README.md) (School); [u31 · Light over large distances](visualizations/u31_light_travel/README.md) (University) |
| <a href="docs/images/s36_lenses.jpg"><img src="docs/images/s36_lenses.jpg" width="300" alt="s36: Lenses: the image on a screen and in the eye"></a> | **[s36 · Lenses: the image on a screen and in the eye](visualizations/s36_lenses/README.md)**<br>A picture, a lens and a screen: slide the screen and watch the image form, turn over and blur.<br>▷ Watch on the site: [A flash through the lens](https://ildar-idrisov.github.io/lfphys/run.html?rec=s36_lenses/flash)<br>◎ On the site: [Watch](https://ildar-idrisov.github.io/lfphys/run.html?demo=s36_lenses&screen=watch) · [Lens and screen](https://ildar-idrisov.github.io/lfphys/run.html?demo=s36_lenses&screen=explore) · [The eye](https://ildar-idrisov.github.io/lfphys/run.html?demo=s36_lenses&screen=eye) · [Lab work](https://ildar-idrisov.github.io/lfphys/run.html?demo=s36_lenses&screen=lab)<br>Scenarios in the player: 5<br>Same topic at other levels: [u35 · Optical bench: boundaries, coatings, polarisation](visualizations/u35_optics_bench/README.md) (University); [s35 · Refraction of light, total internal reflection, the light guide](visualizations/s35_refraction/README.md) (School); [s37 · Dispersion: the prism, the spectrum, colour and the rainbow](visualizations/s37_dispersion/README.md) (School); [s34 · Mirrors: the law of reflection, plane and curved mirrors](visualizations/s34_mirrors/README.md) (School); p05 · Optics and waves (Laboratories, planned) |
| <a href="docs/images/s37_dispersion.jpg"><img src="docs/images/s37_dispersion.jpg" width="300" alt="s37: Dispersion: the prism, the spectrum, colour and the rainbow"></a> | **[s37 · Dispersion: the prism, the spectrum, colour and the rainbow](visualizations/s37_dispersion/README.md)**<br>White light through a prism: the colours on the screen, each turned by its own angle.<br>▷ Watch on the site: [Newton's experiment: a flash through a flint prism](https://ildar-idrisov.github.io/lfphys/run.html?rec=s37_dispersion/newton) · [Two prisms: the colours brought together again](https://ildar-idrisov.github.io/lfphys/run.html?rec=s37_dispersion/recombine)<br>◎ On the site: [Watch](https://ildar-idrisov.github.io/lfphys/run.html?demo=s37_dispersion&screen=watch) · [Prism](https://ildar-idrisov.github.io/lfphys/run.html?demo=s37_dispersion&screen=prism) · [Colours and filters](https://ildar-idrisov.github.io/lfphys/run.html?demo=s37_dispersion&screen=colours) · [Rainbow](https://ildar-idrisov.github.io/lfphys/run.html?demo=s37_dispersion&screen=rainbow) · [Lab work](https://ildar-idrisov.github.io/lfphys/run.html?demo=s37_dispersion&screen=lab)<br>Scenarios in the player: 6<br>Same topic at other levels: [s34 · Mirrors: the law of reflection, plane and curved mirrors](visualizations/s34_mirrors/README.md) (School); [s38 · Interference, diffraction and polarisation of light](visualizations/s38_wave_optics/README.md) (School); [s36 · Lenses: the image on a screen and in the eye](visualizations/s36_lenses/README.md) (School); [u44 · Mie scattering by a drop: the rainbow and the glory](visualizations/u44_mie_scattering/README.md) (University); [s35 · Refraction of light, total internal reflection, the light guide](visualizations/s35_refraction/README.md) (School) |
| <a href="docs/images/s38_wave_optics.jpg"><img src="docs/images/s38_wave_optics.jpg" width="300" alt="s38: Interference, diffraction and polarisation of light"></a> | **[s38 · Interference, diffraction and polarisation of light](visualizations/s38_wave_optics/README.md)**<br>Hardly any light passes two crossed polariser sheets; a third sheet between them brings the light back.<br>▷ Watch on the site: [The analyser turns behind a polariser; then a third sheet](https://ildar-idrisov.github.io/lfphys/run.html?rec=s38_wave_optics/turning)<br>◎ On the site: [Watch](https://ildar-idrisov.github.io/lfphys/run.html?demo=s38_wave_optics&screen=watch) · [Slits](https://ildar-idrisov.github.io/lfphys/run.html?demo=s38_wave_optics&screen=slits) · [Gratings](https://ildar-idrisov.github.io/lfphys/run.html?demo=s38_wave_optics&screen=gratings) · [Soap film](https://ildar-idrisov.github.io/lfphys/run.html?demo=s38_wave_optics&screen=film) · [Polarisers](https://ildar-idrisov.github.io/lfphys/run.html?demo=s38_wave_optics&screen=polar) · [Lab work](https://ildar-idrisov.github.io/lfphys/run.html?demo=s38_wave_optics&screen=lab)<br>Scenarios in the player: 7<br>Same topic at other levels: [s34 · Mirrors: the law of reflection, plane and curved mirrors](visualizations/s34_mirrors/README.md) (School); [s37 · Dispersion: the prism, the spectrum, colour and the rainbow](visualizations/s37_dispersion/README.md) (School); [u32 · The double-slit experiment](visualizations/u32_double_slit/README.md) (University); [u38 · Wave in 3-D: diffraction by an aperture](visualizations/u38_wave_3d/README.md) (University); [r12 · Double slit (long slits, 3-D): the exact Schrödinger equation and Bohm trajectories](visualizations/r12_double_slit_2d/README.md) (Research) |

*Planned demonstrations, by section:*

**Mechanics** · 7

* S01 · Straight-line motion: uniform and uniformly accelerated (grades 7, 9, 10) · *next in the plan*
* S02 · Free fall and Galileo's experiments (grades 9, 10) · *next in the plan*
* S05 · Newton's laws (grades 9, 10)
* S06 · The elastic force, Hooke's law, weight and weightlessness (grades 7, 9, 10)
* S07 · Friction; a block on an inclined plane (grades 7, 9, 10)
* S09 · Work, kinetic and potential energy, the conservation law (grades 7, 9, 10) · *next in the plan*
* S10 · Momentum, collisions, jet propulsion (grades 9, 10)

**Liquids and gases** · 2

* S15 · Pressure in liquids and gases: Pascal's law, communicating vessels, the hydraulic press, atmospheric pressure (grades 7)
* S16 · Archimedes' principle; floating bodies (grades 7)

**Oscillations and waves** · 2

* S13 · Mechanical waves: the rope and the ripple tank (grades 9, 11)
* S14 · Sound: pitch, loudness, resonance, the Doppler effect (grades 9, 11)

**Heat and molecular physics** · 5

* S17 · Brownian motion and diffusion (grades 7, 8, 10)
* S18 · Heat transfer, quantity of heat, the heat balance equation (grades 8, 10)
* S19 · Melting, boiling, evaporation, humidity (grades 8, 10)
* S20 · The gas laws: isotherm, isobar, isochore (grades 8, 10)
* S21 · The first law of thermodynamics and heat engines (grades 8, 10)

**Electricity and magnetism** · 4

* S22 · Electric charges and the electric field (grades 8, 10)
* S23 · The capacitor (grades 10)
* S28 · Current in various media: metals, the semiconductor diode, an electrolyte (grades 8, 10). Already there at another level: [s26 · A lamp in a circuit](visualizations/s26_lamp_circuit/README.md) (School); [s32 · Alternating current, a diode and a capacitor](visualizations/s32_ac_filter/README.md) (School); [u46 · Electrons in a wire: I = nqvA](visualizations/u46_electrons_in_wire/README.md) (University); [r14 · The light-second circuit: where the lamp's energy comes from](visualizations/r14_long_circuit/README.md) (Research)
* S33 · Electromagnetic waves: emission, reflection, polarisation, the scale of waves (grades 9, 11)

**The theory of relativity** · 1

* S39 · Foundations of special relativity: the relativity of simultaneity, time dilation, length contraction, E = mc² (grades 11). Already there at another level: [u31 · Light over large distances](visualizations/u31_light_travel/README.md) (University); [u39 · What a fast observer sees](visualizations/u39_fast_observer/README.md) (University)

**Quantum physics** · 1

* S40 · The photoelectric effect: Stoletov's experiments, the laws, Einstein's equation (grades 11)

**Atomic physics** · 2

* S41 · Rutherford's experiment and the model of the atom (grades 9, 11)
* S42 · Line spectra, energy levels, Bohr's postulates (grades 9, 11). Already there at another level: [u40 · The hydrogen atom in 3-D: orbitals](visualizations/u40_hydrogen_3d/README.md) (University)

**Nuclear physics** · 2

* S43 · Radioactivity: α, β, γ, the half-life, the background (grades 9, 11)
* S44 · Nuclear reactions, binding energy, fission and fusion (grades 9, 11)

**Astrophysics and cosmology** · 1

* S45 · The expansion of the Universe: Hubble's law (grades 11)

### University

The experiments of the university courses, computed from the laws.

**Electricity and magnetism** · 2

| | |
|---|---|
| <a href="docs/images/u45_power_electronics.jpg"><img src="docs/images/u45_power_electronics.jpg" width="300" alt="u45: Transformer, inverter and soft switching"></a> | **[u45 · Transformer, inverter and soft switching](visualizations/u45_power_electronics/README.md)**<br>By the board's own criterion, no Miller plateau, the leading leg switches softly from 89 % of full load, as AN201709 measured; the lagging leg from 40 % here, about a quarter on the board.<br>*Courses:* R. W. Erickson, D. Maksimović, Fundamentals of Power Electronics, 2nd ed. (2001), ch. magnetics, inverters, resonant conversion and soft switching; Infineon AN201709, 800 W ZVS phase shift full bridge evaluation board, rev. 1.1 (2025), ch. 2.1, 3.3, 4.1–4.4, 5.1<br>▷ Watch on the site: [AN201709's converter at full load](https://ildar-idrisov.github.io/lfphys/run.html?rec=u45_power_electronics/converter)<br>◎ On the site: [Watch](https://ildar-idrisov.github.io/lfphys/run.html?demo=u45_power_electronics&screen=watch) · [Transformer](https://ildar-idrisov.github.io/lfphys/run.html?demo=u45_power_electronics&screen=transformer) · [Inverter](https://ildar-idrisov.github.io/lfphys/run.html?demo=u45_power_electronics&screen=inverter) · [Soft switching](https://ildar-idrisov.github.io/lfphys/run.html?demo=u45_power_electronics&screen=soft) · [Lab work](https://ildar-idrisov.github.io/lfphys/run.html?demo=u45_power_electronics&screen=lab)<br>Scenarios in the player: 4<br>Same topic at other levels: U12 · Circuits: RLC transients, phasor diagrams, resonance, filters, the transmission line (University, planned); [s26 · A lamp in a circuit](visualizations/s26_lamp_circuit/README.md) (School); [s32 · Alternating current, a diode and a capacitor](visualizations/s32_ac_filter/README.md) (School); [u46 · Electrons in a wire: I = nqvA](visualizations/u46_electrons_in_wire/README.md) (University); [s46 · The oscillating circuit, resonance and the transformer](visualizations/s46_oscillating_circuit/README.md) (School) |
| <a href="docs/images/u46_electrons_in_wire.jpg"><img src="docs/images/u46_electrons_in_wire.jpg" width="300" alt="u46: Electrons in a wire: I = nqvA"></a> | **[u46 · Electrons in a wire: I = nqvA](visualizations/u46_electrons_in_wire/README.md)**<br>74 µm a second along the wire, 20 cm either way at random: the current is the mean of 10¹⁰<br>*Courses:* N. W. Ashcroft, N. D. Mermin, Solid State Physics (1976), ch. 1–2; E. M. Purcell, D. J. Morin, Electricity and Magnetism, 3rd ed. (2013), ch. 4<br>▷ Watch on the site: [10⁸ tagged electrons, 1 A in 1 mm²](https://ildar-idrisov.github.io/lfphys/run.html?rec=u46_electrons_in_wire/story)<br>◎ On the site: [Watch](https://ildar-idrisov.github.io/lfphys/run.html?demo=u46_electrons_in_wire&screen=watch) · [Drift and diffusion](https://ildar-idrisov.github.io/lfphys/run.html?demo=u46_electrons_in_wire&screen=explore) · [Lab work](https://ildar-idrisov.github.io/lfphys/run.html?demo=u46_electrons_in_wire&screen=lab)<br>Scenarios in the player: 3<br>Same topic at other levels: [s24 · Ohm's law and the resistance of a wire](visualizations/s24_ohms_law/README.md) (School); [s25 · Series, parallel and mixed connections](visualizations/s25_connections/README.md) (School); [s27 · EMF and internal resistance of a cell](visualizations/s27_emf_internal_resistance/README.md) (School); S28 · Current in various media: metals, the semiconductor diode, an electrolyte (School, planned); [s46 · The oscillating circuit, resonance and the transformer](visualizations/s46_oscillating_circuit/README.md) (School); U12 · Circuits: RLC transients, phasor diagrams, resonance, filters, the transmission line (University, planned); p06 · Electricity and magnetism (Laboratories, planned); [s26 · A lamp in a circuit](visualizations/s26_lamp_circuit/README.md) (School); [s32 · Alternating current, a diode and a capacitor](visualizations/s32_ac_filter/README.md) (School); [u45 · Transformer, inverter and soft switching](visualizations/u45_power_electronics/README.md) (University); [r14 · The light-second circuit: where the lamp's energy comes from](visualizations/r14_long_circuit/README.md) (Research) |

**Optics** · 4

| | |
|---|---|
| <a href="docs/images/u35_optics_bench.jpg"><img src="docs/images/u35_optics_bench.jpg" width="300" alt="u35: Optical bench: boundaries, coatings, polarisation"></a> | **[u35 · Optical bench: boundaries, coatings, polarisation](visualizations/u35_optics_bench/README.md)**<br>Photons hit a boundary one by one and split in the fractions that Maxwell's equations give.<br>*Courses:* Hecht, Optics, ch. 4, 8, 9; Sivukhin, General Course of Physics, vol. IV: Optics, ch. V<br>▷ Watch on the site: [One photon at a time at N-BK7 glass: the Watch story](https://ildar-idrisov.github.io/lfphys/run.html?rec=u35_optics_bench/story) · [Total internal reflection: N-BK7 → air at 60°, beyond the critical angle](https://ildar-idrisov.github.io/lfphys/run.html?rec=u35_optics_bench/tir) · [N-BK7 glass at Brewster's angle from air (unpolarised light: only s is reflected)](https://ildar-idrisov.github.io/lfphys/run.html?rec=u35_optics_bench/brewster) · [Surface plasmon resonance (Kretschmann): N-BK7 prism, 50 nm of gold, air, p light](https://ildar-idrisov.github.io/lfphys/run.html?rec=u35_optics_bench/spr)<br>◎ On the site: [Watch](https://ildar-idrisov.github.io/lfphys/run.html?demo=u35_optics_bench&screen=watch) · [Boundary](https://ildar-idrisov.github.io/lfphys/run.html?demo=u35_optics_bench&screen=explore) · [Coatings](https://ildar-idrisov.github.io/lfphys/run.html?demo=u35_optics_bench&screen=coatings) · [Polarisation](https://ildar-idrisov.github.io/lfphys/run.html?demo=u35_optics_bench&screen=polarisation) · [Beam shifts](https://ildar-idrisov.github.io/lfphys/run.html?demo=u35_optics_bench&screen=beams) · [Lab work](https://ildar-idrisov.github.io/lfphys/run.html?demo=u35_optics_bench&screen=lab)<br>Scenarios in the player: 19<br>Same topic at other levels: [s35 · Refraction of light, total internal reflection, the light guide](visualizations/s35_refraction/README.md) (School); [s36 · Lenses: the image on a screen and in the eye](visualizations/s36_lenses/README.md) (School) |
| <a href="docs/images/u38_wave_3d.jpg"><img src="docs/images/u38_wave_3d.jpg" width="300" alt="u38: Wave in 3-D: diffraction by an aperture"></a> | **[u38 · Wave in 3-D: diffraction by an aperture](visualizations/u38_wave_3d/README.md)**<br>Light passes two slits of finite length: the 3-D field behind them, slices at any angle, the energy current.<br>*Courses:* Halliday, Resnick & Walker, Fundamentals of Physics, ch. 36; Hecht, Optics, ch. 10<br>▷ Watch on the site: [Two slits of finite length: the whole volume](https://ildar-idrisov.github.io/lfphys/run.html?rec=u38_wave_3d/double)<br>Scenarios in the player: 5<br>Same topic at other levels: [s38 · Interference, diffraction and polarisation of light](visualizations/s38_wave_optics/README.md) (School) |
| <a href="docs/images/u43_optical_vortices.jpg"><img src="docs/images/u43_optical_vortices.jpg" width="300" alt="u43: Optical vortices: Laguerre–Gauss beams, orbital angular momentum, the rotational Doppler effect"></a> | **[u43 · Optical vortices: Laguerre–Gauss beams, orbital angular momentum, the rotational Doppler effect](visualizations/u43_optical_vortices/README.md)**<br>Light with helical fronts: twisted energy flow, angular momentum per photon, and the beat from a rotating disc.<br>*Courses:* Allen, Beijersbergen, Spreeuw & Woerdman, Phys. Rev. A 45, 8185 (1992); Hecht, Optics<br>▷ Watch on the site: [LG₀³, σ = +1: three helical fronts, the exact model, a rotating disc](https://ildar-idrisov.github.io/lfphys/run.html?rec=u43_optical_vortices/lg3) · [Tight focusing: l = 1, σ = −1, w0 = 0.6 λ: the longitudinal field and the spin-orbit splitting](https://ildar-idrisov.github.io/lfphys/run.html?rec=u43_optical_vortices/tight) · [A Dove prism rotates: a frequency shift 2\|l\|f for the beam l = 2](https://ildar-idrisov.github.io/lfphys/run.html?rec=u43_optical_vortices/dove)<br>Scenarios in the player: 9 |
| <a href="docs/images/u44_mie_scattering.jpg"><img src="docs/images/u44_mie_scattering.jpg" width="300" alt="u44: Mie scattering by a drop: the rainbow and the glory"></a> | **[u44 · Mie scattering by a drop: the rainbow and the glory](visualizations/u44_mie_scattering/README.md)**<br>Sunlight on water drops: the rainbow, its supernumerary bows and the glory from the exact Mie series.<br>*Courses:* Bohren & Huffman, Absorption and Scattering of Light by Small Particles; Hecht, Optics<br>▷ Watch on the site: [Rainbow: drops of radius 0.15 mm ± 2 % in sunlight: the primary and secondary bows, Alexander's band, the supernumerary bows](https://ildar-idrisov.github.io/lfphys/run.html?rec=u44_mie_scattering/rainbow) · [Supernumerary bows: nearly equal drops of radius 0.1 mm ± 0.5 %](https://ildar-idrisov.github.io/lfphys/run.html?rec=u44_mie_scattering/supernumerary) · [Glory: cloud drops of radius 8 µm ± 10 %, coloured rings around the antisolar point](https://ildar-idrisov.github.io/lfphys/run.html?rec=u44_mie_scattering/glory)<br>Scenarios in the player: 7<br>Same topic at other levels: [s37 · Dispersion: the prism, the spectrum, colour and the rainbow](visualizations/s37_dispersion/README.md) (School) |

**The theory of relativity** · 3

| | |
|---|---|
| <a href="docs/images/u31_light_travel.jpg"><img src="docs/images/u31_light_travel.jpg" width="300" alt="u31: Light over large distances"></a> | **[u31 · Light over large distances](visualizations/u31_light_travel/README.md)**<br>Light leaves the Sun and reaches the Earth about 8 minutes later; light cones, deflection, simultaneity.<br>*Courses:* Taylor & Wheeler, Spacetime Physics; Hartle, Gravity: An Introduction to Einstein's General Relativity; Halliday, Resnick & Walker, Fundamentals of Physics, ch. 37; Sivukhin, General Course of Physics, vol. IV: Optics, ch. IX<br>▷ Watch on the site: [Sun → Earth (standard physics)](https://ildar-idrisov.github.io/lfphys/run.html?rec=u31_light_travel/sun_earth) · [Measuring c: at rest, moving along the light, against it (SR)](https://ildar-idrisov.github.io/lfphys/run.html?rec=u31_light_travel/measure_c) *(modified physics)* · [Black hole of 10 M☉: deflection, shadow, two images](https://ildar-idrisov.github.io/lfphys/run.html?rec=u31_light_travel/lensing)<br>Scenarios in the player: 10<br>Same topic at other levels: S39 · Foundations of special relativity: the relativity of simultaneity, time dilation, length contraction, E = mc² (School, planned); [s35 · Refraction of light, total internal reflection, the light guide](visualizations/s35_refraction/README.md) (School) |
| <a href="docs/images/u34_orbits.jpg"><img src="docs/images/u34_orbits.jpg" width="300" alt="u34: Orbits and clocks: general relativity and Newton"></a> | **[u34 · Orbits and clocks: general relativity and Newton](visualizations/u34_orbits/README.md)**<br>An orbit near a black hole turns into a rosette, and the body's clock runs slower than a distant one.<br>*Courses:* Hartle, Gravity: An Introduction to Einstein's General Relativity, ch. 9, 10; Taylor, Wheeler & Bertschinger, Exploring Black Holes<br>▷ Watch on the site: [Black hole 10 M☉: a rosette beside Newton's closed ellipse](https://ildar-idrisov.github.io/lfphys/run.html?rec=u34_orbits/story) · [Black hole 10 M☉: a rosette (periapsis 20M)](https://ildar-idrisov.github.io/lfphys/run.html?rec=u34_orbits/rosette) · [Mercury at the Sun (weak field, 43″ per century)](https://ildar-idrisov.github.io/lfphys/run.html?rec=u34_orbits/mercury) · [Plunge inside the ISCO (5.5M, speed −0.5 %)](https://ildar-idrisov.github.io/lfphys/run.html?rec=u34_orbits/plunge)<br>◎ On the site: [Watch](https://ildar-idrisov.github.io/lfphys/run.html?demo=u34_orbits&screen=watch) · [Explore](https://ildar-idrisov.github.io/lfphys/run.html?demo=u34_orbits&screen=explore) · [Spinning hole](https://ildar-idrisov.github.io/lfphys/run.html?demo=u34_orbits&screen=kerr) · [Inspiral](https://ildar-idrisov.github.io/lfphys/run.html?demo=u34_orbits&screen=inspiral) · [Lab work](https://ildar-idrisov.github.io/lfphys/run.html?demo=u34_orbits&screen=lab)<br>Scenarios in the player: 8<br>Same topic at other levels: [s11 · Gravitation and satellites: Newton's cannon and the first cosmic velocity](visualizations/s11_satellites/README.md) (School); [p01 · Space and gravity](visualizations/p01_gravity/README.md) (Laboratories) |
| <a href="docs/images/u39_fast_observer.jpg"><img src="docs/images/u39_fast_observer.jpg" width="300" alt="u39: What a fast observer sees"></a> | **[u39 · What a fast observer sees](visualizations/u39_fast_observer/README.md)**<br>A ball flying past at 0.9 c still looks round: the cube turns, colours shift, the view crowds forward.<br>*Courses:* Terrell (1959) and Penrose (1959): the invisibility of the Lorentz contraction; The Feynman Lectures on Physics, vol. I, ch. 34<br>▷ Watch on the site: [A cube and a ball fly past at β = 0.9: Terrell rotation, the ball stays a circle](https://ildar-idrisov.github.io/lfphys/run.html?rec=u39_fast_observer/terrell) · [Flight down a street at β = 0.9: aberration, blue ahead, brightness](https://ildar-idrisov.github.io/lfphys/run.html?rec=u39_fast_observer/city)<br>Scenarios in the player: 7<br>Same topic at other levels: S39 · Foundations of special relativity: the relativity of simultaneity, time dilation, length contraction, E = mc² (School, planned) |

**Quantum physics** · 3

| | |
|---|---|
| <a href="docs/images/u32_double_slit.jpg"><img src="docs/images/u32_double_slit.jpg" width="300" alt="u32: The double-slit experiment"></a> | **[u32 · The double-slit experiment](visualizations/u32_double_slit/README.md)**<br>Particles land one by one; the fringes build up hit by hit and vanish under a which-path mark.<br>*Courses:* The Feynman Lectures on Physics, vol. III, ch. 1; Griffiths & Schroeter, Introduction to Quantum Mechanics; Halliday, Resnick & Walker, Fundamentals of Physics, ch. 35, 38; Hecht, Optics, ch. 9<br>▷ Watch on the site: [The double slit, step by step](https://ildar-idrisov.github.io/lfphys/run.html?rec=u32_double_slit/story) · [Photons 633 nm, two slits (Young, one photon at a time)](https://ildar-idrisov.github.io/lfphys/run.html?rec=u32_double_slit/young) · [Quantum eraser: H/V marks + 45° analyser](https://ildar-idrisov.github.io/lfphys/run.html?rec=u32_double_slit/eraser) · [Electrons: the Aharonov–Bohm effect (flux ½ h/e)](https://ildar-idrisov.github.io/lfphys/run.html?rec=u32_double_slit/aharonov_bohm)<br>◎ On the site: [Watch](https://ildar-idrisov.github.io/lfphys/run.html?demo=u32_double_slit&screen=watch) · [Explore](https://ildar-idrisov.github.io/lfphys/run.html?demo=u32_double_slit&screen=explore)<br>Scenarios in the player: 20<br>Same topic at other levels: [s38 · Interference, diffraction and polarisation of light](visualizations/s38_wave_optics/README.md) (School); [r12 · Double slit (long slits, 3-D): the exact Schrödinger equation and Bohm trajectories](visualizations/r12_double_slit_2d/README.md) (Research); [r01 · When is the Aharonov–Bohm phase acquired? A flux switched during the flight](visualizations/r01_ab_switch_2d/README.md) (Research); R02 · A delayed which-path mark and its erasure with massive particles in a spatial double slit (Research, planned); [r03 · Higher-order interference in real slits: Sorkin's κ for matter waves — a bench for the systematic floor](visualizations/r03_sorkin_plate_2d/README.md) (Research); R05 · The pulsed scalar (electric) Aharonov–Bohm effect: numerics for an experiment's design (Research, planned); R08 · A graded which-path mark and the crossing of Bohm trajectories (Research, planned); R09 · A time-modulated slit (Research, planned) |
| <a href="docs/images/u33_quantum_1d.jpg"><img src="docs/images/u33_quantum_1d.jpg" width="300" alt="u33: A quantum particle in one dimension"></a> | **[u33 · A quantum particle in one dimension](visualizations/u33_quantum_1d/README.md)**<br>An electron's wave meets a barrier: part tunnels through, and single detections follow the computed odds.<br>*Courses:* Griffiths & Schroeter, Introduction to Quantum Mechanics, ch. 2; Halliday, Resnick & Walker, Fundamentals of Physics, ch. 39; Young & Freedman, University Physics, ch. 40<br>▷ Watch on the site: [Electron tunnelling through a 1 eV × 0.6 nm barrier](https://ildar-idrisov.github.io/lfphys/run.html?rec=u33_quantum_1d/tunnel) · [The same through Bohm's eyes: trajectories](https://ildar-idrisov.github.io/lfphys/run.html?rec=u33_quantum_1d/bohm)<br>Scenarios in the player: 9 |
| <a href="docs/images/u37_bell_test.jpg"><img src="docs/images/u37_bell_test.jpg" width="300" alt="u37: The Bell test with entangled pairs"></a> | **[u37 · The Bell test with entangled pairs](visualizations/u37_bell_test/README.md)**<br>Entangled pairs reach two distant stations; the CHSH parameter exceeds 2, the bound of any local theory.<br>*Courses:* Sakurai & Napolitano, Modern Quantum Mechanics, ch. 3; Griffiths & Schroeter, Introduction to Quantum Mechanics, ch. 12; Bell, Speakable and Unspeakable in Quantum Mechanics<br>▷ Watch on the site: [Photons \|Φ+⟩, quantum mechanics: optimal CHSH angles 0°, 45° / 22.5°, 67.5°, random choice](https://ildar-idrisov.github.io/lfphys/run.html?rec=u37_bell_test/story) · [Photons \|Φ+⟩, quantum mechanics: optimal CHSH angles 0°, 45° / 22.5°, 67.5°, random choice](https://ildar-idrisov.github.io/lfphys/run.html?rec=u37_bell_test/chsh) · [Photons, local hidden variables: a polarisation model (modification)](https://ildar-idrisov.github.io/lfphys/run.html?rec=u37_bell_test/local_model) *(modified physics)* · [The curve E(Δ): photons, fixed settings a = b = 0°; move b](https://ildar-idrisov.github.io/lfphys/run.html?rec=u37_bell_test/scan)<br>◎ On the site: [Watch](https://ildar-idrisov.github.io/lfphys/run.html?demo=u37_bell_test&screen=watch) · [Explore](https://ildar-idrisov.github.io/lfphys/run.html?demo=u37_bell_test&screen=explore) · [Lab work](https://ildar-idrisov.github.io/lfphys/run.html?demo=u37_bell_test&screen=lab)<br>Scenarios in the player: 13 |

**Atomic physics** · 1

| | |
|---|---|
| <a href="docs/images/u40_hydrogen_3d.jpg"><img src="docs/images/u40_hydrogen_3d.jpg" width="300" alt="u40: The hydrogen atom in 3-D: orbitals"></a> | **[u40 · The hydrogen atom in 3-D: orbitals](visualizations/u40_hydrogen_3d/README.md)**<br>The orbitals of hydrogen in 3-D: clouds, nodes, ring currents and a superposition swaying at the Bohr frequency.<br>*Courses:* Griffiths & Schroeter, Introduction to Quantum Mechanics, ch. 4; Young & Freedman, University Physics, ch. 41; Sivukhin, General Course of Physics, vol. V: Atomic and Nuclear Physics<br>▷ Watch on the site: [3d_z²: lobes along z and a ring](https://ildar-idrisov.github.io/lfphys/run.html?rec=u40_hydrogen_3d/3dz2) · [2p, m = +1 complex: a doughnut and a ring current](https://ildar-idrisov.github.io/lfphys/run.html?rec=u40_hydrogen_3d/ring_current) · [1s + 2p_z: the cloud sways along z at the Bohr frequency (a superposition)](https://ildar-idrisov.github.io/lfphys/run.html?rec=u40_hydrogen_3d/superposition)<br>Scenarios in the player: 10<br>Same topic at other levels: S42 · Line spectra, energy levels, Bohr's postulates (School, planned) |

**Particle physics** · 2

| | |
|---|---|
| <a href="docs/images/u36_qcd.jpg"><img src="docs/images/u36_qcd.jpg" width="300" alt="u36: QCD: asymptotic freedom and quarkonium"></a> | **[u36 · QCD: asymptotic freedom and quarkonium](visualizations/u36_qcd/README.md)**<br>The strong coupling weakens at short distances; a quark model gives charmonium levels near the measured ones.<br>*Courses:* Griffiths, Introduction to Elementary Particles; Review of Particle Physics (Particle Data Group)<br>▷ Watch on the site: [Asymptotic freedom and charmonium (PDG 2024, Cornell model)](https://ildar-idrisov.github.io/lfphys/run.html?rec=u36_qcd/charmonium) · [Bottomonium](https://ildar-idrisov.github.io/lfphys/run.html?rec=u36_qcd/bottomonium)<br>Scenarios in the player: 4 |
| <a href="docs/images/u41_quarkonium_3d.jpg"><img src="docs/images/u41_quarkonium_3d.jpg" width="300" alt="u41: Quarkonium in 3-D: wave functions"></a> | **[u41 · Quarkonium in 3-D: wave functions](visualizations/u41_quarkonium_3d/README.md)**<br>Charmonium and bottomonium in 3-D: the quark pair's clouds, their nodes, and level splittings compared with experiment.<br>*Courses:* Griffiths, Introduction to Elementary Particles, ch. 5<br>▷ Watch on the site: [cc̄ 2S (ψ(2S)): one radial node](https://ildar-idrisov.github.io/lfphys/run.html?rec=u41_quarkonium_3d/cc_2s) · [bb̄ 1S (Υ(1S)): a tighter cloud, heavier quarks](https://ildar-idrisov.github.io/lfphys/run.html?rec=u41_quarkonium_3d/bb_1s) · [cc̄ 1S + 1P_z: the pair sways at the transition frequency (a superposition)](https://ildar-idrisov.github.io/lfphys/run.html?rec=u41_quarkonium_3d/superposition)<br>Scenarios in the player: 10 |

**Astrophysics and cosmology** · 1

| | |
|---|---|
| <a href="docs/images/u42_kerr_shadow.jpg"><img src="docs/images/u42_kerr_shadow.jpg" width="300" alt="u42: The shadow of a Kerr black hole and its photon rings"></a> | **[u42 · The shadow of a Kerr black hole and its photon rings](visualizations/u42_kerr_shadow/README.md)**<br>A rotating black hole with a disc of gas: the shadow and photon rings, traced ray by ray, compared with EHT.<br>*Courses:* Hartle, Gravity: An Introduction to Einstein's General Relativity, ch. 15; Chandrasekhar, The Mathematical Theory of Black Holes; Event Horizon Telescope Collaboration, ApJ Letters 875 (2019)<br>▷ Watch on the site: [M87*: a = 0.9, inclination 163° (as EHT for a &gt; 0), Cunningham's disc: the shadow, the lensing ring, the photon ring](https://ildar-idrisov.github.io/lfphys/run.html?rec=u42_kerr_shadow/m87) · [The disc edge-on (θ = 90°), a = 0.99: the shadow is flattened, the rings are asymmetric](https://ildar-idrisov.github.io/lfphys/run.html?rec=u42_kerr_shadow/edge_on) · [What if: the Johannsen metric with α₁₃ = 3, a larger shadow, compared with EHT](https://ildar-idrisov.github.io/lfphys/run.html?rec=u42_kerr_shadow/whatif) *(modified physics)*<br>Scenarios in the player: 6<br>Same topic at other levels: R10 · Non-Kerr photon rings: a reproduction benchmark (Research, planned) |

<details>
<summary>30 planned</summary>

**Mechanics** · 3

* U01 · Lagrangian mechanics and chaos: the double pendulum, the phase portrait, Poincaré sections, the Lyapunov exponent
* U02 · The rigid body: Euler's equations, the Dzhanibekov effect, precession and nutation of a gyroscope
* U03 · Non-inertial frames: Foucault's pendulum, the Coriolis force

**Liquids and gases** · 1

* U30 · Flow regimes: Poiseuille, Bernoulli and Venturi, the Reynolds number from creeping flow to the Kármán street

**Oscillations and waves** · 1

* U04 · Coupled oscillators, normal modes, beats, the resonance curve and the quality factor

**Heat and molecular physics** · 3

* U05 · Kinetic theory from atoms: Maxwell–Boltzmann, the barometric formula, the mean free path, transport
* U06 · Heat engines and entropy: the Carnot and Otto cycles from molecular dynamics, P–V and T–S diagrams, irreversibility
* U08 · Black-body radiation: cavity modes, Rayleigh–Jeans versus Planck, Wien, Stefan–Boltzmann

**Electricity and magnetism** · 6

* U09 · Electrostatics: boundary-value problems, images, multipoles, capacitance, dielectrics
* U10 · Magnetostatics and inductance: Biot–Savart, Helmholtz coils, Ampère's circuital law, mutual induction
* U11 · Charged particles in fields: the cyclotron, the mass spectrometer, the E×B drift, the magnetic trap, the Hall effect
* U12 · Circuits: RLC transients, phasor diagrams, resonance, filters, the transmission line. Already there at another level: [s32 · Alternating current, a diode and a capacitor](visualizations/s32_ac_filter/README.md) (School); [u45 · Transformer, inverter and soft switching](visualizations/u45_power_electronics/README.md) (University); [u46 · Electrons in a wire: I = nqvA](visualizations/u46_electrons_in_wire/README.md) (University); [r14 · The light-second circuit: where the lamp's energy comes from](visualizations/r14_long_circuit/README.md) (Research)
* U13 · Radiation of charges: the field of an accelerated charge (the kink in the field lines), the dipole, Larmor's formula, synchrotron radiation
* U14 · Waves in matter and in waveguides: waveguide modes, the resonator, the evanescent wave, the one-dimensional photonic crystal

**Optics** · 3

* U15 · Interferometers and coherence: Michelson, Mach–Zehnder, Fabry–Pérot, Fourier spectroscopy
* U16 · Fourier optics: Fraunhofer diffraction as a Fourier transform, 4f filtering, the resolution of a grating, Abbe's theory
* U17 · Polarisation and crystal optics: Jones and Mueller calculus, wave plates, birefringence

**The theory of relativity** · 1

* U27 · Minkowski diagrams and the twin paradox. Already there at another level: [r11 · Thomas–Wigner precession in 3-D](visualizations/r11_thomas_3d/README.md) (Research)

**Quantum physics** · 2

* U18 · The Stern–Gerlach experiment and spin: sequential devices, Larmor precession
* U20 · Photons: the photoelectric effect (h/e after Millikan), the Compton effect

**Atomic physics** · 3

* U19 · The two-level atom: Rabi, Ramsey, the Bloch sphere, the optical Bloch equations, spontaneous emission, quantum jumps
* U22 · The atom: the hydrogen series, fine structure, the Zeeman effect, selection rules
* U24 · Rutherford scattering and the cross-section

**Condensed matter** · 3

* U07 · The Ising model and phase transitions
* U21 · Electron diffraction by a crystal: Davisson–Germer, Debye–Scherrer rings, Bragg's law
* U23 · Bands: Kronig–Penney, tight binding, Bloch oscillations

**Nuclear physics** · 1

* U25 · The nucleus: decay chains (Bateman), α decay as tunnelling (Gamow), the Weizsäcker formula

**Particle physics** · 1

* U26 · Relativistic kinematics: invariant mass, decays, reaction thresholds

**Astrophysics and cosmology** · 2

* U28 · Gravitational waves from a binary: the chirp, h₊ and h×, the Hulse–Taylor pulsar
* U29 · Cosmology: the history of the expansion, the Hubble diagram, distances, age, horizons

</details>

### Research

Set-ups not computed before, to study the harder laws; every novelty is a hypothesis.

**Electricity and magnetism** · 1

| | |
|---|---|
| <a href="docs/images/r14_long_circuit.jpg"><img src="docs/images/r14_long_circuit.jpg" width="300" alt="r14: The light-second circuit: where the lamp's energy comes from"></a> | **[r14 · The light-second circuit: where the lamp's energy comes from](visualizations/r14_long_circuit/README.md)**<br>The lamp's current starts 3.3 ns after the switch, when the field has crossed the gap, while the current along the copper wires takes minutes to reach their far ends.<br>*Question:* In the light-second circuit with real wires and a real lamp, when does the lamp get energy, how much, and through where — and how long does the field-coupled (antenna) current, which flows in the wires besides the line current, keep the lamp below the line theory's prediction? · **Status: hypothesis**<br>*Prior art:* [Veritasium, «The Big Misconception About Electricity» (video, 2021)](https://www.veritasium.com/videos/2021/11/19/the-big-misconception-about-electricity); [Veritasium, «How Electricity Actually Works» (video, 2022: simulations with Ansys and Richard Abbott's modelling; its numbers are in the video only, none taken)](https://www.veritasium.com/videos/2022/5/5/how-electricity-actually-works); [Lenz, «The Cable to the Moon», arXiv:2501.03896 (2025)](https://arxiv.org/abs/2501.03896); [Pejović, «Transmission Lines and Light Bulbs: A Case Study» (slides, 2022)](https://doi.org/10.5281/zenodo.6087979); [Frei, «How Long Does It Take an Engineer to Turn on a Light Bulb?» (COMSOL blog, 2022)](https://www.comsol.com/blogs/how-long-does-it-take-an-engineer-to-turn-on-a-light-bulb); [Marin, Sensor and Simulation Note 173 (1973): two parallel wires, the modes](https://summa.unm.edu/notes/SSN/note173.pdf); [Latham & Lee, Sensor and Simulation Note 83 (1969): an infinite antenna with uniform resistive loading, its radiated field after a step (the mechanism of the long antenna current, one wire)](https://summa.unm.edu/notes/SSN/note83.pdf); [Marin, Sensor and Simulation Note 101 (1970): a resistive tubular antenna excited by a step voltage](https://summa.unm.edu/notes/SSN/note101.pdf); [Wu & King, IEEE Trans. Antennas Propag. 13, 369 (1965): the cylindrical antenna with nonreflecting resistive loading](https://doi.org/10.1109/TAP.1965.1138429); [Liu & Sengupta, IEEE Trans. Antennas Propag. 22, 212 (1974): transient radiation from a linear antenna with nonreflecting resistive loading](https://doi.org/10.1109/TAP.1974.1140747); [Richmond, IEEE Trans. Antennas Propag. 27, 264 (1979): the admittance of an infinitely long wire of finite conductivity](https://doi.org/10.1109/TAP.1979.1142075)<br>▷ Watch on the site: [The first 53 ns: the field crosses the gap](https://ildar-idrisov.github.io/lfphys/run.html?rec=r14_long_circuit/field)<br>◎ On the site: [Watch](https://ildar-idrisov.github.io/lfphys/run.html?demo=r14_long_circuit&screen=watch) · [Light-second circuit](https://ildar-idrisov.github.io/lfphys/run.html?demo=r14_long_circuit&screen=circuit) · [Gap and wire](https://ildar-idrisov.github.io/lfphys/run.html?demo=r14_long_circuit&screen=geometry) · [Lenz's cables](https://ildar-idrisov.github.io/lfphys/run.html?demo=r14_long_circuit&screen=lenz)<br>Scenarios in the player: 7<br>Same topic at other levels: [s24 · Ohm's law and the resistance of a wire](visualizations/s24_ohms_law/README.md) (School); [s25 · Series, parallel and mixed connections](visualizations/s25_connections/README.md) (School); [s27 · EMF and internal resistance of a cell](visualizations/s27_emf_internal_resistance/README.md) (School); S28 · Current in various media: metals, the semiconductor diode, an electrolyte (School, planned); U12 · Circuits: RLC transients, phasor diagrams, resonance, filters, the transmission line (University, planned); p06 · Electricity and magnetism (Laboratories, planned); [s26 · A lamp in a circuit](visualizations/s26_lamp_circuit/README.md) (School); [u46 · Electrons in a wire: I = nqvA](visualizations/u46_electrons_in_wire/README.md) (University) |

**The theory of relativity** · 1

| | |
|---|---|
| <a href="docs/images/r11_thomas_3d.jpg"><img src="docs/images/r11_thomas_3d.jpg" width="300" alt="r11: Thomas–Wigner precession in 3-D"></a> | **[r11 · Thomas–Wigner precession in 3-D](visualizations/r11_thomas_3d/README.md)**<br>A craft's manoeuvre in 3-D: back at rest, its gyroscopes are turned by the holonomy of the loop.<br>*Question:* How does the turn of a craft's gyroscopes depend on the shape of its loop in velocity space, beyond planar manoeuvres and per unit of rapidity spent? · **Status: hypothesis**<br>*Prior art:* Aravind, Am. J. Phys. 65, 634 (1997); [Rhodes & Semon, Am. J. Phys. 72, 943 (2004)](https://arxiv.org/abs/gr-qc/0501070); [O'Donnell & Visser, Eur. J. Phys. 32, 1033 (2011)](https://arxiv.org/abs/1102.2001); [Berry & Visser (2020)](https://arxiv.org/abs/2002.10659); [Palge & Pfeifer, Phys. Rev. A 109, 032206 (2024)](https://arxiv.org/abs/2310.08121); Osserman, Bull. Amer. Math. Soc. 84, 1182 (1978)<br>▷ Watch on the site: [Thomas precession: uniform circular motion, γ = 1.34](https://ildar-idrisov.github.io/lfphys/run.html?rec=r11_thomas_3d/thomas) · [The seam of a ball on the sphere of velocities (non-planar, 96 burns)](https://ildar-idrisov.github.io/lfphys/run.html?rec=r11_thomas_3d/seam) · [Ordinary space: the trajectory and the gyroscopes in Thomas precession](https://ildar-idrisov.github.io/lfphys/run.html?rec=r11_thomas_3d/lab)<br>Scenarios in the player: 8<br>Same topic at other levels: U27 · Minkowski diagrams and the twin paradox (University, planned) |

**Quantum physics** · 4

| | |
|---|---|
| <a href="docs/images/r01_ab_switch_2d.jpg"><img src="docs/images/r01_ab_switch_2d.jpg" width="300" alt="r01: When is the Aharonov–Bohm phase acquired? A flux switched during the flight"></a> | **[r01 · When is the Aharonov–Bohm phase acquired? A flux switched during the flight](visualizations/r01_ab_switch_2d/README.md)**<br>Switch the flux as the packet passes: in this world's runs (a hypothesis until reproduced) the fringes move by about half the static shift and lose contrast, as the line integral along the paths says.<br>*Question:* When an enclosed magnetic flux between two slits changes while a charged particle is in flight, which flux sets the fringe shift on the screen — and is anything lost? · **Status: hypothesis**<br>*Prior art:* [Singleton & Vagenas, Phys. Lett. B 723, 241 (2013)](https://arxiv.org/abs/1305.1498); [Macdougall & Singleton, J. Math. Phys. 55, 042101 (2014)](https://arxiv.org/abs/1312.1405); [Macdougall, Singleton & Vagenas, Phys. Lett. A 379, 1689 (2015)](https://arxiv.org/abs/1505.01510); [Jing et al., Phys. Lett. B 774, 87 (2017)](https://doi.org/10.1016/j.physletb.2017.09.041); [Rai Choudhury & Mahajan, Phys. Lett. A 383, 2467 (2019)](https://arxiv.org/abs/1903.04138); [Wakamatsu, Ann. Phys. 477, 169984 (2025)](https://arxiv.org/abs/2406.18046); [Wakamatsu, arXiv:2511.07775 (2025)](https://arxiv.org/abs/2511.07775); [Wakamatsu, arXiv:2612.07025 (2026)](https://arxiv.org/abs/2612.07025); [Gao, Found. Phys. 55, 85 (2025)](https://arxiv.org/abs/2601.17659); [Chirkov & Ageev, arXiv:quant-ph/0201133](https://arxiv.org/abs/quant-ph/0201133); [Möllenstedt & Lenz, J. Phys. Soc. Jpn. 17 Suppl. B-II, 183 (1962)](https://www.jps.or.jp/books/jpsjs/17BII/jpsj.17sbII.183.pdf); [Caprez, Barwick & Batelaan, Phys. Rev. Lett. 99, 210401 (2007)](https://arxiv.org/abs/0708.2428); [Pawliszak, Tekielak & Zgirski, arXiv:1406.5901](https://arxiv.org/abs/1406.5901)<br>▷ Watch on the site: [A whole flux quantum switched on as the packet passes the slits](https://ildar-idrisov.github.io/lfphys/run.html?rec=r01_ab_switch_2d/quantum_switched) · [Switched on 3 d/v after the passage: almost nothing](https://ildar-idrisov.github.io/lfphys/run.html?rec=r01_ab_switch_2d/after) · [Switched on 3 d/v before the passage: almost the static shift](https://ildar-idrisov.github.io/lfphys/run.html?rec=r01_ab_switch_2d/before)<br>◎ On the site: [Watch](https://ildar-idrisov.github.io/lfphys/run.html?demo=r01_ab_switch_2d&screen=watch) · [Switch time](https://ildar-idrisov.github.io/lfphys/run.html?demo=r01_ab_switch_2d&screen=switch) · [Ramp](https://ildar-idrisov.github.io/lfphys/run.html?demo=r01_ab_switch_2d&screen=ramp) · [Real interferometers](https://ildar-idrisov.github.io/lfphys/run.html?demo=r01_ab_switch_2d&screen=real)<br>Scenarios in the player: 8<br>Same topic at other levels: [u32 · The double-slit experiment](visualizations/u32_double_slit/README.md) (University) |
| <a href="docs/images/r03_sorkin_plate_2d.jpg"><img src="docs/images/r03_sorkin_plate_2d.jpg" width="300" alt="r03: Higher-order interference in real slits: Sorkin's κ for matter waves — a bench for the systematic floor"></a> | **[r03 · Higher-order interference in real slits: Sorkin's κ for matter waves — a bench for the systematic floor](visualizations/r03_sorkin_plate_2d/README.md)**<br>Eight runs for one number: close a slit of a reflecting wall with a mask 1 λ from the plate instead of a plug and, in this world's runs (a hypothesis until reproduced), κ grows by two orders of magnitude.<br>*Question:* How large is the κ that a real plate's boundary conditions give matter waves under the Born rule — the floor a Sorkin test must beat — and how do the way a slit is closed, the wall, a/λ and the distance move it? · **Status: hypothesis**<br>*Prior art:* [Sorkin, Mod. Phys. Lett. A 9, 3119 (1994)](https://doi.org/10.1142/S021773239400294X); [Sinha, Couteau, Jennewein, Laflamme & Weihs, Science 329, 418 (2010)](https://arxiv.org/abs/1007.4193); [De Raedt, Michielsen & Hess, Phys. Rev. A 85, 012101 (2012)](https://arxiv.org/abs/1112.2665); [Sawant, Samuel, Sinha, Sinha & Sinha, Phys. Rev. Lett. 113, 120406 (2014)](https://arxiv.org/abs/1308.2022); [Sinha, Vijay & Sinha, Sci. Rep. 5, 10304 (2015)](https://arxiv.org/abs/1412.2198); [Cotter, Brand, Knobloch, Lilach, Cheshnovsky & Arndt, Sci. Adv. 3, e1602478 (2017)](https://doi.org/10.1126/sciadv.1602478); [Barnea, Cheshnovsky & Even, Phys. Rev. A 97, 023601 (2018)](https://doi.org/10.1103/PhysRevA.97.023601); [Bach, Pope, Liou & Batelaan, New J. Phys. 15, 033018 (2013)](https://doi.org/10.1088/1367-2630/15/3/033018); [de Brito et al., Phys. Rev. A 103, 033707 (2021)](https://arxiv.org/abs/2103.02674); [Rozenman & Bush, arXiv:2611.40334 (2026)](https://arxiv.org/abs/2611.40334)<br>▷ Watch on the site: [Eight runs for one number: Bach et al.'s ratios at a = λ, slits closed by plugs of the wall](https://ildar-idrisov.github.io/lfphys/run.html?rec=r03_sorkin_plate_2d/eight) · [Where κ comes from: the looped waves of plugs of the wall's material](https://ildar-idrisov.github.io/lfphys/run.html?rec=r03_sorkin_plate_2d/looped)<br>◎ On the site: [Watch](https://ildar-idrisov.github.io/lfphys/run.html?demo=r03_sorkin_plate_2d&screen=watch) · [Closing a slit](https://ildar-idrisov.github.io/lfphys/run.html?demo=r03_sorkin_plate_2d&screen=closing) · [Slit width](https://ildar-idrisov.github.io/lfphys/run.html?demo=r03_sorkin_plate_2d&screen=width) · [Wall](https://ildar-idrisov.github.io/lfphys/run.html?demo=r03_sorkin_plate_2d&screen=wall) · [Window in a light sheet](https://ildar-idrisov.github.io/lfphys/run.html?demo=r03_sorkin_plate_2d&screen=window)<br>Scenarios in the player: 8<br>Same topic at other levels: [u32 · The double-slit experiment](visualizations/u32_double_slit/README.md) (University) |
| <a href="docs/images/r12_double_slit_2d.jpg"><img src="docs/images/r12_double_slit_2d.jpg" width="300" alt="r12: Double slit (long slits, 3-D): the exact Schrödinger equation and Bohm trajectories"></a> | **[r12 · Double slit (long slits, 3-D): the exact Schrödinger equation and Bohm trajectories](visualizations/r12_double_slit_2d/README.md)**<br>The exact wave passes two thick slits; Bohm trajectories coloured by their slit build the pattern.<br>*Question:* Where does the paraxial theory of the double slit fail for real slits of finite thickness, and how do a path mark and the Aharonov–Bohm flux change the pattern and the Bohm trajectories? · **Status: hypothesis**<br>*Prior art:* [Das, Deckert, Kellers, Krekels & Struyve, Ann. Phys. 479, 170054 (2025)](https://arxiv.org/abs/2211.13362); [Sanz & Borondo, Eur. Phys. J. D 44, 319 (2007)](https://arxiv.org/abs/quant-ph/0310096); [Xiao, Wiseman et al., Sci. Adv. 5, eaav9547 (2019)](https://arxiv.org/abs/1805.02059); Dürr, Nonn & Rempe, Phys. Rev. Lett. 81, 5705 (1998); [Macdougall, Singleton & Vagenas, Phys. Lett. A 379, 1689 (2015)](https://arxiv.org/abs/1505.01510)<br>▷ Watch on the site: [Narrow slits a = 2λ: diffraction to large angles, the paraxial theory fails](https://ildar-idrisov.github.io/lfphys/run.html?rec=r12_double_slit_2d/narrow) · [Path mark: the spin in slit B turned by 180°: the fringes almost fade, the trajectories cross the axis](https://ildar-idrisov.github.io/lfphys/run.html?rec=r12_double_slit_2d/mark180)<br>Scenarios in the player: 7<br>Same topic at other levels: [u32 · The double-slit experiment](visualizations/u32_double_slit/README.md) (University); [s38 · Interference, diffraction and polarisation of light](visualizations/s38_wave_optics/README.md) (School) |
| <a href="docs/images/r13_arrival_times_2d.jpg"><img src="docs/images/r13_arrival_times_2d.jpg" width="300" alt="r13: Particle arrival time: the rules in 2-D"></a> | **[r13 · Particle arrival time: the rules in 2-D](visualizations/r13_arrival_times_2d/README.md)**<br>Several rules of the arrival time on one run: they agree far from the source and diverge near it.<br>*Question:* When does a particle arrive at a detector? Where do the rules of the arrival time agree, and where do they diverge: near the source, for a train of packets, under backflow, behind two slits? · **Status: hypothesis**<br>*Prior art:* [Ayatollah Rafsanjani et al., Commun. Phys. 6, 195 (2023)](https://arxiv.org/abs/2301.02641); [Das & Struyve, Phys. Rev. A 104, 042214 (2021)](https://arxiv.org/abs/2105.14744); [Das, Deckert, Kellers, Krekels & Struyve, Ann. Phys. 479, 170054 (2025)](https://arxiv.org/abs/2211.13362); [Cavendish & Das, Phys. Rev. A 112, 062217 (2025)](https://journals.aps.org/pra/abstract/10.1103/332p-4nl1); [Jozani & Tumulka, Phys. Rev. Research 8, 033072 (2026)](https://arxiv.org/abs/2603.22044); [Paterek & Goussev, Phys. Rev. Lett. 136, 090202 (2026)](https://arxiv.org/abs/2511.10155)<br>▷ Watch on the site: [One packet: far from the source all the rules almost agree](https://ildar-idrisov.github.io/lfphys/run.html?rec=r13_arrival_times_2d/gauss) · [Close to the source (σz = 1λ, L = 5λ): the rules diverge](https://ildar-idrisov.github.io/lfphys/run.html?rec=r13_arrival_times_2d/near)<br>Scenarios in the player: 5 |

<details>
<summary>8 planned</summary>

**The theory of relativity** · 1

* R07 · The Thomas–Wigner rotation per rapidity budget · *hypothesis*

**Quantum physics** · 6

* R02 · A delayed which-path mark and its erasure with massive particles in a spatial double slit · *hypothesis*. Already there at another level: [u32 · The double-slit experiment](visualizations/u32_double_slit/README.md) (University)
* R04 · Telling the arrival-time rules apart behind a real plate · *hypothesis*
* R05 · The pulsed scalar (electric) Aharonov–Bohm effect: numerics for an experiment's design · *hypothesis*. Already there at another level: [u32 · The double-slit experiment](visualizations/u32_double_slit/README.md) (University)
* R06 · The recoiling slit (Einstein–Bohr) as an exact two-body problem · *hypothesis*
* R08 · A graded which-path mark and the crossing of Bohm trajectories · *hypothesis*. Already there at another level: [u32 · The double-slit experiment](visualizations/u32_double_slit/README.md) (University)
* R09 · A time-modulated slit · *hypothesis*. Already there at another level: [u32 · The double-slit experiment](visualizations/u32_double_slit/README.md) (University)

**Astrophysics and cosmology** · 1

* R10 · Non-Kerr photon rings: a reproduction benchmark · *hypothesis*. Already there at another level: [u42 · The shadow of a Kerr black hole and its photon rings](visualizations/u42_kerr_shadow/README.md) (University)

</details>

### Laboratories

Free benches: build a scene, and the engine computes it live.

*Runs only with a local server* ([Quick start](#quick-start)).

**Liquids and gases** · 1

| | |
|---|---|
| <a href="docs/images/p04_fluids.jpg"><img src="docs/images/p04_fluids.jpg" width="300" alt="p04: Fluids"></a> | **[p04 · Fluids](visualizations/p04_fluids/README.md)**<br>Build a flow past bodies and wings and watch the vortices, the lift and the drag.<br>Scenarios in the player: 7 |

**Heat and molecular physics** · 1

| | |
|---|---|
| <a href="docs/images/p03_molecules.jpg"><img src="docs/images/p03_molecules.jpg" width="300" alt="p03: Particles and molecules"></a> | **[p03 · Particles and molecules](visualizations/p03_molecules/README.md)**<br>Build matter from atoms and watch temperature, pressure and phases arise.<br>Scenarios in the player: 6 |

**Quantum physics** · 1

| | |
|---|---|
| <a href="docs/images/p02_quantum.jpg"><img src="docs/images/p02_quantum.jpg" width="300" alt="p02: Quantum particles"></a> | **[p02 · Quantum particles](visualizations/p02_quantum/README.md)**<br>Build an experiment of wave packets, barriers, slits and fields and watch the wave.<br>Scenarios in the player: 7 |

**Astrophysics and cosmology** · 1

| | |
|---|---|
| <a href="docs/images/p01_gravity.jpg"><img src="docs/images/p01_gravity.jpg" width="300" alt="p01: Space and gravity"></a> | **[p01 · Space and gravity](visualizations/p01_gravity/README.md)**<br>Build a system of stars, planets and black holes and watch gravity move it.<br>Scenarios in the player: 7<br>Same topic at other levels: [u34 · Orbits and clocks: general relativity and Newton](visualizations/u34_orbits/README.md) (University); [s11 · Gravitation and satellites: Newton's cannon and the first cosmic velocity](visualizations/s11_satellites/README.md) (School) |

*Planned benches:*

* p05 · Optics and waves: sources, slits, lenses, mirrors, gratings, screens (batch B9)
* p06 · Electricity and magnetism: charges, currents, magnets, conductors; fields and radiation (batch B9)
* p07 · Relativity: observers, clocks, rods, rockets: what each of them sees (batch B9)

<!-- END generated -->

In a laboratory the scene is not prepared: you build it from a palette, change it at any moment, and the world computes
what follows in real time. The start page's **Laboratories** opens them; each starts from a scenario (**▶ Begin**) or
from a scene file saved earlier (**📂 From a scene file…**). The laboratories need a running server: the public site
shows them greyed out.

* **Palette and objects**: add bodies, packets, atoms, walls, obstacles, detectors and probes at the current moment;
  copy or delete them; the inspector changes an object's parameters live and shows its computed state.
* **Live laws**: the laws the engine can change at the current moment (a viscosity, a time step, an interaction model,
  the grid) change at once; other laws start a new world, which can take the scene and its state along.
* **Drag and throw**: drag an object to move it; Shift-drag throws it with the speed of your hand.
* **Instruments**: every measurable quantity with its value at the history cursor; tick one to plot it over the
  record, export to CSV.
* **Parameter sweeps**: the same experiment from the current moment repeated for a list of values of a law or an
  object's parameter, in a separate process; a table, a plot and a CSV.
* **Scene files and recording**: save a scene to a file and start from it; the record keeps the last 10 minutes of
  computing (at most 1 GB), or everything from the moment you press "● Keep the record".
* Conservation laws are checked as the world runs.

## What is computed and how it is checked

* **Layers.** The engine's core holds established physics only; approximations, interpretations, phenomenological
  models and declared alternatives sit outside it, each stating where it disagrees with the core
  ([`lfphys/LAYERS.md`](lfphys/LAYERS.md)). Every module carries a passport (layer, statement, validity, basis,
  conflicts); the player's panel "Physics of this world" lists the modules a world uses, inside and outside the core.
* **Computed, not drawn.** Every visible consequence comes from the run's own computation; closed forms of the known
  theory appear only as references in the checks. Consequences appear when the world's time reaches them.
* **Checks in every run.** The panel "Checks: computed ↔ reference" shows each quantity computed in the run next to its
  reference (✓ or ✗): a closed form, an independent method or a measured value. A world with a changed law is flagged
  "MODIFIED PHYSICS: …" in the player's top bar, an approximation "APPROXIMATION: …".
* **Tests.** About 1,600 test functions: each engine function against a closed form or a second method, with
  certified interval references (Arb ball arithmetic) for key quantities; each visualization and the server.
* **Reviews.** New physics is reviewed by a reviewer other than its author, and each finding is answered in a
  response: fixed, rejected with a reason, or deferred to `STATUS.md`. The 55 processed reviews so far are internal
  (run within the project) and are kept with their responses in [`reviews/archive/`](reviews/archive/).
* **Third-party libraries, for comparison only.** 2,961 comparisons with CRunDec (rundec), KerrGeoPy, tmm, QuTiP,
  Astropy and miepython: no failures, 19 known disagreements recorded with their numbers
  ([`lfphys/tests/external/RESULTS.md`](lfphys/tests/external/RESULTS.md)); a one-off comparison with the FDTD solver
  Meep ([`lfphys/sources/comparison_2026-11-04_meep.md`](lfphys/sources/comparison_2026-11-04_meep.md)).

This is a research tool: the tests check the stated cases within the stated ranges, not every problem. Open problems
are listed in [`STATUS.md`](STATUS.md).

## Coverage and roadmap

The collection is strongest in optics, quantum physics and relativity, where it reaches from school topics to research
questions. The first half of a school course has no demonstrations yet. The main gaps, in order of their weight in
school and university courses, and what the engine already has for them:

| section | now | main gaps | already in the engine |
|---|---|---|---|
| mechanics | orbits (p01, u34) | kinematics and projectiles, Newton's laws with friction, energy, collisions, rotation | exact elastic collisions of disks and spheres (`core.md.hard`), N bodies with mergers (`core.gravity.nbody`); rigid bodies need a new module |
| oscillations and waves | diffraction (u32, u38, r12), the quantum oscillator (u33), the electrical oscillating circuit and resonance (s46) | pendulum and spring, mechanical damped and driven oscillations; standing waves, sound, the Doppler effect | a 2-D/3-D Maxwell solver (`core.em.fdtd`, used by r14) |
| electricity and magnetism | DC and AC circuits, the transformer (s24, s25, s26, s27, s32, s46, u45, u46, r14) | field lines and potential, the capacitor's field, fields of currents, induction | lumped circuits with real parts and meters (`theories.approx.circuits`, `theories.models.circuit_devices`, `circuit_parts`, `instruments_electric`), 3-D magnetostatics (`core.em.magnetostatics`); fields and radiation of moving point charges (`core.em.charges`, not yet used); a laboratory is planned (`lfphys/PLAN.md` P15.5) |
| optics | u32, u35, u38, u43, u44, s36 | mirrors, prisms, gratings, polarisation | exact rays through lenses (`core.optics.rays`), Snell's law and ray-transfer matrices (`theories.approx.ray_optics`); a laboratory is planned (P15.2) |
| thermal physics | p03 | named gas-law and heat-engine scenarios with a P–V plot | the piston, heat baths, heat and work counters and sweeps of p03 |
| relativity | u31, u34, r11, u39, u42, p01 | time dilation and the twin paradox, spacetime diagrams, relativistic collisions | `core.relativity`, `core.worldlines`, `core.lorentz`; a laboratory is planned (P15.6) |
| quantum and atomic physics | u32, u33, u37, r12, r13, u40, p02 | the photoelectric effect, Compton scattering, black-body spectrum, line spectra, Stern–Gerlach, Rabi oscillations | Compton scattering (`core.quantum.compton`), the two-level atom (`core.quantum.two_level`), both not yet used; Planck's law, hydrogen levels and dipole matrix elements |
| nuclear physics | none | decay and half-life, binding energy, fission and fusion | none |
| astrophysics and cosmology | u31, u42, p01 | the Hubble law and the expansion history | the FLRW background with Planck 2018 parameters (`core.cosmology.flrw`), not yet used |

Where a module exists, a demonstration still has to be designed, built, tested and reviewed; the order of the work is
the author's decision. Plans: [`lfphys/PLAN.md`](lfphys/PLAN.md); open items: [`STATUS.md`](STATUS.md).

## Documentation

* [`visualizations/README.md`](visualizations/README.md): the guide to the server and the player, every world and its
  controls.
* Each world's README, with its model, checks, approximations and tests: u31–u44, r11–r13 and p01–p04, linked in the
  tables above.
* [`visualizations/RULES.md`](visualizations/RULES.md): the rules every visualization follows (physics, causality,
  modified laws, the 3-D environment, the laboratories, the interface's languages, the audiences, the recordings and
  the site) and the server's API; [`visualizations/site/README.md`](visualizations/site/README.md): the recorder and
  the public site's build.
* [`lfphys/README.md`](lfphys/README.md): the engine's catalogue of modules, CPU and GPU, certified references;
  [`lfphys/LAYERS.md`](lfphys/LAYERS.md): the layers; [`lfphys/PLAN.md`](lfphys/PLAN.md): the development plan.
* [`STATUS.md`](STATUS.md): open problems and plans. [`reviews/`](reviews/README.md): the reviews and their
  responses. [`AGENTS.md`](AGENTS.md): the rules for work in this repository. [`LANGUAGES.md`](LANGUAGES.md): the
  project's languages.

## Licence and citation

In short:
* **Allowed:** study, teaching, and academic and research use, free of charge, by individuals, schools, universities
  and other noncommercial institutions.
* **Required:** credit lfphys whenever you use it in public, and cite it in publications. Anything public that uses
  lfphys — a screenshot, image or video of its runs, or teaching materials, a website, a presentation, a video or a post
  that includes them — carries the line `lfphys — Ildar Idrisov — https://github.com/ildar-idrisov/lfphys` (the site's
  address will do too; in a lesson, once on the material you show or hand out; showing lfphys running is enough by
  itself). A scholarly publication of results obtained with lfphys cites it with its version instead
  ([`CITATION.cff`](CITATION.cff); the player shows the version on its page "Licence"; images reproduced there are
  credited "Ildar Idrisov, lfphys &lt;version&gt;"). The site's materials (recordings, posters, worksheets) are under
  CC BY-NC-SA 4.0: credit them with the same line and that licence, mark your changes, and share adapted copies under
  the same licence. Keep the author's notices when you share lfphys or its documentation.
* **Not allowed:** commercial use — of the code, by anyone, without a separate written agreement; of the documentation
  and the site's materials, as CC BY-NC-SA 4.0 defines it ([`COMMERCIAL.md`](COMMERCIAL.md)); and using the name
  lfphys as, or as part of, the name of your own product, service, course or site, or so that it seems to come from or
  be endorsed by the project (saying that you use lfphys is fine).
* **At your own risk:** lfphys is a research tool provided as is, without any warranty. You use it and its results at
  your own risk; the author is not liable for any consequences ([`LICENSE.md`](LICENSE.md) §8).

The full terms: the code under the [lfphys Research Licence 1.0](LICENSE.md), text of 14 November 2026
(source-available, not open source); the documentation, the author's figures and the materials of the public site under
CC BY-NC-SA 4.0 ([`LICENSE-DOCS.txt`](LICENSE-DOCS.txt)), with additional permissions for scholarly publications
([`PUBLICATIONS.md`](PUBLICATIONS.md)); third-party components under their own licences ([`NOTICE`](NOTICE)).
Contributions: [`CONTRIBUTING.md`](CONTRIBUTING.md) and [`CLA.md`](CLA.md).

Questions and commercial use: [idrisov.sci@gmail.com](mailto:idrisov.sci@gmail.com).

Copyright (c) 2026 Ildar Idrisov.
