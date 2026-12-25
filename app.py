# build-bump gradio-build
"""SZL Cosmos v3 — Holographic Estate Showcase (SZL Holdings / SZLHOLDINGS).
v3 frontier push:
- procedural volumetric nebula backdrop (fbm noise shader)
- LIVE verdicts: fetches the public szl-frontier-receipts-holo dataset, fail-closed to baked receipts
- champion-retention gauntlet visualization: every real challenger rung vs the incumbent
- browser-only Cosmos preparation and a metadata-only gateway check
Backend: Python + Gradio. Frontend: Three.js WebGL2.
Doctrine: fail-closed, receipts before claims, readiness never faked."""
import html
import http.client
import json
from pathlib import Path
import gradio as gr

MODELS = [
    ("salad-chaski-frontier-9b-op1-r40sd", "frontier", "2026-12-09", 0, False),
    ("salad-chaski-frontier-9b-op1-r40ap", "frontier", "2026-12-09", 0, False),
    ("salad-chaski-frontier-9b-op1-r40", "frontier", "2026-12-09", 0, False),
    ("salad-chaski-frontier-9b-op1-r37opc", "frontier", "2026-12-08", 0, False),
    ("salad-chaski-frontier-9b-op1-r35cei", "frontier", "2026-12-08", 0, False),
    ("salad-chaski-frontier-9b-op1-r33", "frontier", "2026-12-08", 0, False),
    ("salad-chaski-frontier-9b-op1-r32", "frontier", "2026-12-06", 0, False),
    ("salad-chaski-frontier-9b-op1-r31", "frontier", "2026-12-06", 0, False),
    ("salad-chaski-frontier-9b-op1-r30f", "frontier", "2026-12-07", 0, False),
    ("salad-chaski-frontier-9b-op1-r30e", "frontier", "2026-12-07", 0, False),
    ("salad-chaski-frontier-9b-op1-r30d", "frontier", "2026-12-07", 0, False),
    ("salad-chaski-frontier-9b-op1-r30c", "frontier", "2026-12-06", 0, False),
    ("salad-chaski-frontier-9b-op1-r30b", "frontier", "2026-12-06", 0, False),
    ("salad-chaski-frontier-9b-op1-r20-shrink25", "frontier", "2026-12-05", 0, False),
    ("salad-chaski-frontier-9b-op1-r29", "frontier", "2026-12-05", 0, False),
    ("salad-chaski-frontier-9b-op1-r20", "frontier", "2026-12-04", 0, False),
    ("salad-chaski-frontier-9b-op1-r11", "frontier", "2026-12-02", 0, False),
    ("chaski", "chaski", "2026-12-04", 1138, True),
    ("chaski-5050", "chaski", "2026-12-04", 672, True),
    ("chaski-r4", "chaski", "2026-12-04", 388, True),
    ("SZL-Khipu-1.5B-GGUF", "khipu", "2026-12-03", 12204, True),
    ("SZL-Khipu-1.5B-abstain", "khipu", "2026-12-03", 1182, True),
    ("A11OY-MINI", "estate-mini", "2026-12-03", 1174, True),
    ("SZL-Forge-1.5B-ReceiptAgent-GGUF", "receipt-agent", "2026-12-04", 631, True),
    ("szl-receiptagent-qwen35-0.8b-v3-GGUF", "receipt-agent", "2026-12-04", 536, True),
    ("SZL-Forge-1.5B-ReceiptAgent", "receipt-agent", "2026-12-03", 804, True),
    ("willay-r1-GGUF", "khipu", "2026-12-04", 538, True),
    ("brain-navigator-r2-GGUF", "khipu", "2026-12-04", 393, True),
    ("szl-train-puzzles-7b-v1", "train-kit", "2026-12-04", 0, True),
    ("szl-eval-r2a-puzzles-v1", "eval-kit", "2026-12-05", 0, False),
    ("szl-maskmod", "research", "2026-12-04", 0, True),
    ("szl-receipt-attn", "research", "2026-12-04", 0, True),
    ("szl-provctl", "research", "2026-12-04", 0, True),
    ("szl-invariants", "research", "2026-12-04", 0, True),
    ("szl-infra-bins", "infra", "2026-12-05", 0, True),
]
SPACES = [
    ("a11oy", "2026-12-06"), ("anatomy", "2026-12-06"), ("the-grid", "2026-12-06"),
    ("szl-frontier", "2026-12-06"), ("nexus", "2026-12-06"), ("killinchu", "2026-12-06"),
    ("governed-agent-bench", "2026-12-06"), ("szl-energy-ledger", "2026-12-05"),
    ("szl-bench-suite", "2026-12-05"), ("lyte", "2026-12-06"), ("szl-cosmos", "2026-12-09"),
]
FAMILY_COLORS = {
    "frontier": "#ffd166", "chaski": "#f4a259", "khipu": "#b07dff",
    "receipt-agent": "#4cc9f0", "estate-mini": "#2ec4b6", "train-kit": "#80ed99",
    "eval-kit": "#5390d9", "research": "#e0e0e0", "infra": "#8d99ae",
}
GAUNTLET = {
    "incumbent": "r20-shrink25", "incumbent_overall": 0.94, "verdict": "INCUMBENT_RETAINED",
    "challengers": [
        {"rung": "r30b", "verdict": "STOP", "overall": 0.8541},
        {"rung": "r30c", "verdict": "RED"},
        {"rung": "r30d", "verdict": "RED", "overall": 0.8438},
        {"rung": "r30e", "verdict": "RED"},
        {"rung": "r30f", "verdict": "RED", "overall": 0.8541},
        {"rung": "r31", "verdict": "RED"},
        {"rung": "r32", "verdict": "RED", "overall": 0.8428},
        {"rung": "r33", "verdict": "RED", "overall": 0.9271, "note": "closest-ever, 0.0051 short"},
        {"rung": "r34", "verdict": "RED"},
        {"rung": "r35", "verdict": "RED", "overall": None},
    ],
}
RECEIPTS_BAKED = [
    "Champion retention gauntlet: incumbent r20-shrink25 RETAINED — 10 challengers r30b-r35 all stopped, no manufactured green",
    "r33 closest-ever challenger: overall 0.9271 vs gate 0.9322 (0.0051 short) — RED",
    "r37opc eval v3 adapter-verified: 64/64 keys patched, 32/32 lora_B nonzero; invalid v2 disclosed",
    "r40sd GREEN_R40SD_CANDIDATE_TRAINED 2026-12-09T06:50Z, sha-verified, heldout overlap PASS",
    "Cosmos3-Nano-VLM merge — 750/750 tensors overlaid onto Qwen3-VL-8B, 17.5 GB checkpoint",
    "Energy attest — MEASURED-NVML joules, never fabricates a joule",
]


def manifest_json():
    stars = [{"name": n, "family": f, "color": FAMILY_COLORS.get(f, "#ffffff"),
              "updated": u, "downloads": d, "public": p, "idx": i}
             for i, (n, f, u, d, p) in enumerate(MODELS)]
    orbits = [{"name": n, "updated": u} for n, u in SPACES]
    CANARY = {"verdict": "PASS", "p99_ms": 455, "space_ms": [455,101,85,160,72,67,57,24,24,66,32,26,80,44,40,62,104,59,75,26,37,50,65,70,45,51,204,88,68,98]}
    return json.dumps({"stars": stars, "orbits": orbits, "receipts": RECEIPTS_BAKED, "gauntlet": GAUNTLET, "canary": CANARY})

def ledger_rows():
    return [[n, fam, upd, dl, "public" if pub else "private"] for n, fam, upd, dl, pub in MODELS]

def gauntlet_rows():
    return [[c["rung"], c["verdict"], c.get("overall") if c.get("overall") is not None else "-", c.get("note", "")]
            for c in GAUNTLET["challengers"]] + [
        [GAUNTLET["incumbent"] + " (INCUMBENT)", "RETAINED", GAUNTLET["incumbent_overall"], "champion"]]

def probe_gateway():
    """Only query public metadata. No user input, credentials or generation."""
    hold = "Model metadata unavailable. Generation remains unverified."
    conn = http.client.HTTPSConnection("inference.a-11-oy.com", timeout=8)
    try:
        conn.request("GET", "/v1/models", headers={"Accept": "application/json"})
        response = conn.getresponse()
        if response.status != 200:
            return hold
        raw = response.read(65537)
        if len(raw) > 65536:
            return hold
        items = json.loads(raw)["data"]
        if not isinstance(items, list) or not items or not all(
            isinstance(row, dict) and isinstance(row.get("id"), str) and row["id"].strip()
            for row in items
        ):
            return hold
        listed = any(row["id"] == "SZLHOLDINGS/cosmos3-nano-vlm-forge-run2" for row in items)
        return ("Cosmos listed." if listed else "Cosmos absent from catalog.") + (
            " Metadata only. Revision, GPU lease and generation remain unverified."
        )
    except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError, RecursionError):
        return hold
    finally:
        conn.close()


def preparation_frame():
    page = Path(__file__).with_name("prepare.html").read_text(encoding="utf-8")
    return (
        '<iframe title="Prepare a private Cosmos request" sandbox="allow-scripts allow-downloads" '
        'referrerpolicy="no-referrer" style="width:100%;height:590px;border:0;border-radius:12px" '
        f'srcdoc="{html.escape(page, quote=True)}"></iframe>'
    )


HOLOGRAM_HTML = r"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
html,body{margin:0;height:100%;background:#000;overflow:hidden;font-family:ui-monospace,system-ui}
#stage{width:100%;height:84vh;background:#000}
#hud{position:fixed;top:12px;left:14px;color:#7ee8fa;font:11px/1.7 ui-monospace;text-shadow:0 0 8px rgba(76,201,240,.7);pointer-events:none;white-space:pre}
#legend{position:fixed;top:12px;right:14px;color:#9dd6e8;font:10px/1.8 ui-monospace;text-align:right;pointer-events:none}
#live{position:fixed;bottom:34px;left:14px;color:#7ee8fa;font:10px/1.5 ui-monospace;pointer-events:none;text-shadow:0 0 6px rgba(76,201,240,.5)}
.corner{position:fixed;width:26px;height:26px;border:1px solid rgba(76,201,240,.35);pointer-events:none}
.c1{top:6px;left:6px;border-right:none;border-bottom:none}.c2{top:6px;right:6px;border-left:none;border-bottom:none}
.c3{bottom:32px;left:6px;border-right:none;border-top:none}.c4{bottom:32px;right:6px;border-left:none;border-top:none}
#ticker{position:fixed;bottom:0;left:0;right:0;background:rgba(0,4,10,.92);border-top:1px solid rgba(76,201,240,.4);color:#9dd6e8;font:12px/1.6 ui-monospace;padding:6px 12px;white-space:nowrap;overflow:hidden}
#ticker span{display:inline-block;padding-right:60px;animation:tick 46s linear infinite}
@keyframes tick{from{transform:translateX(0)}to{transform:translateX(-50%)}}
</style>
<script type="importmap">{"imports":{"three":"https://unpkg.com/three@0.160.0/build/three.module.js","three/addons/":"https://unpkg.com/three@0.160.0/examples/jsm/"}}</script>
</head><body>
<div class="corner c1"></div><div class="corner c2"></div><div class="corner c3"></div><div class="corner c4"></div>
<div id="hud">SZL COSMOS v3
drag to orbit · scroll to zoom · hover a star
red nodes = fallen challengers (the gauntlet)</div>
<div id="legend"></div>
<div id="stage"></div>
<div id="live">verdicts: connecting to wave-logs mirror...</div>
<div id="ticker"><span id="tick"></span></div>
<script type="module">
const DATA = __MANIFEST__;
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(60, innerWidth/innerHeight, 0.1, 700);
camera.position.set(0, 18, 40);
const renderer = new THREE.WebGLRenderer({antialias:true});
renderer.setSize(innerWidth, innerHeight*0.84);
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.setClearColor(0x000000, 1);
document.getElementById("stage").appendChild(renderer.domElement);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true; controls.autoRotate = true; controls.autoRotateSpeed = 0.3;
const nebUniforms = { uTime: { value: 0 } };
const nebula = new THREE.Mesh(new THREE.PlaneGeometry(420, 240), new THREE.ShaderMaterial({
  uniforms: nebUniforms, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide,
  vertexShader: "varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }",
  fragmentShader: [
    "varying vec2 vUv; uniform float uTime;",
    "float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }",
    "float noise(vec2 p){ vec2 i = floor(p); vec2 f = fract(p); f = f*f*(3.0-2.0*f);",
    "  return mix(mix(hash(i),hash(i+vec2(1,0)),f.x), mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x), f.y); }",
    "float fbm(vec2 p){ float v = 0.0, a = 0.5; for(int i=0;i<5;i++){ v += a*noise(p); p*=2.1; a*=0.5; } return v; }",
    "void main(){",
    "  vec2 p = vUv * 6.0;",
    "  float n = fbm(p + vec2(uTime*0.012, uTime*0.007));",
    "  float n2 = fbm(p*1.7 - vec2(uTime*0.02, 0.0));",
    "  vec3 col = mix(vec3(0.05,0.02,0.12), vec3(0.02,0.08,0.16), n);",
    "  col += vec3(0.10,0.05,0.18) * pow(n2, 2.2);",
    "  float vign = smoothstep(1.0, 0.25, distance(vUv, vec2(0.5)));",
    "  gl_FragColor = vec4(col * vign, 0.55 * vign);",
    "}"
  ].join("\n")
}));
nebula.position.z = -180; nebula.position.y = 8;
scene.add(nebula);
const cv = document.createElement("canvas"); cv.width = cv.height = 64;
const cx = cv.getContext("2d");
const g = cx.createRadialGradient(32,32,0,32,32,32);
g.addColorStop(0,"rgba(255,255,255,1)"); g.addColorStop(0.35,"rgba(255,255,255,.6)"); g.addColorStop(1,"rgba(255,255,255,0)");
cx.fillStyle = g; cx.fillRect(0,0,64,64);
const tex = new THREE.CanvasTexture(cv);
const N = DATA.stars.length;
const pos = new Float32Array(N*3), col = new Float32Array(N*3);
const c = new THREE.Color();
DATA.stars.forEach((s, i) => {
  const ang = i * 0.42, r = 4.4 + i * 0.32;
  pos[i*3] = Math.cos(ang)*r; pos[i*3+1] = Math.sin(i*1.7)*2.3; pos[i*3+2] = Math.sin(ang)*r;
  c.set(s.color); col[i*3]=c.r; col[i*3+1]=c.g; col[i*3+2]=c.b;
});
const geo = new THREE.BufferGeometry();
geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
geo.setAttribute("color", new THREE.BufferAttribute(col, 3));
const starMat = new THREE.PointsMaterial({size: 0.7, map: tex, vertexColors: true, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false});
const stars = new THREE.Points(geo, starMat);
scene.add(stars);
const CH = DATA.gauntlet.challengers.length;
const chpos = new Float32Array(CH*3), chcol = new Float32Array(CH*3);
c.set("#ff4d6d");
for (let i = 0; i < CH; i++){ chcol[i*3]=c.r; chcol[i*3+1]=c.g; chcol[i*3+2]=c.b; }
const chgeo = new THREE.BufferGeometry();
chgeo.setAttribute("position", new THREE.BufferAttribute(chpos, 3));
chgeo.setAttribute("color", new THREE.BufferAttribute(chcol, 3));
const challengers = new THREE.Points(chgeo, new THREE.PointsMaterial({size: 0.5, map: tex, vertexColors: true, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false}));
scene.add(challengers);
const crown = new THREE.Mesh(new THREE.TorusGeometry(1.9, 0.05, 8, 60), new THREE.MeshBasicMaterial({color: 0xffd166, transparent: true, opacity: 0.9, blending: THREE.AdditiveBlending}));
crown.rotation.x = Math.PI/2.4;
scene.add(crown);
const beat = new THREE.Group();
const bars = [];
const CAN = DATA.canary;
if (CAN && CAN.space_ms) {
  CAN.space_ms.forEach((ms, i) => {
    const h = 0.12 + (ms / 455) * 0.85;
    const bar = new THREE.Mesh(new THREE.BoxGeometry(0.06, h, 0.06), new THREE.MeshBasicMaterial({color: 0x7ee8fa, transparent: true, opacity: 0.8, blending: THREE.AdditiveBlending, depthWrite: false}));
    const a = (i / CAN.space_ms.length) * Math.PI * 2;
    bar.position.set(Math.cos(a) * 2.7, h / 2 - 0.4, Math.sin(a) * 2.7);
    beat.add(bar); bars.push(bar);
  });
  scene.add(beat);
}
const holoUniforms = { uTime: { value: 0 }, uColor: { value: new THREE.Color("#4cc9f0") } };
const core = new THREE.Mesh(new THREE.IcosahedronGeometry(1.35, 1), new THREE.ShaderMaterial({
  uniforms: holoUniforms, transparent: true, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, depthWrite: false,
  vertexShader: [
    "varying vec3 vNormal; varying vec3 vView; varying vec3 vPos; uniform float uTime;",
    "float hash(vec2 co){ return fract(sin(dot(co, vec2(12.9898,78.233)))*43758.5453); }",
    "void main(){",
    "  vNormal = normalize(normalMatrix * normal);",
    "  vec4 mv = modelViewMatrix * vec4(position,1.0);",
    "  vView = normalize(-mv.xyz); vPos = position;",
    "  vec3 p = position;",
    "  if (hash(vec2(floor(uTime*8.0), floor(position.y*4.0))) > 0.96) p.x += 0.12;",
    "  gl_Position = projectionMatrix * modelViewMatrix * vec4(p,1.0);",
    "}"
  ].join("\n"),
  fragmentShader: [
    "varying vec3 vNormal; varying vec3 vView; varying vec3 vPos;",
    "uniform float uTime; uniform vec3 uColor;",
    "void main(){",
    "  float fres = pow(1.0 - abs(dot(normalize(vNormal), normalize(vView))), 2.0);",
    "  float scan = 0.5 + 0.5 * sin(vPos.y*18.0 - uTime*3.0);",
    "  float stripes = 0.85 + 0.15 * sin(vPos.y*90.0);",
    "  float flicker = 0.92 + 0.08 * sin(uTime*24.0);",
    "  float a = (fres*1.4 + scan*0.22 + 0.08) * stripes * flicker;",
    "  gl_FragColor = vec4(uColor * a, a * 0.85);",
    "}"
  ].join("\n")
}));
scene.add(core);
const coreWire = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.IcosahedronGeometry(1.36, 1)), new THREE.LineBasicMaterial({color: 0xb07dff, transparent: true, opacity: 0.7, blending: THREE.AdditiveBlending}));
scene.add(coreWire);
const pick = new THREE.Raycaster(); pick.params.Points.threshold = 0.4;
const mouse = new THREE.Vector2(); let hovered = -1;
addEventListener("pointermove", (e) => { mouse.x = (e.clientX/innerWidth)*2-1; mouse.y = -(e.clientY/innerHeight)*2+1; });
const hud = document.getElementById("hud");
const idleHud = "SZL COSMOS v3\ndrag to orbit - scroll to zoom - hover a star\nred nodes = fallen challengers (the gauntlet)\ncyan ring = 30 real canary latency samples (PASS, p99 455ms)";
renderer.setAnimationLoop((tm) => {
  const time = tm * 0.001;
  holoUniforms.uTime.value = time; nebUniforms.uTime.value = time;
  controls.update();
  core.rotation.y += 0.004; coreWire.rotation.copy(core.rotation);
  crown.rotation.z += 0.002;
  beat.rotation.y += 0.0012;
  const pulse = 0.65 + 0.35 * Math.sin(time * 2.0);
  bars.forEach((b) => { b.material.opacity = pulse; });
  starMat.opacity = 0.85 + 0.15 * Math.sin(time*2.2);
  for (let i = 0; i < CH; i++){
    const a = time*0.3 + i*(Math.PI*2/CH);
    const r = 3.0 + 0.4*Math.sin(time*0.6+i);
    chpos[i*3] = Math.cos(a)*r; chpos[i*3+1] = -1.6 + 0.4*Math.sin(time*0.8+i*2.0); chpos[i*3+2] = Math.sin(a)*r;
  }
  challengers.geometry.attributes.position.needsUpdate = true;
  pick.setFromCamera(mouse, camera);
  const hits = pick.intersectObject(stars);
  if (hits.length) { const i = hits[0].index; if (i !== hovered) { hovered = i; hud.textContent = "* " + DATA.stars[i].name + " / " + DATA.stars[i].family + " dl:" + DATA.stars[i].downloads + " " + DATA.stars[i].updated; } }
  else if (hovered !== -1) { hovered = -1; hud.textContent = idleHud; }
  renderer.render(scene, camera);
});
document.getElementById("tick").textContent = DATA.receipts.join("   +   ") + "   +   ";
document.getElementById("legend").innerHTML = DATA.stars.length + " real models<br>" + new Set(DATA.stars.map(s=>s.family)).size + " families";
const live = document.getElementById("live");
const MIRROR = "https://huggingface.co/datasets/SZLHOLDINGS/szl-frontier-receipts-holo/resolve/main/receipts/champion_retention_gauntlet.json";
fetch(MIRROR).then(r => r.ok ? r.json() : Promise.reject("http " + r.status)).then(j => {
  const lines = j.challengers.map(c2 => c2.rung + " " + c2.verdict).join(", ");
  live.textContent = "LIVE verdicts (wave-logs mirror " + (j.utc || "n/a") + "): " + (j.verdict || "") + " - " + lines;
}).catch(e => { live.textContent = "verdicts: FAIL-CLOSED to baked snapshot (mirror unreachable: " + e + ")"; });
addEventListener("resize", () => { camera.aspect = innerWidth/innerHeight; camera.updateProjectionMatrix(); renderer.setSize(innerWidth, innerHeight*0.84); });
</script></body></html>"""

with gr.Blocks(title="SZL Cosmos — Holographic Estate Showcase") as demo:
    gr.Markdown("# \U0001F30C SZL Cosmos v3\nNavigable hologram of the SZL Holdings governed-AI estate: procedural nebula, hologram-shader proof core, the champion-retention gauntlet (10 real challengers vs the incumbent), and live fail-closed verdicts.")
    # The complete document needs its own script execution context. Gradio
    # inserts ordinary HTML through innerHTML, which leaves script tags inert.
    scene = HOLOGRAM_HTML.replace("__MANIFEST__", manifest_json())
    gr.HTML(
        '<iframe title="Cosmos holographic estate" sandbox="allow-scripts" '
        'referrerpolicy="no-referrer" style="width:100%;height:84vh;border:0" '
        f'srcdoc="{html.escape(scene, quote=True)}"></iframe>'
    )
    with gr.Tab("Estate ledger"):
        gr.Dataframe(value=ledger_rows(), headers=["model", "family", "updated", "downloads", "visibility"], interactive=False)
    with gr.Tab("Champion retention gauntlet"):
        gr.Markdown("Every challenger rung ever fired against the incumbent, with real measured scores. No manufactured green.")
        gr.Dataframe(value=gauntlet_rows(), headers=["rung", "verdict", "overall", "note"], interactive=False)
    with gr.Tab("Cosmos · Private request"):
        gr.HTML(preparation_frame())
        gr.Markdown(
            "Only the owner can run the separate private client. "
            "Never enter credentials here. The optional check reads public model names only."
        )
        probe_btn = gr.Button("Check public model catalog")
        probe_out = gr.Textbox(label="Catalog observation", interactive=False)
        probe_btn.click(probe_gateway, None, probe_out)
    with gr.Tab("Receipts"):
        gr.Markdown(
            "### Estate receipts (fail-closed, published in this repo)\n"
            "- **szl-cosmos-holo launch** — runtime verified, 3 build incidents disclosed (receipts/launch_v3.json)\n"
            "- **Frontier workforce delivery** — Archived engineering plan and edge runbook,\n"
            "  doctrine check passed, honest limitations disclosed (receipts/frontier_workforce.json)\n"
            "- **Champion retention gauntlet** — incumbent r20-shrink25 retained through 10 challengers,\n"
            "  r33 closest-ever 0.9271 vs gate 0.9322, no manufactured green\n"
            "- **Training frontier** — r40sd GREEN_R40SD_CANDIDATE_TRAINED (sha-verified, 2026-12-09)\n"
            "- **Proof core** — Lean lutar-lean corpus, Rust creusot/Why3 lane, DSSE-signed hash-chained wave-logs\n"
            "- **Edge canary PASS** — 30/30 samples over 30 minutes, p99 455ms, zero errors (receipts/edge_canary_pass.json)"
        )
        gr.HTML(
            "<div style='margin-top:10px'>"
            "<h4 style='color:#7ee8fa;font-family:ui-monospace;margin:6px 0'>Signal graphs - live from the public receipts dataset</h4>"
            "<div style='display:flex;flex-wrap:wrap;gap:10px'>"
            "<img src='https://huggingface.co/datasets/SZLHOLDINGS/szl-frontier-receipts-holo/resolve/main/graphs/gauntlet_holo.svg' style='width:48%;background:#000;border:1px solid #12303a;border-radius:8px' alt='gauntlet'>"
            "<img src='https://huggingface.co/datasets/SZLHOLDINGS/szl-frontier-receipts-holo/resolve/main/graphs/gates_holo.svg' style='width:48%;background:#000;border:1px solid #12303a;border-radius:8px' alt='gates'>"
            "<img src='https://huggingface.co/datasets/SZLHOLDINGS/szl-frontier-receipts-holo/resolve/main/graphs/loss_curve_holo.svg' style='width:48%;background:#000;border:1px solid #12303a;border-radius:8px' alt='loss'>"
            "<img src='https://huggingface.co/datasets/SZLHOLDINGS/szl-frontier-receipts-holo/resolve/main/graphs/threshold_holo.svg' style='width:48%;background:#000;border:1px solid #12303a;border-radius:8px' alt='threshold'>"
            "</div></div>"
        )
    with gr.Tab("Proof core"):
        gr.Markdown("- Lean: lutar-lean corpus (Axle-verified theorems, SORRIES gate)\n- Rust: creusot/Why3 verification lane (verify-rust-std subset)\n- Receipts: DSSE-signed, hash-chained wave-logs - failures recorded, never hidden\n- Live mirror: SZLHOLDINGS/szl-frontier-receipts-holo (public)")

if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=7860)
