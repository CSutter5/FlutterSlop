# FlutterShy Python Port - Kearns Supersonic Flutter
# Ported from kearnsSupersonic.m in the original FlutterShy MATLAB Suite

import numpy as np

def kearns_supersonic(mu, r_bar, mach, x_bar, b, freq_h, freq_alpha, machGate):
    """
    Calculate supersonic flutter velocity using Kearns method.
    
    Based on NACA methods and J.P. Kearns, 1962.
    
    Inputs:
        mu        - nondimensional mass ratio, unitless
        r_bar     - chord-normalized radius of gyration, unitless
        mach      - Mach number, unitless (can be vector)
        x_bar     - chord-normalized distance from c.g. to elastic axis, % chord
        b         - semichord length, ft
        freq_h    - bending frequency, rad/s
        freq_alpha- torsion frequency, rad/s
        machGate  - Mach number gate, unitless
    
    Outputs:
        V_f_sup   - supersonic flutter velocity, ft/s
    """
    mu = np.atleast_1d(mu)
    r_bar = np.atleast_1d(r_bar)
    mach = np.atleast_1d(mach)
    x_bar = np.atleast_1d(x_bar)
    b = np.atleast_1d(b)
    freq_h = np.atleast_1d(freq_h)
    freq_alpha = np.atleast_1d(freq_alpha)
    machGate = np.atleast_1d(machGate)
    
    # Broadcast to mach shape
    mu = np.broadcast_to(mu, mach.shape)
    r_bar = np.broadcast_to(r_bar, mach.shape)
    x_bar = np.broadcast_to(x_bar, mach.shape)
    b = np.broadcast_to(b, mach.shape)
    freq_h = np.broadcast_to(freq_h, mach.shape)
    freq_alpha = np.broadcast_to(freq_alpha, mach.shape)
    machGate = np.broadcast_to(machGate, mach.shape)
    
    # MATLAB: sqrt1 = mu .* r_bar.^2 .* sqrt((mach>machGate).*(mach.^2 - 1)) ./ (x_bar .* b);
    term_under_sqrt = (mach > machGate) * (mach**2 - 1)
    term_under_sqrt = np.maximum(0, term_under_sqrt)
    sqrt1 = mu * r_bar**2 * np.sqrt(term_under_sqrt) / (x_bar * b)
    
    sqrt2N = (1 - (freq_h / freq_alpha)**2)**2 + 4 * (x_bar / r_bar)**2 * (freq_h / freq_alpha)**2
    sqrt2D = 2 * (1 + (freq_h / freq_alpha)**2)
    
    V_f_sup = freq_alpha * b * np.sqrt(np.maximum(0, sqrt1 * (sqrt2N / sqrt2D)))
    
    if V_f_sup.size == 1:
        return float(V_f_sup[0])
    return V_f_sup