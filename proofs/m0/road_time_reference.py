"""D267 independent estimate arithmetic. No provider calls or operational admission.
Inputs must be independently justified and frozen before provider observation.
This module cannot establish the truth, rights or applicability of those inputs.
"""
from fractions import Fraction
import hashlib
import json


def _integer(x, minimum=0):
    return type(x) is int and x >= minimum


def freeze(model):
    """Canonical digest and exact interval, in tenths of seconds.

    Edges: length_mm, speed_low_kmh and speed_high_kmh (positive integers),
    evidence and directed edge ID. Turns: one delay interval per adjacent edge
    occurrence, including explicitly justified zero delays. No implicit defaults.
    """
    if not isinstance(model, dict) or set(model) != {'graph', 'profile', 'objective', 'model_source', 'edges', 'turns'}:
        raise ValueError('MODEL_FIELDS')
    def label(x): return isinstance(x, str) and bool(x.strip()) and len(x) <= 1024
    if not all(label(model[k]) for k in ('graph','profile','model_source')) or model['objective'] not in ('distance','duration'):
        raise ValueError('MODEL_SCOPE')
    edges, turns = model['edges'], model['turns']
    if not isinstance(edges, list) or not 1 <= len(edges) <= 20000 or not isinstance(turns, list) or len(turns) != len(edges)-1:
        raise ValueError('PATH_COVERAGE')
    low = high = Fraction(0)
    for e in edges:
        if not isinstance(e, dict) or set(e) != {'id','length_mm','speed_low_kmh','speed_high_kmh','evidence'}:
            raise ValueError('EDGE_FIELDS')
        d, vmin, vmax = (e[k] for k in ('length_mm','speed_low_kmh','speed_high_kmh'))
        if not all(label(e[k]) for k in ('id','evidence')) or not all(_integer(x,1) for x in (d,vmin,vmax)) or vmin > vmax:
            raise ValueError('EDGE_BOUNDS')
        # 1 km/h = 2500/9 mm/s. Tenths = 9*mm/(250*km/h).
        low += Fraction(9*d,250*vmax); high += Fraction(9*d,250*vmin)
    for i,t in enumerate(turns):
        if not isinstance(t,dict) or set(t) != {'from','to','low_tenths','high_tenths','evidence'}:
            raise ValueError('TURN_FIELDS')
        a,b = t['low_tenths'],t['high_tenths']
        if t['from'] != edges[i]['id'] or t['to'] != edges[i+1]['id'] or not label(t['evidence']) or not _integer(a) or not _integer(b) or a>b:
            raise ValueError('TURN_BOUNDS')
        low += a; high += b
    # Round outwards once to the provider's declared 0.1 s resolution.
    lo=low.numerator//low.denominator; hi=-(-high.numerator//high.denominator)
    if lo <= 0 or hi < lo: raise ValueError('TIME_BOUNDS')
    digest=hashlib.sha256(json.dumps(model,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
    return {'sha256':digest,'lower_tenths':lo,'upper_tenths':hi}


def compare(model, frozen_sha256, estimate_tenths, service_tenths, window_tenths):
    """Check a pre-frozen model, provider estimate and one schedule window.

    The caller must separately establish freeze chronology, path matching,
    full plan resource/stock/booking/custody validity and model applicability.
    This reports arithmetic and a single time-window sensitivity only.
    """
    r=freeze(model)
    if r['sha256'] != frozen_sha256: raise ValueError('MODEL_CHANGED')
    if not _integer(estimate_tenths,1) or not _integer(service_tenths) or not _integer(window_tenths,1):
        raise ValueError('COMPARISON_FIELDS')
    lo,hi=r['lower_tenths'],r['upper_tenths']; midpoint=Fraction(lo+hi,2)
    return {**r,'estimate_tenths':estimate_tenths,'within_interval':lo<=estimate_tenths<=hi,
            'midpoint_tenths':str(midpoint),'width_tenths':hi-lo,
            'relative_width':str(Fraction(hi-lo,1)/midpoint),
            'estimate_minus_midpoint_tenths':str(estimate_tenths-midpoint),
            'lower_fits_window':lo+service_tenths<=window_tenths,
            'upper_fits_window':hi+service_tenths<=window_tenths,
            'scope':'arithmetic_only_no_admission'}
