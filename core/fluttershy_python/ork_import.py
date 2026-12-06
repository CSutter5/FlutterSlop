"""Minimal OpenRocket (.ork) importer for the FlutterShy GUI.

Extracts only the fin-set geometry and material name required for the flutter
analysis, so the GUI does not depend on the full RamSTARS ``ork_importer``
(which pulls in RocketPy and the rest of the RamSTARS stack).

An ``.ork`` file is a ZIP archive that contains an XML payload
(``rocket.ork`` or ``rocket.xml``).  OpenRocket stores lengths in SI metres,
so ``rootchord``, ``tipchord``, ``sweeplength``, ``height`` (the semispan) and
``thickness`` are read directly.
"""

from __future__ import annotations

import zipfile
import xml.etree.ElementTree as ET


def _auto_float(value, default=0.0):
    """Parse OpenRocket numeric text, including ``auto 0.0508``."""
    if value is None:
        return default
    text = str(value).strip()
    if text.startswith("auto"):
        parts = text.split()
        return float(parts[1]) if len(parts) > 1 else default
    try:
        return float(text)
    except (TypeError, ValueError):
        return default


def _read_xml(path):
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path, "r") as archive:
            for name in archive.namelist():
                if name.endswith(("rocket.ork", "rocket.xml", ".xml")):
                    return archive.read(name)
        raise ValueError("No XML payload found inside the .ork archive")
    with open(path, "rb") as handle:
        return handle.read()


def _material_name(finset):
    for child in finset:
        if child.tag.lower() == "material":
            text = (child.text or "").strip()
            if text:
                return text
    return None


def load_fin_geometries(ork_path):
    """Return one dict per fin set found in the OpenRocket design.

    Each dict contains ``fin_count``, ``cr``, ``ct``, ``span``, ``sweep``,
    ``thickness`` (all in metres) and ``material_name`` (or ``None``).
    ``span`` is OpenRocket's fin ``height`` (the semispan), matching the
    convention used by the RamSTARS fin flutter adapter.
    """
    root = ET.fromstring(_read_xml(ork_path))
    results = []

    def visit(elem, stage_name=None):
        nonlocal results
        if _local_tag(elem) == "stage":
            stage_name = (elem.findtext("name") or "").strip() or stage_name
        if _local_tag(elem).endswith("finset"):
            finset = elem
            fin = {
                "fin_count": 4,
                "cr": 0.15,
                "ct": 0.05,
                "span": 0.08,
                "sweep": 0.06,
                "thickness": 0.003,
                "material_name": None,
                "stage_name": stage_name,
            }
            if finset.findtext("fincount"):
                fin["fin_count"] = int(_auto_float(finset.findtext("fincount"), 4))
            if finset.findtext("rootchord"):
                fin["cr"] = _auto_float(finset.findtext("rootchord"), fin["cr"])
            if finset.findtext("tipchord"):
                fin["ct"] = _auto_float(finset.findtext("tipchord"), fin["ct"])
            if finset.findtext("height") or finset.findtext("span"):
                fin["span"] = _auto_float(finset.findtext("height") or finset.findtext("span"), fin["span"])
            if finset.findtext("sweeplength") or finset.findtext("sweep"):
                fin["sweep"] = _auto_float(finset.findtext("sweeplength") or finset.findtext("sweep"), fin["sweep"])
            if finset.findtext("thickness"):
                fin["thickness"] = _auto_float(finset.findtext("thickness"), fin["thickness"])
            fin["material_name"] = _material_name(finset)
            results.append(fin)
        for child in elem:
            visit(child, stage_name)

    visit(root)
    return results


def load_openrocket_stage_flights(ork_path):
    """Return named stage trajectories from the packaged OpenRocket simulation."""
    root = ET.fromstring(_read_xml(ork_path))
    simulations = [e for e in root.iter() if _local_tag(e) == "simulation"]

    def flightdata(sim):
        return next((e for e in sim.iter() if _local_tag(e) == "flightdata"), None)

    sim = next((s for s in simulations
                if str(s.attrib.get("status", "")).lower() == "uptodate"
                and flightdata(s) is not None),
               next((s for s in simulations if flightdata(s) is not None), None))
    if sim is None:
        return []
    result = []
    for branch in (e for e in flightdata(sim).iter() if _local_tag(e) == "databranch"):
        columns = [x.strip() for x in branch.attrib.get("types", "").split(",")]
        normalized = [" ".join(name.casefold().replace("_", " ").split())
                      for name in columns]

        def find_column(*needles):
            for i, name in enumerate(normalized):
                if any(name == needle or name.startswith(needle + " ")
                       for needle in needles):
                    return i
            return None

        indexes = (
            find_column("time", "t"),
            find_column("mach number", "mach"),
            find_column("total velocity", "velocity", "speed"),
            find_column("altitude"),
        )
        if any(index is None for index in indexes):
            continue
        rows = []
        for point in branch.iter():
            if _local_tag(point) != "datapoint" or not point.text:
                continue
            values = [_parse_float(v) for v in point.text.split(",")]
            if max(indexes) >= len(values):
                continue
            row = [values[index] for index in indexes]
            if all(v == v and abs(v) != float("inf") for v in row):
                rows.append(row)
        if len(rows) < 2:
            continue
        data = list(zip(*rows))
        result.append({"name": branch.attrib.get("name", "Stage"),
                       "flight": tuple(data)})
    return result


def load_fin_geometry(ork_path):
    """Return the main fin set's geometry (largest semispan) from the design."""
    fins = load_fin_geometries(ork_path)
    if not fins:
        raise ValueError(f"No fin sets found in {ork_path}")
    return max(fins, key=lambda f: f["span"])


def _local_tag(elem):
    return elem.tag.split("}")[-1].lower()


def _parse_float(value, default=float("nan")):
    try:
        text = str(value).strip()
        if not text or text.lower() == "nan":
            return default
        return float(text)
    except (TypeError, ValueError):
        return default


def load_openrocket_burnout(ork_path):
    """Read the packaged OpenRocket simulation's burnout condition.

    OpenRocket stores its last simulation in the ``.ork`` ZIP as
    ``<simulations><simulation>`` with ``<event type="burnout">`` and a
    ``<flightdata>`` table.  This returns the burnout time, AGL altitude,
    apogee, and max Mach when those are available.

    Returns ``None`` when the file has no packaged flight data.
    """
    root = ET.fromstring(_read_xml(ork_path))

    simulations = [
        elem for elem in root.iter() if _local_tag(elem) == "simulation"
    ]
    if not simulations:
        return None

    def simulation_data(sim):
        return next(
            (elem for elem in sim.iter() if _local_tag(elem) == "flightdata"),
            None,
        )

    selected = next(
        (
            sim for sim in simulations
            if str(sim.attrib.get("status", "")).lower() == "uptodate"
            and simulation_data(sim) is not None
        ),
        next((sim for sim in simulations if simulation_data(sim) is not None), None),
    )
    if selected is None:
        return None
    flightdata = simulation_data(selected)
    branch = next(
        (elem for elem in flightdata.iter() if _local_tag(elem) == "databranch"),
        None,
    )
    if branch is None:
        return None

    types = [name.strip() for name in branch.attrib.get("types", "").split(",")]
    columns = {}
    for index, name in enumerate(types):
        columns[name] = index
    time_index = columns.get("Time")
    altitude_index = columns.get("Altitude")
    if altitude_index is None:
        altitude_index = columns.get("Altitude above sea level")
    if time_index is None or altitude_index is None:
        return None

    times = []
    altitudes = []
    machs = []
    velocities = []
    mach_index = columns.get("Mach number")
    velocity_index = columns.get("Total velocity")
    for point in branch:
        if _local_tag(point) != "datapoint":
            continue
        if not point.text:
            continue
        fields = point.text.split(",")
        if len(fields) <= max(time_index, altitude_index):
            continue
        time = _parse_float(fields[time_index])
        altitude = _parse_float(fields[altitude_index])
        if not (float("-inf") < time < float("inf")):
            continue
        if not (float("-inf") < altitude < float("inf")):
            continue
        times.append(time)
        altitudes.append(altitude)
        if mach_index is not None and mach_index < len(fields):
            machs.append(_parse_float(fields[mach_index]))
        if velocity_index is not None and velocity_index < len(fields):
            velocities.append(_parse_float(fields[velocity_index]))
    if not times:
        return None

    burnout_time = None
    for event in selected.iter():
        if _local_tag(event) != "event":
            continue
        if str(event.attrib.get("type", "")).lower() != "burnout":
            continue
        value = _parse_float(event.attrib.get("time"))
        if float("-inf") < value < float("inf"):
            burnout_time = value
            break
    if burnout_time is None:
        return None

    # Interpolate the AGL altitude at the packaged burnout event.
    order = sorted(range(len(times)), key=lambda i: times[i])
    t_sorted = [times[i] for i in order]
    alt_sorted = [altitudes[i] for i in order]
    if burnout_time <= t_sorted[0]:
        burnout_altitude = alt_sorted[0]
    elif burnout_time >= t_sorted[-1]:
        burnout_altitude = alt_sorted[-1]
    else:
        import bisect
        pos = bisect.bisect_left(t_sorted, burnout_time)
        t0, t1 = t_sorted[pos - 1], t_sorted[pos]
        a0, a1 = alt_sorted[pos - 1], alt_sorted[pos]
        frac = 0.0 if t1 == t0 else (burnout_time - t0) / (t1 - t0)
        burnout_altitude = a0 + frac * (a1 - a0)

    finite_machs = [v for v in machs if v == v]
    finite_velocities = [v for v in velocities if v == v]
    return {
        "burnout_time_s": float(burnout_time),
        "burnout_altitude_m": float(burnout_altitude),
        "apogee_m": float(max(altitudes)),
        "max_mach": float(max(finite_machs)) if finite_machs else None,
        "max_velocity_mps": (
            float(max(finite_velocities)) if finite_velocities else None
        ),
        "branch_name": branch.attrib.get("name", ""),
    }
