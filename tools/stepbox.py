"""Write a STEP (AP214) file made of coloured axis-aligned boxes. Units mm. No dependencies.
boxes: list of (x0, y0, z0, x1, y1, z1, (r, g, b))."""

# faces of a box as vertex loops (counter-clockwise seen from outside) and their outward normals
VERTS = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]
FACES = [((0, 3, 2, 1), (0, 0, -1)), ((4, 5, 6, 7), (0, 0, 1)), ((0, 1, 5, 4), (0, -1, 0)),
         ((1, 2, 6, 5), (1, 0, 0)), ((2, 3, 7, 6), (0, 1, 0)), ((3, 0, 4, 7), (-1, 0, 0))]


def write_step(path, name, boxes):
    out = []

    def add(s):
        out.append(s)
        return "#%d" % len(out)

    def pt(p):
        return add("CARTESIAN_POINT('',(%.6f,%.6f,%.6f))" % p)

    def d(v):
        return add("DIRECTION('',(%g,%g,%g))" % v)

    app = add("APPLICATION_CONTEXT('automotive design')")
    add("APPLICATION_PROTOCOL_DEFINITION('international standard','automotive_design',2000,%s)" % app)
    mc = add("MECHANICAL_CONTEXT('none',%s,'mechanical')" % app)
    prod = add("PRODUCT('%s','%s','',(%s))" % (name, name, mc))
    add("PRODUCT_RELATED_PRODUCT_CATEGORY('part',$,(%s))" % prod)
    pdf = add("PRODUCT_DEFINITION_FORMATION_WITH_SPECIFIED_SOURCE('','',%s,.NOT_KNOWN.)" % prod)
    pdc = add("PRODUCT_DEFINITION_CONTEXT('part definition',%s,'design')" % app)
    pdef = add("PRODUCT_DEFINITION('','',%s,%s)" % (pdf, pdc))
    pds = add("PRODUCT_DEFINITION_SHAPE('','',%s)" % pdef)
    lu = add("(LENGTH_UNIT() NAMED_UNIT(*) SI_UNIT(.MILLI.,.METRE.))")
    au = add("(NAMED_UNIT(*) PLANE_ANGLE_UNIT() SI_UNIT($,.RADIAN.))")
    su = add("(NAMED_UNIT(*) SI_UNIT($,.STERADIAN.) SOLID_ANGLE_UNIT())")
    unc = add("UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(0.001),%s,'distance_accuracy_value','confusion accuracy')" % lu)
    ctx = add("(GEOMETRIC_REPRESENTATION_CONTEXT(3) GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT((%s)) GLOBAL_UNIT_ASSIGNED_CONTEXT((%s,%s,%s)) REPRESENTATION_CONTEXT('ctx','3D'))" % (unc, lu, au, su))
    origin = add("AXIS2_PLACEMENT_3D('',%s,%s,%s)" % (pt((0, 0, 0)), d((0, 0, 1)), d((1, 0, 0))))
    solids, styled = [], []
    for x0, y0, z0, x1, y1, z1, rgb in boxes:
        lo, hi = (x0, y0, z0), (x1, y1, z1)
        p = [tuple(hi[i] if v[i] else lo[i] for i in range(3)) for v in VERTS]
        vps = [add("VERTEX_POINT('',%s)" % pt(q)) for q in p]
        edges = {}

        def edge(a, b):
            key = (min(a, b), max(a, b))
            if key not in edges:
                lo_i, hi_i = key
                dx = [p[hi_i][i] - p[lo_i][i] for i in range(3)]
                ln = sum(c * c for c in dx) ** 0.5
                line = add("LINE('',%s,%s)" % (pt(p[lo_i]), add("VECTOR('',%s,%.6f)" % (d(tuple(c / ln for c in dx)), ln))))
                edges[key] = add("EDGE_CURVE('',%s,%s,%s,.T.)" % (vps[lo_i], vps[hi_i], line))
            return add("ORIENTED_EDGE('',*,*,%s,%s)" % (edges[key], ".T." if a < b else ".F."))

        faces = []
        for loop, n in FACES:
            oes = [edge(loop[i], loop[(i + 1) % 4]) for i in range(4)]
            el = add("EDGE_LOOP('',(%s))" % ",".join(oes))
            fb = add("FACE_OUTER_BOUND('',%s,.T.)" % el)
            ref = (1, 0, 0) if n[0] == 0 else (0, 1, 0)
            pl = add("PLANE('',%s)" % add("AXIS2_PLACEMENT_3D('',%s,%s,%s)" % (pt(p[loop[0]]), d(n), d(ref))))
            faces.append(add("ADVANCED_FACE('',(%s),%s,.T.)" % (fb, pl)))
        solid = add("MANIFOLD_SOLID_BREP('',%s)" % add("CLOSED_SHELL('',(%s))" % ",".join(faces)))
        solids.append(solid)
        col = add("COLOUR_RGB('',%g,%g,%g)" % rgb)
        fas = add("FILL_AREA_STYLE('',(%s))" % add("FILL_AREA_STYLE_COLOUR('',%s)" % col))
        ssu = add("SURFACE_STYLE_USAGE(.BOTH.,%s)" % add("SURFACE_SIDE_STYLE('',(%s))" % add("SURFACE_STYLE_FILL_AREA(%s)" % fas)))
        styled.append(add("STYLED_ITEM('',(%s),%s)" % (add("PRESENTATION_STYLE_ASSIGNMENT((%s))" % ssu), solid)))
    rep = add("ADVANCED_BREP_SHAPE_REPRESENTATION('',(%s,%s),%s)" % (origin, ",".join(solids), ctx))
    add("SHAPE_DEFINITION_REPRESENTATION(%s,%s)" % (pds, rep))
    add("MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION('',(%s),%s)" % (",".join(styled), ctx))
    with open(path, "w") as fh:
        fh.write("ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION(('%s'),'2;1');\nFILE_NAME('%s.step','2026-12-29',(''),(''),'','','');\n"
                 "FILE_SCHEMA(('AUTOMOTIVE_DESIGN { 1 0 10303 214 1 1 1 1 }'));\nENDSEC;\nDATA;\n" % (name, name))
        for i, s in enumerate(out, 1):
            fh.write("#%d=%s;\n" % (i, s))
        fh.write("ENDSEC;\nEND-ISO-10303-21;\n")
