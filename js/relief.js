/* Relief: classical bas-relief carvings that live in the page background.

   Every section marked with data-relief="<name>" hides a carving (several names
   can be listed, separated by spaces). The wall looks bare until the pointer
   passes over it; the carving then rises out of the wall and sinks back, and
   bends like water where the pointer moves fast. Touch screens have no pointer,
   so there it rises as it scrolls into view.

   One WebGL canvas sits behind the content, follows the scroll, and only draws
   while something is moving. The lighting maps in assets/relief are baked by
   tools/relief. Without WebGL the hero falls back to a still image (see
   .relief-still in style.css). */
(() => {
  const hosts = [...document.querySelectorAll('[data-relief]')];
  if (!hosts.length) return;

  const root = document.documentElement;
  const matches = (query) => window.matchMedia(query).matches;
  if (matches('(prefers-contrast: more)') || matches('(forced-colors: active)')) return;

  const MAPS = new URL('../assets/relief/', document.currentScript.src).href;
  const reducedMotion = matches('(prefers-reduced-motion: reduce)');
  const touch = matches('(hover: none)');
  const saveData = Boolean(navigator.connection && navigator.connection.saveData);
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const smooth = (a, b, v) => { const t = clamp((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };

  /* ---------- Where each carving sits ---------- */
  // Sizes are in sculpt units. `place` gets the section's box on the page and
  // returns one or more pieces: x, y is where unit (0, 0) lands, k is CSS px per
  // unit, crop picks part of the carving. `feather` sinks an edge into the wall
  // (left, top, right, bottom, in units).
  const CARVINGS = {
    // Hero: a dove rising from a rose garden, open towards the headline.
    garden: {
      w: 1760, h: 1200, feather: [0, 0, 0, 50],
      place(box, host) {
        const title = textBox(host.querySelector('h1'));
        if (box.w >= 960 && box.w / box.h > 1.2) {
          const k = Math.min(box.w / 1760, box.h / 1040);
          let x = box.x + box.w - 1760 * k;
          x += clamp(title.x1 + 40 - (x + 1225 * k), 0, 150 * k);   // keep the dove clear of the headline
          return [{ x, y: box.y + (box.h - 1100 * k) / 2, k }];
        }
        // Phones and tablets: the garden below the copy, the dove above it if there is room.
        const kg = Math.min(clamp(box.w / 760, 0.5, 0.92), box.h / 1000);
        const garden = { x: box.x + box.w - 1760 * kg, y: box.y + box.h - 1120 * kg, k: kg, crop: [440, 650, 1760, 1200] };
        const kd = Math.min(clamp(box.w / 1120, 0.34, 0.7), (title.y0 - box.y - 96) / 390);
        if (kd < 0.22) return [garden];
        const y = box.y + 66 - 110 * kd;
        const end = Math.min(640, (title.y0 - y) / kd);
        return [garden, { x: box.x + box.w - 1690 * kd, y, k: kd, crop: [1130, 80, 1684, end] }];
      },
    },
    // Hero, behind the copy.
    'hero-lilies': {
      map: 'lilies', w: 900, h: 900, feather: [0, 0, 0, 150],
      place(box) {
        if (touch || box.w < 960) return [];
        const k = box.h / 900;
        return [{ x: box.x - 20 * k, y: box.y + box.h - 890 * k, k }];
      },
    },
    // The rest fill the empty space above a section's copy, or stand beside the
    // title of an inner page.
    scroll: { w: 1000, h: 820, side: 'left', cut: 0.42, bounds: [0, 140, 872, 745], fill: 1.02, span: 1.12, at: 0.47 },
    flight: { w: 1000, h: 860, side: 'right', bounds: [115, 60, 1000, 812], beside: [330, 0, 1000, 860], fill: 1.24, span: 1.0, at: 0.52 },
    lilies: { w: 900, h: 900, feather: [0, 0, 0, 190], side: 'left', bounds: [30, 40, 775, 900], fill: 1.18, span: 0.95, at: 0.42 },
    harvest: { w: 1000, h: 860, side: 'right', bounds: [320, 55, 1000, 845], fill: 1.22, span: 0.95, at: 0.50 },
    garland: { w: 1600, h: 620, shine: 0.5, side: 'centre', bounds: [88, 42, 1518, 588], fill: 0.92, span: 1.06, at: 0.47 },
  };

  // Sizes a carving to the gap above the section's copy and sets it against
  // one edge of the screen (or centres it).
  function placeInGap(carving, box, host) {
    const [x0, y0, x1, y1] = carving.bounds;
    const gap = parseFloat(getComputedStyle(host).paddingTop) || 0;
    // Narrow screens have copy across the full width, so stay inside the gap.
    const narrow = box.w < 1100;
    const fill = narrow ? Math.min(carving.fill, 0.98) : carving.fill;
    const at = narrow ? Math.min(carving.at, 0.48) : carving.at;
    const k = Math.min(gap * fill / (y1 - y0), box.w * carving.span / (x1 - x0), 1.25);
    const x = {
      left: box.x - x0 * k,
      right: box.x + box.w - x1 * k,
      centre: box.x + box.w / 2 - (x0 + x1) / 2 * k,
    }[carving.side];
    return [{ x, y: box.y + gap * at - (y0 + y1) / 2 * k, k }];
  }

  // Inner pages: stands the carving beside the title, either down the margin next
  // to the copy or in the band above it, whichever leaves it larger. If neither
  // has room it is left out, unless it may run off the edge of the screen (`cut`
  // is then its smallest scale).
  function placeBesideTitle(carving, box, host) {
    if (box.w < 1000) return [];
    const crop = carving.beside || [0, 0, carving.w, carving.h];
    const x0 = Math.max(crop[0], carving.bounds[0]);
    const [, y0, x1, y1] = carving.bounds;
    const left = carving.side === 'left';
    const title = outline([...host.querySelectorAll('h1, p')]);
    const copy = outline([...document.querySelectorAll('main > .block :is(h2, h3, p, details)')]);
    const room = (text) => (left ? text.x0 : box.w - text.x1) - 14;
    const top = box.y + 84;
    const inMargin = room(copy) / (x1 - x0);
    const inBand = Math.min(room(title) / (x1 - x0), (copy.y0 - 34 - top) / (y1 - y0));
    const fit = Math.max(inMargin, inBand);
    if (fit < 0.3 && !carving.cut) return [];
    const k = clamp(fit, carving.cut || 0.3, 0.72);
    const w = (x1 - x0) * k;
    const beside = w <= room(title);
    let x = left ? 0 : box.w - w;
    let y = top;
    if (k <= inMargin) {
      if (!beside) y = title.y1 + 16;
    } else if (k > inBand) {
      y = Math.min(top, copy.y0 - 34 - (y1 - y0) * k);
      if (!beside) x += (w - room(title)) * (left ? -1 : 1);
    }
    return [{ x: box.x + x - x0 * k, y: y - y0 * k, k, crop }];
  }

  /* ---------- Shaders ---------- */
  const QUAD = `#version 300 es
  precision highp float;
  uniform vec4 uRect;      // x, y, w, h in canvas px (CSS)
  uniform vec4 uCrop;      // same corners in sculpt units
  uniform vec2 uCanvas;    // canvas size in CSS px
  uniform float uFlip;     // -1 on screen, 1 when drawing into the trail
  uniform float uBleed;    // how far to draw past the edges, in px
  out vec2 vPx;
  out vec2 vUnit;
  void main() {
    vec2 q = vec2(gl_VertexID & 1, gl_VertexID >> 1);
    q += (q * 2.0 - 1.0) * uBleed / uRect.zw;
    vPx = uRect.xy + q * uRect.zw;
    vUnit = mix(uCrop.xy, uCrop.zw, q);
    vec2 c = vPx / uCanvas * 2.0 - 1.0;
    gl_Position = vec4(c.x, c.y * uFlip, 0.0, 1.0);
  }`;

  const NOISE = `
  float hash(vec2 p) {
    vec3 q = fract(vec3(p.xyx) * 0.1031);
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
  }
  float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x),
               mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
  }`;

  // Lights one carving and writes only its shadows and highlights, so whatever
  // the page paints behind it (linen, daylight, gradient) stays the wall colour.
  const CARVE = `#version 300 es
  precision highp float;
  uniform sampler2D uMap;
  uniform sampler2D uTrail;
  uniform vec2 uSize;
  uniform vec2 uCanvas;
  uniform vec2 uPage;      // page position of the canvas corner
  uniform vec4 uCrop;
  uniform vec4 uFeather;   // left, top, right, bottom, in units
  uniform float uScale;    // px per unit
  uniform float uLevel;    // mip level that matches one screen pixel
  uniform float uRest;     // how far it stands out without the pointer
  uniform float uShine;
  uniform float uBleed;    // the furthest the surface can be pulled, in px
  uniform vec4 uHush[24];  // text boxes in canvas px, where the relief stays low
  uniform int uHushCount;
  in vec2 vPx;
  in vec2 vUnit;
  out vec4 outColor;
  ${NOISE}
  float tile(vec2 t, vec2 at, vec2 span, float level) {
    vec2 px = exp2(ceil(max(level, 0.0)) - 1.0) / vec2(textureSize(uMap, 0));     // stay clear of the next tile
    return textureLod(uMap, clamp(at + t * span, at + px, at + span - px), level).r;
  }
  float slope(float v) {
    float c = (v * 255.0 - 128.0) / 127.0;
    return sign(c) * c * c;
  }
  void main() {
    vec4 trail = texture(uTrail, vPx / uCanvas);
    if (max(trail.r, uRest) < 0.004) { outColor = vec4(0.0); return; }

    // How far this spot stands out of the wall: 0 is flush, 1 is fully carved.
    vec2 page = vPx + uPage;
    float grain = noise(page * 0.013) * 0.65 + noise(page * 0.034 + 7.0) * 0.35;
    float under = smoothstep(0.03, 0.90, trail.r + (grain - 0.5) * 0.42 * smoothstep(0.0, 0.22, trail.r));
    float hush = 0.0;
    float margin = clamp(uCanvas.x * 0.07, 30.0, 70.0);
    for (int i = 0; i < uHushCount; i++) {
      vec4 b = uHush[i];
      vec2 d = max(max(b.xy - vPx, vPx - b.zw), 0.0);
      hush = max(hush, 1.0 - smoothstep(4.0, margin, length(d)));
    }
    float s = mix(uRest, 0.9, under) * (1.0 - 0.9 * hush);
    vec4 edge = vec4(vUnit - uCrop.xy, uCrop.zw - vUnit) / max(uFeather, 0.001);
    edge = max(smoothstep(0.0, 1.0, edge), step(uFeather, vec4(0.0)));
    s *= edge.x * edge.y * edge.z * edge.w;
    if (s < 0.004) { outColor = vec4(0.0); return; }

    // Where the pointer has pulled the surface along, this spot shows what lay
    // further back. The surface gives less the further it is stretched, and averaging
    // the last third of the way softens fast moves.
    vec2 pull = trail.ba / (1.0 + length(trail.ba) / uBleed);
    float smear = length(pull) * 0.35;
    float looks = clamp(ceil(smear / 3.0), 1.0, 12.0);
    float level = max(uLevel, log2((smear + 0.01) / looks / uScale) - 0.5) - 0.4;
    vec2 n = vec2(0.0);
    float ao = 0.0, hz = 0.0, h = 0.0;
    for (float i = 0.5; i < looks; i++) {
      vec2 t = (vUnit - pull / uScale * mix(0.65, 1.0, i / looks)) / uSize;
      if (abs(t.y - 0.5) > 0.5) { ao += 1.0; continue; }     // bare wall above and below the map
      n += vec2(slope(tile(t, vec2(0.0), vec2(0.5), level)), slope(tile(t, vec2(0.5, 0.0), vec2(0.5), level)));
      ao += tile(t, vec2(0.0, 0.5), vec2(0.5), level);
      float low = tile(t, vec2(0.5, 0.5), vec2(0.25), level - 1.0);
      hz += 1.2 * low / max(1.0 - low, 0.02);
      float up = tile(t, vec2(0.5, 0.75), vec2(0.25), level - 1.0);
      h += up * up * 64.0;
    }
    n /= looks; ao /= looks; hz /= looks; h /= looks;

    // Morning light from the upper left, with the wall bouncing some back.
    const vec3 sun = vec3(-0.4429, -0.5668, 0.6947);
    vec2 g = -n / max(sqrt(max(1.0 - dot(n, n), 0.0)), 0.12) * s;
    float inv = inversesqrt(1.0 + dot(g, g));
    float ndl = (dot(-g, sun.xy) + sun.z) * inv / sun.z;
    ndl = ndl > 0.25 ? ndl : 0.25 / (1.0 + (0.25 - ndl) * 1.6);
    float lit = 1.0 - smoothstep(0.386, 1.400, hz * s) * smoothstep(0.0, 0.3, s);
    ao = mix(1.0, ao, min(1.0, s * 1.05));
    float key = ndl * (0.34 + 0.66 * lit);
    float sky = (0.36 + 0.64 * pow(ao, 1.15)) * (0.74 + 0.26 * inv);
    float L = 0.60 * key + 0.40 * sky;
    L *= 1.0 - 0.055 * smoothstep(0.4, 7.0, h * s);

    float dark = max(1.0 - L, 0.0);
    dark = dark / (1.0 + 0.85 * dark);
    float bright = max(L - 1.0, 0.0);
    bright = (1.0 - exp(-bright * bright / (bright + 0.03) * 7.0)) * uShine;

    // Green pigment lingers in the creases while a carving sinks back.
    float pigment = clamp((trail.g - trail.r) * 1.5, 0.0, 1.0) * smoothstep(0.03, 0.34, 1.0 - ao) * (1.0 - hush);

    // On the wall the shadows show in the hue of --moss, and the pigment in the hue
    // of --leaf (see tools/relief/tint.py).
    vec3 shade = mix(vec3(0.315, 0.336, 0.032), vec3(0.478, 0.621, 0.175), pigment * 0.8);
    float a = clamp(dark / 0.68 + pigment * 0.16, 0.0, 0.92);
    a += (hash(gl_FragCoord.xy) - 0.5) / 255.0 * step(0.002, a);
    outColor = vec4(shade * a, a) + vec4(vec3(1.0), 1.0) * bright * (1.0 - a);
  }`;

  // Remembers where the pointer has been. r rises quickly and sinks slowly;
  // g trails behind r and drives the pigment. b and a hold how hard the pointer has
  // pulled the surface along, in px.
  const TRACE = `#version 300 es
  precision highp float;
  uniform sampler2D uPrev;
  uniform vec2 uCanvas;
  uniform vec2 uShift;     // canvas movement since the last frame, in px
  uniform vec2 uFrom;
  uniform vec2 uTo;
  uniform vec2 uPull;      // how far the pointer pulls the surface this frame, in px
  uniform float uRadius;
  uniform float uPress;
  uniform float uDt;
  uniform float uTime;
  in vec2 vPx;
  in vec2 vUnit;
  out vec4 outColor;
  ${NOISE}
  void main() {
    vec2 drift = vec2(noise(vPx * 0.008 + uTime * 0.12), noise(vPx * 0.008 + 40.0 - uTime * 0.10)) - 0.5;
    vec2 q = (vPx + uShift + drift * uDt * 46.0) / uCanvas;
    vec4 m = texture(uPrev, q) * step(0.0, q.y) * step(q.y, 1.0);
    vec2 ab = uTo - uFrom;
    float along = clamp(dot(vPx - uFrom, ab) / max(dot(ab, ab), 0.001), 0.0, 1.0);
    float away = length(vPx - uFrom - ab * along);
    float d = away / uRadius + (noise(vPx * 0.016 + uTime * 0.25) - 0.5) * 0.55;
    float brush = smoothstep(1.0, 0.12, d) * uPress;
    float speed = brush > m.r ? 1.0 - exp(-uDt / 0.24) : 1.0 - exp(-uDt / 1.7);
    m.r += (brush - m.r) * speed;
    m.r = max(m.r - uDt * 0.012 * step(brush, m.r), 0.0);
    m.g += (m.r - m.g) * (m.r > m.g ? 1.0 - exp(-uDt / 0.5) : 1.0 - exp(-uDt / 2.6));

    // The surface follows the pointer and swings back a little on either side, like
    // water round a finger, with small waves running out from its path. Then it flows
    // back, some parts sooner than others.
    float reach = uRadius * 0.42;
    float off = clamp(away / reach + (noise(vPx * 0.02 + uTime * 0.3) - 0.5) * 0.2, 0.0, 1.6);
    float side = abs(dot(vPx - uFrom, vec2(-uPull.y, uPull.x))) / max(length(uPull), 0.001);
    float grip = (1.0 - smoothstep(0.0, 1.6, off)) * (cos(off * 1.8) + 0.35 * cos(side * 0.1 - uTime * 8.0));
    m.ba *= exp(-uDt / mix(0.22, 0.36, noise(vPx * 0.024 + 9.0)));
    m.ba += uPull * grip * uPress * 1.6 * reach / (reach + length(ab));
    outColor = m;
  }`;

  /* ---------- WebGL set-up ---------- */
  const canvas = document.createElement('canvas');
  canvas.className = 'relief';
  canvas.setAttribute('aria-hidden', 'true');
  const gl = saveData ? null : canvas.getContext('webgl2', {
    alpha: true, antialias: false, depth: false, stencil: false,
    powerPreference: 'low-power', failIfMajorPerformanceCaveat: true,
  });
  if (!gl) { root.classList.add('relief-still'); return; }
  root.classList.add('relief-live');
  document.body.prepend(canvas);

  let carve = null;
  let trace = null;
  let trail = null;
  let pieces = [];
  let texts = [];
  let lost = false;

  const view = { w: 0, h: 0, over: 0, height: 0, dpr: 1, top: 0, doc: 0, quality: 1, radius: 0, bleed: 0 };
  const pointer = { x: 0, y: 0, px: 0, py: 0, lastY: 0, press: 0, target: 0, seen: false };
  let awakeUntil = 0;
  let queued = 0;       // the frame waiting to be drawn, if any
  let steady = false;   // whether it follows straight on from the last one
  let pace = 16;        // average time between steady frames, in ms
  let last = 0;
  let clock = 0;

  function program(fragment) {
    const p = gl.createProgram();
    [[gl.VERTEX_SHADER, QUAD], [gl.FRAGMENT_SHADER, fragment]].forEach(([type, source]) => {
      const shader = gl.createShader(type);
      gl.shaderSource(shader, source);
      gl.compileShader(shader);
      gl.attachShader(p, shader);
    });
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) {
      const log = gl.getAttachedShaders(p).map((s) => gl.getShaderInfoLog(s)).join('\n');
      if (!gl.isContextLost()) throw new Error(`Relief shader: ${gl.getProgramInfoLog(p)}\n${log}`);
    }
    const at = {};
    const count = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS) || 0;
    for (let i = 0; i < count; i++) {
      const { name } = gl.getActiveUniform(p, i);
      at[name.replace('[0]', '')] = gl.getUniformLocation(p, name);
    }
    return { p, at };
  }

  function texture(filter = gl.LINEAR, minFilter = filter) {
    const t = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, t);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, minFilter);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, filter);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    return t;
  }

  function setup() {
    carve = program(CARVE);
    trace = program(TRACE);
    gl.bindVertexArray(gl.createVertexArray());
    gl.getExtension('EXT_color_buffer_float') || gl.getExtension('EXT_color_buffer_half_float');
    trail = null;
  }

  // Two small buffers that take turns holding the pointer trail.
  function sizeTrail() {
    const w = Math.max(2, Math.ceil(view.w / 9));
    const h = Math.max(2, Math.ceil(view.height / 9));
    if (trail && trail.w === w && trail.h === h) return;
    if (trail) trail.sides.forEach((s) => { gl.deleteTexture(s.tex); gl.deleteFramebuffer(s.fbo); });
    const make = (half) => {
      const tex = texture();
      if (half) gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA16F, w, h, 0, gl.RGBA, gl.HALF_FLOAT, null);
      else gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
      const fbo = gl.createFramebuffer();
      gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
      gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0);
      const ok = gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE;
      gl.clearColor(0, 0, 0, 0);
      gl.clear(gl.COLOR_BUFFER_BIT);
      return { tex, fbo, ok };
    };
    let sides = [make(true), make(true)];
    if (!sides[0].ok) sides = [make(false), make(false)];
    trail = { w, h, sides };
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  }

  /* ---------- Layout ---------- */
  // Tight box round the text itself, not the block that holds it. Links count
  // whole, since many of them are buttons.
  function textBox(el) {
    const range = document.createRange();
    if (el.matches('a')) range.selectNode(el);
    else range.selectNodeContents(el);
    const r = range.getBoundingClientRect();
    return { x0: r.left + window.scrollX, y0: r.top + window.scrollY, x1: r.right + window.scrollX, y1: r.bottom + window.scrollY };
  }

  // One box round several pieces of text.
  function outline(els) {
    return els.map(textBox).filter((b) => b.x1 > b.x0).reduce((a, b) => ({
      x0: Math.min(a.x0, b.x0), y0: Math.min(a.y0, b.y0), x1: Math.max(a.x1, b.x1), y1: Math.max(a.y1, b.y1),
    }));
  }

  function layout() {
    // A phone's toolbar sliding away is no reason to start over.
    const sameScreen = touch && root.clientWidth === view.w && Math.abs(window.innerHeight - view.h) < 160;
    view.w = root.clientWidth;
    if (!sameScreen) view.h = window.innerHeight;
    view.over = touch ? 220 : 140;
    view.doc = Math.ceil(document.body.getBoundingClientRect().height);
    view.height = Math.min(view.h + 2 * view.over, Math.max(view.doc, view.h));
    view.radius = clamp(view.w * 0.155, 120, 260);     // how far round the pointer a carving rises
    view.bleed = view.radius * 0.35;                   // the furthest the pointer can pull it
    const cap = Math.min(window.devicePixelRatio || 1, view.w < 760 ? 2 : 1.5) * view.quality;
    view.dpr = Math.min(cap, Math.sqrt(5e6 / (view.w * view.height)));
    const w = Math.round(view.w * view.dpr);
    const h = Math.round(view.height * view.dpr);
    const resized = canvas.width !== w || canvas.height !== h;
    if (resized) {
      canvas.width = w;
      canvas.height = h;
      canvas.style.height = `${view.height}px`;
    }
    sizeTrail();

    texts = [...document.querySelectorAll('main :is(h1, h2, h3, p, li, a, summary), .page-end :is(h2, p, form)')]
      .map(textBox)
      .filter((b) => b.x1 > b.x0 && b.y1 > b.y0);

    const known = new Map(pieces.map((p) => [p.id, p]));
    pieces = [];
    hosts.forEach((host, i) => {
      const r = host.getBoundingClientRect();
      const box = { x: r.left + window.scrollX, y: r.top + window.scrollY, w: r.width, h: r.height };
      const spots = host.dataset.relief.split(/\s+/).flatMap((name) => {
        const carving = CARVINGS[name];
        if (!carving) return [];
        const place = carving.place ? carving.place.bind(carving, box, host)
          : (host.classList.contains('hero--page') ? placeBesideTitle : placeInGap).bind(null, carving, box, host);
        const placed = place();
        return placed.map((spot) => ({ ...spot, carving, name: carving.map || name }));
      });
      spots.forEach((spot, j) => {
        const { carving, name } = spot;
        const id = `${i}:${j}`;
        const crop = spot.crop || [0, 0, carving.w, carving.h];
        const piece = Object.assign(known.get(id) || { id, born: null }, {
          name, carving, crop, k: spot.k,
          feather: [0, 1, 2, 3].map((s) => (crop[s] === [0, 0, carving.w, carving.h][s] ? (carving.feather || [])[s] || 0 : 60)),
          x: spot.x + crop[0] * spot.k,
          y: spot.y + crop[1] * spot.k,
          w: (crop[2] - crop[0]) * spot.k,
          h: (crop[3] - crop[1]) * spot.k,
        });
        const room = view.bleed + 60;
        piece.hush = texts
          .filter((b) => b.x1 > piece.x - room && b.x0 < piece.x + piece.w + room && b.y1 > piece.y - room && b.y0 < piece.y + piece.h + room)
          .slice(0, 24);
        pieces.push(piece);
      });
    });
    // Resizing wipes the canvas, so redraw before the browser shows it.
    if (resized) frame(performance.now());
    wake(80);
  }

  /* ---------- Lighting maps ---------- */
  const maps = new Map();
  function load(name) {
    if (maps.has(name)) return;
    const map = { tex: null };
    maps.set(name, map);
    fetch(`${MAPS}${name}.avif`)
      .then((res) => { if (!res.ok) throw new Error(`HTTP ${res.status}`); return res.blob(); })
      .then((blob) => createImageBitmap(blob, { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }))
      .then((bitmap) => {
        if (lost) { maps.delete(name); return; }
        map.tex = texture(gl.LINEAR, gl.LINEAR_MIPMAP_LINEAR);
        gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, gl.RED, gl.UNSIGNED_BYTE, bitmap);
        gl.generateMipmap(gl.TEXTURE_2D);
        bitmap.close();
        wake(200);
      })
      .catch(() => {
        // No AVIF support, or a missing file.
        if (![...maps.values()].some((m) => m.tex)) showStill();
      });
  }

  function showStill() {
    root.classList.remove('relief-live');
    root.classList.add('relief-still');
  }

  /* ---------- Drawing ---------- */
  function wake(ms) {
    awakeUntil = Math.max(awakeUntil, performance.now() + ms);
    if (!queued && !lost) { steady = false; queued = requestAnimationFrame(frame); }
  }

  function traceStep(dt, shift) {
    const [prev, next] = trail.sides;
    const { p, at } = trace;
    gl.bindFramebuffer(gl.FRAMEBUFFER, next.fbo);
    gl.viewport(0, 0, trail.w, trail.h);
    gl.disable(gl.BLEND);
    gl.useProgram(p);
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, prev.tex);
    gl.uniform1i(at.uPrev, 0);
    gl.uniform2f(at.uCanvas, view.w, view.height);
    gl.uniform4f(at.uRect, 0, 0, view.w, view.height);
    gl.uniform1f(at.uFlip, 1);
    gl.uniform4f(at.uCrop, 0, 0, 1, 1);
    gl.uniform2f(at.uShift, 0, shift);
    const from = pointer.py - shift;
    const to = pointer.y + window.scrollY - view.top;
    gl.uniform2f(at.uFrom, pointer.px, from);
    gl.uniform2f(at.uTo, pointer.x, to);
    // The surface is pulled by a pointer that moves over it, but not by the page
    // scrolling under a still mouse, or by a finger that takes the page along. A slow
    // hand barely pulls.
    const own = pointer.y - pointer.lastY;
    const dx = pointer.x - pointer.px;
    const dy = Math.abs(own) < Math.abs(to - from) ? own : to - from;
    const speed = Math.hypot(dx, dy) / dt;
    const hold = speed / (speed + 600);
    gl.uniform2f(at.uPull, dx * hold, dy * hold);
    gl.uniform1f(at.uRadius, view.radius);
    gl.uniform1f(at.uPress, pointer.press);
    gl.uniform1f(at.uDt, dt);
    gl.uniform1f(at.uTime, clock);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    trail.sides.reverse();
  }

  // Keeps the pointer's place for the next frame to start from.
  function mark() {
    pointer.px = pointer.x;
    pointer.py = pointer.y + window.scrollY - view.top;
    pointer.lastY = pointer.y;
  }

  // How far a carving stands out by itself: not at all if there is a pointer to
  // find it. Otherwise it rises on its way to the middle of the screen, or just
  // stands still for visitors who prefer less motion.
  function standing(p, now) {
    if (reducedMotion) return 0.34;
    if (!touch) return 0;
    const mid = Math.abs(p.y + p.h / 2 - window.scrollY - view.h / 2) / (view.h / 2 + p.h / 2);
    return 0.42 * smooth(1, 0.45, mid) * smooth(0, 1600, now - p.born);
  }

  function frame(now) {
    cancelAnimationFrame(queued);
    queued = 0;
    if (lost) return;
    // Below 25 frames a second, draw fewer pixels.
    if (steady) pace += (clamp(now - last, 0, 100) - pace) * 0.06;
    if (pace > 40 && view.quality > 0.5) { view.quality *= 0.7; pace = 16; relayout(); }
    const dt = clamp((now - last) / 1000, 0.001, 0.05);
    last = now;
    clock += dt;

    // Follow the scroll. The canvas is part of the page, so between frames the
    // browser scrolls it together with the text and the two never drift apart.
    const top = clamp(Math.round(window.scrollY - view.over), 0, Math.max(0, view.doc - view.height));
    const shift = top - view.top;
    if (shift) canvas.style.transform = `translate3d(0, ${top}px, 0)`;
    view.top = top;

    const near = pieces.filter((p) => p.y < window.scrollY + view.h * 2.2 && p.y + p.h > window.scrollY - view.h * 1.2);
    near.forEach((p) => load(p.name));

    if (!reducedMotion) {
      pointer.press += (pointer.target - pointer.press) * (1 - Math.exp(-dt / 0.18));
      traceStep(dt, shift);
      mark();
    }

    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.viewport(0, 0, canvas.width, canvas.height);
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    gl.useProgram(carve.p);
    const { at } = carve;
    gl.uniform2f(at.uCanvas, view.w, view.height);
    gl.uniform2f(at.uPage, 0, view.top);
    gl.uniform1f(at.uFlip, -1);
    gl.uniform1f(at.uBleed, view.bleed);
    gl.activeTexture(gl.TEXTURE1);
    gl.bindTexture(gl.TEXTURE_2D, trail.sides[0].tex);
    gl.uniform1i(at.uTrail, 1);
    gl.uniform1i(at.uMap, 0);
    gl.activeTexture(gl.TEXTURE0);

    pieces.forEach((p) => {
      const map = maps.get(p.name);
      const y = p.y - view.top;
      if (!map || !map.tex || y > view.height || y + p.h < 0) return;
      if (p.born === null) { p.born = now; if (touch) awakeUntil = Math.max(awakeUntil, now + 1700); }

      gl.bindTexture(gl.TEXTURE_2D, map.tex);
      gl.uniform4f(at.uRect, p.x, y, p.w, p.h);
      gl.uniform4fv(at.uCrop, p.crop);
      gl.uniform4fv(at.uFeather, p.feather);
      gl.uniform2f(at.uSize, p.carving.w, p.carving.h);
      gl.uniform1f(at.uScale, p.k);
      gl.uniform1f(at.uLevel, -Math.log2(p.k * view.dpr));
      gl.uniform1f(at.uRest, standing(p, now));
      gl.uniform1f(at.uShine, p.carving.shine || 0.7);
      const hush = new Float32Array(96);
      p.hush.forEach((b, i) => hush.set([b.x0, b.y0 - view.top, b.x1, b.y1 - view.top], i * 4));
      gl.uniform4fv(at.uHush, hush);
      gl.uniform1i(at.uHushCount, p.hush.length);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    });

    steady = now < awakeUntil;
    if (steady) queued = requestAnimationFrame(frame);
  }

  /* ---------- Events ---------- */
  const SETTLE = 9000; // long enough for a carving to sink back completely
  if (!reducedMotion) {
    const press = ({ clientX, clientY }) => {
      pointer.x = clientX;
      pointer.y = clientY;
      if (!pointer.seen) { pointer.seen = true; mark(); }
      pointer.target = 1;
      wake(SETTLE);
    };
    const release = () => { pointer.target = 0; pointer.seen = false; wake(SETTLE); };
    // pointerover also reports a mouse that hasn't moved while the page scrolls.
    ['pointermove', 'pointerover'].forEach((type) => window.addEventListener(type, (e) => {
      if (e.pointerType !== 'touch') press(e);
    }, { passive: true }));
    root.addEventListener('pointerleave', (e) => { if (e.pointerType !== 'touch') release(); });
    // Pointer events stop once a finger starts scrolling; touch events don't.
    ['touchstart', 'touchmove'].forEach((type) => window.addEventListener(type, (e) => press(e.touches[0]), { passive: true }));
    ['touchend', 'touchcancel'].forEach((type) => window.addEventListener(type, release, { passive: true }));
  }
  window.addEventListener('scroll', () => wake(pointer.seen ? SETTLE : 400), { passive: true });

  let resizing = 0;
  function relayout() {
    cancelAnimationFrame(resizing);
    resizing = requestAnimationFrame(() => { if (!lost) layout(); });
  }
  window.addEventListener('resize', relayout, { passive: true });
  if ('ResizeObserver' in window) new ResizeObserver(relayout).observe(document.body);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(relayout);

  canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); lost = true; });
  canvas.addEventListener('webglcontextrestored', () => {
    lost = false;
    queued = 0;
    maps.clear();
    setup();
    layout();
  });

  try { setup(); } catch (error) { lost = true; showStill(); throw error; }
  layout();
})();
