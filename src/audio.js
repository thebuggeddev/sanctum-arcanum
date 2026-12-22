/**
 * Procedural Web Audio synthesizer: warm mystic drone, crackling portal fire,
 * crisp eldritch bolt chimes, mandala shield hum, mirror fracture glass shimmer,
 * emerald chrono slow-down drop, rift seal chord, and soft wood footsteps.
 */
export class SanctumAudio {
  constructor() {
    this.ctx = null;
    this.master = null;
    this.muted = false;
    this.started = false;
    this.portalGain = null;
    this.droneFilter = null;
    this.noiseBuf = null;
    this.stepTimer = 0;
  }

  init() {
    if (this.started) {
      if (this.ctx && this.ctx.state === 'suspended') this.ctx.resume().catch(() => {});
      return;
    }
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return;
    try {
      this.ctx = new AC();
      this.master = this.ctx.createGain();
      this.master.gain.value = this.muted ? 0 : 0.42;
      this.master.connect(this.ctx.destination);
      this.started = true;

      // Shared 2-second white/pink-ish noise buffer
      const sr = this.ctx.sampleRate;
      this.noiseBuf = this.ctx.createBuffer(1, sr * 2, sr);
      const data = this.noiseBuf.getChannelData(0);
      let b0 = 0, b1 = 0, b2 = 0;
      for (let i = 0; i < data.length; i++) {
        const w = Math.random() * 2 - 1;
        b0 = 0.997 * b0 + w * 0.029;
        b1 = 0.985 * b1 + w * 0.032;
        b2 = 0.950 * b2 + w * 0.048;
        data[i] = (b0 + b1 + b2 + w * 0.18) * 1.4;
      }

      this._startAmbientDrone();
      this._startPortalBed();
      this._startWeatherBed();
    } catch {
      // Ignore blocked autoplay
    }
  }

  _startWeatherBed() {
    const c = this.ctx;
    const src = c.createBufferSource();
    src.buffer = this.noiseBuf;
    src.loop = true;
    const flt = c.createBiquadFilter();
    flt.type = 'bandpass';
    flt.frequency.value = 600;
    flt.Q.value = 0.6;
    const g = c.createGain();
    g.gain.value = 0.0;
    src.connect(flt).connect(g).connect(this.master);
    src.start();
    this.weatherFilter = flt;
    this.weatherGain = g;
    this.droneGainNode = this.droneGainNode || null;
  }

  setRealm(realmId) {
    if (!this.started || !this.ctx || !this.weatherGain) return;
    const t = this.ctx.currentTime;
    if (realmId === 'sanctum') {
      this.weatherGain.gain.setTargetAtTime(0.0, t, 0.4);
    } else if (realmId === 'kyrat') {
      // Howling crisp high-altitude Himalayan wind
      this.weatherFilter.type = 'bandpass';
      this.weatherFilter.frequency.setTargetAtTime(420, t, 0.35);
      this.weatherFilter.Q.setTargetAtTime(2.6, t, 0.35);
      this.weatherGain.gain.setTargetAtTime(0.24, t, 0.45);
    } else if (realmId === 'dockyard') {
      // Steady pouring harbor rainstorm
      this.weatherFilter.type = 'highpass';
      this.weatherFilter.frequency.setTargetAtTime(1150, t, 0.35);
      this.weatherFilter.Q.setTargetAtTime(0.7, t, 0.35);
      this.weatherGain.gain.setTargetAtTime(0.18, t, 0.4);
    } else {
      // Soft hushed nocturnal city skyline breeze
      this.weatherFilter.type = 'lowpass';
      this.weatherFilter.frequency.setTargetAtTime(340, t, 0.4);
      this.weatherGain.gain.setTargetAtTime(0.14, t, 0.45);
    }
  }

  playDimensionWarp() {
    if (!this.started || this.muted) return;
    const c = this.ctx, t = c.currentTime;
    // Deep dimensional bass whoosh + ascending golden mystic chord
    const sub = c.createOscillator();
    const sg = c.createGain();
    sub.type = 'sine';
    sub.frequency.setValueAtTime(180, t);
    sub.frequency.exponentialRampToValueAtTime(38, t + 0.55);
    sg.gain.setValueAtTime(0.36, t);
    sg.gain.exponentialRampToValueAtTime(0.001, t + 0.65);
    sub.connect(sg).connect(this.master);
    sub.start(t);
    sub.stop(t + 0.68);
    this.playPortalOpen();
    [293.66, 440, 659.25, 880].forEach((f, i) => {
      const o = c.createOscillator();
      const g = c.createGain();
      o.type = 'triangle';
      o.frequency.setValueAtTime(f * 0.85, t + i * 0.04);
      o.frequency.exponentialRampToValueAtTime(f, t + 0.45);
      g.gain.setValueAtTime(0.09, t + i * 0.04);
      g.gain.exponentialRampToValueAtTime(0.001, t + 0.85);
      o.connect(g).connect(this.master);
      o.start(t + i * 0.04);
      o.stop(t + 0.9);
    });
  }

  setMuted(m) {
    this.muted = m;
    if (this.master && this.ctx) {
      this.master.gain.setTargetAtTime(m ? 0 : 0.42, this.ctx.currentTime, 0.08);
    }
  }

  _startAmbientDrone() {
    const c = this.ctx;
    const filter = c.createBiquadFilter();
    filter.type = 'lowpass';
    filter.frequency.value = 260;
    filter.Q.value = 1.4;
    const g = c.createGain();
    g.gain.value = 0.16;
    filter.connect(g).connect(this.master);
    this.droneFilter = filter;

    // Warm D-minor/Dorian mystic fifth drone (D2, A2, F3)
    const freqs = [73.42, 110.0, 146.83, 174.61];
    freqs.forEach((f, idx) => {
      const osc = c.createOscillator();
      osc.type = idx < 2 ? 'sawtooth' : 'triangle';
      osc.frequency.value = f;
      osc.detune.value = (idx - 1.5) * 4.5;
      const og = c.createGain();
      og.gain.value = idx === 0 ? 0.34 : idx === 1 ? 0.24 : 0.12;
      osc.connect(og).connect(filter);
      osc.start();
    });

    // Slow breathing LFO on drone cutoff
    const lfo = c.createOscillator();
    lfo.frequency.value = 0.09;
    const lg = c.createGain();
    lg.gain.value = 85;
    lfo.connect(lg).connect(filter.frequency);
    lfo.start();
  }

  _startPortalBed() {
    const c = this.ctx;
    const src = c.createBufferSource();
    src.buffer = this.noiseBuf;
    src.loop = true;

    const bp = c.createBiquadFilter();
    bp.type = 'bandpass';
    bp.frequency.value = 540;
    bp.Q.value = 0.9;

    const g = c.createGain();
    g.gain.value = 0.0;
    src.connect(bp).connect(g).connect(this.master);
    src.start();
    this.portalGain = g;
  }

  updateAmbience(portalProximity, chronoActive, mirrorActive) {
    if (!this.started || !this.ctx) return;
    const t = this.ctx.currentTime;
    if (this.portalGain) {
      const target = Math.max(0, Math.min(0.22, portalProximity * 0.22));
      this.portalGain.gain.setTargetAtTime(target, t, 0.15);
    }
    if (this.droneFilter) {
      const cutoff = chronoActive ? 130 : mirrorActive ? 520 : 260;
      this.droneFilter.frequency.setTargetAtTime(cutoff, t, 0.25);
    }
  }

  playBolt() {
    if (!this.started || this.muted) return;
    const c = this.ctx, t = c.currentTime;
    const osc = c.createOscillator();
    const g = c.createGain();
    osc.type = 'triangle';
    osc.frequency.setValueAtTime(880, t);
    osc.frequency.exponentialRampToValueAtTime(220, t + 0.16);
    g.gain.setValueAtTime(0.22, t);
    g.gain.exponentialRampToValueAtTime(0.001, t + 0.19);
    osc.connect(g).connect(this.master);
    osc.start(t);
    osc.stop(t + 0.2);
    this._sparkBurst(0.11, 2400);
  }

  playShieldDeflect() {
    if (!this.started || this.muted) return;
    const c = this.ctx, t = c.currentTime;
    [523.25, 783.99, 1174.66].forEach((f, i) => {
      const osc = c.createOscillator();
      const g = c.createGain();
      osc.type = 'sine';
      osc.frequency.setValueAtTime(f, t + i * 0.015);
      osc.frequency.exponentialRampToValueAtTime(f * 1.18, t + 0.28);
      g.gain.setValueAtTime(0.14, t + i * 0.015);
      g.gain.exponentialRampToValueAtTime(0.001, t + 0.34);
      osc.connect(g).connect(this.master);
      osc.start(t + i * 0.015);
      osc.stop(t + 0.36);
    });
  }

  playPortalOpen() {
    if (!this.started || this.muted) return;
    const c = this.ctx, t = c.currentTime;
    const src = c.createBufferSource();
    src.buffer = this.noiseBuf;
    const f = c.createBiquadFilter();
    f.type = 'bandpass';
    f.frequency.setValueAtTime(220, t);
    f.frequency.exponentialRampToValueAtTime(1600, t + 0.45);
    f.frequency.exponentialRampToValueAtTime(480, t + 0.9);
    f.Q.value = 1.6;
    const g = c.createGain();
    g.gain.setValueAtTime(0.01, t);
    g.gain.linearRampToValueAtTime(0.32, t + 0.18);
    g.gain.exponentialRampToValueAtTime(0.001, t + 0.95);
    src.connect(f).connect(g).connect(this.master);
    src.start(t);
    src.stop(t + 1.0);
  }

  playMirrorShift() {
    if (!this.started || this.muted) return;
    const c = this.ctx, t = c.currentTime;
    // Crystalline shimmering dissonant cluster resolving into open chord
    [659.25, 932.33, 1318.5, 1864.6, 440].forEach((f, i) => {
      const osc = c.createOscillator();
      const g = c.createGain();
      osc.type = 'sine';
      osc.frequency.setValueAtTime(f * 0.92, t + i * 0.03);
      osc.frequency.exponentialRampToValueAtTime(f * 1.06, t + 0.65);
      g.gain.setValueAtTime(0.001, t + i * 0.03);
      g.gain.linearRampToValueAtTime(0.09, t + i * 0.03 + 0.04);
      g.gain.exponentialRampToValueAtTime(0.001, t + 0.85);
      osc.connect(g).connect(this.master);
      osc.start(t + i * 0.03);
      osc.stop(t + 0.9);
    });
  }

  playChrono(entering) {
    if (!this.started || this.muted) return;
    const c = this.ctx, t = c.currentTime;
    const osc = c.createOscillator();
    const g = c.createGain();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(entering ? 240 : 62, t);
    osc.frequency.exponentialRampToValueAtTime(entering ? 52 : 210, t + 0.6);
    g.gain.setValueAtTime(0.32, t);
    g.gain.exponentialRampToValueAtTime(0.001, t + 0.68);
    osc.connect(g).connect(this.master);
    osc.start(t);
    osc.stop(t + 0.72);
    // Emerald clock chime
    const chime = c.createOscillator();
    const cg = c.createGain();
    chime.type = 'triangle';
    chime.frequency.setValueAtTime(entering ? 1046.5 : 1318.5, t);
    cg.gain.setValueAtTime(0.08, t);
    cg.gain.exponentialRampToValueAtTime(0.001, t + 0.9);
    chime.connect(cg).connect(this.master);
    chime.start(t);
    chime.stop(t + 0.95);
  }

  playRiftSeal() {
    if (!this.started || this.muted) return;
    const c = this.ctx, t = c.currentTime;
    [293.66, 440.0, 587.33, 739.99, 880.0].forEach((f, i) => {
      const osc = c.createOscillator();
      const g = c.createGain();
      osc.type = 'triangle';
      osc.frequency.setValueAtTime(f, t + i * 0.045);
      g.gain.setValueAtTime(0.12, t + i * 0.045);
      g.gain.exponentialRampToValueAtTime(0.001, t + 1.15);
      osc.connect(g).connect(this.master);
      osc.start(t + i * 0.045);
      osc.stop(t + 1.2);
    });
  }

  playHit() {
    if (!this.started || this.muted) return;
    const c = this.ctx, t = c.currentTime;
    const osc = c.createOscillator();
    const g = c.createGain();
    osc.type = 'sawtooth';
    osc.frequency.setValueAtTime(140, t);
    osc.frequency.exponentialRampToValueAtTime(42, t + 0.28);
    g.gain.setValueAtTime(0.26, t);
    g.gain.exponentialRampToValueAtTime(0.001, t + 0.3);
    osc.connect(g).connect(this.master);
    osc.start(t);
    osc.stop(t + 0.32);
  }

  playFootstep(dt, moving, sprinting) {
    if (!moving || !this.started || this.muted) {
      this.stepTimer = 0.2;
      return;
    }
    this.stepTimer -= dt;
    if (this.stepTimer > 0) return;
    this.stepTimer = sprinting ? 0.32 : 0.48;
    const c = this.ctx, t = c.currentTime;
    const osc = c.createOscillator();
    const g = c.createGain();
    osc.type = 'sine';
    const base = 78 + Math.random() * 22;
    osc.frequency.setValueAtTime(base, t);
    osc.frequency.exponentialRampToValueAtTime(34, t + 0.07);
    g.gain.setValueAtTime(0.11, t);
    g.gain.exponentialRampToValueAtTime(0.001, t + 0.085);
    osc.connect(g).connect(this.master);
    osc.start(t);
    osc.stop(t + 0.09);
  }

  _sparkBurst(vol, freq) {
    if (!this.noiseBuf) return;
    const c = this.ctx, t = c.currentTime;
    const src = c.createBufferSource();
    src.buffer = this.noiseBuf;
    const hp = c.createBiquadFilter();
    hp.type = 'highpass';
    hp.frequency.value = freq;
    const g = c.createGain();
    g.gain.setValueAtTime(vol, t);
    g.gain.exponentialRampToValueAtTime(0.001, t + 0.14);
    src.connect(hp).connect(g).connect(this.master);
    src.start(t, Math.random() * 1.2, 0.16);
  }
}
