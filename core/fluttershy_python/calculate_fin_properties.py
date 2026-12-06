# FlutterShy Python Port - Calculate Fin Properties
# Ported from calculateFinProperties.m in the original FlutterShy MATLAB Suite

import numpy as np

def calculate_fin_properties(fin):
    """
    Calculate fin aeroelastic properties from geometry and material properties.
    
    Input fin structure fields:
        rootchord  - root chord, ft
        tipchord   - tip chord, ft
        span       - span, ft
        thickness  - max thickness, ft
        airfoil    - airfoil shape: 'rectangular', 'hexagonal', 'diamond', 'biconvex'
        density    - material density, slug/ft^3
        E          - Young's modulus, lb/ft^2
        poisson    - Poisson's ratio, unitless (optional)
    
    Output fin structure adds/computes:
        c          - average chord, ft
        b          - average semi-chord, ft
        planformArea - planform area, ft^2
        volume     - fin volume, ft^3
        J0         - polar moment of inertia, lb*ft^2
        r_bar      - reduced radius of gyration, ft/ft
        m          - mass per unit span, slug/ft
        foilArea   - foil area, ft^2
        freq_h     - bending frequency, rad/s (if E provided)
        freq_alpha - torsion frequency, rad/s (if G provided)
        G          - shear modulus, lb/ft^2 (if E and poisson provided)
    """
    # Fin parameters
    cr = fin['rootchord']
    ct = fin['tipchord']
    h = fin['span']
    t = fin['thickness']
    airfoil = fin['airfoil']
    density = fin['density']
    E = fin.get('E', None)
    poisson = fin.get('poisson', 0.3)  # default
    
    fin = {}
    fin['rootchord'] = cr
    fin['tipchord'] = ct
    fin['span'] = h
    fin['thickness'] = t
    fin['airfoil'] = airfoil
    fin['density'] = density
    
    # Average chord
    c = (ct + cr) / 2
    fin['c'] = c
    
    # Average semi-chord
    b = c / 2
    fin['b'] = b
    
    beta1 = 1.87510407  # first bending mode constant
    
    if airfoil == 'rectangular':
        # Rectangular/flat cross-section
        fin['planformArea'] = c * h
        fin['volume'] = fin['planformArea'] * t
        fin['J0'] = c * t * (c**2 + t**2) / 12  # polar moment of inertia
        fin['r_bar'] = np.sqrt((1 + (t / c)**2) / 3)  # reduced radius of gyration
        Ix = c * t**3 / 12  # fin x area moment of inertia
        fin['foilArea'] = c * t
        
    elif airfoil == 'hexagonal':
        # hexagonal airfoil
        # Note: original requires chamferHeight field
        hc = fin.get('chamferHeight', t)  # default
        Achamf = t * hc / 2
        xbarchamf = hc / 3
        Ixchamf = hc * t**3 / 48
        Iychamf = t * hc**3 / 36
        rectbase = c - (2 * hc)  # avg rectangle section width
        Ixrect = rectbase * t**3 / 12
        Iyrect = t * rectbase**3 / 12
        d = xbarchamf + (rectbase / 2)
        Ix = Ixrect + (2 * (Ixchamf + (Achamf * d)))
        Iy = Iyrect + (2 * Iychamf)
        fin['volume'] = (2 * Achamf * h) + (((cr - (2 * hc)) + (ct - (2 * hc))) * h * t / 2)
        fin['J0'] = Ix + Iy
        # r_bar calculation from original
        fin['r_bar'] = np.sqrt(h * fin['J0'] / (b**2 * fin['volume']))
        fin['foilArea'] = (2 * Achamf) + (c * t)
        
    elif airfoil == 'diamond':
        # diamond airfoil
        hc = b  # note: original uses hc = b
        Achamf = t * hc / 2
        xbarchamf = hc / 3
        Ixchamf = hc * t**3 / 48
        Iychamf = t * hc**3 / 36
        d = xbarchamf
        Ix = 2 * (Ixchamf + (Achamf * d))
        Iy = 2 * Iychamf
        fin['volume'] = 0.25 * t * h * (cr + ct)
        fin['J0'] = Ix + Iy
        fin['r_bar'] = np.sqrt(h * fin['J0'] / (b**2 * fin['volume']))
        fin['foilArea'] = 2 * Achamf
        
    elif airfoil == 'biconvex':
        # biconvex airfoil
        fin['volume'] = t * h * (cr + ct) / 3
        Ix = 4 * t**3 * c / 105
        Iy = t * c**3 / 30
        fin['J0'] = Ix + Iy
        fin['r_bar'] = np.sqrt(h * fin['J0'] / (b**2 * fin['volume']))
        fin['foilArea'] = 4 * t * ((c / 2) - (c / 3))
    
    # Mass per unit span
    fin['m'] = fin['volume'] * density / h
    
    # Bending frequency if E provided
    if E is not None:
        fin['freq_h'] = beta1**2 * np.sqrt(E * Ix / (fin['m'] * h**4))
        
        # Shear modulus if poisson provided
        if poisson is not None:
            G = E / (2 * (1 + poisson))
            fin['G'] = G
            
            # Torsional stiffness and frequency
            if airfoil == 'rectangular':
                K_tors = (c / 2) * (t / 2)**3 * ((16 / 3) - (3.36 * (t / c) * (1 - (t**4 / (12 * c**4)))))
            else:
                K_tors = 4 * Ix / (1 + (16 * (Ix / (fin['foilArea'] * c**2))))
            
            fin['freq_alpha'] = np.pi * np.sqrt(K_tors * G / (h**2 * density * fin['J0'])) / 2
    
    return fin