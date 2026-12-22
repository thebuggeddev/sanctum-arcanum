import * as THREE from 'three/webgpu';
import {
  color,
  float,
  length,
  pow,
  clamp,
  texture,
  uniform,
  uv,
} from 'three/tsl';

/**
 * Multiverse Convergence gameplay:
 *  - 8 Astral Rifts distributed across all 4 realms (2 in Sanctum, 2 in Kyrat, 2 in Dockyard, 2 in Rooftop!)
 *  - Sealed state persists as the player steps through Sling-Ring Portals between realms.
 *  - Eldritch Bolts (LMB), Mandala Shield deflection (RMB), Mirror Dimension veiled rifts (M), Chrono Seal slow-mo (T).
 */
export class RiftGameplay {
  constructor(scene, mandalaTex, audio, callbacks) {
    this.scene = scene;
    this.mandalaTex = mandalaTex;
    this.audio = audio;
    this.cb = callbacks; // { onHud, onToast, onEnd, onDeflect, onHit, onSeal, onRealmClear }

    this.mode = 'title'; // 'title' | 'rifts' | 'roam'
    this.active = false;
    this.integrity = 100;
    this.rifts = [];
    this.bolts = [];
    this.enemyOrbs = [];
    this.bursts = [];
    this.boltCooldown = 0;
    this.currentRealmId = 'sanctum';
    this.realmDefs = [];

    this.root = new THREE.Group();
    scene.add(this.root);

    this.boltGeo = new THREE.OctahedronGeometry(0.11, 1);
    this.orbGeo = new THREE.IcosahedronGeometry(0.17, 1);
    this.shardGeo = new THREE.OctahedronGeometry(0.28, 0);
    this.burstGeo = new THREE.OctahedronGeometry(0.06, 0);

    this.boltMat = new THREE.MeshBasicNodeMaterial({
      color: 0xffd275,
      transparent: true,
      blending: THREE.AdditiveBlending,
    });
    this.orbMat = new THREE.MeshBasicNodeMaterial({
      color: 0xff3b2f,
      transparent: true,
      blending: THREE.AdditiveBlending,
    });
    this.deflectedOrbMat = new THREE.MeshBasicNodeMaterial({
      color: 0xffdf7a,
      transparent: true,
      blending: THREE.AdditiveBlending,
    });
  }

  registerRealms(realms) {
    this.realmDefs = realms;
  }

  startMode(mode, realmId = 'sanctum') {
    this.clearEntities();
    this.mode = mode;
    this.active = mode === 'rifts';
    this.integrity = 100;
    this.currentRealmId = realmId;
    if (mode === 'rifts') {
      this._spawnAllRealmRifts();
      this.setCurrentRealm(realmId);
      this.cb.onToast('8 rifts span 4 realms — press M for Mirror, R/E to open a portal');
    }
    this._emitHud();
  }

  setCurrentRealm(realmId) {
    this.currentRealmId = realmId;
    // Clear in-flight projectiles when crossing dimensions
    for (const b of this.bolts) this.root.remove(b.mesh);
    for (const o of this.enemyOrbs) this.root.remove(o.mesh);
    this.bolts = [];
    this.enemyOrbs = [];
    for (const r of this.rifts) {
      r.group.visible = !r.sealed && r.realmId === realmId;
    }
    this._emitHud();
  }

  clearEntities() {
    for (const r of this.rifts) this.root.remove(r.group);
    for (const b of this.bolts) this.root.remove(b.mesh);
    for (const o of this.enemyOrbs) this.root.remove(o.mesh);
    for (const p of this.bursts) this.root.remove(p.mesh);
    this.rifts = [];
    this.bolts = [];
    this.enemyOrbs = [];
    this.bursts = [];
  }

  _spawnAllRealmRifts() {
    let idx = 0;
    for (const realm of this.realmDefs) {
      for (const sp of realm.riftSpots || []) {
        const g = new THREE.Group();
        g.position.copy(sp.pos);
        g.visible = realm.id === this.currentRealmId;

        const uVis = uniform(sp.mirrorOnly ? 0.18 : 1.0);
        const uFlash = uniform(0.0);
        const baseHex = sp.mirrorOnly ? 0x3ec8ff : 0xff4626;

        const coreMat = new THREE.MeshBasicNodeMaterial({
          transparent: true,
          blending: THREE.AdditiveBlending,
        });
        coreMat.colorNode = color(baseHex).mul(float(1.8).add(uFlash.mul(4.0))).mul(uVis);
        const core = new THREE.Mesh(this.shardGeo, coreMat);
        core.scale.set(0.92, 2.0, 0.92);
        g.add(core);

        const haloMat = new THREE.MeshBasicNodeMaterial({
          transparent: true,
          depthWrite: false,
          blending: THREE.AdditiveBlending,
          side: THREE.DoubleSide,
        });
        const mt = this.mandalaTex ? texture(this.mandalaTex, uv()) : color(baseHex);
        haloMat.colorNode = mt.rgb.mul(color(baseHex)).mul(mt.a).mul(float(2.4).add(uFlash.mul(3.5))).mul(uVis);
        const halo = new THREE.Mesh(new THREE.PlaneGeometry(1.75, 1.75), haloMat);
        halo.renderOrder = 6;
        g.add(halo);

        const splinters = [];
        for (let k = 0; k < 4; k++) {
          const sm = new THREE.Mesh(this.shardGeo, coreMat);
          sm.scale.set(0.30, 0.68, 0.30);
          g.add(sm);
          splinters.push({ mesh: sm, ang: (k / 4) * Math.PI * 2 });
        }

        const light = new THREE.PointLight(baseHex, sp.mirrorOnly ? 2 : 12, 9.0, 1.7);
        g.add(light);

        this.root.add(g);
        this.rifts.push({
          id: idx++,
          realmId: realm.id,
          realmName: realm.name,
          group: g,
          core,
          halo,
          splinters,
          light,
          uVis,
          uFlash,
          mirrorOnly: sp.mirrorOnly,
          hp: 3,
          sealed: false,
          baseY: sp.pos.y,
          phase: idx * 1.4,
          fireTimer: 3.6 + (idx % 2) * 2.1,
          flash: 0,
        });
      }
    }
  }

  fireBolt(origin, dir) {
    if (this.boltCooldown > 0 || this.mode === 'title') return false;
    this.boltCooldown = 0.22;
    this.audio.playBolt();

    const g = new THREE.Group();
    g.position.copy(origin).addScaledVector(dir, 0.68);
    const core = new THREE.Mesh(this.boltGeo, this.boltMat);
    const haloMat = new THREE.SpriteNodeMaterial({
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    });
    const d = length(uv().sub(0.5)).mul(2.0);
    haloMat.colorNode = color(0xffaa33).mul(pow(clamp(float(1.0).sub(d), 0.0, 1.0), 2.2)).mul(2.9);
    const halo = new THREE.Sprite(haloMat);
    halo.scale.setScalar(0.62);
    g.add(core, halo);
    this.root.add(g);

    this.bolts.push({
      mesh: g,
      vel: dir.clone().normalize().multiplyScalar(22.0),
      life: 1.8,
    });
    this._spawnBurst(g.position, 0xffc65c, 6, 2.4);
    return true;
  }

  damageRiftsNear(pos, radius, mirrorActive) {
    if (!this.active) return;
    for (const r of this.rifts) {
      if (r.sealed || r.realmId !== this.currentRealmId) continue;
      if (r.mirrorOnly && !mirrorActive) continue;
      if (r.group.position.distanceTo(pos) <= radius) this._hitRift(r, 2);
    }
  }

  _hitRift(r, dmg) {
    r.hp -= dmg;
    r.flash = 1.0;
    this._spawnBurst(r.group.position, r.mirrorOnly ? 0x62d8ff : 0xffb84d, 14, 4.4);
    if (r.hp <= 0) {
      r.sealed = true;
      r.group.visible = false;
      this.audio.playRiftSeal();
      this._spawnBurst(r.group.position, 0xffe08a, 28, 6.2);
      this.cb.onSeal?.();
      const total = this.rifts.length;
      const remAll = this.rifts.filter((x) => !x.sealed);
      const remHere = remAll.filter((x) => x.realmId === this.currentRealmId);
      if (remAll.length === 0) {
        this.active = false;
        this.cb.onEnd?.(true);
      } else if (remHere.length === 0) {
        const nextR = remAll[0];
        this.cb.onRealmClear?.(nextR.realmId, nextR.realmName);
        this.cb.onToast(`${r.realmName} cleared — open a portal to ${nextR.realmName} [F]`);
      } else if (remHere.every((x) => x.mirrorOnly)) {
        this.cb.onToast('Rift sealed — shift into the Mirror Dimension [M] for the veiled rift');
      } else {
        this.cb.onToast(`Rift sealed (${total - remAll.length} / ${total})`);
      }
      this._emitHud();
    }
  }

  _spawnBurst(pos, hex, count, speed) {
    const mat = new THREE.MeshBasicNodeMaterial({
      color: hex,
      transparent: true,
      blending: THREE.AdditiveBlending,
    });
    for (let i = 0; i < count; i++) {
      const m = new THREE.Mesh(this.burstGeo, mat);
      m.position.copy(pos);
      const vel = new THREE.Vector3(Math.random() - 0.5, Math.random() - 0.3, Math.random() - 0.5)
        .normalize()
        .multiplyScalar(speed * (0.45 + Math.random() * 0.85));
      this.root.add(m);
      this.bursts.push({ mesh: m, vel, life: 0.45 + Math.random() * 0.35, maxLife: 0.75 });
    }
  }

  getRealmCounts() {
    const out = {};
    for (const rd of this.realmDefs) {
      const list = this.rifts.filter((r) => r.realmId === rd.id);
      out[rd.id] = { remaining: list.filter((r) => !r.sealed).length, total: list.length };
    }
    return out;
  }

  _emitHud() {
    const sealed = this.rifts.filter((r) => r.sealed).length;
    this.cb.onHud?.({
      mode: this.mode,
      sealed,
      total: this.rifts.length || 8,
      integrity: this.integrity,
      realmCounts: this.getRealmCounts(),
    });
  }

  update(dt, simDt, simTime, camera, playerPos, { shieldActive, mirrorMix }) {
    this.boltCooldown = Math.max(0, this.boltCooldown - dt);
    const mirrorActive = mirrorMix > 0.45;
    let aimedAtRift = false;
    const camDir = new THREE.Vector3();
    camera.getWorldDirection(camDir);

    for (const r of this.rifts) {
      if (r.sealed || r.realmId !== this.currentRealmId) continue;
      r.group.position.y = r.baseY + Math.sin(simTime * 1.9 + r.phase) * 0.24;
      r.core.rotation.y = simTime * 2.2 + r.phase;
      r.core.rotation.x = Math.sin(simTime * 1.3 + r.phase) * 0.4;
      r.halo.lookAt(camera.position);
      r.halo.rotation.z = -simTime * 1.6 + r.phase;
      for (const s of r.splinters) {
        const a = s.ang + simTime * 2.6;
        s.mesh.position.set(Math.cos(a) * 0.65, Math.sin(a * 1.4) * 0.30, Math.sin(a) * 0.65);
        s.mesh.rotation.y = a * 2;
      }
      r.uVis.value = r.mirrorOnly ? (0.16 + mirrorMix * 0.90) : 1.0;
      r.light.intensity = (r.mirrorOnly ? (1.2 + mirrorMix * 12.0) : 12.0) + r.flash * 14.0;
      r.flash = Math.max(0, r.flash - dt * 3.5);
      r.uFlash.value = r.flash;

      const toR = r.group.position.clone().sub(camera.position);
      const dist = toR.length();
      if (dist < 22 && toR.normalize().dot(camDir) > 0.975 && (!r.mirrorOnly || mirrorActive)) {
        aimedAtRift = true;
      }

      if (this.active && (!r.mirrorOnly || mirrorActive) && this.enemyOrbs.length < 3) {
        r.fireTimer -= simDt;
        if (r.fireTimer <= 0) {
          r.fireTimer = 4.5 + Math.random() * 2.8;
          const orb = new THREE.Mesh(this.orbGeo, this.orbMat);
          orb.position.copy(r.group.position);
          this.root.add(orb);
          const vel = playerPos.clone().sub(r.group.position).normalize().multiplyScalar(4.4);
          this.enemyOrbs.push({ mesh: orb, vel, life: 7.0, deflected: false });
        }
      }
    }

    for (let i = this.bolts.length - 1; i >= 0; i--) {
      const b = this.bolts[i];
      b.life -= dt;
      b.mesh.position.addScaledVector(b.vel, dt);
      b.mesh.rotation.x += dt * 14;
      b.mesh.rotation.y += dt * 10;
      let remove = b.life <= 0 || b.mesh.position.length() > 36 || b.mesh.position.y < -1;
      if (!remove) {
        for (let j = this.enemyOrbs.length - 1; j >= 0; j--) {
          const o = this.enemyOrbs[j];
          if (!o.deflected && o.mesh.position.distanceTo(b.mesh.position) < 0.48) {
            this._spawnBurst(o.mesh.position, 0xffb347, 10, 3.2);
            this.root.remove(o.mesh);
            this.enemyOrbs.splice(j, 1);
            remove = true;
            break;
          }
        }
      }
      if (!remove) {
        for (const r of this.rifts) {
          if (r.sealed || r.realmId !== this.currentRealmId) continue;
          if (r.group.position.distanceTo(b.mesh.position) < 0.95) {
            if (r.mirrorOnly && !mirrorActive) {
              this.cb.onToast('Veiled rift — enter Mirror Dimension [M] to strike it');
              this._spawnBurst(b.mesh.position, 0x5ccfff, 8, 2.5);
            } else {
              this._hitRift(r, 1);
            }
            remove = true;
            break;
          }
        }
      }
      if (remove) {
        this.root.remove(b.mesh);
        this.bolts.splice(i, 1);
      }
    }

    for (let i = this.enemyOrbs.length - 1; i >= 0; i--) {
      const o = this.enemyOrbs[i];
      const stepDt = o.deflected ? dt : simDt;
      o.life -= stepDt;
      o.mesh.position.addScaledVector(o.vel, stepDt);
      let remove = o.life <= 0 || o.mesh.position.length() > 36;
      if (!remove && !o.deflected) {
        if (o.mesh.position.distanceTo(playerPos) < (shieldActive ? 1.65 : 0.78)) {
          if (shieldActive) {
            o.deflected = true;
            o.mesh.material = this.deflectedOrbMat;
            o.vel = camDir.clone().multiplyScalar(18.0);
            o.life = 2.2;
            this.audio.playShieldDeflect();
            this._spawnBurst(o.mesh.position, 0xffd270, 14, 4.0);
            this.cb.onDeflect?.();
          } else {
            this.integrity = Math.max(0, this.integrity - 16);
            this.audio.playHit();
            this.cb.onHit?.();
            this._emitHud();
            remove = true;
            if (this.integrity <= 0 && this.active) {
              this.active = false;
              this.cb.onEnd?.(false);
            }
          }
        }
      } else if (!remove && o.deflected) {
        for (const r of this.rifts) {
          if (r.sealed || r.realmId !== this.currentRealmId) continue;
          if (r.group.position.distanceTo(o.mesh.position) < 1.05) {
            this._hitRift(r, 3);
            remove = true;
            break;
          }
        }
      }
      if (remove) {
        this.root.remove(o.mesh);
        this.enemyOrbs.splice(i, 1);
      }
    }

    for (let i = this.bursts.length - 1; i >= 0; i--) {
      const p = this.bursts[i];
      p.life -= simDt;
      p.mesh.position.addScaledVector(p.vel, simDt);
      p.vel.y -= 5.2 * simDt;
      p.mesh.scale.setScalar(Math.max(0.001, p.life / p.maxLife));
      if (p.life <= 0) {
        this.root.remove(p.mesh);
        this.bursts.splice(i, 1);
      }
    }

    return aimedAtRift;
  }
}
