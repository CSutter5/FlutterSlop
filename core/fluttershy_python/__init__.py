# FlutterShy Python Port
# A Python implementation of the FlutterShy MATLAB Suite for flutter analysis
# Based on the original by Alexander Ketzle (AKetzle/FlutterShy)

from .atmos import atmos
from .calculate_fin_properties import calculate_fin_properties
from .kearns_supersonic import kearns_supersonic
from .tr496_tr685 import tr496_tr685
from .flutter_shy import flutter_shy

__all__ = ['atmos', 'calculate_fin_properties', 'kearns_supersonic', 
           'tr496_tr685', 'flutter_shy']