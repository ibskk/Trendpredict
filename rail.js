import * as THREE from "three";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";

export const CATEGORIES = Object.freeze([
  "Men",
  "Women",
  "Unisex",
  "Sports",
  "High fashion",
  "Work",
]);

const STEP = (Math.PI * 2) / CATEGORIES.length;
const RAIL_RADIUS = 1.08;

const SHOULDER_DROP = 0.15;

const LOOKS = {
  Men: {
    color: 0x2a3140,
    height: 0.62,
    shoulder: 0.42,
    waist: 0.34,
    hem: 0.38,
    folds: 0.016,
    foldCount: 5,
    neck: 0.13,
    neckWidth: 0.13,
    sleeves: "long",
    collar: true,
    lapel: true,
    sheen: 0.55,
    rough: 0.78,
  },
  Women: {
    color: 0x8c4a32,
    height: 0.84,
    shoulder: 0.28,
    waist: 0.2,
    hem: 0.5,
    folds: 0.022,
    foldCount: 7,
    neck: 0.16,
    neckWidth: 0.12,
    sleeves: "straps",
    flare: 0.55,
    sheen: 0.62,
    rough: 0.72,
  },
  Unisex: {
    color: 0x5c6148,
    height: 0.5,
    shoulder: 0.46,
    waist: 0.42,
    hem: 0.44,
    folds: 0.014,
    foldCount: 4,
    neck: 0.15,
    neckWidth: 0.16,
    sleeves: "short",
    collar: true,
    sheen: 0.42,
    rough: 0.88,
  },
  Sports: {
    color: 0x4d6f6a,
    height: 0.36,
    shoulder: 0.34,
    waist: 0.3,
    hem: 0.32,
    folds: 0.006,
    foldCount: 3,
    neck: 0.2,
    neckWidth: 0.2,
    sleeves: "none",
    sheen: 0.35,
    clearcoat: 0.18,
    rough: 0.55,
  },
  "High fashion": {
    color: 0x1c1a18,
    height: 0.92,
    shoulder: 0.26,
    waist: 0.2,
    hem: 0.34,
    folds: 0.028,
    foldCount: 8,
    neck: 0.18,
    neckWidth: 0.11,
    sleeves: "drape",
    sheen: 0.72,
    rough: 0.62,
  },
  Work: {
    color: 0xcbbfa8,
    height: 0.66,
    shoulder: 0.4,
    waist: 0.34,
    hem: 0.36,
    folds: 0.011,
    foldCount: 5,
    neck: 0.12,
    neckWidth: 0.12,
    sleeves: "long",
    collar: true,
    placket: true,
    sheen: 0.28,
    rough: 0.92,
  },
};

export function mountRail(stage) {
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setSize(stage.clientWidth, stage.clientHeight);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.08;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  stage.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0xf3ead7);
  scene.fog = new THREE.Fog(0xf3ead7, 3.2, 7.5);

  const camera = new THREE.PerspectiveCamera(34, 1, 0.1, 30);
  camera.position.set(0.12, 1.02, 3.15);

  try {
    const pmrem = new THREE.PMREMGenerator(renderer);
    scene.environment = pmrem.fromScene(new RoomEnvironment(), 0).texture;
    pmrem.dispose();
  } catch (err) {
    scene.environment = null;
  }

  scene.add(new THREE.AmbientLight(0xfff4e6, 0.55));
  const key = new THREE.DirectionalLight(0xfff1df, 2.4);
  key.position.set(-1.6, 3.2, 2.4);
  key.castShadow = true;
  key.shadow.mapSize.set(1024, 1024);
  key.shadow.camera.near = 0.5;
  key.shadow.camera.far = 8;
  key.shadow.camera.left = -2;
  key.shadow.camera.right = 2;
  key.shadow.camera.top = 2;
  key.shadow.camera.bottom = -2;
  key.shadow.bias = -0.0004;
  scene.add(key);
  const fill = new THREE.DirectionalLight(0xd5e0d8, 0.55);
  fill.position.set(2.2, 1.4, 1.2);
  scene.add(fill);
  const rim = new THREE.DirectionalLight(0xf0d2bf, 0.7);
  rim.position.set(0, 2.2, -2.4);
  scene.add(rim);

  const floor = new THREE.Mesh(
    new THREE.CircleGeometry(4.2, 48),
    new THREE.MeshStandardMaterial({ color: 0xe4d5c0, roughness: 0.96, metalness: 0 }),
  );
  floor.rotation.x = -Math.PI / 2;
  floor.receiveShadow = true;
  scene.add(floor);

  const backdrop = new THREE.Mesh(
    new THREE.SphereGeometry(6.5, 40, 24, 0, Math.PI * 2, 0, Math.PI * 0.48),
    new THREE.MeshStandardMaterial({ color: 0xefe2cf, side: THREE.BackSide, roughness: 1 }),
  );
  backdrop.position.y = 0.2;
  scene.add(backdrop);

  const carousel = new THREE.Group();
  scene.add(carousel);

  const rail = new THREE.Mesh(
    new THREE.TorusGeometry(RAIL_RADIUS, 0.016, 16, 96),
    new THREE.MeshStandardMaterial({ color: 0x3a342e, metalness: 0.82, roughness: 0.38 }),
  );
  rail.rotation.x = Math.PI / 2;
  rail.position.y = 1.42;
  rail.castShadow = true;
  carousel.add(rail);

  CATEGORIES.forEach((name, index) => {
    const angle = index * STEP;
    const stop = new THREE.Group();
    stop.name = name;
    stop.position.set(Math.sin(angle) * RAIL_RADIUS, 1.2, Math.cos(angle) * RAIL_RADIUS);
    stop.rotation.y = angle + 0.22;
    const hanger = makeHanger();
    hanger.name = "hanger";
    const garment = makeGarment(LOOKS[name]);
    garment.name = "garment";
    stop.add(hanger, garment);
    carousel.add(stop);
  });

  let index = 0;
  let rotation = 0;
  let target = 0;
  let dragging = false;
  let lastX = 0;
  let velocity = 0;
  const listeners = new Set();

  function notify() {
    const name = CATEGORIES[index];
    listeners.forEach((fn) => fn(name, index));
  }

  function wrapIndex(value) {
    return ((value % CATEGORIES.length) + CATEGORIES.length) % CATEGORIES.length;
  }

  function goTo(next, { immediate = false } = {}) {
    index = wrapIndex(next);
    target = -index * STEP;
    const turn = Math.PI * 2;
    while (target - rotation > Math.PI) target -= turn;
    while (rotation - target > Math.PI) target += turn;
    if (immediate) rotation = target;
    notify();
  }

  function snap(extra) {
    let nearest = Math.round(-rotation / STEP);
    if (extra) nearest += extra;
    goTo(nearest);
  }

  const canvas = renderer.domElement;
  canvas.addEventListener("pointerdown", (event) => {
    dragging = true;
    lastX = event.clientX;
    velocity = 0;
    canvas.setPointerCapture(event.pointerId);
  });
  canvas.addEventListener("pointermove", (event) => {
    if (!dragging) return;
    const dx = event.clientX - lastX;
    lastX = event.clientX;
    velocity = dx;
    target += dx * 0.0075;
    rotation = target;
    index = wrapIndex(Math.round(-rotation / STEP));
    notify();
  });
  function endDrag() {
    if (!dragging) return;
    dragging = false;
    const flick = velocity < -8 ? 1 : velocity > 8 ? -1 : 0;
    snap(flick);
  }
  canvas.addEventListener("pointerup", endDrag);
  canvas.addEventListener("pointercancel", endDrag);
  canvas.addEventListener(
    "wheel",
    (event) => {
      event.preventDefault();
      if (event.deltaY === 0) return;
      goTo(index + Math.sign(event.deltaY));
    },
    { passive: false },
  );

  function frame() {
    if (!dragging) rotation += (target - rotation) * 0.14;
    carousel.rotation.y = rotation;
    camera.lookAt(0, 0.7, 0);
    renderer.render(scene, camera);
    requestAnimationFrame(frame);
  }

  function resize() {
    const width = stage.clientWidth || 1;
    const height = stage.clientHeight || 1;
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
    renderer.setSize(width, height);
  }
  resize();
  requestAnimationFrame(resize);
  window.addEventListener("resize", resize);
  frame();
  notify();

  return {
    categories: CATEGORIES,
    get index() {
      return index;
    },
    get category() {
      return CATEGORIES[index];
    },
    goTo,
    next() {
      goTo(index + 1);
    },
    prev() {
      goTo(index - 1);
    },
    onChange(fn) {
      listeners.add(fn);
      fn(CATEGORIES[index], index);
    },
    canvas,
  };
}

const FABRIC = fabricTextures();

function clothMaterial(look) {
  const color = new THREE.Color(look.color);
  const sheenColor = color.clone().offsetHSL(0.02, -0.05, 0.18);
  return new THREE.MeshPhysicalMaterial({
    color,
    map: FABRIC.map,
    normalMap: FABRIC.normalMap,
    normalScale: new THREE.Vector2(0.35, 0.35),
    roughness: look.rough,
    metalness: 0,
    sheen: look.sheen,
    sheenRoughness: 0.62,
    sheenColor,
    clearcoat: look.clearcoat || 0,
    clearcoatRoughness: 0.6,
    side: THREE.DoubleSide,
  });
}

function makeGarment(look) {
  const group = new THREE.Group();
  const material = clothMaterial(look);
  const front = new THREE.Mesh(panelGeometry(look, 1, 1), material);
  const back = new THREE.Mesh(panelGeometry(look, -1, 0.62), material);
  front.castShadow = true;
  front.receiveShadow = true;
  back.castShadow = true;
  group.add(front, back);

  if (look.sleeves === "long" || look.sleeves === "short") {
    const length = look.sleeves === "short" ? 0.18 : 0.42;
    const cuff = look.sleeves === "short" ? 0.1 : 0.08;
    const geo = sleeveCloth(length, 0.13, cuff, look.folds);
    [-1, 1].forEach((side) => {
      const sleeve = new THREE.Mesh(geo, material);
      sleeve.castShadow = true;
      sleeve.position.set(side * (look.shoulder * 0.42), -0.16, 0.015);
      sleeve.rotation.z = side * -0.18;
      group.add(sleeve);
    });
  }
  if (look.sleeves === "straps") {
    [-1, 1].forEach((side) => {
      const strap = new THREE.Mesh(new THREE.BoxGeometry(0.016, 0.18, 0.006), material);
      strap.position.set(side * look.shoulder * 0.32, -0.08, 0.012);
      strap.rotation.z = side * 0.12;
      strap.castShadow = true;
      group.add(strap);
    });
  }
  if (look.sleeves === "drape") {
    const drape = new THREE.Mesh(drapeGeometry(look), material);
    drape.castShadow = true;
    drape.position.set(-0.04, -0.02, 0.03);
    group.add(drape);
  }
  if (look.collar) {
    const collar = new THREE.Mesh(
      new THREE.TorusGeometry(0.048, 0.007, 8, 28, Math.PI * 1.7),
      material,
    );
    collar.rotation.x = Math.PI / 2;
    collar.rotation.z = 0.4;
    collar.position.set(0, -0.045, 0.015);
    group.add(collar);
  }
  if (look.lapel) {
    const lapelGeo = new THREE.PlaneGeometry(0.075, 0.2);
    [-1, 1].forEach((side) => {
      const lapel = new THREE.Mesh(lapelGeo, material);
      lapel.position.set(side * 0.055, -0.16, 0.028);
      lapel.rotation.z = side * -0.42;
      lapel.rotation.y = side * 0.35;
      group.add(lapel);
    });
  }
  if (look.placket) {
    const ink = new THREE.MeshStandardMaterial({ color: 0x8d7b68, roughness: 0.8 });
    const placket = new THREE.Mesh(new THREE.BoxGeometry(0.01, look.height * 0.62, 0.004), material);
    placket.position.set(0, -look.height * 0.42, 0.03);
    group.add(placket);
    for (let i = 0; i < 5; i += 1) {
      const button = new THREE.Mesh(new THREE.SphereGeometry(0.006, 8, 8), ink);
      button.position.set(0, -0.16 - i * 0.07, 0.036);
      group.add(button);
    }
  }
  return group;
}

function panelGeometry(look, facing, neckScale) {
  const ys = 56;
  const xs = 40;
  const positions = [];
  const indices = [];
  for (let y = 0; y <= ys; y += 1) {
    const v = y / ys;
    const width = widthAt(v, look);
    for (let x = 0; x <= xs; x += 1) {
      const u = x / xs;
      const edge = Math.abs(u - 0.5) * 2;
      const pinch = edge ** 2.2;
      const slope = SHOULDER_DROP * edge * Math.max(0, 1 - v / 0.2);
      const hemSag = v > 0.86 ? (1 - edge * edge) * 0.018 * ((v - 0.86) / 0.14) : 0;
      const wave = Math.sin(u * Math.PI * look.foldCount);
      const fold = wave * look.folds * (0.25 + v * 0.75) + Math.sin(v * Math.PI * 2.5 + u * 2) * look.folds * 0.2;
      const xPos = (u - 0.5) * width;
      const yPos = -v * look.height - slope - hemSag;
      const zPos = facing * ((0.07 * (1 - pinch * 0.72)) + fold);
      positions.push(xPos, yPos, zPos);
    }
  }
  const neckV = (look.neck || 0.14) * neckScale;
  const neckU = look.neckWidth || 0.14;
  for (let y = 0; y < ys; y += 1) {
    const v = (y + 0.5) / ys;
    for (let x = 0; x < xs; x += 1) {
      const u = (x + 0.5) / xs;
      const neckSpan = neckU * (1 - v / Math.max(neckV, 0.001));
      if (v < neckV && Math.abs(u - 0.5) < neckSpan) continue;
      const a = y * (xs + 1) + x;
      const b = a + 1;
      const c = a + xs + 1;
      const d = c + 1;
      if (facing > 0) indices.push(a, c, b, b, c, d);
      else indices.push(a, b, c, b, d, c);
    }
  }
  return indexedGeometry(positions, indices);
}

function widthAt(v, look) {
  const flare = look.flare || 0;
  let width;
  if (v < 0.42) width = look.shoulder + (look.waist - look.shoulder) * (v / 0.42);
  else width = look.waist + (look.hem - look.waist) * ((v - 0.42) / 0.58);
  return width * (1 + flare * v * v);
}

function sleeveCloth(length, shoulderWidth, cuffWidth, folds) {
  const ys = 28;
  const xs = 10;
  const positions = [];
  const indices = [];
  for (let y = 0; y <= ys; y += 1) {
    const v = y / ys;
    const width = shoulderWidth + (cuffWidth - shoulderWidth) * v;
    for (let x = 0; x <= xs; x += 1) {
      const u = x / xs;
      const fold = Math.sin(u * Math.PI * 2) * folds * (0.4 + v) + Math.sin(v * Math.PI * 3) * folds * 0.25;
      positions.push((u - 0.5) * width, -v * length, fold);
    }
  }
  for (let y = 0; y < ys; y += 1) {
    for (let x = 0; x < xs; x += 1) {
      const a = y * (xs + 1) + x;
      indices.push(a, a + xs + 1, a + 1, a + 1, a + xs + 1, a + xs + 2);
    }
  }
  return indexedGeometry(positions, indices);
}

function drapeGeometry(look) {
  const ys = 40;
  const xs = 14;
  const positions = [];
  const indices = [];
  for (let y = 0; y <= ys; y += 1) {
    const v = y / ys;
    for (let x = 0; x <= xs; x += 1) {
      const u = x / xs;
      positions.push(
        -0.16 + u * 0.22 + Math.sin(v * 6) * 0.012,
        -SHOULDER_DROP * (1 - u * 0.35) - v * look.height * 0.92,
        0.045 + Math.sin(u * Math.PI) * 0.02 + Math.sin(v * 10 + u * 4) * look.folds,
      );
    }
  }
  for (let y = 0; y < ys; y += 1) {
    for (let x = 0; x < xs; x += 1) {
      const a = y * (xs + 1) + x;
      indices.push(a, a + xs + 1, a + 1, a + 1, a + xs + 1, a + xs + 2);
    }
  }
  return indexedGeometry(positions, indices);
}

function indexedGeometry(positions, indices) {
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
  geometry.setIndex(indices);
  geometry.computeVertexNormals();
  return geometry;
}

function makeHanger() {
  const group = new THREE.Group();
  const wood = new THREE.MeshStandardMaterial({
    color: 0x6b4630,
    roughness: 0.62,
    metalness: 0.02,
    map: woodGrain(),
  });
  const metal = new THREE.MeshStandardMaterial({ color: 0xc8c2b6, roughness: 0.22, metalness: 0.92 });
  const hookPath = new THREE.CatmullRomCurve3([
    new THREE.Vector3(0, 0, 0),
    new THREE.Vector3(0, 0.1, 0),
    new THREE.Vector3(0.035, 0.2, 0),
    new THREE.Vector3(0.1, 0.24, 0),
    new THREE.Vector3(0.145, 0.18, 0),
    new THREE.Vector3(0.1, 0.13, 0),
  ]);
  const hook = new THREE.Mesh(new THREE.TubeGeometry(hookPath, 28, 0.006, 8, false), metal);
  hook.castShadow = true;
  const neck = new THREE.Vector3(0, 0.01, 0);
  const leftTip = new THREE.Vector3(-0.24, -SHOULDER_DROP, 0);
  const rightTip = new THREE.Vector3(0.24, -SHOULDER_DROP, 0);
  group.add(hook, woodTube(neck, leftTip, 0.011, wood), woodTube(neck, rightTip, 0.011, wood));
  group.add(
    woodTube(
      new THREE.Vector3(-0.2, -SHOULDER_DROP + 0.012, 0),
      new THREE.Vector3(0.2, -SHOULDER_DROP + 0.012, 0),
      0.007,
      wood,
    ),
  );
  return group;
}

function woodTube(from, to, radius, material) {
  const direction = new THREE.Vector3().subVectors(to, from);
  const length = direction.length();
  const mesh = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius * 0.85, length, 8), material);
  mesh.position.copy(from).addScaledVector(direction, 0.5);
  mesh.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), direction.normalize());
  mesh.castShadow = true;
  return mesh;
}

function fabricTextures() {
  const size = 128;
  const color = document.createElement("canvas");
  color.width = size;
  color.height = size;
  const ctx = color.getContext("2d");
  const pixels = ctx.createImageData(size, size);
  const normal = document.createElement("canvas");
  normal.width = size;
  normal.height = size;
  const nctx = normal.getContext("2d");
  const normals = nctx.createImageData(size, size);
  for (let y = 0; y < size; y += 1) {
    for (let x = 0; x < size; x += 1) {
      const rib = Math.sin((x / size) * Math.PI * 40) * 10;
      const weft = y % 3 === 0 ? -14 : 6;
      const tone = 176 + rib + weft;
      const i = (y * size + x) * 4;
      pixels.data[i] = tone;
      pixels.data[i + 1] = tone - 6;
      pixels.data[i + 2] = tone - 14;
      pixels.data[i + 3] = 255;
      normals.data[i] = 128 + rib;
      normals.data[i + 1] = y % 3 === 0 ? 118 : 136;
      normals.data[i + 2] = 240;
      normals.data[i + 3] = 255;
    }
  }
  ctx.putImageData(pixels, 0, 0);
  nctx.putImageData(normals, 0, 0);
  const map = new THREE.CanvasTexture(color);
  const normalMap = new THREE.CanvasTexture(normal);
  [map, normalMap].forEach((texture) => {
    texture.wrapS = THREE.RepeatWrapping;
    texture.wrapT = THREE.RepeatWrapping;
    texture.repeat.set(5, 7);
    texture.anisotropy = 4;
  });
  map.colorSpace = THREE.SRGBColorSpace;
  return { map, normalMap };
}

function woodGrain() {
  const canvas = document.createElement("canvas");
  canvas.width = 64;
  canvas.height = 64;
  const ctx = canvas.getContext("2d");
  ctx.fillStyle = "#6b4630";
  ctx.fillRect(0, 0, 64, 64);
  for (let y = 0; y < 64; y += 3) {
    ctx.fillStyle = y % 6 === 0 ? "#5a3928" : "#7a5340";
    ctx.fillRect(0, y, 64, 1);
  }
  const texture = new THREE.CanvasTexture(canvas);
  texture.wrapS = THREE.RepeatWrapping;
  texture.wrapT = THREE.RepeatWrapping;
  texture.colorSpace = THREE.SRGBColorSpace;
  return texture;
}
