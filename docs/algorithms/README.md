# Implemented algorithms and provenance

## SPK and time

jplephem 2.24 evaluates SPK Type 2 Chebyshev position/analytic derivative and Type 3 position/velocity. Aria resolves each target's highest-precedence covering segment recursively through its centre chain. The algorithm follows the [NAIF SPK required reading](https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/req/spk.html), including fallback on earlier segments. Dates are passed as split TDB JDs. Type 3 stored km/s becomes km/day.

ERFA provides UTC→TAI→TT, TT↔TDB (geocentric dtdb), UT1 conversion and IAU standards rotations. See [ERFA source routines](https://github.com/liberfa/erfa/tree/master/src) `utctai`, `taitt`, `dtdb`, `pnm06a`, `ecm06`, `c2t06a`, `gst06a`. ERFA is derived from SOFA with its documented independent terms. Aria retains their notices. Non-strict delta-T polynomials are transcribed from [NASA's Espenak/Meeus publication](https://eclipse.gsfc.nasa.gov/SEcat5/deltatpoly.html), restricted to 1900–2149; they are not modern EOP predictions.

## Apparent positions and rates

From observer state o(t), iterate τ = |r(t−τ)−o(t)|/c, c = 299792.458 km/s, with at most 12 iterations and 1e−12-day change tolerance. Source padding covers retarded time and derivative offsets. Deflection uses ERFA `ld` with finite source/deflector geometry for Sun, Jupiter and Saturn and bounded closest light-path approach. Its fixed dlim values are 1e−6, 3e−9 and 3e−10 respectively. For unit ray p, deflector-to-observer e, deflector-to-source q, the added unit vector is (2GM/(c²r max(q·(q+e),dlim))) [(p·q)e−(p·e)q]. The limiter defines the alignment convention, including non-observable rays through a body; no physical imaging claim is made there. Aberration uses ERFA `ab`, observer barycentric velocity/c, source unit direction and observer–Sun distance. Atmosphere and planetary-centre corrections are excluded. These conventions are independently compared with [Skyfield's astrometric/apparent pipeline](https://rhodesmill.org/skyfield/positions.html), adapted to the same finite-source deflection limiter by a separately implemented vector equation in `tools/reference/skyfield_match.py`. It does not call ERFA ld or Aria positions. Skyfield still supplies its own light-time, aberration and frame pipeline. Unmodified Skyfield discrepancies near alignment are separately recorded.

For geometric output v, dv/dt from kernel velocities plus dR/dt frame motion, longitude derivative is (x y′ − y x′)/(x²+y²), converted to degrees/day. Apparent correction derivatives use the five-point centred formula [f(−2h)−8f(−h)+8f(h)−f(2h)]/(12h), h=0.001 TT day, on circular offsets about the central longitude. The step and truncation error are checked against independent Skyfield differences with another step. This numerical derivative is an explicit implementation choice, not a claim of a fully analytic apparent-state derivative.

## Chart geometry

These formulas are Aria's independent spherical derivation, not a translation of a third-party astrology engine. Set θ = GST06A(TT,UT1)+east longitude, φ=geodetic latitude, ε=true obliquity. In true equatorial axes use zenith z=(cosφ cosθ, cosφ sinθ, sinφ), east e=(−sinθ,cosθ,0), ecliptic normal n=(0,−sinε,cosε). ASC is the direction z×n selected by positive dot with e; MC is e×n selected toward the upper meridian. Rotate to ecliptic axes and apply atan2. Aria's closed-form equations are independently tested against this vector-plane construction using Skyfield's sidereal time and obliquity. DSC=ASC+180°, IC=MC+180°. Degenerate norms/east orientation and poles are rejected.

Equal cusps: c[k]=(ASC+30k) mod360. Whole-sign cusps: c[k]=(30 floor(ASC/30)+30k) mod360, k=0..11. House assignment uses circular intervals [c[k],c[k+1]); sign index=floor(λ/30). Aspect separation is |wrap180(λa−λb)|; orb is |separation−angle|. Applying iff residual×residual derivative<0; separating iff >0; near exactness or low rate gives indeterminate.

## Lunar points (RM-002/002)

Five calculated points are returned through the optional `points` request field: `north_node_mean`, `south_node_mean`, `north_node_true`, `south_node_true` and `black_moon_lilith_mean`. They are definitions, not observed bodies: there is no light-time, deflection, aberration, parallax, NAIF target, distance or ICRS vector.

**Mean node (`mean-node-iers2003-v1`) and mean apogee (`mean-apogee-iers2003-v1`).** ERFA `faom03`, `fal03` and `faf03` give the IERS Conventions 2003 lunar fundamental arguments Ω, l and F (Simon et al. 1994, *Astron. Astrophys.* 282, 663; IERS Conventions 2010 eq. 5.43), with t in Julian centuries of TDB. Ω is the mean node. Since F = L − Ω, the mean longitude of perigee is ϖ = (F + Ω) − l, and the mean apogee is ϖ + 180°. Both are longitudes on the mean ecliptic from the mean equinox of date. Aria forms the unit vector (cos λ, sin λ, 0) in that frame, maps it to ICRS with the transpose of ERFA `ecm06`, and then applies the engine's own output-frame rotation. Nutation is therefore never added by hand. In `mean_ecliptic_of_date` the latitude is zero by definition.

**True node (`true-node-osculating-geocentric-v1`).** From the geometric DE geocentric Moon state (Moon minus Earth, TDB, ICRS), h = r × v is rotated into the requested ecliptic frame. The ascending node direction is ẑ × h = (−h_y, h_x, 0), so λ = atan2(h_x, −h_y) and the latitude is zero. Only the direction of h is used, so no gravitational parameter enters. The definition is the instantaneous osculating node of a perturbed orbit; it is not a smoothed or interpolated node.

**South nodes (`south-node-mean-v1`, `south-node-true-v1`).** Exact antipodes of the corresponding north node: λ + 180°, mirrored latitude, identical rate.

**Rates.** The five-point centred difference over ±0.002 TT day (h = 0.001 day) of the complete definition, including frame rotation, on circular offsets. Measured agreement: mean points against the analytic IERS polynomial derivative within 1e−7 °/day, which is dominated by rounding in the large polynomial arguments; true node against an independent two-point difference within 5e−7 °/day.

**Independent references.** `tools/datasets/qualify_points.py` compares the engine with a second implementation of the IERS 2010 polynomials written from the published text, and with a true-node implementation that reads the SPK through jplephem without the engine's kernel class. It also compares with 224 frozen JPL Horizons osculating-element cases (`data/fixtures/horizons/lunar-nodes/`, acquired by `tools/datasets/acquire_lunar_node_fixtures.py`) in Horizons' own J2000 ecliptic (ICRF X-axis, IAU76 obliquity 84381.448″). This convention differs from the engine's IAU 2006 `ecliptic_j2000`; at the Moon's inclination of about 5°, the difference reaches about 0.47″ in the node and is reported as a convention diagnostic, not a defect. Meeus (*Astronomical Algorithms*, 2nd ed., chapters 47 and 50) mean-node and mean-perigee polynomials come from a different lunar theory; their differences are reported, never gated.

## Chart points (RM-002/004)

Eight observer-dependent points are returned by `chart()` when requested in `points`. They are
defined only in `true_ecliptic_of_date`, with `point_origin: "observer"`.

**Angles (`angle-horizon-ecliptic-v1`).** `asc`, `mc`, `dsc` and `ic` are the existing chart
geometry above, now with signed rates. They agree with the textbook closed forms
ASC = atan2(cos θ, −(sin ε tan φ + cos ε sin θ)) (rising point selected explicitly) and
MC = atan2(sin θ, cos θ cos ε) to about 2e−13°.

**Vertex (`vertex-prime-vertical-west-v1`) and Antivertex.** In true equatorial axes the prime
vertical's pole is the north point n = (−sinφ cosθ, −sinφ sinθ, cosφ), and the ecliptic pole is
k = (0, −sinε, cosε). d = n × k is the intersection line; the Vertex is the western branch
(d·e < 0 for the east point e = (−sinθ, cosθ, 0)), rotated to ecliptic longitude. It is
undefined at the poles, when the prime vertical coincides with the ecliptic, or when the
ecliptic passes through the zenith (`HOUSE_UNDEFINED`). It is verified against the independent
identity Vertex = ASC(same-sign co-latitude, θ + 180°) to about 1e−13°. The Antivertex is the
exact antipode.

**Sect (`sect-solar-altitude-v1`).** h = asin(sinφ sinδ + cosφ cosδ cos(θ − α)), from the
chart's Sun right ascension and declination (true equator of date, in the request's apparent or
geometric mode). There is no refraction, parallax or semidiameter. Day if h > 0. Compared with
Skyfield's airless topocentric solar altitude, h differs by at most 0.0025°, consistent with
solar parallax.

**Part of Fortune (`fortune-sect-v1`, `fortune-day-formula-v1`).** Day: ASC + Moon − Sun; night:
ASC + Sun − Moon. The `part_of_fortune_day` variant always uses the day formula. The Sun and
Moon come from the chart's own positions; they are computed internally if they were not
requested. The rate is the same linear combination of rates within the current sect. Fortune
jumps where the sect changes, and its rate is not defined there.

**Rates.** A five-point centred difference with h = 0.00001 day (0.864 s), shifting UT1 with TT.
The angles move about 1,000 times faster than planets; near the polar circles the Ascendant can
exceed 10,000 °/day. There, the planet pipeline's 0.001-day step had a truncation error of
0.0017 °/day, which the finer step reduces to about 1e−7 °/day. Measured agreement with an
independent 0.0864 s central difference is within 6e−5 °/day.

## Event search

Sample at no more than min(request step,0.25)/4 days. Locate relative-longitude rate sign changes with bounded bisection and subdivide longitude brackets at those extrema. Unwrap each local phase continuously; enumerate 30° ingress targets or both branches of aspect angle; refine each crossing by bisection. Add exact/near-tolerance endpoints and recognised grazing aspect extrema; deduplicate. Report residual, iterations, bracket width and slope conditioning. Bisection is bounded by machine resolution and configured iteration limits.

Seeded grids, denser independently scanned Skyfield functions and SciPy Brent refinement test physical-event completeness in declared windows. This procedure cannot formally exclude arbitrarily many oscillations hidden within a scan cell; it is qualified empirically for the supported bodies, not as a universal root-finding theorem. Synthetic regressions test wrap, recrossing, tangency, budget and cancellation behaviour.
