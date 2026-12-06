#!/usr/bin/env python3
"""Test OpenRocket packaged-flight burnout extraction."""

from __future__ import annotations

import os
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORE = os.path.join(ROOT, "core")
if CORE not in sys.path:
    sys.path.insert(0, CORE)

from fluttershy_python.ork_import import load_openrocket_burnout  # noqa: E402

XML = """<?xml version="1.0" encoding="UTF-8"?>
<rocket>
  <simulations>
    <simulation status="uptodate">
      <events>
        <event type="burnout" time="2.0"/>
      </events>
      <flightdata>
        <databranch name="Sustainer"
          types="Time,Altitude,Mach number,Total velocity">
          <datapoint>0,0,0,0</datapoint>
          <datapoint>1,500,0.8,250</datapoint>
          <datapoint>2,1000,1.2,300</datapoint>
          <datapoint>3,1500,1.0,280</datapoint>
        </databranch>
      </flightdata>
    </simulation>
  </simulations>
</rocket>
"""


def main():
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "test.ork")
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("rocket.ork", XML)
        data = load_openrocket_burnout(path)
        assert data is not None
        assert abs(data["burnout_time_s"] - 2.0) < 1e-9
        assert abs(data["burnout_altitude_m"] - 1000.0) < 1e-9
        assert abs(data["apogee_m"] - 1500.0) < 1e-9
        assert abs(data["max_mach"] - 1.2) < 1e-9
        assert abs(data["max_velocity_mps"] - 300.0) < 1e-9
    print("OpenRocket burnout extraction: OK")


if __name__ == "__main__":
    main()
