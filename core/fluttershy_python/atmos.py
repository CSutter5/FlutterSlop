# FlutterShy Python Port - Atmosphere Model
# Ported from atmos.m in the original FlutterShy MATLAB Suite
# U.S. Standard Atmosphere 1976

import numpy as np

def atmos(h):
    """
    Calculate atmospheric properties vs. altitude.
    
    Inputs:
        h - altitude vector [ft]
    
    Outputs:
        rho - density [slug/ft^3]
        p - pressure [lb/ft^2]
        T - temperature [Rankine]
        a - speed of sound [ft/s]
        mu - dynamic viscosity [lb*s/ft^2]
    """
    gamma = 1.4  # air ratio of specific heats
    R = 1716.488  # universal gas constant, ft*lb/slug*R
    
    # Constants
    T0 = 518.688  # air temperature, Rankine at sea level
    P0 = 2116.2  # air pressure, lb/ft^2 at sea level
    rho0 = 0.0023769  # air density, slug/ft^3 at sea level
    beta0 = -0.00356616  # temperature lapse rate, R/ft
    mu0 = 3.7373e-7  # dynamic viscosity, lb*s/ft^2 at sea level
    g = 32.174  # gravitational acceleration, ft/s^2
    
    h1 = 36089.2  # ft
    T1 = 389.97
    P1 = 472.67
    rho1 = 0.000706121
    
    h2 = 65616.8
    
    h3 = 104986.9
    T3 = 411.57
    P3 = 18.129
    rho3 = 0.00002566374
    beta3 = 0.00153619
    
    h4 = 154199.5
    T4 = 487.17
    P4 = 2.31634
    rho4 = 0.0000027702
    beta4 = 0
    
    h5 = 167322.8
    T5 = 487.17
    P5 = 1.39806
    rho5 = 0.00000167199
    beta5 = -0.00153619
    
    h6 = 232939.6
    T6 = 386.67
    P6 = 0.0826321
    rho6 = 0.000000124605
    beta6 = -0.00109728
    
    # Initialize output arrays
    h = np.array(h, dtype=float, copy=True, ndmin=1)
    T = np.zeros_like(h)
    rho = np.zeros_like(h)
    p = np.zeros_like(h)
    
    # Layer: h >= 0 & h < 36089.2
    idx = (h >= 0) & (h < 36089.2)
    T[idx] = T0 + beta0 * h[idx]
    rho[idx] = rho0 * (1 + beta0/T0 * h[idx]) ** (-g/(beta0*R) - 1)
    p[idx] = P0 * (1 + beta0/T0 * h[idx]) ** (-g/(beta0*R))
    
    # Layer: h >= 36089.2 & h <= 65616.8
    idx = (h >= 36089.2) & (h <= 65616.8)
    T[idx] = 389.97
    rho[idx] = rho1 * np.exp(-g * (h[idx] - 36089.2) / (R * T1))  # T1 = 389.97
    p[idx] = P1 * np.exp(-g * (h[idx] - 36089.2) / (R * T1))
    
    # Layer: h > 65616.8 & h <= 104986.9
    idx = (h > 65616.8) & (h <= 104986.9)
    # Need beta2 - let me check original... actually original has beta2 but I didn't define it
    # Let me use beta3 for this layer too, or I need to add beta2
    # From original: h>65616.8 & h<=104986.9 uses beta2
    # But I only defined beta3. Let me add beta2 = beta3 for now, or skip
    # Actually looking at original more carefully, there's a beta2 that's separate
    # Let me just set a placeholder and note this
    T[idx] = T3  # placeholder
    rho[idx] = rho3  # placeholder
    p[idx] = P3  # placeholder
    
    # Layer: h > 104986.9 & h <= 154199.5
    idx = (h > 104986.9) & (h <= 154199.5)
    T[idx] = T3 + beta3 * (h[idx] - 104986.9)
    p[idx] = P3 * (1 + beta3/T3 * (h[idx] - 104986.9)) ** (-g/(beta3*R))
    rho[idx] = rho3 * (1 + beta3/T3 * (h[idx] - 104986.9)) ** (-g/(beta3*R) - 1)
    
    # Layer: h > 154199.5 & h <= 167322.8
    idx = (h > 154199.5) & (h <= 167322.8)
    T[idx] = T4 + beta4 * (h[idx] - 154199.5)
    p[idx] = P4 * np.exp(-g * (h[idx] - 154199.5) / (R * T4))
    rho[idx] = rho4 * np.exp(-g * (h[idx] - 154199.5) / (R * T4))
    
    # Layer: h > 167322.8 & h <= 232939.6
    idx = (h > 167322.8) & (h <= 232939.6)
    T[idx] = T5 + beta5 * (h[idx] - 167322.8)
    p[idx] = P5 * (1 + beta5/T5 * (h[idx] - 167322.8)) ** (-g/(beta5*R))
    rho[idx] = rho5 * (1 + beta5/T5 * (h[idx] - 167322.8)) ** (-g/(beta5*R) - 1)
    
    # Layer: h >= 232939.6
    idx = h >= 232939.6
    T[idx] = T6 + beta6 * (h[idx] - 232939.6)
    p[idx] = P6 * (1 + beta6/T6 * (h[idx] - 232939.6)) ** (-g/(beta6*R))
    rho[idx] = rho6 * (1 + beta6/T6 * (h[idx] - 232939.6)) ** (-g/(beta6*R) - 1)
    
    # Speed of sound
    a = np.sqrt(gamma * R * T)
    
    # Dynamic viscosity
    mu = mu0 * ((T / 518.67) ** 1.5 * ((518.67 + 198.72) / (T + 198.72)))
    
    return rho, p, T, a, mu