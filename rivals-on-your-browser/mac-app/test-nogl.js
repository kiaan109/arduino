// Test only: GitHub's Macs have no graphics chip, so this stands in for the drawing. Everything else in the page stays real.
(() => {
  const K = WebGL2RenderingContext.prototype, real = HTMLCanvasElement.prototype.getContext, P = WebGL2RenderingContext;
  const fake = canvas => new Proxy({ canvas }, { get(o, k) {
    if (k in o) return o[k]; if (typeof k === 'string' && /^[A-Z0-9_]+$/.test(k)) return P[k];
    return (...a) => {
      if (/^create/.test(k)) return {}; if (k === 'getExtension') return null; if (k === 'getShaderPrecisionFormat') return { precision: 23, rangeMin: 127, rangeMax: 127 }; if (k === 'getContextAttributes') return { alpha: true };
      if (k === 'getParameter') return a[0] === P.VERSION ? 'WebGL 2.0' : a[0] === P.SHADING_LANGUAGE_VERSION ? 'WebGL GLSL ES 3.00' : a[0] === P.VIEWPORT || a[0] === P.SCISSOR_BOX ? new Int32Array([0, 0, canvas.width, canvas.height]) : 4096;
      if (k === 'getProgramParameter') return a[1] === P.LINK_STATUS ? true : 0; if (k === 'getShaderParameter') return true; if (/InfoLog$/.test(k)) return ''; if (k === 'checkFramebufferStatus') return P.FRAMEBUFFER_COMPLETE; if (k === 'getAttribLocation') return -1; if (k === 'isContextLost') return false; if (k === 'getError') return 0; return null;
    };
  } });
  HTMLCanvasElement.prototype.getContext = function (t, ...a) { return /webgl/.test(t) ? this.fakeGl || (this.fakeGl = fake(this)) : real.call(this, t, ...a); };
})();
