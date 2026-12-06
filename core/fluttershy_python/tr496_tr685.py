# FlutterShy Python Port - TR496/TR685 Flutter Analysis
# Ported from TR496TR685.m in the original FlutterShy MATLAB Suite
# Based on NACA TR496, NACA TR685, and Y.C. Fung's "An Introduction to the Theory of Aeroelasticity"

import numpy as np


def tr496_tr685(freq_alpha, freq_h, a_h, x_bar, r_bar, b, mu, F, g_h, g_alpha, k, G2_k, invk):
    """
    Calculate flutter velocity based on the sqrt(X) vs 1/k method.
    
    Originally found in NACA TR496 and NACA TR685.
    Also in Y.C. Fung's "An Introduction to the Theory of Aeroelasticity".
    
    Flutter condition is when the real and imaginary portions of sqrt(X)
    plotted against 1/k cross.
    
    All scalar inputs except k, G2_k, invk which are vectors.
    
    Parameters:
        freq_alpha - Natural pitching frequency of fin, rad/s (scalar)
        freq_h     - Natural plunge frequency of fin, rad/s (scalar)
        a_h        - location of elastic axis behind mid-chord / semichord (scalar)
        x_bar      - location of c.g. behind E.A. as ratio of semichord (scalar)
        r_bar      - reduced radius of gyration around E.A. divided by semichord (scalar)
        b          - semichord length, feet (scalar)
        mu         - nondimensional mass ratio, unitless (scalar)
        F          - real part of Theodorsen function, unitless (vector)
        g_h        - plunge damping coefficient, unitless (scalar)
        g_alpha    - pitch damping coefficient, unitless (scalar)
        k          - advance ratio vector, unitless (vector)
        G2_k       - 2*imag(Theodorsen)/k, unitless (vector)
        invk       - 1/k vector, unitless (vector)
    
    Outputs:
        Uf - flutter velocity, ft/s (scalar)
    """
    # Some repeated calculations done here
    freqratiosq = freq_h**2 / freq_alpha**2
    musq = mu**2
    rbarsq = r_bar**2
    mu_rbarsq = mu * rbarsq
    
    # Calculate the determinant elements
    A_R = -(mu + 1) - G2_k
    A_I = 2 * F / k
    B_R = -((mu * x_bar) - a_h) + (A_I / k) - ((0.5 - a_h) * G2_k)
    B_I = (1 / k) * (1 + G2_k + ((0.5 - a_h) * 2 * F))
    D_R = -((mu * x_bar) - a_h) + ((0.5 + a_h) * G2_k)
    D_I = -(0.5 + a_h) * A_I
    E_R = -(mu_rbarsq + a_h**2 + 0.125) + ((0.25 - a_h**2) * G2_k) - ((0.5 + a_h) * A_I / k)
    E_I = (1 / k) * ((0.5 - a_h) - ((0.5 + a_h) * G2_k) - ((0.25 - a_h**2) * 2 * F))
    
    # Calculate the real components of the determinant
    delta_R_A = (1 - g_h * g_alpha) * musq * rbarsq * freqratiosq
    delta_R_B = mu * freqratiosq * (E_R - g_h * E_I) + mu_rbarsq * (A_R - g_alpha * A_I)
    delta_R_C = A_R * E_R - B_R * D_R - A_I * E_I + B_I * D_I
    
    # Calculate the imaginary components of the determinant
    delta_I_A = (g_h + g_alpha) * musq * rbarsq * freqratiosq
    delta_I_B = mu * freqratiosq * (g_h * E_R + E_I) + mu_rbarsq * (A_I + g_alpha * A_R)
    delta_I_C = A_I * E_R - B_R * D_I + A_R * E_I - B_I * D_R
    
    # Calculate the real component roots.  Negative discriminants give
    # complex roots, which MATLAB discards by setting them to NaN.  Do not
    # clamp the discriminant to zero: that fabricates non-physical roots.
    disc_R = delta_R_B**2 - 4.0 * delta_R_A * delta_R_C
    with np.errstate(invalid='ignore', divide='ignore'):
        X_R1 = (-delta_R_B - np.sqrt(disc_R.astype(complex))) / (2.0 * delta_R_A)
        X_R2 = (-delta_R_B + np.sqrt(disc_R.astype(complex))) / (2.0 * delta_R_A)
    X_R1 = np.where(np.abs(np.imag(X_R1)) > 1e-12, np.nan, np.real(X_R1))
    X_R2 = np.where(np.abs(np.imag(X_R2)) > 1e-12, np.nan, np.real(X_R2))

    # Calculate the imaginary component roots.
    disc_I = delta_I_B**2 - 4.0 * delta_I_A * delta_I_C
    with np.errstate(invalid='ignore', divide='ignore'):
        X_I11 = (((-delta_I_B - np.sqrt(disc_I.astype(complex))) / (2.0 * delta_I_A))
                 * (delta_I_A != 0))
        X_I12 = ((-delta_I_C / delta_I_B) * (delta_I_A == 0))
        X_I21 = (((-delta_I_B + np.sqrt(disc_I.astype(complex))) / (2.0 * delta_I_A))
                 * (delta_I_A != 0))
        X_I22 = ((-delta_I_C / delta_I_B) * (delta_I_A == 0))
    X_I11 = np.where(np.isnan(X_I11), 0, X_I11)
    X_I12 = np.where(np.isnan(X_I12), 0, X_I12)
    X_I1 = X_I11 + X_I12
    X_I21 = np.where(np.isnan(X_I21), 0, X_I21)
    X_I22 = np.where(np.isnan(X_I22), 0, X_I22)
    X_I2 = X_I21 + X_I22

    # Calculate sqrt(X) and sanitize bad output.
    with np.errstate(invalid='ignore'):
        rt_X_R1 = np.sqrt(X_R1.astype(complex))
        rt_X_R2 = np.sqrt(X_R2.astype(complex))
        rt_X_I1 = np.sqrt(X_I1.astype(complex))
        rt_X_I2 = np.sqrt(X_I2.astype(complex))
    rt_X_R1 = np.where(np.abs(np.imag(rt_X_R1)) > 1e-12, np.nan, np.real(rt_X_R1))
    rt_X_R2 = np.where(np.abs(np.imag(rt_X_R2)) > 1e-12, np.nan, np.real(rt_X_R2))
    rt_X_I1 = np.where(np.abs(np.imag(rt_X_I1)) > 1e-12, np.nan, np.real(rt_X_I1))
    rt_X_I2 = np.where(np.abs(np.imag(rt_X_I2)) > 1e-12, np.nan, np.real(rt_X_I2))
    
    # Calculate the intercepts of the real and imaginary components
    if np.all(np.isfinite(rt_X_I1)):
        XRatio1 = np.abs(1 - np.abs(rt_X_R1 / rt_X_I1))
        XRatio2 = np.abs(1 - np.abs(rt_X_R2 / rt_X_I1))
    else:
        XRatio1 = np.abs(1 - np.abs(rt_X_R1 / rt_X_I2))
        XRatio2 = np.abs(1 - np.abs(rt_X_R2 / rt_X_I2))
    
    # Handle NaN and Inf
    XRatio1 = np.nan_to_num(XRatio1, nan=1.0, posinf=1.0, neginf=1.0)
    XRatio2 = np.nan_to_num(XRatio2, nan=1.0, posinf=1.0, neginf=1.0)
    
    idx1 = np.argmin(XRatio1)
    idx2 = np.argmin(XRatio2)
    r1 = XRatio1[idx1]
    r2 = XRatio2[idx2]
    
    # Calculate flutter velocity
    invk_idx1 = invk[idx1]
    invk_idx2 = invk[idx2]
    rt_X_R1_sel = rt_X_R1[idx1]
    rt_X_R2_sel = rt_X_R2[idx2]
    
    # Avoid division by zero
    term1 = invk_idx1 / rt_X_R1_sel if rt_X_R1_sel != 0 else 0.0
    term2 = invk_idx2 / rt_X_R2_sel if rt_X_R2_sel != 0 else 0.0
    
    Uf = freq_alpha * b * ((term1 * (r1 < r2)) + (term2 * (r2 < r1)))
    
    return float(Uf)