#!/usr/bin/env python3
"""
Fin bending and torsion frequency estimates.

Two models are provided:

  simple   - uniform cantilever formulas using the average chord
  transfer - variable-property transfer matrix for bending and a Rayleigh
             quotient for torsion, with an optional root rotational spring

The transfer model uses a rectangular section approximation:
    I(y) = c(y) t^3 / 12
    J(y) = c(y) t^3 / 3
    m(y) = rho c(y) t
    I_alpha(y) = rho c(y) t (c(y)^2 + t^2) / 12

All inputs are SI: metres, Pa, kg/m^3, N*m/rad, rad/s.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np
from scipy.optimize import brentq


@dataclass
class JointProperties:
    """Simplified Roark-style root joint properties.

    For a bolted joint, the rotational stiffness is approximated by summing
    the axial stiffness of the bolts times the square of their moment arm:

        k_theta = sum(k_bolt * r_i^2)

    For a bonded joint, the shear stiffness of the bond layer is used:

        k_theta ~ G_bond * A_bond * r^2 / t_bond
    """

    bolt_count: int = 0
    bolt_diameter_m: float = 0.0
    grip_length_m: float = 0.0
    bolt_modulus_pa: float = 200.0e9
    bolt_circle_radius_m: float = 0.0

    bonded_area_m2: float = 0.0
    bond_shear_modulus_pa: float = 1.0e9
    bond_thickness_m: float = 0.001


def estimate_root_spring_stiffness(fin_props: dict, joint: Optional[JointProperties]) -> float:
    """Estimate the fin-root rotational spring stiffness in N*m/rad.

    Returns a rigid value when no joint data is supplied.
    """
    if joint is None:
        return 1.0e12

    r = joint.bolt_circle_radius_m
    if r <= 0.0:
        r = 0.25 * float(fin_props["cr"])

    if joint.bolt_count > 0 and joint.bolt_diameter_m > 0.0 and joint.grip_length_m > 0.0:
        area = np.pi * (0.5 * joint.bolt_diameter_m) ** 2
        k_bolt = joint.bolt_modulus_pa * area / joint.grip_length_m
        return float(joint.bolt_count * k_bolt * r * r)

    if joint.bonded_area_m2 > 0.0 and joint.bond_thickness_m > 0.0:
        return float(
            joint.bond_shear_modulus_pa
            * joint.bonded_area_m2
            * r
            * r
            / joint.bond_thickness_m
        )

    return 1.0e12


def _chord_at(fin_props: dict, y: float) -> float:
    cr = float(fin_props["cr"])
    ct = float(fin_props["ct"])
    span = float(fin_props["span"])
    return cr + (ct - cr) * y / span


def _section(fin_props: dict, y: float, e_mod: float, g_mod: float, rho: float):
    c = _chord_at(fin_props, y)
    t = float(fin_props["thickness"])
    i = c * t**3 / 12.0
    j = c * t**3 / 3.0
    m = rho * c * t
    ip = c * t * (c * c + t * t) / 12.0
    i_alpha = rho * ip
    return e_mod * i, g_mod * j, m, i_alpha


def simple_frequencies(
    fin_props: dict,
    e_mod: float,
    g_mod: float,
    rho: float,
) -> tuple[float, float]:
    """Uniform cantilever formulas using the average chord."""
    cr = float(fin_props["cr"])
    ct = float(fin_props["ct"])
    span = float(fin_props["span"])
    t = float(fin_props["thickness"])
    c = 0.5 * (cr + ct)

    i = c * t**3 / 12.0
    j = c * t**3 / 3.0
    m = rho * c * t
    ip = c * t * (c * c + t * t) / 12.0
    i_alpha = rho * ip

    beta1 = 1.87510407
    freq_h = beta1**2 * np.sqrt(e_mod * i / (m * span**4))
    freq_alpha = (np.pi / (2.0 * span)) * np.sqrt(g_mod * j / i_alpha)
    return float(freq_h), float(freq_alpha)


def _field_bending(d: float, ei: float) -> np.ndarray:
    return np.array(
        [
            [1.0, d, d * d / (2.0 * ei), d**3 / (6.0 * ei)],
            [0.0, 1.0, d / ei, d * d / (2.0 * ei)],
            [0.0, 0.0, 1.0, d],
            [0.0, 0.0, 0.0, 1.0],
        ]
    )


def _point_mass(m: float, omega: float) -> np.ndarray:
    return np.array(
        [
            [1.0, 0.0, 0.0, 0.0],
            [0.0, 1.0, 0.0, 0.0],
            [0.0, 0.0, 1.0, 0.0],
            [omega * omega * m, 0.0, 0.0, 1.0],
        ]
    )


def _bending_det(
    omega: float,
    fin_props: dict,
    e_mod: float,
    g_mod: float,
    rho: float,
    n_seg: int,
    k_theta: float,
) -> float:
    span = float(fin_props["span"])
    d = span / n_seg
    transfer = np.eye(4)
    for i in range(n_seg):
        y = (i + 0.5) * d
        ei, _gj, m, _ia = _section(fin_props, y, e_mod, g_mod, rho)
        transfer = _field_bending(d, ei) @ transfer
        transfer = _point_mass(m * d, omega) @ transfer

    root = np.array(
        [
            [0.0, 0.0],
            [1.0, 0.0],
            [k_theta, 0.0],
            [0.0, 1.0],
        ]
    )
    tip = transfer @ root
    return float(np.linalg.det(tip[2:4, :]))


def _first_root(func, lo: float, hi: float, n_scan: int = 1200) -> float:
    xs = np.linspace(lo, hi, n_scan)
    vals = np.array([func(x) for x in xs])
    for i in range(1, len(xs)):
        if np.isfinite(vals[i - 1]) and np.isfinite(vals[i]) and vals[i - 1] * vals[i] < 0:
            return float(brentq(func, xs[i - 1], xs[i]))
    return float("nan")


def bending_frequency_transfer(
    fin_props: dict,
    e_mod: float,
    g_mod: float,
    rho: float,
    root_spring: float,
    n_seg: int = 60,
) -> float:
    fh_simple, _ = simple_frequencies(fin_props, e_mod, g_mod, rho)
    return _first_root(
        lambda w: _bending_det(w, fin_props, e_mod, g_mod, rho, n_seg, root_spring),
        0.1 * fh_simple,
        5.0 * fh_simple,
    )


def torsion_frequency_rayleigh(
    fin_props: dict,
    e_mod: float,
    g_mod: float,
    rho: float,
    n_seg: int = 200,
) -> float:
    span = float(fin_props["span"])
    d = span / n_seg
    num = 0.0
    den = 0.0
    for i in range(n_seg):
        y = (i + 0.5) * d
        _ei, gj, _m, i_alpha = _section(fin_props, y, e_mod, g_mod, rho)
        phi = np.sin(np.pi * y / (2.0 * span))
        dphi = (np.pi / (2.0 * span)) * np.cos(np.pi * y / (2.0 * span))
        num += gj * dphi * dphi * d
        den += i_alpha * phi * phi * d
    return float(np.sqrt(num / den))


def compute_fin_frequencies(
    fin_props: dict,
    e_mod: float,
    g_mod: float,
    rho: float,
    model: str = "simple",
    root_spring: Optional[float] = None,
    joint: Optional[JointProperties] = None,
) -> tuple[float, float]:
    """Return (bending, torsion) frequencies in rad/s."""
    if model == "simple":
        return simple_frequencies(fin_props, e_mod, g_mod, rho)

    if model != "transfer":
        raise ValueError(f"Unknown frequency model: {model}")

    if root_spring is None:
        root_spring = estimate_root_spring_stiffness(fin_props, joint)

    fh = bending_frequency_transfer(fin_props, e_mod, g_mod, rho, root_spring)
    fa = torsion_frequency_rayleigh(fin_props, e_mod, g_mod, rho)
    return fh, fa
