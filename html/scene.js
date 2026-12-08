(async () => {
  "use strict";

  const sceneData = document.querySelector("#scene");
  const scene = JSON.parse(sceneData.textContent);
  const binary = atob(scene.bytes);
  const compressed = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) compressed[i] = binary.charCodeAt(i);
  const stream = new Blob([compressed]).stream().pipeThrough(new DecompressionStream("gzip"));
  const buffer = await new Response(stream).arrayBuffer();
  const types = { "<f4": Float32Array, u1: Uint8Array, i1: Int8Array };
  const arrays = Object.fromEntries(Object.entries(scene.sections).map(
    ([name, [offset, count, type]]) => [name, new types[type](buffer, offset, count)]
  ));
  delete scene.bytes;
  sceneData.remove();

  const {
    WIDTH, SCENE_HEIGHT: HEIGHT, CELL_W, CELL_H, PLAYBACK_RATE, BEAT,
    GROW_START, LIGHT_START, STAR_START, MESSAGE_START, MESSAGE,
  } = scene;
  const COLS = WIDTH / CELL_W;
  const ROWS = HEIGHT / CELL_H;
  const CELLS = COLS * ROWS;
  const CENTER = WIDTH / 2;
  const TAU = 2 * Math.PI;
  const NEEDLES = 0;
  const GARLAND = 1;
  const LIGHT = 2;
  const GIFT = 4;
  const SEED = 5;
  const FADE_TIMES = [0.27, 0.52, 0.57, 0.56, 0.18, 0.125];
  const MESSAGE_PALETTE = [[215, 92, 84], [244, 191, 104], [121, 213, 165]];
  const glyphId = Object.fromEntries(scene.glyphs.map(([character], index) => [character, index]));
  const atlas = scene.glyphs.map(([, mask]) => {
    const pixels = [];
    for (let y = 0; y < 7; y++) {
      for (let x = 0; x < 5; x++) {
        if ((mask[y] >> (4 - x)) & 1) pixels.push((y * WIDTH + x) * 4);
      }
    }
    return pixels;
  });

  const canvas = document.querySelector("#winter");
  const context = canvas.getContext("2d", { alpha: false });
  const frame = context.createImageData(WIDTH, HEIGHT);
  const pixels = frame.data;
  const background = makeBackground();
  const grid = new Uint8Array(CELLS);
  const colors = new Float32Array(CELLS * 3);
  const depth = new Float64Array(CELLS);
  const nearest = new Int32Array(CELLS);
  const nearestZ = new Float32Array(CELLS);
  const treeShadow = new Float32Array(CELLS);
  const treeGlow = new Float32Array(CELLS);
  const starVertices = Array.from({ length: 10 }, (_, index) => {
    const angle = index * Math.PI / 5 - Math.PI / 2;
    const radius = index % 2 === 0 ? 33 : 14;
    return [Math.cos(angle) * radius, Math.sin(angle) * radius];
  });
  const starGlyphs = Array.from("**+#@", (character) => glyphId[character]);
  const flare = makeFlare();
  const gifts = Array.from(arrays.giftStarts, () => ({}));

  function clamp(value, low = 0, high = 1) {
    return Math.max(low, Math.min(high, value));
  }

  function ease(value) {
    const progress = clamp(value);
    return progress * progress * (3 - 2 * progress);
  }

  function mod(value, period) {
    const remainder = value % period;
    return remainder < 0 ? remainder + period : remainder;
  }

  function project(x, y, z, sine, cosine) {
    const rx = x * cosine + z * sine;
    const rz = z * cosine - x * sine;
    y -= 1.85;
    const up = y * 0.9915 - rz * 0.13;
    const depth = y * 0.13 + rz * 0.9915;
    const scale = 1230 / (10.2 - depth);
    return [CENTER + rx * scale, 346 - up * scale * 0.95, depth];
  }

  function makeBackground() {
    const image = new Uint8Array(WIDTH * HEIGHT * 4);
    for (let y = 0; y < HEIGHT; y++) {
      for (let x = 0; x < WIDTH; x++) {
        const ambient = Math.exp(-(((x - CENTER) / 314) ** 2 + ((y - 423) / 345) ** 2));
        const pixel = (y * WIDTH + x) * 4;
        image[pixel] = 2 + ambient * 2;
        image[pixel + 1] = 6 + ambient * 4;
        image[pixel + 2] = 10 + ambient * 5;
        image[pixel + 3] = 255;
      }
    }
    return image;
  }

  for (let row = 0; row < ROWS; row++) {
    const y = (row + 0.5) * CELL_H;
    for (let col = 0; col < COLS; col++) {
      const x = (col + 0.5) * CELL_W - CENTER;
      const cell = row * COLS + col;
      treeShadow[cell] = Math.exp(-((x / 147) ** 2 + ((y - 559) / 22) ** 2));
      treeGlow[cell] = Math.exp(-((x / 159) ** 2 + ((y - 573) / 39) ** 2));
    }
  }

  function prepareGifts(elapsed, sine, cosine) {
    const { giftCenters, giftStarts } = arrays;
    for (let index = 0; index < gifts.length; index++) {
      const gift = gifts[index];
      gift.age = elapsed - giftStarts[index];
      if (gift.age <= 0) continue;
      gift.x = giftCenters[index * 3];
      gift.y = giftCenters[index * 3 + 1];
      gift.z = giftCenters[index * 3 + 2];
      [gift.screenX, gift.screenY, gift.depth] = project(gift.x, gift.y, gift.z, sine, cosine);
      const opening = ease(gift.age / 0.38);
      const spring = Math.sin(Math.PI * clamp((gift.age - 0.15) / 0.61)) ** 2;
      gift.spread = 0.53 + 0.47 * opening + 0.085 * spring;
      gift.rise = 0.34 + 0.66 * opening + 0.12 * spring;
      gift.lift = 0.085 * spring;
      gift.shine = ease((gift.age - 0.045) / 0.16) * (1 - ease((gift.age - 0.30) / 0.49));
    }
  }

  function shadeFloor(elapsed) {
    const { floorColor, floorPhase, giftRibbons } = arrays;
    const treeWeight = ease((elapsed - GROW_START) / 3.3);
    const warm = ease((elapsed - LIGHT_START) / 2.6) * (0.92 + 0.08 * Math.sin(elapsed * 2.2));
    grid.set(arrays.floorGrid);
    for (let cell = 0; cell < CELLS; cell++) {
      const shimmer = 0.96 + 0.09 * Math.sin(floorPhase[cell] + elapsed * 0.95);
      const shade = shimmer * (1 - 0.30 * treeWeight * treeShadow[cell]);
      const glow = warm * treeGlow[cell];
      const offset = cell * 3;
      colors[offset] = floorColor[offset] * shade + glow * 28;
      colors[offset + 1] = floorColor[offset + 1] * shade + glow * 16;
      colors[offset + 2] = floorColor[offset + 2] * shade + glow * 5;
    }

    for (let index = 0; index < gifts.length; index++) {
      const { age, screenX: gx, screenY: gy, depth: z } = gifts[index];
      if (age <= 0) continue;
      const contact = ease(age / 0.46);
      const scale = 1 + 0.14 * z;
      const left = Math.max(0, Math.trunc((gx - 139 * scale) / CELL_W));
      const right = Math.min(COLS, Math.trunc((gx + 139 * scale) / CELL_W) + 1);
      const top = Math.max(0, Math.trunc((gy - 39 * scale) / CELL_H));
      const bottom = Math.min(ROWS, Math.trunc((gy + 68 * scale) / CELL_H) + 1);
      const flash = ease(age / 0.22) * (1 - ease((age - 0.23) / 0.57));
      const red = 0.096 * contact * giftRibbons[index * 3] + flash * 26;
      const green = 0.096 * contact * giftRibbons[index * 3 + 1] + flash * 29;
      const blue = 0.096 * contact * giftRibbons[index * 3 + 2] + flash * 30;
      for (let row = top; row < bottom; row++) {
        const oy = ((row + 0.5) * CELL_H - gy) / scale;
        for (let col = left; col < right; col++) {
          const ox = ((col + 0.5) * CELL_W - gx) / scale;
          const shadow = 1 - 0.25 * contact * Math.exp(-((ox / 29) ** 2 + (oy / 9) ** 2));
          const reflect = Math.exp(-((ox / 49) ** 2 + ((oy - 13) / 18) ** 2));
          const offset = (row * COLS + col) * 3;
          colors[offset] = colors[offset] * shadow + reflect * red;
          colors[offset + 1] = colors[offset + 1] * shadow + reflect * green;
          colors[offset + 2] = colors[offset + 2] * shadow + reflect * blue;
        }
      }
    }
  }

  function needleFlash(age) {
    return ease((age - 0.03) / 0.13) * (1 - ease((age - 0.25) / 0.54));
  }

  function drawPoints(elapsed, sine, cosine) {
    const { positions, colors: source, times, glyphs, materials, frost, giftIds } = arrays;
    depth.fill(-Infinity);
    nearest.fill(-1);
    for (let point = 0; point < times.length; point++) {
      const age = elapsed - times[point];
      const material = materials[point];
      if (age < 0.045 || (material === SEED && elapsed >= GROW_START + 0.62)) continue;
      const offset = point * 3;
      let x = positions[offset];
      let y = positions[offset + 1];
      let z = positions[offset + 2];
      if (material === NEEDLES && age < BEAT) {
        const remaining = 1 - ease(age / BEAT);
        x *= 1 - remaining * 0.22;
        y += remaining * 0.055;
        z *= 1 - remaining * 0.22;
      } else if (material === GIFT) {
        const gift = gifts[giftIds[point]];
        if (gift.age < 0.77) {
          x = gift.x + (x - gift.x) * gift.spread;
          y = gift.y + (y - gift.y) * gift.rise + gift.lift;
          z = gift.z + (z - gift.z) * gift.spread;
        }
      }
      const rx = x * cosine + z * sine;
      const rz = z * cosine - x * sine;
      const height = y - 1.85;
      const up = height * 0.9915 - rz * 0.13;
      const pointDepth = height * 0.13 + rz * 0.9915;
      const scale = 1230 / (10.2 - pointDepth);
      const col = Math.trunc((CENTER + rx * scale) / CELL_W);
      const row = Math.trunc((346 - up * scale * 0.95) / CELL_H);
      if (col < 0 || col >= COLS || row < 1 || row >= 76) continue;
      const cell = row * COLS + col;
      const tip = frost[point] === 1 && age < 0.79 ? needleFlash(age) * 0.31 : 0;
      const priority = pointDepth - (1 - ease(age / 0.28)) * 0.19 + tip;
      if (priority >= depth[cell]) {
        depth[cell] = priority;
        nearest[cell] = point;
        nearestZ[cell] = pointDepth;
      }
    }

    const phase = mod(elapsed - LIGHT_START, BEAT);
    const beatGlow = 0.12 * Math.exp(-(((phase - 0.12) / 0.085) ** 2));
    for (let cell = 0; cell < CELLS; cell++) {
      const point = nearest[cell];
      if (point < 0) continue;
      const age = elapsed - times[point];
      const material = materials[point];
      const shade = clamp(0.85 + nearestZ[cell] * 0.16, 0.48, 1.19);
      const offset = point * 3;
      let red = source[offset] * shade;
      let green = source[offset + 1] * shade;
      let blue = source[offset + 2] * shade;
      let fade = ease(age / FADE_TIMES[material]);
      if (material === NEEDLES && age < 0.79) {
        const silver = needleFlash(age) * frost[point];
        red += (232 - red) * silver;
        green += (255 - green) * silver;
        blue += (242 - blue) * silver;
      } else if (material === GARLAND) {
        fade *= 0.93 + 0.14 * Math.exp(-(((age - 0.48) / 0.30) ** 2));
      } else if (material === LIGHT) {
        fade *= 0.85 + beatGlow + 0.15 * Math.sin(elapsed * 3.7 + point * 0.26);
      } else if (material === SEED) {
        fade *= 1 - ease((age - 0.16) / 0.38);
      } else if (material === GIFT) {
        const shine = gifts[giftIds[point]].shine;
        if (shine > 0) {
          const sheen = 0.80 + 0.20 * Math.sin(point * 1.77) ** 2;
          red += (238 * sheen - red) * shine;
          green += (248 * sheen - green) * shine;
          blue += (255 * sheen - blue) * shine;
        }
      }
      setCell(cell, glyphs[point], red * fade, green * fade, blue * fade);
    }
  }

  function setCell(cell, glyph, red, green, blue) {
    grid[cell] = glyph;
    const offset = cell * 3;
    colors[offset] = red;
    colors[offset + 1] = green;
    colors[offset + 2] = blue;
  }

  function drawGiftSparks(sine, cosine) {
    for (let index = 0; index < gifts.length; index++) {
      const gift = gifts[index];
      const { age } = gift;
      if (age <= 0.12 || age >= 0.73) continue;
      const travel = ease((age - 0.12) / 0.61);
      const spread = 0.23 + 0.28 * travel;
      const glow = ease((age - 0.12) / 0.11) * (1 - ease((age - 0.30) / 0.43));
      for (let spark = 0; spark < 11; spark++) {
        const direction = spark * TAU / 11 + index * 0.8;
        const [x, y, z] = project(
          gift.x + Math.sin(direction) * spread,
          gift.y + 0.38 + 0.15 * Math.cos(direction * 2) + 0.22 * travel,
          gift.z + Math.cos(direction) * spread,
          sine, cosine
        );
        const col = Math.trunc(x / CELL_W);
        const row = Math.trunc(y / CELL_H);
        if (col < 0 || col >= COLS || row < 0 || row >= 75) continue;
        if (z <= -0.29 && Math.abs(x - CENTER) <= 162) continue;
        const cell = row * COLS + col;
        if (grid[cell] === arrays.floorGrid[cell]) {
          setCell(cell, glyphId["*"], 174 * glow, 207 * glow, 221 * glow);
        }
      }
    }
  }

  function drawStar(elapsed) {
    const age = elapsed - STAR_START;
    if (age < 0) return;
    const opening = 0.61 + 0.39 * ease(age / 0.49);
    const reveal = ease(age / 0.19);
    const warm = ease((age - 0.35) / 0.63);
    const startRow = Math.floor((scene.starY - 34) / CELL_H);
    const endRow = Math.ceil((scene.starY + 34) / CELL_H);
    const startCol = Math.floor((CENTER - 34) / CELL_W);
    const endCol = Math.ceil((CENTER + 34) / CELL_W);
    for (let row = startRow; row <= endRow; row++) {
      const y = (row + 0.44) * CELL_H - scene.starY;
      for (let col = startCol; col <= endCol; col++) {
        const x = (col + 0.42) * CELL_W - CENTER;
        let inside = false;
        for (let i = 0, previous = 9; i < 10; previous = i++) {
          const [x1, y1] = starVertices[i];
          const [x2, y2] = starVertices[previous];
          if ((y1 * opening > y) === (y2 * opening > y)) continue;
          const boundary = x1 * opening + (y - y1 * opening) * (x2 - x1) / (y2 - y1);
          if (x < boundary) inside = !inside;
        }
        if (!inside) continue;
        const glow = (0.96 - 0.10 * warm + 0.065 * Math.sin(elapsed * 3.8 + x * 0.1)) * reveal;
        const glyph = starGlyphs[(col + row * 3) % starGlyphs.length];
        setCell(row * COLS + col, glyph, (241 + 14 * warm) * glow,
          (251 - 33 * warm) * glow, (255 - 151 * warm) * glow);
      }
    }
  }

  function makeFlare() {
    const width = 183;
    const height = 131;
    const core = new Float32Array(width * height);
    const light = new Float32Array(core.length);
    const rays = scene.starRays.map(([degrees, length, strength]) => {
      const angle = degrees * Math.PI / 180;
      const sine = Math.sin(angle);
      const cosine = Math.cos(angle);
      const stripe = degrees === -90 ? 0.192 : 0.60;
      const samples = [];
      for (let y = -86; y < 45; y++) {
        for (let x = -91; x < 92; x++) {
          const along = x * cosine + y * sine;
          if (along <= 0 || along >= 12 + length) continue;
          const across = -x * sine + y * cosine;
          const profile = Math.exp(-Math.abs(across) / 0.82) * ease(along / 8) * strength;
          if (profile >= 1 / 255) {
            samples.push((y + 86) * width + x + 91, along, profile,
              Math.cos(along * 0.26), Math.sin(along * 0.26));
          }
        }
      }
      return { length, stripe, samples: Float32Array.from(samples) };
    });
    for (let y = 0; y < height; y++) {
      for (let x = 0; x < width; x++) {
        core[y * width + x] = Math.exp(-0.5 * (((x - 91) / 22) ** 2 + ((y - 86) / 18) ** 2)) * 0.18;
      }
    }
    return { width, height, core, light, rays };
  }

  function drawStarFlare(elapsed) {
    const age = elapsed - STAR_START;
    if (age <= 0 || age >= 1.16) return;
    const burst = ease(age / 0.14) * (1 - ease((age - 0.26) / 0.90));
    const rise = ease(age / 0.42);
    const phaseCos = Math.cos(age * 12);
    const phaseSin = Math.sin(age * 12);
    const { width, height, core, light, rays } = flare;
    light.set(core);
    for (const { length, stripe, samples } of rays) {
      const tip = 12 + length * rise;
      for (let i = 0; i < samples.length; i += 5) {
        const pixel = samples[i];
        const tail = 1 - ease((samples[i + 1] - tip + 24) / 24);
        const wave = (samples[i + 3] * phaseCos + samples[i + 4] * phaseSin) ** 2;
        const intensity = samples[i + 2] * tail * (1 - stripe + stripe * wave ** 3);
        if (intensity > light[pixel]) light[pixel] = intensity;
      }
    }
    const x0 = CENTER - 91;
    const y0 = Math.round(scene.starY) - 86;
    for (let y = 0; y < height; y++) {
      for (let x = 0; x < width; x++) {
        const glow = light[y * width + x] * burst;
        maxPixel((y + y0) * WIDTH + x + x0, 222 * glow, 233 * glow, 240 * glow);
      }
    }
  }

  function drawMessage(elapsed) {
    const age = elapsed - MESSAGE_START;
    if (age < 0) return;
    const row = 76 * COLS;
    const start = Math.floor((COLS - 2 * MESSAGE.length) / 2);
    const dim = 1 - 0.93 * ease(age / 0.42);
    for (let col = start - 2; col < start + 2 * MESSAGE.length + 2; col++) {
      const offset = (row + col) * 3;
      colors[offset] *= dim;
      colors[offset + 1] *= dim;
      colors[offset + 2] *= dim;
    }
    const count = Math.min(MESSAGE.length, Math.trunc(age * 13) + 1);
    for (let index = 0; index < count; index++) {
      const [red, green, blue] = MESSAGE_PALETTE[Math.floor(index / 2) % 3];
      const brightness = ease((age - index / 13) / 0.36);
      setCell(row + start + index * 2, glyphId[MESSAGE[index]],
        red * brightness, green * brightness, blue * brightness);
    }
  }

  function maxPixel(pixel, red, green, blue) {
    const offset = pixel * 4;
    if (red > pixels[offset]) pixels[offset] = red | 0;
    if (green > pixels[offset + 1]) pixels[offset + 1] = green | 0;
    if (blue > pixels[offset + 2]) pixels[offset + 2] = blue | 0;
  }

  function drawGlyphs() {
    pixels.set(background);
    for (let cell = 0; cell < CELLS; cell++) {
      const glyph = atlas[grid[cell]];
      if (glyph.length === 0) continue;
      const offset = cell * 3;
      const red = Math.min(colors[offset] | 0, 255);
      const green = Math.min(colors[offset + 1] | 0, 255);
      const blue = Math.min(colors[offset + 2] | 0, 255);
      const x = (cell % COLS) * CELL_W;
      const y = Math.floor(cell / COLS) * CELL_H;
      const base = (y * WIDTH + x) * 4;
      for (const pixel of glyph) {
        const target = (base + pixel) / 4;
        maxPixel(target, red, green, blue);
        if (x > 0 || pixel % (WIDTH * 4) > 0) {
          maxPixel(target - 1, red >> 2, green >> 2, blue >> 2);
        }
        maxPixel(target + 1, red >> 2, green >> 2, blue >> 2);
        if (y > 0 || pixel >= WIDTH * 4) {
          maxPixel(target - WIDTH, red >> 2, green >> 2, blue >> 2);
        }
        maxPixel(target + WIDTH, red / 3, green / 3, blue / 3);
      }
    }
  }

  function drawSnow(elapsed) {
    const { snow } = arrays;
    for (let i = 0; i < snow.length; i += 7) {
      const speed = snow[i + 2];
      const phase = snow[i + 3];
      const layer = snow[i + 6];
      const breeze = Math.sin(elapsed * (0.79 + 0.23 * layer) + phase);
      const x = mod(snow[i] + elapsed * (2.8 + speed * 0.16) + breeze * (2.5 + 3.5 * layer), WIDTH);
      const y = mod(snow[i + 1] + elapsed * speed, HEIGHT);
      const px = x | 0;
      const py = y | 0;
      const cell = Math.floor(py / CELL_H) * COLS + Math.floor(px / CELL_W);
      if (snow[i + 5] <= depth[cell]) continue;
      const twinkle = (0.70 + 0.30 * Math.sin(elapsed * 2.35 + phase) ** 2) * snow[i + 4];
      const fx = x - px;
      const fy = y - py;
      paintSnow(px, py, Math.sqrt((1 - fx) * (1 - fy)) * twinkle);
      paintSnow(px + 1, py, Math.sqrt(fx * (1 - fy)) * twinkle);
      paintSnow(px, py + 1, Math.sqrt((1 - fx) * fy) * twinkle);
      paintSnow(px + 1, py + 1, Math.sqrt(fx * fy) * twinkle);
      if (layer < 1 || twinkle <= 0.54) continue;
      const cx = Math.round(x);
      const cy = Math.round(y);
      paintSnow(cx - 1, cy, 0.68 * twinkle);
      paintSnow(cx + 1, cy, 0.68 * twinkle);
      paintSnow(cx, cy - 1, 0.68 * twinkle);
      paintSnow(cx, cy + 1, 0.68 * twinkle);
      if (layer === 2) {
        paintSnow(cx - 2, cy, 0.34 * twinkle);
        paintSnow(cx + 2, cy, 0.34 * twinkle);
        paintSnow(cx, cy - 2, 0.35 * twinkle);
        paintSnow(cx, cy + 2, 0.35 * twinkle);
      }
    }
  }

  function paintSnow(x, y, glow) {
    if (x >= 0 && x < WIDTH && y >= 0 && y < HEIGHT) {
      maxPixel(y * WIDTH + x, glow * 215, glow * 233, glow * 251);
    }
  }

  function render(elapsed) {
    const angle = elapsed * Math.PI / 10;
    const sine = Math.sin(angle);
    const cosine = Math.cos(angle);
    prepareGifts(elapsed, sine, cosine);
    shadeFloor(elapsed);
    drawPoints(elapsed, sine, cosine);
    drawGiftSparks(sine, cosine);
    drawStar(elapsed);
    drawMessage(elapsed);
    drawGlyphs();
    drawStarFlare(elapsed);
    drawSnow(elapsed);
    context.putImageData(frame, 0, 0);
  }

  const motion = matchMedia("(prefers-reduced-motion: reduce)");
  let paused = motion.matches;
  let elapsed = paused ? MESSAGE_START + 2 : 0;
  let last = null;
  let pendingFrame = 0;

  function animate(now) {
    pendingFrame = 0;
    if (last !== null) elapsed += Math.min((now - last) / 1000, 0.1) * PLAYBACK_RATE;
    last = now;
    render(elapsed);
    schedule();
  }

  function schedule() {
    if (paused || document.hidden) {
      cancelAnimationFrame(pendingFrame);
      pendingFrame = 0;
      last = null;
    } else if (!pendingFrame) {
      pendingFrame = requestAnimationFrame(animate);
    }
  }

  function togglePause() {
    paused = !paused;
    schedule();
  }

  function replay() {
    elapsed = 0;
    last = null;
    paused = false;
    render(elapsed);
    schedule();
  }

  canvas.addEventListener("click", togglePause);
  canvas.addEventListener("dblclick", replay);
  document.addEventListener("visibilitychange", schedule);
  motion.addEventListener("change", (event) => {
    if (event.matches) {
      paused = true;
      elapsed = MESSAGE_START + 2;
      render(elapsed);
      schedule();
    }
  });
  document.addEventListener("keydown", (event) => {
    if (event.repeat || event.ctrlKey || event.metaKey || event.altKey) return;
    if (event.code === "Space" || (event.key === "Enter" && document.activeElement === canvas)) {
      event.preventDefault();
      togglePause();
    } else if (event.key.toLowerCase() === "r") {
      replay();
    }
  });

  render(elapsed);
  schedule();
})().catch((error) => {
  console.error(error);
  const message = document.createElement("p");
  message.textContent = "动画加载失败，请刷新页面或使用新版浏览器打开。";
  document.querySelector("#winter").replaceWith(message);
});
