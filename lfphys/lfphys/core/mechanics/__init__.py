# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Classical mechanics of point bodies (plan M1, first scope: the projectile; design
``lfphys/sources/explore_2026-11-14_design.md`` §4).

* ``particle``: a point body in a uniform gravitational field with any declared forces, integrated by DOP853 with
  located events (landing, apex, declared ones), the forces' work carried along (the running energy balance), sampling
  on exact multiples of 1/rate, and the closed forms of the flight in vacuum.
* ``drag``: linear (Stokes) drag of a sphere, its Reynolds number along the path, and the closed forms of a flight
  with linear drag (the landing time from a height by Lambert's W); Basset's history force along a flight by product
  integration and a bound on every history force with a positive kernel below Basset's (``history_bound``).
* ``earth_frame``: the WGS 84 normal gravity and the Coriolis force of the rotating Earth (a declared force), the
  sideways offset of a planar flight.
* ``oscillators`` (AB4): a sphere on a thread or a rod (the plane, spherical and conical pendulum) with the buoyancy,
  the added mass and declared drag laws of the bob and of the suspension, the tension, events and the energy ledger; a
  helical spring with its own mass (the continuum's modes, a chain of masses as the second method), an initial tension,
  a maker's max. load, a support driven by an eccentric, disc dampers, the driven steady state by harmonic balance.
* ``rigid`` (AB4): planar rigid bodies with Coulomb's dry friction: a lever on a pivot (its own mass, the pin's
  friction circle, equilibrium as a band, its motion stopping in the band), ropes over sheaves with their mass, inertia
  and axle friction (the fixed and movable pulley, the block and tackle, the Atwood machine), a block or a cart on an
  incline pulled through a dynamometer's spring (stick and slip as events, the stick-slip cycle's closed form), the
  energy ledger.

A body in a fluid at rest (``Medium``): ``fly`` adds the buoyancy and the added mass.

The quadratic drag with a constant drag coefficient is a model with a fitted parameter and lives outside the core:
``lfphys.theories.models.drag_quadratic`` (it plugs into ``fly`` as a declared force). Constraints and
collisions are later modules of this package (``constraints.py``, ``contact.py``); they will not change ``particle``'s
interface.
"""

from .particle import (G_STANDARD, Body, Event, Flight, Medium, fly, vacuum_apex_height,  # noqa: F401
                       vacuum_landing_time, vacuum_state)
from .drag import (STOKES_RE_MAX, LinearDrag, air, basset_integral, history_bound,  # noqa: F401
                   linear_drag_apex_time, linear_drag_landing_time, linear_drag_state, oseen_error, stokes_drag)
from .earth_frame import (OMEGA_EARTH, WGS84, Coriolis, drop_east_drift, latitude_for_gravity,  # noqa: F401
                          normal_gravity, omega_vector, sideways)
