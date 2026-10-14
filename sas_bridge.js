// Technische Browserbrücke für die neue Bibliothek „SaS für Python“.
// Das Python-Objektmodell bleibt in sas.py; hier wird nur dargestellt.
(function initSaSBridge(global) {
  "use strict";

  const state = {
    canvas: null,
    context: null,
    frame: null,
    caption: null,
    open: false,
    title: "SaS-Programm",
    listenersInstalled: false,
    resizeObserver: null,
    images: new Map(),
    lastScene: null,
    keysDown: new Set(),
    keyPresses: [],
    charBuffer: [],
    mouse: {
      x: 0, y: 0, down: false, dragged: false,
      pressSerial: 0, releaseSerial: 0, clickSerial: 0, dragSerial: 0,
      pressX: 0, pressY: 0, releaseX: 0, releaseY: 0,
      clickX: 0, clickY: 0, dragX: 0, dragY: 0,
    },
  };

  function normalizeKey(key) {
    const names = {
      ArrowLeft: "Left", ArrowRight: "Right", ArrowUp: "Up", ArrowDown: "Down",
      Enter: "Enter", Backspace: "Backspace", Escape: "Escape", " ": "Space",
    };
    const value = names[key] || String(key);
    return value.length === 1 ? value.toLowerCase() : value;
  }

  function mousePosition(event) {
    const rect = state.canvas.getBoundingClientRect();
    return {
      x: (event.clientX - rect.left) * state.canvas.width / Math.max(1, rect.width),
      y: (event.clientY - rect.top) * state.canvas.height / Math.max(1, rect.height),
    };
  }

  function installInputListeners(canvas) {
    if (state.listenersInstalled) return;
    state.listenersInstalled = true;

    window.addEventListener("keydown", (event) => {
      if (!state.open) return;
      const key = normalizeKey(event.key);
      state.keysDown.add(key);
      if (!event.repeat) {
        state.keyPresses.push(key);
        if (event.key.length === 1) state.charBuffer.push(event.key);
        else if (event.key === "Enter") state.charBuffer.push("\n");
      }
      if (!event.metaKey && !event.ctrlKey && !event.altKey) {
        event.preventDefault();
      }
    }, true);

    window.addEventListener("keyup", (event) => {
      if (!state.open) return;
      state.keysDown.delete(normalizeKey(event.key));
    }, true);

    canvas.addEventListener("pointerdown", (event) => {
      if (!state.open || event.button !== 0) return;
      canvas.focus({ preventScroll: true });
      const point = mousePosition(event);
      Object.assign(state.mouse, {
        x: point.x, y: point.y, down: true, dragged: false,
        pressX: point.x, pressY: point.y,
        pressSerial: state.mouse.pressSerial + 1,
      });
      try { canvas.setPointerCapture(event.pointerId); } catch { }
    });

    canvas.addEventListener("pointermove", (event) => {
      if (!state.open) return;
      const point = mousePosition(event);
      state.mouse.x = point.x;
      state.mouse.y = point.y;
      if (state.mouse.down) {
        const distance = Math.hypot(
          point.x - state.mouse.pressX,
          point.y - state.mouse.pressY,
        );
        if (distance >= 3) state.mouse.dragged = true;
        state.mouse.dragX = point.x;
        state.mouse.dragY = point.y;
        state.mouse.dragSerial += 1;
      }
    });

    canvas.addEventListener("pointerup", (event) => {
      if (!state.open || event.button !== 0) return;
      const point = mousePosition(event);
      const wasDragged = state.mouse.dragged;
      Object.assign(state.mouse, {
        x: point.x, y: point.y, down: false,
        releaseX: point.x, releaseY: point.y,
        releaseSerial: state.mouse.releaseSerial + 1,
      });
      if (!wasDragged) {
        state.mouse.clickX = point.x;
        state.mouse.clickY = point.y;
        state.mouse.clickSerial += 1;
      }
      try { canvas.releasePointerCapture(event.pointerId); } catch { }
    });
  }

  function ensureCanvas() {
    const wrap = document.getElementById("canvas-wrap");
    if (!wrap) throw new Error("SaS: #canvas-wrap wurde nicht gefunden");

    let frame = document.getElementById("sas-frame");
    if (!frame) {
      frame = document.createElement("div");
      frame.id = "sas-frame";
      frame.className = "gfx-layer";

      const titlebar = document.createElement("div");
      titlebar.id = "sas-titlebar";

      const caption = document.createElement("span");
      caption.id = "sas-caption";
      caption.textContent = state.title;

      const closeButton = document.createElement("button");
      closeButton.id = "sas-close";
      closeButton.type = "button";
      closeButton.setAttribute("aria-label", "SaS-Fenster schließen");
      closeButton.textContent = "×";
      closeButton.addEventListener("click", () => {
        state.open = false;
        frame.style.display = "none";
        frame.classList.remove("show");
        state.canvas?.classList.remove("show");
      });

      titlebar.append(caption, closeButton);
      frame.appendChild(titlebar);
      wrap.appendChild(frame);
      state.caption = caption;
    }

    let canvas = document.getElementById("sasCanvas");
    if (!canvas) {
      canvas = document.createElement("canvas");
      canvas.id = "sasCanvas";
      canvas.className = "gfx-layer";
      canvas.tabIndex = 0;
    }
    if (canvas.parentNode !== frame) frame.appendChild(canvas);

    state.frame = frame;
    state.caption = document.getElementById("sas-caption");
    state.canvas = canvas;
    state.context = canvas.getContext("2d");
    installInputListeners(canvas);
    if (!state.resizeObserver && typeof ResizeObserver !== "undefined") {
      state.resizeObserver = new ResizeObserver(() => fitCanvasToWrap());
      state.resizeObserver.observe(wrap);
    }
    return canvas;
  }

  function fitCanvasToWrap() {
    if (!state.canvas || !state.frame || !state.open) return;
    const wrap = document.getElementById("canvas-wrap");
    if (!wrap) return;

    const naturalWidth = state.canvas.width;
    const naturalHeight = state.canvas.height;
    const titlebarHeight = state.caption?.parentElement?.offsetHeight || 44;
    const availableWidth = Math.max(1, wrap.clientWidth - 4);
    const availableHeight = Math.max(1, wrap.clientHeight - titlebarHeight - 4);
    const scale = Math.min(
      1,
      availableWidth / naturalWidth,
      availableHeight / naturalHeight,
    );

    state.canvas.style.width = `${naturalWidth * scale}px`;
    state.canvas.style.height = `${naturalHeight * scale}px`;
  }

  function openView(width, height, name) {
    const canvas = ensureCanvas();
    canvas.width = Math.max(1, Number(width) || 600);
    canvas.height = Math.max(1, Number(height) || 400);
    canvas.style.position = "static";
    canvas.style.inset = "auto";
    canvas.style.display = "block";
    canvas.style.pointerEvents = "auto";
    state.title = String(name || "SaS-Programm");
    if (state.caption) state.caption.textContent = state.title;
    if (state.frame) {
      state.frame.style.display = "flex";
      state.frame.classList.add("show");
    }
    canvas.classList.add("show");
    try { canvas.focus({ preventScroll: true }); } catch { canvas.focus(); }
    state.keysDown.clear();
    state.keyPresses.length = 0;
    state.charBuffer.length = 0;
    state.mouse.down = false;
    state.open = true;
    fitCanvasToWrap();
    requestAnimationFrame(fitCanvasToWrap);
  }

  function closeView() {
    if (!state.canvas) return;
    state.context?.clearRect(0, 0, state.canvas.width, state.canvas.height);
    state.open = false;
    state.canvas.style.display = "none";
    state.frame && (state.frame.style.display = "none");
  }

  function isOpen() {
    return state.open;
  }

  function isKeyDown(key) {
    return state.keysDown.has(normalizeKey(String(key)));
  }

  function consumeKey(key) {
    const wanted = normalizeKey(String(key));
    const index = state.keyPresses.indexOf(wanted);
    if (index < 0) return false;
    state.keyPresses.splice(index, 1);
    return true;
  }

  function consumeAnyKey() {
    if (!state.keyPresses.length) return false;
    state.keyPresses.shift();
    return true;
  }

  function getChar() {
    return state.charBuffer.length ? state.charBuffer.shift() : "";
  }

  function clearKeyBuffer() {
    state.keyPresses.length = 0;
    state.charBuffer.length = 0;
  }

  function getInputStateJson() {
    return JSON.stringify({ mouse: state.mouse });
  }

  function fontString(family, size, bold) {
    const safeFamily = String(family || "sans-serif");
    const safeSize = Math.max(1, Number(size) || 20);
    return `${bold ? "bold " : ""}${safeSize}px ${safeFamily}`;
  }

  function measureTextJson(text, family, size, bold) {
    ensureCanvas();
    const context = state.context;
    context.save();
    context.font = fontString(family, size, Boolean(bold));
    const metrics = context.measureText(String(text ?? ""));
    const height = (metrics.actualBoundingBoxAscent || Number(size) || 20)
      + (metrics.actualBoundingBoxDescent || (Number(size) || 20) * 0.2);
    context.restore();
    return JSON.stringify({ width: Math.max(1, metrics.width), height: Math.max(1, height) });
  }

  function message(text, title) {
    const heading = String(title || "Meldung");
    window.alert(`${heading}\n\n${String(text ?? "")}`);
  }

  function confirmDialog(text, title) {
    const heading = String(title || "Bestätigung");
    return window.confirm(`${heading}\n\n${String(text ?? "")}`);
  }

  function inputDialog(text, initialValue, title) {
    const heading = String(title || "Eingabe");
    const result = window.prompt(
      `${heading}\n\n${String(text ?? "")}`,
      String(initialValue ?? ""),
    );
    return result === null ? "" : String(result);
  }

  function cssColor(value, fallback = "black") {
    // Python-Tupel werden beim JSON-Transport zu JavaScript-Arrays.
    // Canvas erwartet dafuer rgb(...) bzw. rgba(...), nicht "255,0,0".
    if (Array.isArray(value) && value.length >= 3) {
      const channel = (entry) => Math.max(0, Math.min(255, Math.round(Number(entry) || 0)));
      const red = channel(value[0]);
      const green = channel(value[1]);
      const blue = channel(value[2]);
      if (value.length >= 4) {
        const rawAlpha = Number(value[3]);
        const alpha = Math.max(0, Math.min(1, rawAlpha > 1 ? rawAlpha / 255 : rawAlpha));
        return `rgba(${red}, ${green}, ${blue}, ${alpha})`;
      }
      return `rgb(${red}, ${green}, ${blue})`;
    }
    return String(value ?? fallback);
  }

  function applyPaint(context, shape) {
    const transparency = Math.max(0, Math.min(100, Number(shape.transparency) || 0));
    context.globalAlpha = 1 - transparency / 100;
    context.fillStyle = cssColor(shape.color, "black");
    if (shape.texture) {
      const image = getImage(shape.texture);
      if (image?.complete && image.naturalWidth) {
        context.fillStyle = context.createPattern(image, "repeat") || context.fillStyle;
      }
    }
  }

  function getImage(filename) {
    const source = String(filename || "");
    if (!source) return null;
    if (state.images.has(source)) return state.images.get(source);
    const image = new Image();
    image.onload = () => {
      if (state.lastScene && state.open) render(state.lastScene);
    };
    image.src = source;
    state.images.set(source, image);
    return image;
  }

  function registerImageData(key, dataUrl) {
    const source = String(key || "");
    if (!source) return;
    const image = new Image();
    image.onload = () => {
      if (state.lastScene && state.open) render(state.lastScene);
    };
    image.src = String(dataUrl || "");
    state.images.set(source, image);
  }

  function drawPicture(context, shape) {
    const image = getImage(shape.filename);
    if (!image?.complete || !image.naturalWidth) return;
    const matrix = shape.matrix;
    context.transform(
      Number(matrix[0][0]), Number(matrix[1][0]),
      Number(matrix[0][1]), Number(matrix[1][1]),
      Number(matrix[0][2]), Number(matrix[1][2]),
    );
    context.drawImage(image, 0, 0, Number(shape.width), Number(shape.height));
  }

  function picturesIntersectJson(firstJson, secondJson) {
    const first = JSON.parse(String(firstJson));
    const second = JSON.parse(String(secondJson));
    const firstImage = getImage(first.filename);
    const secondImage = getImage(second.filename);
    if (!firstImage?.complete || !firstImage.naturalWidth
        || !secondImage?.complete || !secondImage.naturalWidth) {
      return JSON.stringify({ ready: false, intersects: false });
    }

    const bounds = (shape) => {
      const xs = shape.points.map(point => Number(point[0]));
      const ys = shape.points.map(point => Number(point[1]));
      return {
        left: Math.min(...xs), top: Math.min(...ys),
        right: Math.max(...xs), bottom: Math.max(...ys),
      };
    };
    const a = bounds(first);
    const b = bounds(second);
    const left = Math.max(a.left, b.left);
    const top = Math.max(a.top, b.top);
    const right = Math.min(a.right, b.right);
    const bottom = Math.min(a.bottom, b.bottom);
    if (right <= left || bottom <= top) {
      return JSON.stringify({ ready: true, intersects: false });
    }

    const width = Math.max(1, Math.ceil(right - left));
    const height = Math.max(1, Math.ceil(bottom - top));
    const paintAlpha = (shape, image) => {
      const surface = document.createElement("canvas");
      surface.width = width;
      surface.height = height;
      const context = surface.getContext("2d", { willReadFrequently: true });
      const matrix = shape.matrix;
      context.translate(-left, -top);
      context.transform(
        Number(matrix[0][0]), Number(matrix[1][0]),
        Number(matrix[0][1]), Number(matrix[1][1]),
        Number(matrix[0][2]), Number(matrix[1][2]),
      );
      context.drawImage(image, 0, 0, Number(shape.width), Number(shape.height));
      return context.getImageData(0, 0, width, height).data;
    };

    const firstPixels = paintAlpha(first, firstImage);
    const secondPixels = paintAlpha(second, secondImage);
    for (let index = 3; index < firstPixels.length; index += 4) {
      if (firstPixels[index] > 10 && secondPixels[index] > 10) {
        return JSON.stringify({ ready: true, intersects: true });
      }
    }
    return JSON.stringify({ ready: true, intersects: false });
  }

  function drawPolygon(context, points) {
    if (!Array.isArray(points) || points.length === 0) return;
    context.beginPath();
    context.moveTo(Number(points[0][0]), Number(points[0][1]));
    for (const point of points.slice(1)) {
      context.lineTo(Number(point[0]), Number(point[1]));
    }
    if (points.length > 2) context.closePath();
    points.length > 2 ? context.fill() : context.stroke();
  }

  function drawEllipse(context, shape) {
    const matrix = shape.matrix;
    if (!Array.isArray(matrix) || matrix.length < 2) return;
    context.save();
    context.transform(
      Number(matrix[0][0]),
      Number(matrix[1][0]),
      Number(matrix[0][1]),
      Number(matrix[1][1]),
      Number(matrix[0][2]),
      Number(matrix[1][2]),
    );
    context.beginPath();
    context.ellipse(
      Number(shape.width) / 2,
      Number(shape.height) / 2,
      Math.abs(Number(shape.width) / 2),
      Math.abs(Number(shape.height) / 2),
      0,
      0,
      Math.PI * 2,
    );
    context.fill();
    context.restore();
  }

  function render(scene) {
    state.lastScene = scene;
    const canvas = ensureCanvas();
    const context = state.context;
    if (!context) return;

    if (canvas.width !== Number(scene.width) || canvas.height !== Number(scene.height)) {
      openView(scene.width, scene.height, scene.name);
    }

    canvas.style.display = "block";
    context.save();
    context.globalAlpha = 1;
    context.fillStyle = cssColor(scene.background, "white");
    context.fillRect(0, 0, canvas.width, canvas.height);

    for (const shape of scene.shapes || []) {
      context.save();
      applyPaint(context, shape);
      if (shape.kind === "picture") {
        drawPicture(context, shape);
      } else if (shape.kind === "circle" || shape.kind === "ellipse") {
        drawEllipse(context, shape);
      } else if (shape.kind === "text") {
        const matrix = shape.matrix;
        context.transform(
          Number(matrix[0][0]), Number(matrix[1][0]),
          Number(matrix[0][1]), Number(matrix[1][1]),
          Number(matrix[0][2]), Number(matrix[1][2]),
        );
        context.font = fontString(shape.fontFamily, shape.fontSize, Boolean(shape.bold));
        context.textBaseline = "top";
        context.fillText(String(shape.text ?? ""), 0, 0);
      } else {
        drawPolygon(context, shape.points);
      }
      context.restore();
    }
    context.restore();
  }

  function renderJson(serializedScene) {
    render(JSON.parse(String(serializedScene)));
  }

  global.SaSBridge = Object.freeze({
    openView, closeView, isOpen, renderJson,
    isKeyDown, consumeKey, consumeAnyKey, getChar, clearKeyBuffer,
    getInputStateJson, measureTextJson, message, confirmDialog, inputDialog,
    registerImageData, picturesIntersectJson,
  });
})(window);
