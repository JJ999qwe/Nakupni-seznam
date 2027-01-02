"""Dlouhý meč podle webové hry (stejné délky, jemnější tvar): vytvoří mec.obj a v Unrealu z něj udělá /Game/Klani/Zbrane/SM_Mec.

Počátek je ve středu sevření pravé ruky, čepel míří nahoru (+Z), ostří do +X. Rozměry jsou v centimetrech.
"""
import math
import os

SOUBOR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mec.obj")
CIL = "/Game/Klani/Zbrane"


def tvary():
    """vrátí [(materiál, plochy)], plocha = seznam (bod, normála nebo None)"""
    ocel, kuze, kov = [], [], []

    def deska(cil, body):
        a, b, c = body[:3]
        u, v = [b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)]
        n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        d = math.sqrt(sum(x * x for x in n))
        if d < 1e-9 and len(body) == 4:
            a, b, c = body[0], body[2], body[3]
            u, v = [b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)]
            n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
            d = math.sqrt(sum(x * x for x in n)) or 1.0
        cil.append([(p, tuple(x / (d or 1.0) for x in n)) for p in body])

    # čepel: ostří, plochy a žlábek do dvou třetin délky
    rezy = []
    for i in range(41):
        t = i / 40
        z = 6.6 + 95.0 * t
        w = (2.55 - 1.15 * t) * (1 if t < 0.93 else math.sqrt(max(0.0, 1 - ((t - 0.93) / 0.07) ** 2)))
        d = 0.27 - 0.13 * t
        z0 = 0.17 * max(0.0, min(1.0, (0.66 - t) / 0.08))       # hloubka žlábku
        f = 0.36 * w
        d *= min(1.0, w / 0.7)
        p = [(w, 0), (f, d), (f * 0.62, d - z0 * 0.5), (0, d - z0), (-f * 0.62, d - z0 * 0.5), (-f, d)]
        p = [(x, y) for x, y in p] + [(-x, -y) for x, y in p]
        rezy.append([(x, y, z) for x, y in p])
    for a, b in zip(rezy, rezy[1:]):
        for j in range(12):
            deska(ocel, [a[j], a[(j + 1) % 12], b[(j + 1) % 12], b[j]])

    def rotace(cil, profil, n=24, ox=1.0, oy=1.0):              # profil = [(z, poloměr)], hladké normály
        for (z0, r0), (z1, r1) in zip(profil, profil[1:]):
            s = math.hypot(z1 - z0, r1 - r0) or 1.0
            nz, nr = -(r1 - r0) / s, (z1 - z0) / s
            for j in range(n):
                q = []
                for k, z, r in ((j, z0, r0), (j + 1, z0, r0), (j + 1, z1, r1), (j, z1, r1)):
                    a = 2 * math.pi * k / n
                    q.append(((math.cos(a) * r * ox, math.sin(a) * r * oy, z), (math.cos(a) * nr, math.sin(a) * nr, nz)))
                cil.append(q)

    # rukojeť ovinutá kůží: mírně soudkovitá, tři prstence
    profil = [(-22.0, 0.0), (-22.0, 1.25)]
    for i in range(61):
        z = -22.0 + 27.3 * i / 60
        r = 1.42 + 0.22 * math.sin(math.pi * i / 60) + 0.05 * math.sin(z * 5.2)
        for zk in (-21.0, -8.2, 4.6):
            r += 0.2 * math.exp(-((z - zk) / 0.35) ** 2)
        profil.append((z, r))
    rotace(kuze, profil + [(5.3, 0.0)], 20, 1.12, 0.86)

    # záštita: rovná, ke koncům se rozšiřuje
    def kvadr_rez(x, h, d, z):
        return [(x, -d, z - h), (x, d, z - h), (x, d, z + h), (x, -d, z + h)]
    osy = [(-11.2, 0.95, 0.72), (-10.6, 1.0, 0.78), (-9.4, 0.72, 0.62), (-2.6, 0.62, 0.72), (-2.0, 0.9, 1.0), (2.0, 0.9, 1.0),
           (2.6, 0.62, 0.72), (9.4, 0.72, 0.62), (10.6, 1.0, 0.78), (11.2, 0.95, 0.72)]
    r = [kvadr_rez(x, h, d, 5.9 + 0.012 * x * x) for x, h, d in osy]
    for a, b in zip(r, r[1:]):
        for j in range(4):
            deska(kov, [a[j], b[j], b[(j + 1) % 4], a[(j + 1) % 4]])
    deska(kov, r[0])
    deska(kov, r[-1][::-1])

    # hlavice: kolo naležato s osou v tloušťce meče
    kolo = []
    rotace(kolo, [(-1.35, 0.0), (-1.35, 1.35), (-1.0, 1.6), (-0.95, 2.25), (-0.55, 2.62), (0.55, 2.62), (0.95, 2.25), (1.0, 1.6), (1.35, 1.35), (1.35, 0.0)], 32)
    for q in kolo:
        kov.append([((x, -z, y - 24.4), (n[0], -n[2], n[1])) for (x, y, z), n in q])
    return [("Ocel", ocel), ("Kuze", kuze), ("Kov", kov)]


def zapis():
    v, vn, vt, casti = [], [], [], []
    for jmeno, plochy in tvary():
        casti.append(f"usemtl {jmeno}\n")
        for plocha in plochy:
            i = len(v) + 1
            for (x, y, z), n in plocha:
                v.append(f"v {x:.4f} {y:.4f} {z:.4f}\n")
                vn.append(f"vn {n[0]:.4f} {n[1]:.4f} {n[2]:.4f}\n")
                vt.append(f"vt {(x + y) / 20:.4f} {z / 20:.4f}\n")
            casti.append("f " + " ".join(f"{i + k}/{i + k}/{i + k}" for k in range(len(plocha))) + "\n")
    with open(SOUBOR, "w", encoding="ascii") as f:
        f.write("o SM_Mec\n" + "".join(v) + "".join(vt) + "".join(vn) + "".join(casti))
    return len(v)


def vloz():
    import unreal
    EAL = unreal.EditorAssetLibrary
    u = unreal.AssetImportTask()
    for k, h in dict(filename=SOUBOR, destination_path=CIL, destination_name="SM_Mec", automated=True, replace_existing=True, save=True).items():
        u.set_editor_property(k, h)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([u])
    mesh = next((EAL.load_asset(p) for p in u.get_editor_property("imported_object_paths") if isinstance(EAL.load_asset(p), unreal.StaticMesh)), None)
    if not mesh:
        raise RuntimeError("Meč se nepodařilo vložit.")
    mat = "/Game/Klani/Materialy"
    MEL = unreal.MaterialEditingLibrary

    def ocel(jmeno, odstin, **cisla):
        """udržovaná ocel bez skvrn rzi, zblízka by na úzké čepeli rušily; čepel není čistý kov, jinak v ní odraz hlíny vypadá jako dřevo"""
        cesta = f"{mat}/{jmeno}"
        mi = EAL.load_asset(cesta) if EAL.does_asset_exist(cesta) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            jmeno, mat, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mi, EAL.load_asset(f"{mat}/M_Zbroj"))
        for k, h in dict(Rez=-3.0, Vyska_blata=-500.0, **cisla).items():
            MEL.set_material_instance_scalar_parameter_value(mi, k, h)
        MEL.set_material_instance_vector_parameter_value(mi, "Odstin", unreal.LinearColor(*odstin, 1))
        MEL.update_material_instance(mi)
        EAL.save_loaded_asset(mi)
        return mi
    druhy = {"Ocel": ocel("MI_Cepel", (0.50, 0.52, 0.55), Drsnost_lesk=0.30, Drsnost_mat=0.42, Kovovost=0.82), "Kuze": EAL.load_asset(f"{mat}/MI_Kuze"),
             "Kov": ocel("MI_Zastita", (0.40, 0.39, 0.375), Drsnost_lesk=0.42, Drsnost_mat=0.48)}
    for i, s in enumerate(mesh.static_materials):
        for k, m in druhy.items():
            if k.lower() in str(s.material_slot_name).lower():
                mesh.set_material(i, m)
    ns = mesh.get_editor_property("nanite_settings")          # malý model, bez Nanite drží přesný tvar
    ns.set_editor_property("enabled", False)
    mesh.set_editor_property("nanite_settings", ns)
    sm = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    bs = sm.get_lod_build_settings(mesh, 0)
    bs.set_editor_property("recompute_normals", False)
    sm.set_lod_build_settings(mesh, 0, bs)
    EAL.save_loaded_asset(mesh)
    b = mesh.get_bounding_box()
    return f"SM_Mec {b.min.to_tuple()} {b.max.to_tuple()} sloty {[str(s.material_slot_name) for s in mesh.static_materials]}"


bodu = zapis()
try:
    vysledek = vloz()
except ImportError:
    vysledek = f"zapsáno {bodu} bodů (mimo Unreal)"
print(vysledek)
