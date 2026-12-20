# Bubbler - Copyright (C) 2026 InPoint Automation Sp. z o.o.
# Licensed under the GNU General Public License v3 or later; see LICENSE.
#
# Tessellate STEP file to raw mesh npz.
import os
import sys
import tempfile

import numpy as np

TOL = 0.5
ANG_TOL = 0.1


def _read(step_path):
    from OCP.BRep import BRep_Tool
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.STEPControl import STEPControl_Reader
    from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopoDS import TopoDS

    rd = STEPControl_Reader()
    if rd.ReadFile(step_path) != IFSelect_RetDone:
        raise RuntimeError("cannot read STEP: %s" % step_path)
    rd.TransferRoots()
    shape = rd.OneShape()
    BRepMesh_IncrementalMesh(shape, TOL, True, ANG_TOL, True)
    verts, tris, off = [], [], 0
    ex = TopExp_Explorer(shape, TopAbs_FACE)
    while ex.More():
        face = TopoDS.Face_s(ex.Current())
        ex.Next()
        loc = TopLoc_Location()
        poly = BRep_Tool.Triangulation_s(face, loc)
        if poly is None:
            continue
        trsf = loc.Transformation()
        rev = face.Orientation() == TopAbs_REVERSED
        for i in range(1, poly.NbNodes() + 1):
            p = poly.Node(i).Transformed(trsf)
            verts.append((p.X(), p.Y(), p.Z()))
        for t in poly.Triangles():
            a, b, c = t.Value(1), t.Value(2), t.Value(3)
            if rev:
                b, c = c, b
            tris.append((a + off - 1, b + off - 1, c + off - 1))
        off += poly.NbNodes()
    return (np.array(verts, dtype="float32").reshape(-1, 3),
            np.array(tris, dtype="int32").reshape(-1, 3))


def _selftest():
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
    from OCP.STEPControl import STEPControl_AsIs, STEPControl_Writer

    d = tempfile.mkdtemp()
    p = os.path.join(d, "box.step")
    w = STEPControl_Writer()
    w.Transfer(BRepPrimAPI_MakeBox(10.0, 20.0, 30.0).Shape(), STEPControl_AsIs)
    w.Write(p)
    v, f = _read(p)
    os.remove(p)
    os.rmdir(d)
    # 6 faces, 2 tris each
    ok = len(f) == 12 and np.allclose(v.max(0) - v.min(0), (10, 20, 30))
    print("step_worker selftest:", "ok" if ok else "FAIL", len(v), len(f))
    return 0 if ok else 1


def main():
    if len(sys.argv) == 2 and sys.argv[1] == "--selftest":
        return _selftest()
    if len(sys.argv) < 3:
        sys.stderr.write("usage: step_worker.py <part.step> <out.npz>\n")
        return 2
    verts, tris = _read(sys.argv[1])
    if len(verts) == 0 or len(tris) == 0:
        sys.stderr.write("empty tessellation\n")
        return 3
    np.savez(sys.argv[2], verts=verts, tris=tris)
    return 0


if __name__ == "__main__":
    sys.exit(main())
