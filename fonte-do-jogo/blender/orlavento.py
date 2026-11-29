# Fio de Alvorada — mapa de Orlavento (Capítulo 1), montado aos poucos para ver ao vivo
import bpy, bmesh, math, random, os
from mathutils import Vector, noise
OUT = r"C:\Users\paulo\Documents\claude-fio-de-alvorada\modelos"
os.makedirs(OUT, exist_ok=True)
random.seed(7)
try: os.remove(os.path.join(OUT, 'orlavento_log.txt'))
except OSError: pass
NOME = 'Orlavento'
open(os.path.join(OUT, 'orlavento_log.txt'), 'a').write('inicio\n')
scn = bpy.context.scene
for o in list(scn.objects): bpy.data.objects.remove(o, do_unlink=True)
for c in list(scn.collection.children): bpy.data.collections.remove(c)
for m in list(bpy.data.meshes):
    if m.users == 0: bpy.data.meshes.remove(m)
scn.name = NOME
col = scn.collection
def GP(x, z, h=0.0): return Vector((x, -z, h))   # coordenadas do jogo -> Blender
def srgb(hx): return tuple(pow(((hx >> s) & 255) / 255, 2.2) for s in (16, 8, 0)) + (1,)
MATS = {}
def mat(nome, hx, rough=.8, metal=0.0, vc=False):
    if nome in MATS: return MATS[nome]
    m = bpy.data.materials.new('OV_' + nome); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = srgb(hx); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if vc:
        a = m.node_tree.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'Col'
        mix = m.node_tree.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1
        m.node_tree.links.new(a.outputs['Color'], b.inputs['Base Color'])
    m.diffuse_color = srgb(hx); MATS[nome] = m; return m
def link(o, m=None):
    col.objects.link(o)
    if m: o.data.materials.append(m)
    return o
def bevel(o, w=.03, seg=2):
    md = o.modifiers.new('bev', 'BEVEL'); md.width = w; md.segments = seg; md.limit_method = 'ANGLE'
def caixa(nome, x, z, h, w, d, alt, m, ry=0.0, bev=.03, rx=0.0, rz=0.0):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); me = bpy.data.meshes.new(nome); bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new(nome, me), m); o.location = GP(x, z, h); o.scale = (w, d, alt); o.rotation_euler = (rx, rz, -ry)
    if bev and min(w, d, alt) > .5: bevel(o, bev)
    return o
def cil(nome, x, z, h, r, alt, m, v=16, r2=None):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=v, radius1=r, radius2=r if r2 is None else r2, depth=alt)
    me = bpy.data.meshes.new(nome); bm.to_mesh(me); bm.free(); o = link(bpy.data.objects.new(nome, me), m); o.location = GP(x, z, h); return o
RCACHE = {}
def rocha(nome, x, z, h, s, m, seed=0):
    k = int(abs(seed)) % 6
    if k not in RCACHE:
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
        for v in bm.verts:
            n = noise.noise(v.co * 1.7 + Vector((k * 3.1, k * .9, 0)))
            v.co *= 1 + .35 * n; v.co.z *= .7
        me = bpy.data.meshes.new('Rocha%d' % k); bm.to_mesh(me); bm.free()
        for p in me.polygons: p.use_smooth = True
        RCACHE[k] = me
    o = bpy.data.objects.new(nome, RCACHE[k]); col.objects.link(o)
    if not RCACHE[k].materials: RCACHE[k].materials.append(m)
    o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = m
    o.location = GP(x, z, h); o.scale = s; o.rotation_euler.z = seed * 1.3
    return o
TCACHE = {}
def tronco_obj(x, z, h, s, m):
    if 't' not in TCACHE:
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=7, radius1=.22, radius2=.14, depth=3.2)
        me = bpy.data.meshes.new('TroncoBase'); bm.to_mesh(me); bm.free(); me.materials.append(m); TCACHE['t'] = me
    o = bpy.data.objects.new('Tronco', TCACHE['t']); col.objects.link(o); o.location = GP(x, z, h); o.scale = (s, s, s); return o
# ---------- áreas andáveis (iguais às do jogo) ----------
WALK = [(-20, 20, 16, -42), (-4, 4, -49, -54.6), (-14, 14, -67.9, -96), (-3.5, 3.5, -95, -101)]
BOSS = (0, -128, 17); CH = (-54.5, -68); CHX = (-96, 40)  # o lago/abismo da ponte vai de x -96 até 40
def sst(a, b, x): t = max(0, min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def catmull(P, n=8):
    out = []
    for i in range(len(P) - 1):
        p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
        for k in range(n):
            t = k / n; t2, t3 = t * t, t * t * t
            out.append(tuple(.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2 + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in range(3)))
    out.append(P[-1]); return out
SX, HS, LARG = 170, 45, 6.0
T_VILA = catmull([(-19, -34, 0), (-32, -33, 1), (-46, -26, 2.5), (-58, -13, 4), (-74, -5, 6), (-92, -13, 7), (-104, -30, 8), (-117, -42, 8), (-120, -57, 7), (-106, -63, 6), (-92, -52, 5), (-74, -51, 4), (-52, -50, 3), (-30, -51, 1.5), (-4, -51, 0)])
V_CAVE = (6 * 8, 10 * 8)  # trecho da caverna (antes dele: desfiladeiro; depois: beira do lago)
T_RAVINA = catmull([(0, -100, 0), (-15, -104, 1.5), (-34, -98, 4), (-52, -104, 7), (-62, -118, 10), (-58, -134, 10), (-44, -148, 7), (-26, -150, 4), (-14, -140, 1.5), (-10, -135, 0)])
PONTOS = [(16, -126, 0), (45, -120, 2), (100, -110, 7), (112, -95, 10), (60, -80, 15), (48, -65, 18), (100, -50, 24), (112, -35, 27),
          (60, -20, 32), (50, -5, 35), (105, 8, 40), (150, 18, 44), (170, 9, 45)]
CAMINHO = catmull(PONTOS)
T_SERRA = [catmull([(170, -9, 45), (188, -22, 46), (206, -13, 48), (223, -30, 49.5), (206, -50, 48), (186, -58, 47), (172, -72, 46), (170, -85, 45)]),
           catmull([(170, -117, 45), (192, -126, 46), (211, -145, 48), (196, -161, 47), (176, -168, 46), (170, -179, 45)]),
           catmull([(171, -216, 45), (195, -228, 47), (215, -245, 49), (201, -262, 47.5), (180, -267, 46), (172, -278, 45)])]
BOX = {}
def seg_perto(T, x, z):
    k = id(T)
    if k not in BOX: BOX[k] = (min(p[0] for p in T) - 45, max(p[0] for p in T) + 45, min(p[1] for p in T) - 45, max(p[1] for p in T) + 45)
    bx = BOX[k]
    if x < bx[0] or x > bx[1] or z < bx[2] or z > bx[3]: return (1e9, 0, 0)
    best = (1e9, 0, 0)
    for i in range(len(T) - 1):
        ax, az, ah = T[i]; bx, bz, bh = T[i + 1]; dx, dz = bx - ax, bz - az; L = dx * dx + dz * dz or 1
        t = max(0, min(1, ((x - ax) * dx + (z - az) * dz) / L)); px, pz = ax + dx * t, az + dz * t; d = math.hypot(x - px, z - pz)
        if d < best[0]: best = (d, ah + (bh - ah) * t, i + t)
    return best
def perto_caminho(x, z): return seg_perto(CAMINHO, x, z)
def dist_walk(x, z):  # vila, ravina, arena e as trilhas baixas
    d = 1e9
    for x0, x1, z0, z1 in WALK:
        dx = max(x0 - x, 0, x - x1); dz = max(z1 - z, 0, z - z0); d = min(d, math.hypot(dx, dz))
    d = min(d, max(0, math.hypot(x - BOSS[0], z - BOSS[1]) - BOSS[2]))
    for T in (T_VILA, T_RAVINA): d = min(d, max(0, seg_perto(T, x, z)[0] - LARG / 2))
    return d
def alt_monte(x, z):  # encosta aberta: média das alturas da trilha (sem paredes)
    sw = sh = 0
    for i in range(0, len(CAMINHO) - 1):
        ax, az, ah = CAMINHO[i]; bx, bz, bh = CAMINHO[i + 1]; dx, dz = bx - ax, bz - az; L = dx * dx + dz * dz or 1
        t = max(0, min(1, ((x - ax) * dx + (z - az) * dz) / L)); d = math.hypot(x - ax - dx * t, z - az - dz * t); w = 1 / (d * d + 6)
        sw += w; sh += w * (ah + (bh - ah) * t)
    return sh / sw
BARREIRAS = [(-26, 24, -42.5, -47.8, 26), (-9, 22, -101.5, -110.5, 18)]  # paredões que escondem a próxima área
PONTES = [(4, .25, .75), (8, .25, .75)]  # trechos da subida que viram ponte de corda sobre o abismo (segmento, de, até)
def massa(x, z):  # a montanha "cheia" entre as áreas
    n = noise.noise(Vector((x * .03, z * .03, 2.7))) * .5 + .5; n2 = noise.noise(Vector((x * .11, z * .11, 5.1)))
    return 18 + n * 14 + n2 * 2.5
def em_ponte(x, z):
    d, h, s = perto_caminho(x, z)
    if d > 13: return False
    for seg, a0, a1 in PONTES:
        if seg * 8 + a0 * 8 <= s <= seg * 8 + a1 * 8: return True
    return False
def altura(x, z):
    dM, hp, sM = perto_caminho(x, z)
    if dM <= LARG / 2: return hp - .03 if not em_ponte(x, z) else -45
    dV, hV, sV = seg_perto(T_VILA, x, z); dR, hR, _ = seg_perto(T_RAVINA, x, z)
    if dV <= LARG / 2: return hV - .03
    if dR <= LARG / 2: return hR - .03
    if dist_walk(x, z) <= 0: return 0   # vila, ponte, floresta e arena do chefe: chão no nível certo (0)
    M = massa(x, z); low = M
    def junta(d, a, b_, h):
        nonlocal low
        t = 0 if d <= a else 1 if d >= b_ else (d - a) / (b_ - a); low = min(low, h + sst(0, 1, t) * (M - h))
    for (x0, x1, z0, z1), (a_, b_) in zip(WALK, ((3, 17), (1.5, 6), (3, 13), (1.5, 6))):
        junta(math.hypot(max(x0 - x, 0, x - x1), max(z1 - z, 0, z - z0)), a_, b_, 0)
    junta(max(0, math.hypot(x - BOSS[0], z - BOSS[1]) - BOSS[2]), 2, 14, 0)
    junta(max(0, math.hypot(x, z - 30) - 13), 2, 12, .4)   # prado da Árvore-Tear
    if dV < 60:
        cav = V_CAVE[0] - 2 <= sV <= V_CAVE[1] + 2; beira = sV > V_CAVE[1]
        junta(dV - LARG / 2, 0 if cav else .8, 3.5 if cav else 7 if beira else 8, hV)   # caverna: paredes retas; desfiladeiro: paredes bem inclinadas
    if dR < 60: junta(dR - LARG / 2, 1, 11, hR)
    h = low
    dL = dist_walk(x, z)
    for x0, x1, z0, z1, H in BARREIRAS:
        dr = math.hypot(max(x0 - x, 0, x - x1), max(z1 - z, 0, z - z0))
        h = max(h, H * sst(.4, 3, dL) * (1 - sst(0, 8, dr)))
    if 22 < x < 31 and -40 < z < 54:   # rio da vila
        h = min(h, h + (-1.7 - h) * (1 - sst(2.4, 4.2, abs(x - 26.5))))
    if x > 152 and dM > LARG / 2 + 1: return -70
    if em_ponte(x, z): return -45
    if dM > 60: return h
    monte = alt_monte(x, z) + min(2.2, (dM - LARG / 2) * .22) + noise.noise(Vector((x * .08, z * .08, 2.2))) * 1.2 * sst(3, 10, dM)
    wL, wM = 1 / (dL * dL + 30), 1 / (dM * dM + 30)
    return (wL * h + wM * monte) / (wL + wM)
def brilho(nome, hx, forca=3):
    m = mat('janela_' + nome, hx, .4); b_ = m.node_tree.nodes['Principled BSDF']
    b_.inputs['Emission Color'].default_value = srgb(hx); b_.inputs['Emission Strength'].default_value = forca; return m
ETAPAS = []
def etapa(f): ETAPAS.append(f); return f
HGRID = {}
@etapa
def terreno():
    S = 1.5; X0, X1, Z0, Z1 = -134, 158, 60, -172
    nx, nz = int((X1 - X0) / S), int((Z0 - Z1) / S)
    bm = bmesh.new(); vs = {}; hs = []
    cl = bm.loops.layers.color.new('Col')
    for j in range(nz + 1):
        for i in range(nx + 1):
            x, z = X0 + i * S, Z0 - j * S; y = altura(x, z)
            if CH[1] < z < CH[0] and CHX[0] < x < CHX[1]: y = -26
            vs[i, j] = bm.verts.new(GP(x, z, y)); hs.append(round(y, 2))
    HGRID.update({'x0': X0, 'z0': Z0, 's': S, 'nx': nx + 1, 'nz': nz + 1, 'h': hs})
    def cor(x, z):
        n1 = noise.noise(Vector((x * .12, z * .12, 7))) * .5 + .5; n2 = noise.noise(Vector((x * .7, z * .7, 9))) * .5 + .5
        grass = (.18 + .1 * n1, .22 + .08 * n1, .06 + .02 * n2); dirt = (.36 + .05 * n2, .27 + .04 * n2, .17)
        trilha = perto_caminho(x, z)[0] <= LARG / 2 or seg_perto(T_VILA, x, z)[0] <= LARG / 2 or seg_perto(T_RAVINA, x, z)[0] <= LARG / 2
        rua = (abs(x + math.sin(z * .12) * .6) < 3.1 and -101 < z < 15 and abs(x) < 4) or math.hypot(x, z + 12) < 7.5
        if trilha or rua: return dirt
        if (-97 < z < -66 and abs(x) < 15) or math.hypot(x - BOSS[0], z - BOSS[1]) < BOSS[2] + 2: return (.3, .26, .2)
        if x > 40 and perto_caminho(x, z)[0] < 9: return (.34 + .06 * n2, .31 + .05 * n2, .26)  # beira de pedra da trilha
        return tuple(a * (.85 + .3 * n2) for a in grass)
    for j in range(nz):
        for i in range(nx):
            za, zb = Z0 - j * S, Z0 - (j + 1) * S; xa = X0 + i * S
            if ((CH[1] < za < CH[0]) or (CH[1] < zb < CH[0])) and CHX[0] < xa < CHX[1] - S: continue
            f = bm.faces.new((vs[i, j], vs[i + 1, j], vs[i + 1, j + 1], vs[i, j + 1])); f.smooth = True
            c = cor(X0 + (i + .5) * S, Z0 - (j + .5) * S)
            for l in f.loops: l[cl] = (c[0], c[1], c[2], 1)
    me = bpy.data.meshes.new('Terreno'); bm.to_mesh(me); bm.free()
    link(bpy.data.objects.new('Terreno', me), mat('terra', 0xffffff, .95, vc=True))
def paredao(nome, pts, topo, fundo, normal, m, rug=.9, seed=0):
    """parede de rocha irregular: pts = lista de (x,z) ao longo da borda; desce de topo(x,z) até fundo"""
    bm = bmesh.new(); L = 9; rows = []
    for k, (x, z) in enumerate(pts):
        col_ = []
        for j in range(L + 1):
            t = j / L; y0 = topo(x, z); y = y0 + (fundo - y0) * t
            n = noise.noise(Vector((x * .35 + seed, y * .35, seed * .7)))
            n2 = noise.noise(Vector((x * 1.3, y * 1.3, seed + 3))) * .3
            off = (n + n2) * rug * min(1, t * 4)
            col_.append(bm.verts.new(GP(x + normal[0] * off, z + normal[1] * off, y)))
        rows.append(col_)
    for k in range(len(rows) - 1):
        for j in range(L):
            f = bm.faces.new((rows[k][j], rows[k + 1][j], rows[k + 1][j + 1], rows[k][j + 1])); f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(nome); bm.to_mesh(me); bm.free(); return link(bpy.data.objects.new(nome, me), m)
@etapa
def fenda():
    m = mat('rocha_escura', 0x4a4038, .9)
    xs = [CHX[0] + k * 1.5 for k in range(int((CHX[1] - CHX[0]) / 1.5) + 1)]
    paredao('ParedeN', [(x, CH[0]) for x in xs], lambda x, z: altura(x, z), -30, (0, -1), m, 1.0, 1)
    paredao('ParedeS', [(x, CH[1]) for x in xs], lambda x, z: altura(x, z), -30, (0, 1), m, 1.0, 5)
    f = mat('fundo', 0x07050a, 1)
    caixa('Fundo', -28, -61.25, -29, 138, 16, 1, f, bev=0)
    agua = brilho('agua_lago', 0x2a5a78, .6); caixa('Lago', -28, -61.25, -17, 138, 14, .1, agua, bev=0)
    nev = mat('nevoa', 0x2a2236, 1); nev.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = srgb(0x6a4a9a); nev.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = .6
    caixa('Nevoa', -28, -61.25, -13, 138, 14, .05, nev, bev=0)
    queda = brilho('agua_queda', 0xcfe8ff, 1.2)
    for x in (CHX[0] + .5, CHX[1] - .5): caixa('Cachoeira', x, -61.25, -6, .6, 9, 24, queda, bev=0)
@etapa
def casas():
    pedra, reboco, madeira, telha, porta, janela = mat('pedra', 0x837a6c, .9), mat('reboco', 0xd2c4a6, .85), mat('madeira', 0x5a3e28, .7), mat('telha', 0x5e3528, .75), mat('porta', 0x3a2618, .6), mat('janela', 0xffb060, .4)
    janela.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = srgb(0xffa040); janela.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 3
    for k, (x, z) in enumerate([(-10.5, 9), (10.5, 8), (-10.5, -3), (10.5, -4.5), (-11, -24), (10.5, -23), (11, -34.5), (-16.5, 3), (17, -14)]):
        w, d, h = 5.6 + random.random() * 1.5, 4.6 + random.random() * 1.2, 2.6 + random.random() * .8
        caixa('Base', x, z, h / 2, d, w, h, pedra, bev=.06)
        caixa('Andar', x, z, h + .9, d - .15, w - .15, 1.6, reboco, bev=.02)
        for s in (-1, 1):  # vigas
            for t in (-.48, -.16, .16, .48): caixa('Viga', x + s * (d / 2 - .03), z + t * (w - .5), h + .9, .14, .16, 1.62, madeira, bev=.01)
            caixa('Viga', x + s * (d / 2 - .03), z, h + .15, .16, w, .16, madeira, bev=.01); caixa('Viga', x + s * (d / 2 - .03), z, h + 1.65, .16, w, .16, madeira, bev=.01)
        for s in (-1, 1): caixa('Telhado', x, z + s * (w * .26), h + 2.25, d + 1.0, w * .6, .16, telha, rx=-s * .6, bev=.02)
        caixa('Cumeeira', x, z, h + 2.62, d + 1.0, .26, .22, madeira, bev=.02)
        fx = x - math.copysign(d / 2 + .04, x)
        caixa('Porta', fx, z, 1.05, .1, 1.1, 2.1, porta, bev=.02)
        for t in (-1, 1): caixa('Janela', fx, z + t * w * .3, 1.6, .08, .7, .7, janela, bev=0); caixa('Moldura', fx, z + t * w * .3, 1.6, .1, .82, .82, madeira, bev=.01)
        if random.random() > .4: caixa('Chamine', x + d * .2, z - w * .25, h + 2.6, .6, .6, 1.6, pedra, bev=.04)
@etapa
def praca():
    pedra, madeira, pano = mat('pedra', 0x837a6c), mat('madeira', 0x5a3e28), mat('pano', 0x8a3a2a, .9)
    cil('Poco', 5, -18, .45, .9, .9, pedra, 24); cil('Agua', 5, -18, .92, .72, .04, mat('agua', 0x1a2a30, .1))
    for s in (-1, 1): caixa('Poste', 5 + s * .8, -18, 1.6, .14, .14, 1.5, madeira)
    caixa('Trave', 5, -18, 2.4, 2.2, .3, .14, madeira)
    for x, z, ry in [(-6, -10, .3), (-6.5, -15, -.2), (6.5, -7, .1)]:
        caixa('Banca', x, z, .45, 1.8, 1.0, .9, madeira, ry); caixa('Toldo', x, z, 2.4, 2.2, 1.5, .06, pano, ry, rx=.15)
        for s in (-1, 1): caixa('Poste', x + s * .8, z, 1.2, .1, .1, 2.4, madeira, ry)
    for k in range(0):
        x = math.copysign(6 + random.random() * 2, random.random() - .5); z = 12 - random.random() * 52
        if random.random() < .5: caixa('Caixote', x, z, .3, .6, .6, .6, madeira, random.random() * 3)
        else: cil('Barril', x, z, .45, .32, .9, madeira, 14, .28)
    for z in [12 - k * 9 for k in range(7)]:
        for s in (-1, 1):
            x = s * 4.2; caixa('PosteLume', x, z, 1.4, .18, .18, 2.8, madeira); caixa('Lanterna', x, z, 2.6, .24, .24, .34, mat('janela', 0xffb060))
    for z in [15 - k * 2.2 for k in range(26)]:
        for s in (-1, 1):
            if s < 0 and -40.5 < z < -27.5: continue  # abertura da cerca para a trilha das colinas
            caixa('Cerca', s * 19.8, z, .5, .12, .12, 1, madeira); caixa('Cerca', s * 19.8, z - 1.1, .75, .06, 2.2, .08, madeira)
    for x, z in [(-6.2, 2.2), (-6.2, -.2)]:
        cil('Boneco', x, z, .8, .07, 1.6, madeira, 8); cil('Palha', x, z, 1.25, .25, .8, mat('palha', 0xb8a060, .95), 12)
@etapa
def arvores():
    tronco, folha, folha2 = mat('tronco', 0x3e2e22, .9), mat('folha', 0x3d4c22, .85), mat('folha2', 0x56592a, .85)
    pos = [(-15, 12), (15, 12), (-14, -16), (15, -30), (-16, -38)]
    while len(pos) < 90:
        x, z = random.uniform(-64, 26), random.uniform(-166, 30)
        if (CH[1] - 2 < z < CH[0] + 2 and CHX[0] - 2 < x < CHX[1] + 2) or dist_walk(x, z) < 1.5 or perto_caminho(x, z)[0] < 5: continue
        if dist_walk(x, z) < 6 and abs(x) < 15 and -97 < z < -66: continue
        pos.append((x, z))
    for k, (x, z) in enumerate(pos):
        s = random.uniform(.8, 1.4); y = altura(x, z)
        tronco_obj(x, z, y + 1.6 * s, s, tronco)
        for q in range(3):
            r = rocha('Copa', x + random.uniform(-.9, .9) * s, z + random.uniform(-.9, .9) * s, y + (3.3 + q * .55) * s, (1.4 * s, 1.4 * s, 1.15 * s), folha if q % 2 else folha2, k * 4 + q)
@etapa
def pedras():
    m = mat('pedra_campo', 0x6e665a, .9)
    for k in range(70):
        x, z = random.uniform(-60, 26), random.uniform(-164, 30)
        if (CH[1] - 1 < z < CH[0] + 1 and CHX[0] - 2 < x < CHX[1] + 2) or dist_walk(x, z) < 2 or perto_caminho(x, z)[0] < 5: continue
        s = random.uniform(.5, 2); rocha('Pedra', x, z, altura(x, z), (s * 1.2, s, s * .7), m, k)
@etapa
def ponte():
    madeira, corda = mat('madeira', 0x5a3e28), mat('corda', 0x8a6a42, .9)
    z = -54.5
    while z > -68:
        if not (-64.1 < z < -58.4): caixa('Tabua', random.uniform(-.05, .05), z - .25, -.06, 3 + random.random() * .3, .44, .12, madeira, random.uniform(-.04, .04), bev=.01)
        z -= .5
    for sx in (-1.6, 1.6):
        for zz in (-54.8, -58.3, -64.2, -67.7): caixa('Poste', sx, zz, .5, .18, .18, 1.4, madeira)
    caixa('PosteCostura', -2.6, -53.6, 1.1, .32, .32, 2.2, mat('pedra', 0x837a6c)); caixa('Lume', -2.6, -53.6, 2.25, .5, .5, .15, mat('ouro', 0xb08a3e, .3, .8))
@etapa
def ravina():
    m = mat('rocha_ravina', 0x7a6a58, .9)
    zs = [-66 - k * 1.0 for k in range(33)]
    for sx in (-1, 1):
        paredao('Penhasco', [(sx * 15.2, z) for z in zs], lambda x, z: altura(x, z) + 7, -1, (-sx, 0), m, 1.1, 9 + sx)
    for x, z in [(-9, -76), (8, -85), (-6, -90), (10, -72), (-12, -94), (12, -80)]: rocha('Pedregulho', x, z, .3, (1.6, 1.4, 1.0), m, int(x * 7))
    # (as pedras da trilha antiga saíram: ficavam no meio do caminho novo das ruínas)
@etapa
def arena():
    m = mat('menir', 0x625c58, .85)
    for k in range(14):
        a = k / 14 * math.tau
        if min(abs(math.atan2(math.sin(a - t), math.cos(a - t))) for t in (-1.95, 1.45)) < .32: continue
        x, z = BOSS[0] + math.sin(a) * (BOSS[2] + 1.2), BOSS[1] + math.cos(a) * (BOSS[2] + 1.2); h = random.uniform(3, 5.5)
        caixa('Menir', x, z, h / 2, 1.2, .8, h, m, a + random.uniform(-.2, .2), bev=.12, rx=random.uniform(-.08, .08))
@etapa
def montanhas():
    m = mat('montanha', 0x5a5a68, .95); n = mat('neve', 0xd8d4d0, .6)
    for k in range(26):
        a = k / 26 * math.tau; r = 150 + random.random() * 60; x, z = math.sin(a) * r, -60 + math.cos(a) * r; h = random.uniform(40, 90)
        if x > -10 and -200 < z < 90: continue  # o lado da trilha da montanha fica livre
        o = cil('Montanha', x, z, h / 2 - 4, random.uniform(30, 55), h, m, 9, 0); o.rotation_euler.z = random.random() * 6
        cil('Neve', x, z, h * .85 - 4, random.uniform(8, 12), h * .3, n, 9, 0)

@etapa
def trilha_detalhes():
    m = mat('pedra_campo', 0x6e665a, .9); madeira = mat('madeira', 0x5a3e28); fogo = mat('janela', 0xffb060)
    tronco, folha = mat('tronco', 0x3e2e22, .9), mat('folha', 0x3d4c22, .85)
    for T, kk in [(T, kk) for T in (CAMINHO, T_VILA, T_RAVINA) for kk in range(0, len(T) - 1, 2)]:
        x, z, h = T[kk]; x2, z2, _ = T[kk + 1]; a = math.atan2(x2 - x, z2 - z); px, pz = math.cos(a), -math.sin(a)
        for sgn in (-1, 1):
            if False: rocha('PedraTrilha', x + px * sgn * (LARG / 2 + .9), z + pz * sgn * (LARG / 2 + .9), altura(x + px * sgn * (LARG / 2 + .9), z + pz * sgn * (LARG / 2 + .9)) + .1, (.8, .7, .5), m, kk * 3 + sgn)
        if kk % 10 == 0:  # tochas pelo caminho
            sx = x + px * (LARG / 2 - .4); sz = z + pz * (LARG / 2 - .4)
            caixa('PosteLume', sx, sz, h + 1, .16, .16, 2, madeira); caixa('Lanterna', sx, sz, h + 2.1, .28, .28, .3, fogo, bev=0)
    for k in range(0):  # árvores pela encosta (agora vêm do pacote de natureza)
        x, z = random.uniform(30, 150), random.uniform(-160, 36); y = altura(x, z)
        if y < -5 or perto_caminho(x, z)[0] < LARG / 2 + 3 or dist_walk(x, z) < 3: continue
        s = random.uniform(.8, 1.3); tronco_obj(x, z, y + 1.6 * s, s, tronco)
        for q in range(3): rocha('Copa', x + random.uniform(-.8, .8) * s, z + random.uniform(-.8, .8) * s, y + (3.3 + q * .55) * s, (1.4 * s, 1.4 * s, 1.15 * s), folha, k * 3 + q)
    pico = mat('montanha', 0x5a5a68, .95); neve = mat('neve', 0xd8d4d0, .6)
    for x, z, r, hh in [(40, -190, 30, 70), (120, -195, 35, 85), (70, 80, 38, 100), (-10, 75, 26, 60)]:  # picos em volta
        cil('Pico', x, z, hh / 2 - 4, r, hh, pico, 9, 0); cil('Neve', x, z, hh * .85 - 4, r * .22, hh * .3, neve, 9, 0)
@etapa
def serra_cristas():
    S = 2.0; X0, X1, Z0, Z1 = 159, 250, 25, -305
    nx, nz = int((X1 - X0) / S), int((Z0 - Z1) / S)
    bm = bmesh.new(); vs = {}; cl = bm.loops.layers.color.new('Col'); info = {}
    for j in range(nz + 1):
        for i in range(nx + 1):
            x, z = X0 + i * S, Z0 - j * S; best, bd = -85, 1e9
            for T in T_SERRA:
                d, h, _ = seg_perto(T, x, z)
                if d < 50: best = max(best, h - .03 - max(0, d - LARG / 2) * 1.35 + (noise.noise(Vector((x * .15, z * .15, 3))) * 1.5 if d > LARG / 2 + 1 else 0)); bd = min(bd, d)
            vs[i, j] = bm.verts.new(GP(x, z, best)); info[i, j] = bd
    for j in range(nz):
        for i in range(nx):
            f = bm.faces.new((vs[i, j], vs[i + 1, j], vs[i + 1, j + 1], vs[i, j + 1])); f.smooth = True
            n2 = noise.noise(Vector(((X0 + i * S) * .5, (Z0 - j * S) * .5, 5))) * .5 + .5; d = info[i, j]
            c = (.37 + .05 * n2, .3 + .04 * n2, .2) if d <= LARG / 2 else (.36 + .07 * n2, .35 + .07 * n2, .37 + .06 * n2) if d < 14 else (.22 + .05 * n2, .23 + .05 * n2, .27)
            for l in f.loops: l[cl] = (c[0], c[1], c[2], 1)
    me = bpy.data.meshes.new('Cristas'); bm.to_mesh(me); bm.free()
    link(bpy.data.objects.new('Cristas', me), mat('terra', 0xffffff, .95, vc=True))
    # rochas enormes nas curvas: escondem a próxima parte até você chegar perto
    m = mat('rocha_escura', 0x4a4038, .9); madeira = mat('madeira', 0x5a3e28); fogo = mat('janela', 0xffb060)
    for n, T in enumerate(T_SERRA):
        L = len(T)
        for q, fr in enumerate((.3, .55, .8)):
            k = int(L * fr); x, z, h = T[k]; x2, z2, _ = T[min(k + 1, L - 1)]; a = math.atan2(x2 - x, z2 - z); px, pz = math.cos(a), -math.sin(a); sg = 1 if q % 2 else -1
            rocha('Agulha', x + px * sg * 7.5, z + pz * sg * 7.5, h - 4, (5, 4.5, 13), m, n * 7 + q)
        for k in range(0, L - 1, 6):
            x, z, h = T[k]; x2, z2, _ = T[k + 1]; a = math.atan2(x2 - x, z2 - z); px, pz = math.cos(a), -math.sin(a)
            sx = x + px * (LARG / 2 - .4); sz = z + pz * (LARG / 2 - .4)
            caixa('PosteLume', sx, sz, h + 1, .16, .16, 2, madeira); caixa('Lanterna', sx, sz, h + 2.1, .28, .28, .3, fogo, bev=0)
CAV_S = []
CAV_IDX = []
BOCAS = []
CAVERNAS = [('vila', V_CAVE[0] / 113, V_CAVE[1] / 113), ('ravina', .55, .7), ('monte', .50, .63), ('serra1', .40, .58), ('serra2', .35, .6), ('serra3', .38, .62)]
@etapa
def cavernas():
    TR = {'vila': T_VILA, 'ravina': T_RAVINA, 'monte': CAMINHO, 'serra1': T_SERRA[0], 'serra2': T_SERRA[1], 'serra3': T_SERRA[2]}
    pedra = mat('rocha_caverna', 0x3a3430, .95); verde = mat('janela_verde', 0x5dffa0, .3)
    verde.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = srgb(0x40ff90); verde.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 4
    for nome, f0, f1 in CAVERNAS:
        T = TR[nome]; i0, i1 = int(len(T) * f0), int(len(T) * f1)
        acc = [0]
        for q in range(1, len(T)): acc.append(acc[-1] + math.hypot(T[q][0] - T[q - 1][0], T[q][1] - T[q - 1][1]))
        CAV_S.append([nome, round(acc[i0], 2), round(acc[i1], 2)])
        CAV_IDX.append((T, i0, i1))
        # túnel de rocha irregular: muitas faces, ruído em 3 escalas, saliências e cores em camadas
        bm = bmesh.new(); aneis = []; NA = 26; cl = bm.loops.layers.color.new('Col'); cores = []
        amostras = []
        for i in range(i0, i1):
            for q in range(3): amostras.append((i, q / 3))
        amostras.append((i1, 0))
        for i, fr in amostras:
            ax, az, ah = T[i]; bx, bz, bh = T[min(i + 1, len(T) - 1)]
            x, z, h = ax + (bx - ax) * fr, az + (bz - az) * fr, ah + (bh - ah) * fr
            if i < len(T) - 1: a = math.atan2(bx - ax, bz - az)
            px, pz = math.cos(a), -math.sin(a)
            boca = min((i + fr) - i0, i1 - (i + fr)) / 3.0; esc = .72 + .28 * min(1, boca)
            anel = []; ca = []
            for k in range(NA + 1):
                t = math.pi * (-.1 + 1.2 * k / NA); P = Vector((x * .22, z * .22, k * .45))
                n = noise.noise(P) * 1.1 + noise.noise(P * 2.7) * .55 + noise.noise(P * 6.1) * .22
                sal = max(0, noise.noise(Vector((x * .5, z * .5, k * 1.3)))) * 1.4   # saliências de pedra
                r = 6.8 + n - sal; hx = math.cos(t) * r; hy = max(-.7, math.sin(t) * (6.2 + n * .8 - sal * .5) * esc)
                anel.append(bm.verts.new(GP(x + px * hx, z + pz * hx, h - .45 + hy)))
                camada = noise.noise(Vector((hy * .9, x * .05, z * .05))) * .5 + .5; m2 = noise.noise(P * 4) * .5 + .5
                base = (.2 + .1 * camada, .17 + .08 * camada, .15 + .06 * camada)
                if hy < .3: base = (.16 + .05 * m2, .14 + .04 * m2, .12)
                ca.append(tuple(v * (.75 + .45 * m2) for v in base))
            aneis.append(anel); cores.append(ca)
        for j in range(len(aneis) - 1):
            for k in range(NA):
                f = bm.faces.new((aneis[j][k], aneis[j + 1][k], aneis[j + 1][k + 1], aneis[j][k + 1])); f.smooth = True
                for l, (jj, kk) in zip(f.loops, ((j, k), (j + 1, k), (j + 1, k + 1), (j, k + 1))): c_ = cores[jj][kk]; l[cl] = (c_[0], c_[1], c_[2], 1)
        me = bpy.data.meshes.new('Caverna'); bm.to_mesh(me); bm.free(); link(bpy.data.objects.new('Caverna', me), mat('rocha_caverna_vc', 0xffffff, .95, vc=True))
        # entradas e saídas: moldura de pedras grandes, pedra de cima, cristais e lanternas dos lados
        pedraB, madeiraB, fogoB = mat('rocha_boca', 0x5a4c40, .9), mat('madeira', 0x5a3e28), mat('janela', 0xffb060)
        for ib, sgn in ((i0, -1), (i1, 1)):
            x, z, h = T[ib]; xa, za, _ = T[min(ib + 1, len(T) - 1)] if ib < len(T) - 1 else T[ib]; xb, zb, _ = T[max(ib - 1, 0)]
            a = math.atan2(xa - xb, za - zb); fx, fz = math.sin(a) * sgn, math.cos(a) * sgn; px, pz = math.cos(a), -math.sin(a)
            cx, cz = x + fx * .8, z + fz * .8
            for k in range(13):
                t = math.pi * (-.06 + 1.12 * k / 12); r = 7.3 + random.uniform(0, .9)
                s = random.uniform(1.4, 2.4) * (1.25 if 3 < k < 9 else 1)
                rocha('RochaBoca', cx + px * math.cos(t) * r, cz + pz * math.cos(t) * r, h - .45 + max(-.3, math.sin(t) * 4.6), (s, s * .9, s * 1.1), pedraB, k + ib)
            rocha('RochaBoca', cx, cz, h + 5.4, (4.2, 2.2, 1.8), pedraB, ib + 7)
            for sg in (-1, 1):
                bx, bz = cx + px * sg * 4.6 + fx * 1.2, cz + pz * sg * 4.6 + fz * 1.2
                caixa('PosteLume', bx, bz, h + 1.1, .2, .2, 2.2, madeiraB, bev=0); caixa('Lanterna', bx, bz, h + 2.3, .3, .3, .36, fogoB, bev=0)
                for q in range(4):
                    s2 = random.uniform(.5, 1.3); o = cil('CristalG' if q == 0 else 'Cristal', bx + px * sg * random.uniform(.6, 1.4) + random.uniform(-.4, .4), bz + pz * sg * random.uniform(.6, 1.4) + random.uniform(-.4, .4), h + s2 * .9, .28 * s2, 2.3 * s2, verde, 5, 0)
                    o.rotation_euler = (random.uniform(-.5, .5), random.uniform(-.5, .5), random.uniform(0, 3))
            BOCAS.append((cx, cz, h, a, px, pz, fx, fz))
        pontas, veio = mat('rocha_ponta', 0x4a4038, .9), brilho('veio_verde', 0x3dff9a, 2.5)
        for i in range(i0, i1):
            x, z, h = T[i]; x2, z2, _ = T[i + 1]; a = math.atan2(x2 - x, z2 - z); px, pz = math.cos(a), -math.sin(a)
            for q in range(random.randint(2, 4)):   # estalactites no teto
                t = random.uniform(.3, .7) * math.pi; r = random.uniform(4.5, 6); ox = math.cos(t) * r; L = random.uniform(.7, 2.2)
                topo = h - .45 + math.sin(t) * 5.6
                if topo - L < h + 3.8: L = max(.3, topo - h - 3.8)
                cil('Estalactite', x + px * ox, z + pz * ox, topo - L / 2, .01, L, pontas, 6, random.uniform(.25, .6))
            for sg in (-1, 1):   # estalagmites e pedras na base da parede
                if random.random() < .6:
                    d = random.uniform(3.8, 5.6); L = random.uniform(.5, 2.4)
                    cil('Estalagmite', x + px * sg * d, z + pz * sg * d, h + L / 2 - .2, random.uniform(.3, .7), L, pontas, 6, .01)
                if random.random() < .5: rocha('PedraCaverna', x + px * sg * random.uniform(4.6, 6), z + pz * sg * random.uniform(4.6, 6), h + .1, (random.uniform(.6, 1.4), random.uniform(.6, 1.2), random.uniform(.4, 1)), pontas, i * 2 + sg)
            if False:   # (veios tirados: ficavam soltos no ar)
                sg = random.choice((-1, 1)); t = random.uniform(.15, .45) * math.pi; r = 6.1; ox = sg * math.cos(t) * r
                caixa('Veio', x + px * ox, z + pz * ox, h - .45 + math.sin(t) * 5.6, .08, random.uniform(1.5, 3.5), .12, veio, a, rx=random.uniform(-.6, .6), bev=0)
            if (i - i0) % 4 == 0:   # aglomerado de cristais
                sg = random.choice((-1, 1)); d = random.uniform(4.2, 5.2); cx, cz = x + px * sg * d, z + pz * sg * d
                for q in range(random.randint(3, 6)):
                    s = random.uniform(.4, 1.2); o = cil('CristalG' if q == 0 and (i - i0) % 8 == 0 else 'Cristal', cx + random.uniform(-.5, .5), cz + random.uniform(-.5, .5), h + s * .9, .26 * s, 2.2 * s, verde, 5, 0)
                    o.rotation_euler = (random.uniform(-.6, .6), random.uniform(-.6, .6), random.uniform(0, 3))
    # pedras de lume verdes na beira das trilhas (o caminho brilha de leve)
    for T in (T_VILA, T_RAVINA, CAMINHO) + tuple(T_SERRA):
        for i in range(3, len(T) - 1, 7):
            x, z, h = T[i]; x2, z2, _ = T[i + 1]; a = math.atan2(x2 - x, z2 - z); px, pz = math.cos(a), -math.sin(a); sg = 1 if i % 2 else -1
            o = cil('Cristal', x + px * sg * (LARG / 2 + .3), z + pz * sg * (LARG / 2 + .3), h + .35, .18, .9, verde, 5, 0); o.rotation_euler = (.3 * sg, .2, i)
# ===================== MUNDO NOVO: marcos e detalhes de cada área =====================
COLISAO = []
def sol(x, z, r): COLISAO.append([round(x, 2), round(z, 2), round(r, 2)])
def lado(T, i, d):
    x, z, h = T[i]; x2, z2, _ = T[min(i + 1, len(T) - 1)] if i < len(T) - 1 else (T[i][0] + (T[i][0] - T[i - 1][0]), T[i][1] + (T[i][1] - T[i - 1][1]), 0)
    a = math.atan2(x2 - x, z2 - z); return x + math.cos(a) * d, z - math.sin(a) * d, h, a
@etapa
def arvore_tear():  # o marco da vila: uma árvore gigante com fios de lume
    tronco, folha, fio = mat('tronco_velho', 0x4a3426, .95), mat('folha_tear', 0x46602a, .8), brilho('fio', 0xffc860, 4)
    X, Z = 0, 31; y = altura(X, Z)
    cil('TroncoTear', X, Z, y + 9, 2.6, 20, tronco, 12, 1.6)
    for k in range(6):
        a = k / 6 * math.tau; caixa('Raiz', X + math.sin(a) * 2.8, Z + math.cos(a) * 2.8, y + .6, 1.1, 3.6, 1.4, tronco, a, rx=.5)
    for k in range(9):
        a = k / 9 * math.tau; r = 5 + random.random() * 3
        rocha('CopaTear', X + math.sin(a) * r, Z + math.cos(a) * r, y + 19 + random.random() * 3, (5, 5, 3.6), folha, k)
    rocha('CopaTear', X, Z, y + 23, (7, 7, 4.5), folha, 9)
    for k in range(10):  # fios dourados pendurados
        a = k / 10 * math.tau; r = 4 + random.random() * 4
        caixa('FioTear', X + math.sin(a) * r, Z + math.cos(a) * r, y + 13, .06, .06, 9 + random.random() * 4, fio, bev=0)
    sol(X, Z, 3.2)
@etapa
def arco_natural():  # arco de pedra sobre a trilha das colinas
    m = mat('rocha_arco', 0x7a6a5a, .9)
    for i in (int(len(T_VILA) * .2), int(len(T_VILA) * .78)):
        xa, za, h, a = lado(T_VILA, i, LARG / 2 + 1.6); xb, zb, _, _ = lado(T_VILA, i, -(LARG / 2 + 1.6))
        for x, z in ((xa, za), (xb, zb)): rocha('PilarArco', x, z, h + 3, (1.6, 1.6, 4.5), m, i); sol(x, z, 1.4)
        caixa('TopoArco', (xa + xb) / 2, (za + zb) / 2, h + 7.5, LARG + 6, 2.4, 1.8, m, a + math.pi / 2, bev=.3)
        rocha('TopoArco', (xa + xb) / 2, (za + zb) / 2, h + 8.3, (4.5, 2, 1.6), m, i + 3)
@etapa
def abismo():  # agulhas de pedra saindo da névoa do abismo
    m = mat('rocha_abismo', 0x4a4048, .9); cr = brilho('cristal_abismo', 0x7a5aff, 3)
    for k in range(16):
        x = random.uniform(CHX[0] + 4, CHX[1] - 4)
        if abs(x) < 8: continue
        z = random.uniform(CH[1] + 2.5, CH[0] - 2.5); h = random.uniform(8, 22)
        cil('AgulhaAbismo', x, z, -18 + h / 2, random.uniform(1, 2.2), h, m, 7, .3)
        if k % 3 == 0: cil('CristalAbismo', x, z, -18 + h + .5, .4, 1.6, cr, 5, 0)
@etapa
def floresta_gigante():  # árvores enormes e cogumelos que brilham
    tronco, folha, cog, chapeu = mat('tronco_gigante', 0x3a2c20, .95), mat('folha_gigante', 0x2e4a24, .85), mat('cogumelo', 0xd8ccb8, .7), brilho('cogumelo', 0x50c8ff, 3)
    for x, z in []:  # (as árvores gigantes agora são as retorcidas do pacote)
        s = random.uniform(1, 1.3); y = altura(x, z)
        cil('TroncoGigante', x, z, y + 7 * s, 1.25 * s, 15 * s, tronco, 10, .9 * s)
        for q in range(4):
            a = q / 4 * math.tau + random.random(); caixa('RaizGigante', x + math.sin(a) * 1.5 * s, z + math.cos(a) * 1.5 * s, y + .4, .7, 2.6 * s, .9, tronco, a, rx=.45)
        for q in range(4): rocha('CopaGigante', x + random.uniform(-3, 3), z + random.uniform(-3, 3), y + 15 * s + q * .8, (4.5 * s, 4.5 * s, 2.6), folha, q + int(z))
        sol(x, z, 1.3 * s)
    for k in range(40):
        x = random.choice((-1, 1)) * random.uniform(8.5, 14); z = random.uniform(-95, -69); y = altura(x, z); s = random.uniform(.4, 1)
        cil('PeCogumelo', x, z, y + .35 * s, .1 * s, .7 * s, cog, 6); cil('Cogumelo', x, z, y + .75 * s, .45 * s, .22 * s, chapeu, 10, .1 * s)
@etapa
def ruinas():  # ruínas antigas pela trilha até a clareira do chefe
    pedra, musgo = mat('ruina', 0x8a8478, .9), mat('ruina_musgo', 0x6a7458, .9); runa = brilho('runa', 0x60ffb0, 2.5)
    T = T_RAVINA
    for i in range(4, len(T) - 3, 5):
        for sg in (-1, 1):
            if random.random() < .25: continue
            x, z, h, a = lado(T, i, sg * (LARG / 2 + 1.1)); alt = random.choice((5.5, 4.8, 2.2, 1.4))
            cil('Coluna', x, z, h + alt / 2, .55, alt, pedra if alt > 3 else musgo, 12)
            cil('BaseColuna', x, z, h + .2, .8, .4, pedra, 8); sol(x, z, .8)
            if alt > 3: caixa('Capitel', x, z, h + alt + .15, 1.4, 1.4, .3, pedra, a, bev=.05)
            else: dx_, dz_ = random.uniform(-1.5, 1.5), random.uniform(-1.5, 1.5); rocha('Destroco', x + dx_, z + dz_, h + .2, (.8, .6, .4), musgo, i); sol(x + dx_, z + dz_, .7)
    for f in (.3, .62):  # portais de ruína por cima do caminho
        i = int(len(T) * f); xa, za, h, a = lado(T, i, LARG / 2 + 1.1); xb, zb, _, _ = lado(T, i, -(LARG / 2 + 1.1))
        for x, z in ((xa, za), (xb, zb)): cil('ColunaPortal', x, z, h + 3.5, .65, 7, pedra, 12); sol(x, z, .8)
        caixa('Lintel', (xa + xb) / 2, (za + zb) / 2, h + 7.3, LARG + 3.4, 1.2, .9, pedra, a + math.pi / 2, bev=.08)
        caixa('Runa', (xa + xb) / 2, (za + zb) / 2, h + 7.3, 1.4, 1.25, .3, runa, a + math.pi / 2, bev=0)
    # estátua quebrada atrás da arena (marco da clareira)
    cil('Pedestal', 0, -151, altura(0, -151) + 1, 3.5, 2, pedra, 8); caixa('Estatua', 0, -151, altura(0, -151) + 6, 2.2, 1.6, 8, pedra, .2, bev=.2)
    rocha('CabecaEstatua', 3, -147, altura(3, -147) + .8, (1.3, 1.3, 1.3), musgo, 4)
@etapa
def runas_arena():  # círculo de runas no chão da arena
    runa = brilho('runa_arena', 0xff6090, 2)
    for k in range(24):
        a = k / 24 * math.tau
        caixa('RunaChao', BOSS[0] + math.sin(a) * 12, BOSS[1] + math.cos(a) * 12, .03, .5, 1.6, .04, runa, a, bev=0)
    for k in range(8):
        a = k / 8 * math.tau; caixa('RunaChao', BOSS[0] + math.sin(a) * 6, BOSS[1] + math.cos(a) * 6, .03, .35, 1.0, .04, runa, a + .7, bev=0)
@etapa
def montanha_cordas():  # postes com corda na beira da subida e neve no alto
    madeira, corda, neve = mat('madeira', 0x5a3e28), mat('corda', 0x8a6a42, .9), mat('neve', 0xd8d4d0, .6)
    T = CAMINHO
    for i in range(2, len(T) - 2, 3):
        x, z, h, a = lado(T, i, LARG / 2 + .2)
        if altura(x + math.cos(a) * 3, z - math.sin(a) * 3) > h - 2: x, z, h, a = lado(T, i, -(LARG / 2 + .2))
        caixa('PosteCorda', x, z, h + .55, .16, .16, 1.2, madeira, bev=0)
        x2, z2, h2, _ = lado(T, i + 3, LARG / 2 + .2) if i + 3 < len(T) else (x, z, h, a)
        if math.hypot(x2 - x, z2 - z) < 12:
            caixa('Corda', (x + x2) / 2, (z + z2) / 2, (h + h2) / 2 + .95, .05, math.hypot(x2 - x, z2 - z), .05, corda, math.atan2(x2 - x, z2 - z), bev=0)
    for k in range(30):
        i = random.randrange(len(T) * 2 // 3, len(T)); x, z, h, _ = lado(T, i, random.choice((-1, 1)) * random.uniform(5, 14))
        y = altura(x, z)
        if y > 25: rocha('Neve', x, z, y, (random.uniform(1.5, 3.5), random.uniform(1.5, 3), .4), neve, k)
@etapa
def ilhas_flutuantes():  # pedaços de rocha flutuando em volta da Serra
    m = mat('rocha_flutua', 0x6a5e5a, .9); cr = brilho('cristal_serra', 0x60ffc8, 3.5); grama = mat('grama_ilha', 0x5a6a34, .9)
    for k in range(22):
        x = SX + random.choice((-1, 1)) * random.uniform(30, 75); z = random.uniform(-300, 20); y = HS + random.uniform(-10, 25); s = random.uniform(2, 6)
        rocha('IlhaFlutua', x, z, y, (s, s, s * 1.6), m, k); rocha('TopoIlha', x, z, y + s * 1.1, (s * .9, s * .9, .5), grama, k + 1)
        if k % 2 == 0: cil('CristalIlha', x, z, y + s * 1.4, .35, 1.8, cr, 5, 0)
# ===================== CENÁRIO COM MODELOS PRONTOS (Quaternius, CC0) =====================
INFO = {"CommonTree_1":{"h":7.02,"y0":-0.24,"r":2.52,"tris":0},"CommonTree_2":{"h":7.4,"y0":-0.24,"r":2.53,"tris":0},"CommonTree_3":{"h":9.18,"y0":-0.24,"r":2.35,"tris":0},"CommonTree_4":{"h":9.2,"y0":-0.24,"r":2.11,"tris":0},"CommonTree_5":{"h":6.76,"y0":-0.24,"r":2.16,"tris":0},"Pine_1":{"h":7.08,"y0":-0.24,"r":2.88,"tris":0},"Pine_2":{"h":7.14,"y0":-0.24,"r":3.3,"tris":0},"Pine_3":{"h":7.16,"y0":-0.24,"r":2.61,"tris":0},"Pine_4":{"h":10.0,"y0":-0.24,"r":3.34,"tris":0},"Pine_5":{"h":8.49,"y0":-0.24,"r":3.78,"tris":0},"TwistedTree_1":{"h":16.52,"y0":-0.2,"r":11.68,"tris":0},"TwistedTree_2":{"h":18.75,"y0":-0.2,"r":7.07,"tris":0},"TwistedTree_3":{"h":15.87,"y0":-0.2,"r":7.0,"tris":0},"TwistedTree_4":{"h":18.54,"y0":-0.2,"r":7.29,"tris":0},"TwistedTree_5":{"h":15.46,"y0":-0.2,"r":6.36,"tris":0},"DeadTree_1":{"h":9.16,"y0":-0.34,"r":3.73,"tris":0},"DeadTree_2":{"h":11.15,"y0":-0.34,"r":5.04,"tris":0},"DeadTree_3":{"h":12.94,"y0":-0.34,"r":4.07,"tris":0},"DeadTree_4":{"h":12.44,"y0":-0.34,"r":4.84,"tris":0},"Bush_Common":{"h":1.35,"y0":-0.23,"r":1.06,"tris":0},"Bush_Common_Flowers":{"h":1.35,"y0":-0.23,"r":1.06,"tris":0},"Fern_1":{"h":0.76,"y0":-0.08,"r":1.45,"tris":0},"Plant_1_Big":{"h":2.31,"y0":-0.04,"r":1.17,"tris":0},"Plant_7_Big":{"h":0.3,"y0":0.05,"r":0.89,"tris":0},"Mushroom_Common":{"h":0.45,"y0":-0.02,"r":0.51,"tris":0},"Mushroom_Laetiporus":{"h":0.61,"y0":-0.16,"r":0.84,"tris":0},"Rock_Medium_1":{"h":1.99,"y0":-0.27,"r":1.86,"tris":0},"Rock_Medium_2":{"h":1.85,"y0":-0.05,"r":1.88,"tris":0},"Rock_Medium_3":{"h":2.0,"y0":-0.32,"r":2.61,"tris":0},"Pebble_Round_1":{"h":0.09,"y0":-0.01,"r":0.28,"tris":0},"Pebble_Round_3":{"h":0.1,"y0":-0.0,"r":0.28,"tris":0},"Pebble_Square_2":{"h":0.14,"y0":-0.01,"r":0.25,"tris":0},"Grass_Common_Tall":{"h":1.84,"y0":-0.03,"r":0.57,"tris":0},"Grass_Wispy_Tall":{"h":1.64,"y0":-0.04,"r":0.92,"tris":0},"Flower_3_Group":{"h":2.02,"y0":-0.03,"r":0.89,"tris":0},"Flower_4_Group":{"h":2.43,"y0":-0.06,"r":0.99,"tris":0},"Clover_1":{"h":1.13,"y0":-0.01,"r":0.53,"tris":0},"RockPath_Round_Wide":{"h":0.1,"y0":-0.01,"r":1.35,"tris":0},"RockPath_Square_Wide":{"h":0.17,"y0":-0.01,"r":1.38,"tris":0},"Barrel":{"h":0.9,"y0":0.0,"r":0.35,"tris":0},"Barrel_Apples":{"h":0.9,"y0":0.0,"r":0.35,"tris":0},"Crate_Wooden":{"h":0.88,"y0":-0.05,"r":0.58,"tris":0},"FarmCrate_Apple":{"h":0.23,"y0":-0.02,"r":0.37,"tris":0},"FarmCrate_Carrot":{"h":0.4,"y0":-0.02,"r":0.43,"tris":0},"Stall_Cart_Empty":{"h":2.63,"y0":-0.0,"r":2.13,"tris":0},"Stall_Empty":{"h":2.62,"y0":-0.0,"r":1.01,"tris":0},"Banner_1":{"h":0.84,"y0":-1.55,"r":1.61,"tris":0},"Banner_2":{"h":0.84,"y0":-1.23,"r":1.61,"tris":0},"Bench":{"h":0.53,"y0":-0.01,"r":1.41,"tris":0},"Anvil":{"h":0.56,"y0":0.0,"r":0.6,"tris":0},"Workbench":{"h":0.89,"y0":0.0,"r":1.13,"tris":0},"Torch_Metal":{"h":0.37,"y0":-0.28,"r":0.39,"tris":0},"Bucket_Wooden_1":{"h":0.29,"y0":0.0,"r":0.22,"tris":0},"Cauldron":{"h":0.81,"y0":-0.0,"r":0.5,"tris":0},"Lantern_Wall":{"h":1.42,"y0":0.08,"r":1.25,"tris":0},"WeaponStand":{"h":1.11,"y0":-0.0,"r":0.84,"tris":0},"Table_Large":{"h":0.81,"y0":0.0,"r":1.53,"tris":0},"Pot_1":{"h":0.2,"y0":-0.02,"r":0.27,"tris":0},"Vase_Rubble_Medium":{"h":0.18,"y0":0.0,"r":0.42,"tris":0},"Wall_Plaster_Straight":{"h":3.12,"y0":-0.0,"r":1.05,"tris":0},"Wall_UnevenBrick_Straight":{"h":3.12,"y0":0.0,"r":1.05,"tris":0},"Wall_Plaster_WoodGrid":{"h":3.12,"y0":0.0,"r":1.05,"tris":0},"Wall_UnevenBrick_Door_Round":{"h":3.12,"y0":0.0,"r":1.05,"tris":0},"Wall_Plaster_Door_Round":{"h":3.12,"y0":0.0,"r":1.05,"tris":0},"Wall_Plaster_Window_Wide_Round":{"h":3.12,"y0":0.0,"r":1.05,"tris":0},"Wall_UnevenBrick_Window_Wide_Round":{"h":3.12,"y0":0.0,"r":1.05,"tris":0},"Window_Wide_Round1":{"h":2.74,"y0":1.02,"r":0.74,"tris":0},"WindowShutters_Wide_Round_Open":{"h":2.74,"y0":1.09,"r":1.26,"tris":0},"Door_1_Round":{"h":2.35,"y0":0.03,"r":1.07,"tris":0},"Corner_Exterior_Wood":{"h":3.0,"y0":-0.0,"r":0.16,"tris":0},"Corner_Exterior_Brick":{"h":3.01,"y0":-0.01,"r":0.39,"tris":0},"Roof_RoundTiles_4x6":{"h":3.72,"y0":-0.52,"r":4.57,"tris":0},"Roof_Front_Brick4":{"h":2.94,"y0":-0.13,"r":2.24,"tris":0},"Prop_Wagon":{"h":1.53,"y0":0.0,"r":3.23,"tris":0},"Prop_WoodenFence_Single":{"h":0.81,"y0":-0.03,"r":1.03,"tris":0},"Prop_WoodenFence_Extension1":{"h":0.81,"y0":-0.03,"r":1.03,"tris":0},"Prop_MetalFence_Simple":{"h":2.87,"y0":-0.0,"r":0.98,"tris":0},"Prop_Crate":{"h":1.06,"y0":0.0,"r":0.77,"tris":0},"Prop_Vine2":{"h":0.48,"y0":-2.12,"r":0.89,"tris":0},"Prop_Support":{"h":2.92,"y0":1.21,"r":1.92,"tris":0},"Prop_Chimney":{"h":3.18,"y0":0.0,"r":0.71,"tris":0}}
PROPS = []
LIB = {}
def carregar_biblioteca():
    p = os.path.join(OUT, 'cenario.glb')
    antes = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=p)
    bib = bpy.data.collections.new('Biblioteca'); scn.collection.children.link(bib); bib.hide_viewport = True; bib.hide_render = True
    for o in set(bpy.data.objects) - antes:
        for c in list(o.users_collection): c.objects.unlink(o)
        bib.objects.link(o)
        if o.type == 'MESH': LIB[o.name.split('.')[0]] = o
CEN = None
def por(nome, x, z, yaw=None, s=1.0, y=None, sol_r=None):
    global CEN
    if nome not in INFO: return
    if nome.startswith('Rock_'):   # pedra grande: colisão do tamanho dela e nunca dentro do caminho
        rv = INFO[nome]['r'] * s
        if dist_walk(x, z) < rv * .85: return
        sol_r = INFO[nome]['r'] * .8
    if yaw is None: yaw = random.uniform(0, math.tau)
    if y is None: y = altura(x, z)
    PROPS.append([nome, round(x, 2), round(y, 2), round(z, 2), round(yaw, 3), round(s, 3)])
    if sol_r: sol(x, z, sol_r * s)
    src = LIB.get(nome)
    if src is not None:
        if CEN is None: CEN = bpy.data.collections.new('Cenario'); scn.collection.children.link(CEN)
        o = bpy.data.objects.new('P_' + nome, src.data); CEN.objects.link(o); o.location = GP(x, z, y); o.rotation_euler = (math.radians(90) if abs(src.rotation_euler.x) > 1 else 0, 0, -yaw); o.scale = (s, s, s)
def livre(x, z, folga=2.5):
    if CH[1] - 3 < z < CH[0] + 3 and CHX[0] - 3 < x < CHX[1] + 3: return False
    if 21 < x < 32 and -42 < z < 56: return False  # rio
    if dist_walk(x, z) < folga: return False
    for T in (CAMINHO, T_VILA, T_RAVINA):
        if seg_perto(T, x, z)[0] < LARG / 2 + folga: return False
    if math.hypot(x, z - 31) < 9: return False  # Árvore-Tear
    return altura(x, z) > -4
@etapa
def cenario_natureza():
    carregar_biblioteca()
    ARV = ['CommonTree_%d' % i for i in range(1, 6)]; PIN = ['Pine_%d' % i for i in range(1, 6)]; SEC = ['DeadTree_%d' % i for i in range(1, 5)]; TOR = ['TwistedTree_%d' % i for i in range(1, 6)]
    for gx in range(-68, 158, 7):
        for gz in range(38, -172, -7):
            x, z = gx + random.uniform(-3, 3), gz + random.uniform(-3, 3)
            if not livre(x, z): continue
            y = altura(x, z); r = random.random()
            if y > 14 and dist_walk(x, z) > 12 and perto_caminho(x, z)[0] > 12 and random.random() < .6: continue  # em cima da montanha: menos árvores
            if z > -46 and abs(x) < 45:   # em volta da vila: árvores comuns e arbustos
                if r < .45: por(random.choice(ARV), x, z, s=random.uniform(.8, 1.15), sol_r=.45)
                elif r < .75: por(random.choice(['Bush_Common', 'Bush_Common_Flowers']), x, z, s=random.uniform(1, 1.6))
                elif r < .85: por(random.choice(['Rock_Medium_1', 'Rock_Medium_2', 'Rock_Medium_3']), x, z, s=random.uniform(.6, 1.2), sol_r=1.1)
            elif -100 < z <= -46 and x < 30:   # floresta: pinheiros e árvores, bem fechada
                if r < .7: por(random.choice(PIN + ARV[:3]), x, z, s=random.uniform(.9, 1.3), sol_r=.45)
                elif r < .85: por(random.choice(['Fern_1', 'Plant_1_Big', 'Bush_Common']), x, z, s=random.uniform(1, 1.8))
            elif z <= -100 and x < 30:   # ruínas e clareira: árvores secas e retorcidas
                if r < .3: por(random.choice(SEC), x, z, s=random.uniform(.6, .9), sol_r=.6)
                elif r < .4: por(random.choice(TOR), x, z, s=random.uniform(.45, .6), sol_r=1.2)
                elif r < .6: por(random.choice(['Rock_Medium_1', 'Rock_Medium_3']), x, z, s=random.uniform(.8, 1.6), sol_r=1.2)
            else:   # encosta da montanha: pinheiros, que rareiam lá no alto
                if y > 30 and r < .5: continue
                if r < .55: por(random.choice(PIN), x, z, s=random.uniform(.8, 1.25), sol_r=.45)
                elif r < .75: por(random.choice(['Rock_Medium_1', 'Rock_Medium_2', 'Rock_Medium_3']), x, z, s=random.uniform(.7, 1.5), sol_r=1.1)
    # árvores gigantes retorcidas na floresta (no lugar das que eu tinha feito à mão)
    for x, z in [(-21, -72), (21, -77), (-23, -88), (22, -93), (-20, -99), (24, -66)]:
        por(random.choice(TOR), x, z, s=random.uniform(.7, .85), sol_r=1.5)
    # beira das trilhas: capim, flores, samambaias, pedrinhas e cogumelos
    for T in (T_VILA, T_RAVINA, CAMINHO):
        for i in range(0, len(T) - 1):
            for sg in (-1, 1):
                if random.random() < .45: continue
                x, z, h, a = lado(T, i, sg * (LARG / 2 + random.uniform(.7, 2.6)))
                if dist_walk(x, z) < .5: continue
                k = random.random(); hy = altura(x, z)
                nome = ('Grass_Common_Tall' if k < .3 else 'Grass_Wispy_Tall' if k < .5 else 'Flower_3_Group' if k < .6 and T is not CAMINHO else 'Flower_4_Group' if k < .67 and T is not CAMINHO
                        else 'Fern_1' if k < .78 else 'Mushroom_Common' if k < .84 and T is T_RAVINA else 'Pebble_Round_1' if k < .9 else 'Clover_1')
                por(nome, x, z, s=random.uniform(.7, 1.1), y=hy)
    # flores e capim dentro e em volta da vila (sem tampar a rua)
    for k in range(70):
        x, z = random.choice((-1, 1)) * random.uniform(13, 19.3), random.uniform(-41, 15)
        por(random.choice(['Grass_Common_Tall', 'Flower_3_Group', 'Flower_4_Group', 'Clover_1', 'Bush_Common_Flowers']), x, z, s=random.uniform(.6, 1))
    for k in range(40):   # cogumelos e samambaias na floresta
        x, z = random.choice((-1, 1)) * random.uniform(8.5, 13.5), random.uniform(-95, -69)
        por(random.choice(['Mushroom_Common', 'Mushroom_Laetiporus', 'Fern_1', 'Plant_7_Big']), x, z, s=random.uniform(.8, 1.5))
CASAS = [(-10.5, 9), (10.5, 8), (-10.5, -3), (10.5, -4.5), (-11, -24), (10.5, -23), (11, -34.5), (-16.5, 3), (17, -14)]
@etapa
def cavernas_pedras():
    for cx, cz, h, a, px, pz, fx, fz in BOCAS:   # cipós pendurados e plantas na boca das cavernas
        for k in range(7):
            t = math.pi * (.15 + .7 * k / 6); r = 6.8
            por('Prop_Vine2', cx + px * math.cos(t) * r - fx * .3, cz + pz * math.cos(t) * r - fz * .3, a + random.uniform(-.3, .3), random.uniform(1.4, 2.2), h - .45 + math.sin(t) * 5.2)
        for k in range(10):
            sg = random.choice((-1, 1)); d = random.uniform(3.4, 6.5)
            por(random.choice(['Fern_1', 'Grass_Wispy_Tall', 'Grass_Common_Tall', 'Plant_1_Big', 'Flower_3_Group']), cx + px * sg * d + fx * random.uniform(0, 3), cz + pz * sg * d + fz * random.uniform(0, 3), s=random.uniform(.8, 1.3), y=h)
    for T, i0, i1 in CAV_IDX:
        for i in range(i0, i1, 2):
            x, z, h, a = lado(T, i, random.choice((-1, 1)) * random.uniform(4.4, 5.8))
            por(random.choice(['Rock_Medium_1', 'Rock_Medium_2', 'Rock_Medium_3']), x, z, s=random.uniform(.5, 1.1), y=T[i][2] - .2)
            if random.random() < .6:
                x, z, h, a = lado(T, i + 1, random.choice((-1, 1)) * random.uniform(3.5, 4.4)); por(random.choice(['Pebble_Round_1', 'Pebble_Round_3', 'Pebble_Square_2', 'Mushroom_Common']), x, z, s=random.uniform(.8, 1.4), y=T[i][2])
@etapa
def casas_modulares():  # casas montadas com as peças da vila medieval (4 m x 6 m, telhado de telhas)
    for k, (X, Z) in enumerate(CASAS):
        tijolo = k % 3 == 1; rua = -1 if X > 0 else 1   # lado que dá para a rua
        lisa, porta, janela = ('Wall_UnevenBrick_Straight', 'Wall_UnevenBrick_Door_Round', 'Wall_UnevenBrick_Window_Wide_Round') if tijolo else (random.choice(['Wall_Plaster_Straight', 'Wall_Plaster_WoodGrid']), 'Wall_Plaster_Door_Round', 'Wall_Plaster_Window_Wide_Round')
        def parede(nome, lx, lz, dx, dz):
            yaw = math.atan2(dx, dz); por(nome, X + lx, Z + lz, yaw, 1, 0)
            if 'Window' in nome: por('Window_Wide_Round1', X + lx, Z + lz, yaw, 1, 0); por('WindowShutters_Wide_Round_Open', X + lx, Z + lz, yaw, 1, 0)
            if 'Door' in nome: por('Door_1_Round', X + lx - dz * .53 + dx * .02, Z + lz + dx * .53 + dz * .02, yaw, 1, 0)
        for i, lz in enumerate((-2, 0, 2)):   # paredes compridas (frente para a rua e fundos)
            parede(porta if i == 1 else janela, rua * 2, lz, rua, 0)
            parede(janela if i == 1 else lisa, -rua * 2, lz, -rua, 0)
        for lx in (-1, 1):   # paredes das pontas
            parede(janela if lx == rua else lisa, lx, 3, 0, 1); parede(lisa, lx, -3, 0, -1)
        for cx in (-2, 2):
            for cz in (-3, 3): por('Corner_Exterior_Brick' if tijolo else 'Corner_Exterior_Wood', X + cx, Z + cz, math.atan2(cx, cz), 1, 0)
        por('Roof_RoundTiles_4x6', X, Z, 0, 1, 3.12)
        por('Roof_Front_Brick4', X, Z + 3, 0, 1, 3.12); por('Roof_Front_Brick4', X, Z - 3, math.pi, 1, 3.12)
        if k % 2 == 0: por('Prop_Chimney', X - rua * .9, Z - 1.5, 0, .8, 4.2)
@etapa
def cenario_vila():  # objetos da vila: barris, caixotes, barracas, carroça e a ferraria
    for x, z, ry in [(-6.5, -10, .3), (-7, -15, -.2), (6.8, -7, .1)]: por('Stall_Empty', x, z, ry + math.pi / 2, 1.0, 0, 1.0)
    por('Stall_Cart_Empty', 7, -29, -1.2, 1, 0, 1.4); por('Prop_Wagon', -15.5, -9, .4, .9, 0, 1.6)
    por('Anvil', 7, 2, .3, 1, 0, .5); por('Workbench', 7.5, 4.5, -math.pi / 2, 1, 0, .9); por('WeaponStand', 6.6, -1, -math.pi / 2, 1, 0, .6)
    por('Cauldron', -7, -33, 0, 1, 0, .5); por('Bench', -6.8, -21, math.pi / 2, 1, 0, .7); por('Bench', 6.8, -18, -math.pi / 2, 1, 0, .7)
    for k in range(18):
        sg = random.choice((-1, 1)); x, z = sg * random.uniform(6, 7.6), random.uniform(-40, 13)
        if any(abs(z - zz) < 3 for zz in (-10, -15, -7, 2, 4.5, -1, -29, -33, -21, -18)): continue
        por(random.choice(['Barrel', 'Barrel_Apples', 'Crate_Wooden', 'FarmCrate_Apple', 'FarmCrate_Carrot', 'Prop_Crate', 'Bucket_Wooden_1', 'Pot_1']), x, z, s=1, y=0, sol_r=.45)
    for z in (13, -41):   # estandartes na entrada e na saída (bem para os lados)
        for sg in (-1, 1): por('Banner_1' if sg < 0 else 'Banner_2', sg * 5.4, z, math.pi / 2, 1.3, 2.6)
@etapa
def rio_moinho():  # rio do lado leste da vila, cachoeira no fundo do vale e um moinho
    agua, queda = brilho('agua_rio', 0x3a7a9a, .5), brilho('agua_queda', 0xcfe8ff, 1.2)
    madeira, pedra, telha = mat('madeira', 0x5a3e28), mat('pedra', 0x837a6c, .9), mat('telha', 0x5e3528, .75)
    caixa('Rio', 26.5, 7, -.9, 5.2, 94, .08, agua, bev=0)
    caixa('Cachoeira', 26.5, 53.5, 9, 4.2, .6, 22, queda, bev=0); caixa('Espuma', 26.5, 51.5, -.6, 6, 3, .3, brilho('espuma', 0xffffff, .8), bev=0)
    X, Z = 33.5, -8   # moinho
    caixa('Moinho', X, Z, 2.4, 5, 5, 4.8, pedra, bev=.1); caixa('TelhadoMoinho', X, Z, 5.4, 6, 6, .3, telha, .0, bev=.05)
    cil('TelhadoMoinho', X, Z, 6.6, 3.6, 2.2, telha, 4, 0).rotation_euler.z = math.pi / 4
    o = cil('Roda', 30.3, Z, 1.2, 2.4, .5, madeira, 16); o.rotation_euler = (0, math.pi / 2, 0)
    for k in range(8):
        a = k / 8 * math.tau; caixa('Pa', 30.3, Z + math.cos(a) * 2.2, 1.2 + math.sin(a) * 2.2, .6, .2, .9, madeira, rx=a, bev=0)
    sol(X, Z, 3.4)
    for z in range(-36, 50, 3):   # pedras na beira do rio
        for sg in (-1, 1):
            if random.random() < .5: rocha('PedraRio', 26.5 + sg * random.uniform(2.8, 3.6), z + random.uniform(-1, 1), -.6, (.7, .6, .4), pedra, z * 3 + sg)
@etapa
def beira_lago():  # cerca de corda na beira do lago (lado do abismo) e mirante
    madeira, corda = mat('madeira', 0x5a3e28), mat('corda', 0x8a6a42, .9)
    T = T_VILA; ant = None
    for i in range(V_CAVE[1] + 2, len(T) - 1, 3):
        x, z, h, a = lado(T, i, -(LARG / 2 + .25))
        if z > -52.5: x, z, h, a = lado(T, i, LARG / 2 + .25)
        caixa('PosteCorda', x, z, h + .55, .16, .16, 1.2, madeira, bev=0)
        if ant and math.hypot(x - ant[0], z - ant[1]) < 12:
            caixa('Corda', (x + ant[0]) / 2, (z + ant[1]) / 2, (h + ant[2]) / 2 + .95, .05, math.hypot(x - ant[0], z - ant[1]), .05, corda, math.atan2(x - ant[0], z - ant[1]), bev=0)
        ant = (x, z, h)
@etapa
def pontes_corda():  # pontes de tábua e corda sobre o abismo na subida
    madeira, corda = mat('madeira', 0x5a3e28), mat('corda', 0x8a6a42, .9)
    T = CAMINHO
    for seg, a0, a1 in PONTES:
        i0, i1 = int(seg * 8 + a0 * 8) - 1, int(seg * 8 + a1 * 8) + 2
        for i in range(i0, min(i1, len(T) - 1)):
            x, z, h = T[i]; x2, z2, h2 = T[i + 1]; L = math.hypot(x2 - x, z2 - z); a = math.atan2(x2 - x, z2 - z)
            for k in range(int(L / .6)):
                t = (k + .5) / int(L / .6); caixa('Tabua', x + (x2 - x) * t, z + (z2 - z) * t, h + (h2 - h) * t - .08, LARG - .6, .45, .1, madeira, a, bev=0)
            for sg in (-1, 1):
                px, pz = math.cos(a) * sg * (LARG / 2 - .2), -math.sin(a) * sg * (LARG / 2 - .2)
                caixa('Corda', (x + x2) / 2 + px, (z + z2) / 2 + pz, (h + h2) / 2 + .9, .05, L, .05, corda, a, bev=0)
                caixa('PosteCorda', x + px, z + pz, h + .45, .14, .14, 1.0, madeira, bev=0)
@etapa
def exportar():
    import json
    meshes, objs = {}, []
    def r3(v): return [round(v[0], 3), round(v[2], 3), round(-v[1], 3)]   # Blender -> jogo (x, y, z)
    for o in col.objects:
        if o.type != 'MESH': continue
        me = o.data
        if me.name not in meshes:
            me.calc_loop_triangles()
            p = []
            for v in me.vertices: p += r3(v.co)
            idx = []
            for t in me.loop_triangles: idx += [t.vertices[0], t.vertices[1], t.vertices[2]]
            d = {'p': p, 'i': idx, 'liso': any(pl.use_smooth for pl in me.polygons[:4])}
            ca = me.color_attributes.get('Col') if hasattr(me, 'color_attributes') else None
            if ca:
                cs = [[0, 0, 0, 0] for _ in me.vertices]
                for l in me.loops:
                    c = ca.data[l.index].color; q = cs[l.vertex_index]; q[0] += c[0]; q[1] += c[1]; q[2] += c[2]; q[3] += 1
                d['c'] = [round(q[k] / max(q[3], 1), 3) for q in cs for k in range(3)]
            meshes[me.name] = d
        m = o.material_slots[0].material if o.material_slots else None
        cor = [round(x, 3) for x in m.diffuse_color[:3]] if m else [.5, .5, .5]
        emis = 1 if (m and m.name.startswith('OV_janela')) else 0
        mw = o.matrix_world
        # matriz 3x4 convertida para o eixo do jogo
        R = [[mw[0][0], mw[0][2], -mw[0][1], mw[0][3]], [mw[2][0], mw[2][2], -mw[2][1], mw[2][3]], [-mw[1][0], -mw[1][2], mw[1][1], -mw[1][3]]]
        objs.append([me.name, [round(x, 4) for row in R for x in row], cor, emis, o.name.split('.')[0]])
    p = os.path.join(OUT, 'orlavento.json')
    with open(p, 'w') as f: json.dump({'malhas': meshes, 'objetos': objs, 'caminho': {'pts': [[round(a, 2), round(b, 2), round(c, 2)] for a, b, c in CAMINHO], 'larg': LARG, 'sx': SX, 'hs': HS}, 'alturas': HGRID, 'cavernas': CAV_S, 'colisao': COLISAO, 'props': PROPS}, f, separators=(',', ':'))
    open(os.path.join(OUT, 'orlavento_log.txt'), 'a').write('EXPORTADO %d objetos, %d malhas, %d bytes\n' % (len(objs), len(meshes), os.path.getsize(p)))
# ---------- câmera da vista para acompanhar ----------
import mathutils
WIN = bpy.context.window_manager.windows[0]
def vista(alvo, dist, alt):
    for a in WIN.screen.areas:
        if a.type == 'VIEW_3D':
            sp = a.spaces[0]; sp.shading.type = 'SOLID'; sp.shading.color_type = 'MATERIAL'; r3 = sp.region_3d
            r3.view_location = alvo; r3.view_distance = dist; r3.view_rotation = mathutils.Euler((math.radians(alt), 0, math.radians(20)), 'XYZ').to_quaternion()
VNOME = {'terreno': (GP(40, -60), 260, 55), 'casas': (GP(0, -10), 60, 58), 'arvore_tear': (GP(0, 22), 60, 70), 'arco_natural': (GP(-45, -35), 70, 55), 'abismo': (GP(0, -61), 90, 50), 'floresta_gigante': (GP(0, -82), 60, 55), 'ruinas': (GP(-30, -125), 90, 50), 'runas_arena': (GP(0, -128), 50, 40), 'cenario_natureza': (GP(0, -60), 160, 55), 'cenario_vila': (GP(0, -14), 45, 55), 'casas_modulares': (GP(-10, 0), 30, 60), 'rio_moinho': (GP(26, -5), 40, 55), 'beira_lago': (GP(-50, -55), 80, 50), 'pontes_corda': (GP(60, -60), 70, 50), 'terreno': (GP(-20, -60), 300, 55), 'montanha_cordas': (GP(90, -50), 200, 50), 'ilhas_flutuantes': (GP(200, -140), 300, 45), 'exportar': (GP(60, -80), 330, 50)}
VISTAS = {12: (GP(95, -55), 230, 50), 0: (GP(0, -50), 150, 55), 2: (GP(0, -10), 45, 60), 3: (GP(0, -12), 35, 62), 4: (GP(0, -30), 90, 58), 6: (GP(0, -60), 30, 62), 7: (GP(0, -85), 50, 58), 8: (GP(0, -128), 45, 55), 9: (GP(0, -60), 260, 70)}
d = bpy.data.lights.new('Sol', 'SUN'); d.energy = 3.5; d.color = (1, .93, .82); d.angle = .05
o = bpy.data.objects.new('Sol', d); col.objects.link(o); o.rotation_euler = (math.radians(50), math.radians(10), math.radians(35))
w = scn.world or bpy.data.worlds.new('Ceu'); scn.world = w; w.use_nodes = True
bg = w.node_tree.nodes.get('Background')
if bg: bg.inputs['Color'].default_value = (.45, .55, .75, 1); bg.inputs['Strength'].default_value = .8
ETAPAS[:] = [f for f in ETAPAS if f.__name__ not in ('arvores', 'pedras', 'casas')]
LOG = os.path.join(OUT, 'orlavento_log.txt')
for i, f in enumerate(ETAPAS):
    try:
        if f.__name__ in VNOME: vista(*VNOME[f.__name__])
        f(); scn.view_layers[0].update()
        open(LOG, 'a').write('etapa %s ok (%d objetos)\n' % (f.__name__, len(col.objects)))
    except Exception as e:
        import traceback; open(LOG, 'a').write('ERRO %s: %s\n' % (f.__name__, traceback.format_exc()))
    try: bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP', iterations=1)
    except Exception: pass
