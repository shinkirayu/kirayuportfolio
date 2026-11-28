// The character that walks around the room (sprites/character.png, made by gen_character.py). Needs out/world.js (written by render.py) for the furniture.
// All positions are the page's canvas pixels (836 x 470); (x, y) is the point between the feet.
const Walker = (() => {
  const me = { x: 420, y: 415, facing: "down", step: 0, target: null };
  const held = new Set();
  const KEYS = { ArrowLeft: "left", a: "left", ArrowRight: "right", d: "right",
                 ArrowUp: "up", w: "up", ArrowDown: "down", s: "down" };
  // How big things are at depth y: same camera as the room (1 at the back wall, larger toward the viewer).
  const near = (y) => (2 * y - 410) / 272;
  const HEIGHT = 135;                       // character height in canvas pixels at the back wall (about 1.4 m)

  function inside(px, py, poly) {
    let hit = false;
    for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
      const [xi, yi] = poly[i], [xj, yj] = poly[j];
      if ((yi > py) !== (yj > py) && px < (xj - xi) * (py - yi) / (yj - yi) + xi) hit = !hit;
    }
    return hit;
  }
  function free(x, y) {
    if (y < 344 || y > 464) return false;                                   // back wall, front of the picture
    const half = 10 * near(y);
    const leftWall = y < 401 ? 141 - (y - 341) * 141 / 60 : 0, rightWall = Math.min(836, 772 + (y - 341) * 2);
    if (x - half < leftWall || x + half > rightWall) return false;
    if (x - 22 * near(y) < 0 || x + 22 * near(y) > 836) return false;      // stays fully inside the picture
    return !WORLD.blocks.some((poly) => [x - half, x, x + half].some((px) => inside(px, y, poly)));
  }

  // ---- sprite sheet: 4 rows x 6 frames of 64 x 112; character 100 px tall, feet 4 px above the cell's bottom -------
  const SW = 64, SH = 112, ART = 100, FEET = 108;
  const sheet = new Image(); sheet.src = "sprites/character.png";
  const IDLE = { down: [[0, 0], [0, 1]], right: [[0, 2], [0, 3]], up: [[0, 4], [0, 5]] };          // breathing
  const row = (r, cols) => cols.map((c) => [r, c]);
  const WALK = { right: row(1, [0, 1, 2, 3, 4, 5]),
                 down: [[0, 0], ...row(2, [0, 4, 0]), [0, 0], ...row(2, [2, 1, 2])],
                 up: row(3, [0, 1, 2, 1, 3, 4, 5, 4]) };

  // ---- movement ---------------------------------------------------------------------------------------------------
  let moving = false;
  function update(dt) {
    me.clock = (me.clock || 0) + dt;
    let dx = (held.has("right") ? 1 : 0) - (held.has("left") ? 1 : 0);
    let dy = (held.has("down") ? 1 : 0) - (held.has("up") ? 1 : 0);
    if (dx || dy) me.target = null;
    else if (me.target) {
      const tx = me.target[0] - me.x, ty = me.target[1] - me.y;
      if (Math.abs(tx) < 3 && Math.abs(ty) < 2) me.target = null;
      else { const n = Math.hypot(tx, ty * 2); dx = tx / n; dy = ty * 2 / n; }
    }
    moving = false;
    if (dx || dy) {
      const n = Math.max(1, Math.hypot(dx, dy)), s = near(me.y);
      const nx = me.x + dx / n * 95 * s * dt, ny = me.y + dy / n * 50 * s * dt;
      if (dx && free(nx, me.y)) { me.x = nx; moving = true; }                 // each axis alone, so it slides
      if (dy && free(me.x, ny)) { me.y = ny; moving = true; }                 // along furniture instead of stopping
      me.facing = Math.abs(dx) >= Math.abs(dy) ? (dx < 0 ? "left" : "right") : (dy < 0 ? "up" : "down");
      if (!moving) me.target = null;
    }
    me.step = moving ? me.step + dt * 8 : 0;
    return moving;
  }

  // ---- drawing: shadow, figure, then any furniture standing in front of it is painted back over ---------------------
  const behind = document.createElement("canvas"), cut = document.createElement("canvas");
  behind.width = cut.width = 836; behind.height = cut.height = 470;
  const masks = {};
  for (const o of WORLD.occluders) { masks[o.file] = new Image(); masks[o.file].src = o.file; }

  function draw(g, night) {
    behind.getContext("2d").drawImage(g.canvas, 0, 0);
    const s = near(me.y), h = HEIGHT * s, k = h / ART;
    g.save();
    g.fillStyle = "rgba(15,8,18,0.35)";
    g.beginPath(); g.ellipse(me.x, me.y - 1, h * 0.17, h * 0.035, 0, 0, Math.PI * 2); g.fill();
    g.imageSmoothingEnabled = false;
    const side = me.facing === "left" || me.facing === "right", way = side ? "right" : me.facing;
    const frames = (me.step ? WALK : IDLE)[way];
    const [r, c0] = frames[Math.floor(me.step ? me.step : (me.clock || 0) / 0.8) % frames.length];
    g.translate(Math.round(me.x), Math.round(me.y));
    if (me.facing === "left") g.scale(-1, 1);                                 // walking left is walking right mirrored
    g.filter = `brightness(${0.9 - 0.36 * night}) saturate(${1 - 0.15 * night})`;   // sits in the room's light
    if (sheet.complete) g.drawImage(sheet, c0 * SW, r * SH, SW, SH, -SW / 2 * k, -FEET * k, SW * k, SH * k);
    g.restore();
    const c = cut.getContext("2d");
    for (const o of WORLD.occluders) {
      if (o.base <= me.y || !masks[o.file].complete) continue;
      c.globalCompositeOperation = "source-over"; c.clearRect(0, 0, 836, 470); c.drawImage(masks[o.file], 0, 0);
      c.globalCompositeOperation = "source-in"; c.drawImage(behind, 0, 0);
      g.drawImage(cut, 0, 0);
    }
  }

  // ---- input -------------------------------------------------------------------------------------------------------
  function listen(canvas, wake) {
    const key = (e) => KEYS[e.key] || KEYS[e.key.toLowerCase()];
    addEventListener("keydown", (e) => {
      const k = key(e);
      if (!k || e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey) return;   // the blind chain uses arrows too
      e.preventDefault(); held.add(k); wake();
    });
    addEventListener("keyup", (e) => { const k = key(e); if (k) held.delete(k); });
    addEventListener("blur", () => held.clear());
    canvas.addEventListener("pointerdown", (e) => {
      const r = canvas.getBoundingClientRect();
      const x = (e.clientX - r.left) * 836 / r.width, y = (e.clientY - r.top) * 470 / r.height;
      me.target = [x, Math.min(462, Math.max(345, y))]; wake();
    });
  }

  return { me, update, draw, listen, free };
})();
