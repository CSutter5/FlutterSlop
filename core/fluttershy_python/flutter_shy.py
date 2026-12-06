# FlutterShy Python Port - Main Flutter Analysis
# Ported from FlutterShySuper.m in the original FlutterShy MATLAB Suite

import numpy as np
from .atmos import atmos
from .calculate_fin_properties import calculate_fin_properties
from .kearns_supersonic import kearns_supersonic
from .tr496_tr685 import tr496_tr685
from scipy.special import hankel2


def flutter_shy(parameters):
    """
    Main FlutterShy flutter analysis function.
    
    Performs supersonic and subsonic flutter analysis for a fin,
    following the same logic as FlutterShySuper.m from the original suite.
    
    Parameters (dict):
        c           : fin average chord, ft
        m           : mass per unit span, slug / ft
        x_bar       : chord-normalized distance from c.g. to elastic axis, % chord
        r_bar       : chord-normalized radius of gyration, % chord
        freq_h      : bending frequency, rad/s
        freq_alpha  : torsion frequency, rad/s
        a_h         : location of elastic axis behind mid-chord / semichord, unitless
        g_h         : plunge damping coefficient, unitless
        g_alpha     : pitch damping coefficient, unitless
        mach        - Mach number vector, unitless
        b           - semi-chord, ft
        machGate    - Mach number gate, unitless
        invkstepsize - size of difference between discrete points of 1/k
        invkMax     - maximum value of 1/k to calculate to
        subsonicCorrection - 'none', 'tr685', 'mat1', 'mat2', 'kearns'
        rho         - air density, slug/ft^3
        a           - speed of sound, ft/s
        Velocity    - velocity vector, ft/s
    
    Returns:
        FlutterShyResults dict with:
            M_f_sub   - subsonic Mach numbers
            V_f       - flutter velocities, ft/s
            M_f       - flutter Mach numbers
            fs_flutter - flutter factor of safety
            V_f2      - flutter velocities (velocity > 50 ft/s)
    """
    # --- Extract parameters ---
    mu = np.atleast_1d(parameters['mu'])
    r_bar = np.atleast_1d(parameters['r_bar'])
    Mach = np.atleast_1d(parameters['mach'])
    x_bar = np.atleast_1d(parameters['x_bar'])
    a_h = np.atleast_1d(parameters.get('a_h', 0.0))
    b = np.atleast_1d(parameters['b'])
    freq_h = np.atleast_1d(parameters['freq_h'])
    freq_alpha = np.atleast_1d(parameters['freq_alpha'])
    g_h = np.atleast_1d(parameters['g_h'])
    g_alpha = np.atleast_1d(parameters['g_alpha'])
    machGate = parameters.get('machGate', 1.01)
    invkstepsize = parameters.get('invkstepsize', 0.0001)
    invkMax = parameters.get('invkMax', 8)
    subsonicCorrection = parameters.get('subsonicCorrection', 'none')
    rho = np.atleast_1d(parameters.get('rho', 0.0023769))
    a_speed = np.atleast_1d(parameters.get('a', 1116.45))
    Velocity = np.atleast_1d(parameters.get('Velocity', np.logspace(0, 3, 100)))
    
    n_mu = len(mu)
    n_vel = len(Velocity)
    
    # --- Supersonic flutter velocity (Kearns method) ---
    V_f_sup = kearns_supersonic(mu, r_bar, Mach, x_bar, b, freq_h, freq_alpha, machGate)
    
    # --- Subsonic flutter velocity (Theodorsen function via TR496/TR685) ---
    invkrange = [invkstepsize, invkMax]
    n_invk = int(np.ceil(((invkrange[1] - invkrange[0]) / invkstepsize)) + 1)
    invk = np.linspace(invkrange[0], invkrange[1], n_invk)
    k = 1.0 / invk
    
    H1_2 = hankel2(1, k)
    H0_2 = hankel2(0, k)
    Ch_k = H1_2 / (H1_2 + 1j * H0_2)
    
    F = np.real(Ch_k)
    G = np.imag(Ch_k)
    G2_k = 2 * G / k
    
    # Compute V_f_sub for each mu value (same as MATLAB loop)
    V_f_sub = np.zeros(n_mu)
    
    for j in range(n_mu):
        mu_j = mu[j]
        V_f_sub_j = tr496_tr685(
            freq_alpha[j], freq_h[j], a_h[j], x_bar[j], r_bar[j], b[j],
            mu_j, F, g_h[j], g_alpha[j], k, G2_k, invk
        )
        # Apply Mach gate: V_f_sub(j) = V_f_sub(j) .*(Mach(j)<=machGate)
        if len(Mach) > j:
            V_f_sub_j = V_f_sub_j * (Mach[j] <= machGate)
        else:
            V_f_sub_j = V_f_sub_j * (Mach[0] <= machGate)
        V_f_sub[j] = V_f_sub_j
    
    # M_f_sub1 = V_f_sub ./ a  (use the full speed-of-sound vector)
    a_arr = np.broadcast_to(a_speed, V_f_sub.shape)
    M_f_sub1 = V_f_sub / a_arr
    
    # Subsonic correction options
    if subsonicCorrection == 'none':
        M_f_sub = M_f_sub1.copy()
    elif subsonicCorrection == 'tr685':
        with np.errstate(invalid='ignore'):
            M_f_sub = np.sqrt(M_f_sub1**2 * (np.sqrt(np.maximum(0, 1 - (M_f_sub1**4 / 4))) - (M_f_sub1**2 / 2)))
    elif subsonicCorrection == 'mat1':
        M_f_sub = np.sqrt(M_f_sub1**2 * (np.sqrt(4 + M_f_sub1**4) - M_f_sub1**2)) / np.sqrt(2)
    elif subsonicCorrection == 'mat2':
        term1 = np.sqrt(M_f_sub1**2 * (np.sqrt(4 + M_f_sub1**4) - M_f_sub1**2)) / np.sqrt(2)
        term2 = np.sqrt(np.maximum(0, M_f_sub1**2 * (np.sqrt(np.maximum(0, 1 - M_f_sub1**4 / 4)) - M_f_sub1**2 / 2)))
        M_f_sub = term1 * (M_f_sub1 >= 1) + term2 * (M_f_sub1 < 1)
    elif subsonicCorrection == 'kearns':
        M_f_sub = np.zeros_like(M_f_sub1)
        for j in range(n_mu):
            M_f_sub[j] = kearns_supersonic(mu[j], r_bar[j], M_f_sub1[j] if len(M_f_sub1) > j else M_f_sub1[0],
                                           x_bar[j], b[j], freq_h[j], freq_alpha[j], machGate) / a_arr[j]
    
    V_f_sub = M_f_sub * a_arr
    M_f_sup = V_f_sup / a_arr
    
    # Combine subsonic and supersonic
    V_f = V_f_sub + V_f_sup
    M_f = M_f_sub + M_f_sup
    
    # Factor of safety: fs_flutter = (V_f ./ abs(Velocity)) .* (Velocity > 50)
    fs_flutter = np.zeros(n_vel)
    V_f2 = np.zeros(n_vel)
    for i in range(n_vel):
        if Velocity[i] > 50:
            vf_val = V_f[i % n_mu] if n_mu > 1 else V_f[0]
            fs_flutter[i] = vf_val / abs(Velocity[i])
            V_f2[i] = vf_val
        else:
            fs_flutter[i] = np.nan
            V_f2[i] = np.nan
    
    FlutterShyResults = {}
    FlutterShyResults['M_f_sub'] = M_f_sub
    FlutterShyResults['V_f'] = V_f
    FlutterShyResults['M_f'] = M_f
    FlutterShyResults['fs_flutter'] = fs_flutter
    FlutterShyResults['V_f2'] = V_f2
    
    return FlutterShyResults
