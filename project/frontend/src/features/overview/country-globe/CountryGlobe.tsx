"use client";

/**
 * CountryGlobe — satellite Earth with live blinking country markers and
 * flowing orange->violet arcs (dark-blue Earth, city lights, soft white
 * clouds, thin glowing orbits on a radial-gradient stage).
 *
 * Load client-only from the page with `next/dynamic(..., { ssr: false })`.
 * Textures are bundled locally in `/public/globe/` (no CDN at runtime).
 */

import type { GlobeInstance } from "globe.gl";
import { type ReactNode, useEffect, useMemo, useRef, useState } from "react";
import * as THREE from "three";
import { cn } from "@/lib/cn";

export type GlobeCountry = {
  iso3: string;
  name: string;
  lat: number;
  lng: number;
  /** Active-metric value 0–100. null = not scored / not observed. */
  value: number | null;
  /** Optional rich HTML tooltip override. */
  tooltipHtml?: string;
};

export type CountryGlobeProps = {
  countries: GlobeCountry[];
  selectedIso: string | null;
  selectionNonce?: number;
  resetNonce?: number;
  /** Called on dot click. Fetch /api/v1/countries/{iso3} (or open panel) here. */
  onSelect: (iso3: string) => void;
  metricLabel: string;
  autoRotate?: boolean;
  theme?: "light" | "dark";
  fallback?: ReactNode;
  onFailure?: () => void;
  basePath?: string;
  className?: string;
};

type Arc = {
  startLat: number;
  startLng: number;
  endLat: number;
  endLng: number;
  kind: "ambient" | "peer";
  alt: number;
  speed: number;
};

/* ---------- helpers ---------- */

const clamp = (n: number, a = 0, b = 1) => Math.min(b, Math.max(a, n));
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

function hash01(s: string): number {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return (h >>> 0) / 4294967295;
}

const esc = (s: string) =>
  s.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

// violet (low) -> near-white (mid) -> orange (high): matches the reference palette
const LOW: [number, number, number] = [124, 131, 255];
const MID: [number, number, number] = [236, 238, 255];
const HIGH: [number, number, number] = [255, 138, 36];

function rgbFor(v: number | null): [number, number, number] {
  if (v == null) return [150, 160, 182];
  const t = clamp(v / 100);
  const [a, b, u] = t < 0.5 ? [LOW, MID, t * 2] : [MID, HIGH, (t - 0.5) * 2];
  return [lerp(a[0], b[0], u), lerp(a[1], b[1], u), lerp(a[2], b[2], u)].map(
    Math.round,
  ) as [number, number, number];
}

const css = (c: [number, number, number], a = 1) =>
  `rgba(${c[0]},${c[1]},${c[2]},${a})`;

function supportsWebGL(): boolean {
  if (typeof window === "undefined") return false;
  try {
    const canvas = document.createElement("canvas");
    return Boolean(
      window.WebGLRenderingContext &&
        (canvas.getContext("webgl2") || canvas.getContext("webgl")),
    );
  } catch {
    return false;
  }
}

/* ---------- shaders (light is fixed in VIEW space, so the lit side
   always faces the viewer's upper-left, like the reference) ---------- */

const SUN = new THREE.Vector3(-0.55, 0.38, 0.75).normalize();

const VERT = `
varying vec3 vNormal;
varying vec2 vUv;
void main() {
  vNormal = normalize(normalMatrix * normal);
  vUv = uv;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}`;

const EARTH_FRAG = `
uniform sampler2D dayTexture;
uniform sampler2D nightTexture;
uniform vec3 sunDir;
varying vec3 vNormal;
varying vec2 vUv;
void main() {
  vec3 n = normalize(vNormal);
  float d = dot(n, normalize(sunDir));
  float dayMix = smoothstep(-0.12, 0.28, d);
  vec3 day = texture2D(dayTexture, vUv).rgb;
  vec3 night = texture2D(nightTexture, vUv).rgb;
  day *= 0.50 + 0.80 * max(d, 0.0);
  night = night * 1.5 + vec3(0.012, 0.022, 0.06);
  vec3 col = mix(night, day, dayMix);
  float rim = pow(1.0 - clamp(n.z, 0.0, 1.0), 3.0);
  col += vec3(0.22, 0.42, 1.0) * rim * 0.30;
  gl_FragColor = vec4(col, 1.0);
}`;

const CLOUD_FRAG = `
uniform sampler2D cloudTex;
uniform vec3 sunDir;
uniform float useAlpha;
varying vec3 vNormal;
varying vec2 vUv;
void main() {
  vec4 c = texture2D(cloudTex, vUv);
  float cover = mix(c.r, c.a, useAlpha);
  float d = dot(normalize(vNormal), normalize(sunDir));
  float lit = smoothstep(-0.25, 0.30, d);
  gl_FragColor = vec4(vec3(1.0), cover * (0.10 + 0.44 * lit));
}`;

const DEFAULT_POV = { lat: 22, lng: 40, altitude: 2.08 };
const SELECT_ALTITUDE = 2.05;

/* ---------- component ---------- */

export default function CountryGlobe({
  countries,
  selectedIso,
  selectionNonce = 0,
  resetNonce = 0,
  onSelect,
  metricLabel,
  autoRotate = true,
  theme = "light",
  fallback = null,
  onFailure,
  basePath = "/globe",
  className,
}: CountryGlobeProps) {
  const wrapRef = useRef<HTMLDivElement>(null);
  const hostRef = useRef<HTMLDivElement>(null);
  const globeRef = useRef<GlobeInstance | null>(null);
  const resumeTimer = useRef<number | undefined>(undefined);
  const visibleRef = useRef(true);
  const autoRotateRef = useRef(autoRotate);
  autoRotateRef.current = autoRotate;
  const onSelectRef = useRef(onSelect);
  onSelectRef.current = onSelect;
  const onFailureRef = useRef(onFailure);
  onFailureRef.current = onFailure;
  const selectedIsoRef = useRef(selectedIso);
  selectedIsoRef.current = selectedIso;
  const metricLabelRef = useRef(metricLabel);
  metricLabelRef.current = metricLabel;
  const themeRef = useRef(theme);
  themeRef.current = theme;
  const prevSelectionRef = useRef<string | null>(selectedIso);
  const prevNonceRef = useRef(selectionNonce);
  const prevResetRef = useRef(resetNonce);

  const [ready, setReady] = useState(false);
  const [failed, setFailed] = useState(false);

  const reduced = useMemo(
    () =>
      typeof window !== "undefined" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches,
    [],
  );
  const reducedRef = useRef(reduced);
  reducedRef.current = reduced;

  const selected = useMemo(
    () => countries.find((c) => c.iso3 === selectedIso) ?? null,
    [countries, selectedIso],
  );

  const arcs = useMemo<Arc[]>(() => {
    const scored = countries
      .filter((c) => c.value != null)
      .sort((a, b) => (b.value as number) - (a.value as number));
    const top = scored.slice(0, 26);
    const out: Arc[] = [];
    for (const c of top) {
      const o = top[Math.floor(hash01(`${c.iso3}x`) * top.length)];
      if (!o || o.iso3 === c.iso3) continue;
      out.push({
        startLat: c.lat,
        startLng: c.lng,
        endLat: o.lat,
        endLng: o.lng,
        kind: "ambient",
        alt: 0.14 + hash01(`${c.iso3}${o.iso3}`) * 0.24,
        speed: 3200 + hash01(c.iso3) * 3000,
      });
    }
    if (selected) {
      const peers = top.filter((t) => t.iso3 !== selected.iso3);
      const stride = Math.max(1, Math.floor(peers.length / 6));
      for (
        let i = 0;
        i < peers.length && out.filter((a) => a.kind === "peer").length < 6;
        i += stride
      ) {
        const p = peers[i];
        out.push({
          startLat: selected.lat,
          startLng: selected.lng,
          endLat: p.lat,
          endLng: p.lng,
          kind: "peer",
          alt: 0.15 + hash01(p.iso3) * 0.2,
          speed: 2200,
        });
      }
    }
    return out;
  }, [countries, selected]);

  const lowPower = useMemo(
    () => typeof window !== "undefined" && window.innerWidth < 768,
    [],
  );

  const rings = useMemo(() => {
    const scored = countries.filter((c) => c.value != null);
    const pool = lowPower
      ? scored
          .sort((a, b) => (b.value as number) - (a.value as number))
          .slice(0, 40)
      : scored;
    if (selected && !pool.some((c) => c.iso3 === selected.iso3)) {
      return [...pool, selected];
    }
    return pool;
  }, [countries, selected, lowPower]);

  const initialLayerDataRef = useRef({ countries, arcs, rings, selected });
  initialLayerDataRef.current = { countries, arcs, rings, selected };

  // Mount scene once
  useEffect(() => {
    const wrap = wrapRef.current;
    const host = hostRef.current;
    if (!wrap || !host) return;

    if (!supportsWebGL()) {
      setFailed(true);
      onFailureRef.current?.();
      return;
    }

    let cancelled = false;
    const teardowns: (() => void)[] = [];

    const small = window.matchMedia("(max-width: 767px)").matches;
    const isCoarsePointer = window.matchMedia("(pointer: coarse)").matches;
    const sfx = small || isCoarsePointer ? "-2k" : "";

    async function init() {
      try {
        const [{ default: Globe }] = await Promise.all([import("globe.gl")]);
        if (cancelled || !host || !wrap) return;

        const size = Math.max(260, Math.floor(wrap.clientWidth || 520));
        const globe = new Globe(host, {
          rendererConfig: {
            antialias: true,
            alpha: true,
            powerPreference: "high-performance",
          },
        })
          .width(size)
          .height(size)
          .backgroundColor("rgba(0,0,0,0)")
          .showAtmosphere(true)
          .atmosphereColor("#8aa4ff")
          .atmosphereAltitude(0.2)
          .pointsMerge(false)
          .pointLat("lat")
          .pointLng("lng")
          .pointResolution(12)
          .pointAltitude((d: object) =>
            (d as GlobeCountry).iso3 === selectedIsoRef.current ? 0.05 : 0.012,
          )
          .pointRadius((d: object) => {
            const c = d as GlobeCountry;
            if (c.iso3 === selectedIsoRef.current) return 0.95;
            return c.value == null ? 0.34 : 0.42 + (c.value / 100) * 0.44;
          })
          .pointColor((d: object) => {
            const c = d as GlobeCountry;
            return c.iso3 === selectedIsoRef.current
              ? "#ff7a18"
              : css(rgbFor(c.value), c.value == null ? 0.55 : 1);
          })
          .pointLabel((d: object) => {
            const c = d as GlobeCountry;
            if (c.tooltipHtml) return c.tooltipHtml;
            const v = c.value == null ? "Not scored" : c.value.toFixed(1);
            return `<div style="padding:6px 10px;border-radius:8px;background:rgba(15,20,40,.92);color:#fff;font:12px/1.4 system-ui">
              <b>${esc(c.name)}</b><br/>${esc(metricLabelRef.current)}: ${v}</div>`;
          })
          .onPointClick((d: object) => {
            onSelectRef.current((d as GlobeCountry).iso3);
          })
          .onPointHover((d: object | null) => {
            if (wrapRef.current) {
              wrapRef.current.style.cursor = d ? "pointer" : "grab";
            }
          })
          .ringsData([])
          .ringLat("lat")
          .ringLng("lng")
          .ringAltitude(0.006)
          .ringColor((d: object) => {
            const c = d as GlobeCountry;
            const rgb =
              c.iso3 === selectedIsoRef.current
                ? ([255, 122, 24] as const)
                : rgbFor(c.value);
            return (t: number) =>
              `rgba(${rgb[0]},${rgb[1]},${rgb[2]},${(1 - t) * 0.85})`;
          })
          .ringMaxRadius((d: object) => {
            const c = d as GlobeCountry;
            return c.iso3 === selectedIsoRef.current
              ? 5.5
              : 1.6 + ((c.value ?? 0) / 100) * 1.6;
          })
          .ringPropagationSpeed((d: object) =>
            (d as GlobeCountry).iso3 === selectedIsoRef.current ? 3 : 1.1,
          )
          .ringRepeatPeriod((d: object) => {
            const c = d as GlobeCountry;
            return c.iso3 === selectedIsoRef.current
              ? 1400
              : 1800 + hash01(c.iso3) * 2400;
          })
          .arcsData([])
          .arcStartLat("startLat")
          .arcStartLng("startLng")
          .arcEndLat("endLat")
          .arcEndLng("endLng")
          .arcAltitude((d: object) => (d as Arc).alt)
          .arcStroke((d: object) => ((d as Arc).kind === "peer" ? 0.5 : 0.2))
          .arcColor((d: object) =>
            (d as Arc).kind === "peer"
              ? ["rgba(255,140,40,0.95)", "rgba(140,120,255,0.6)"]
              : ["rgba(255,150,60,0.55)", "rgba(130,120,255,0.28)"],
          )
          .arcDashLength(0.5)
          .arcDashGap(0.25)
          .arcDashAnimateTime((d: object) => (d as Arc).speed)
          .labelsData([])
          .labelLat("lat")
          .labelLng("lng")
          .labelText("name")
          .labelSize(1.3)
          .labelDotRadius(0.4)
          .labelAltitude(0.07)
          .labelColor(() => "#ffffff")
          .labelResolution(2);

        globeRef.current = globe;
        (
          wrap as HTMLDivElement & {
            __getScreenCoords?: (
              lat: number,
              lng: number,
            ) => { x: number; y: number };
          }
        ).__getScreenCoords = (lat: number, lng: number) =>
          globe.getScreenCoords(lat, lng, 0.012);

        const renderer = globe.renderer();
        renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));

        const loader = new THREE.TextureLoader();
        const [dayTex, nightTex] = await Promise.all([
          loader.loadAsync(`${basePath}/earth-day${sfx}.jpg`),
          loader.loadAsync(`${basePath}/earth-night${sfx}.jpg`),
        ]);
        if (cancelled) {
          dayTex.dispose();
          nightTex.dispose();
          globe._destructor();
          globeRef.current = null;
          return;
        }

        const maxAniso = renderer.capabilities.getMaxAnisotropy();
        for (const t of [dayTex, nightTex]) {
          t.anisotropy = Math.min(16, maxAniso);
          t.minFilter = THREE.LinearMipmapLinearFilter;
          t.magFilter = THREE.LinearFilter;
          t.generateMipmaps = true;
        }

        const earthMaterial = new THREE.ShaderMaterial({
          uniforms: {
            dayTexture: { value: dayTex },
            nightTexture: { value: nightTex },
            sunDir: { value: SUN.clone() },
          },
          vertexShader: VERT,
          fragmentShader: EARTH_FRAG,
        });
        globe.globeMaterial(earthMaterial);

        const controls = globe.controls();
        controls.enablePan = false;
        controls.enableDamping = true;
        controls.dampingFactor = 0.08;
        controls.minDistance = 160;
        controls.maxDistance = 420;
        controls.autoRotateSpeed = 0.4;
        controls.autoRotate = autoRotateRef.current && !reducedRef.current;

        if (isCoarsePointer) {
          const touches = controls.touches as unknown as {
            ONE: number | null;
            TWO: number;
          };
          touches.ONE = null;
          touches.TWO = THREE.TOUCH.DOLLY_ROTATE;
        }

        const resume = (ms: number) => {
          window.clearTimeout(resumeTimer.current);
          resumeTimer.current = window.setTimeout(() => {
            controls.autoRotate = autoRotateRef.current && !reducedRef.current;
          }, ms);
        };
        const onStart = () => {
          controls.autoRotate = false;
          window.clearTimeout(resumeTimer.current);
        };
        const onEnd = () => resume(3500);
        controls.addEventListener("start", onStart);
        controls.addEventListener("end", onEnd);

        const ro = new ResizeObserver(([entry]) => {
          const next = Math.max(260, Math.floor(entry.contentRect.width));
          globe.width(next).height(next);
          renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
        });
        ro.observe(wrap);

        const io = new IntersectionObserver(([entry]) => {
          visibleRef.current = entry.isIntersecting && !document.hidden;
          if (visibleRef.current) globe.resumeAnimation();
          else globe.pauseAnimation();
        });
        io.observe(wrap);

        const onVisibility = () => {
          visibleRef.current = !document.hidden;
          if (visibleRef.current) globe.resumeAnimation();
          else globe.pauseAnimation();
        };
        document.addEventListener("visibilitychange", onVisibility);

        // Optional clouds layer
        let cloudMesh: THREE.Mesh | null = null;
        let cloudGeo: THREE.SphereGeometry | null = null;
        let cloudMat: THREE.ShaderMaterial | null = null;
        let cloudTex: THREE.Texture | null = null;
        let cloudRaf = 0;

        loader
          .loadAsync(`${basePath}/clouds${sfx}.png`)
          .then((tex) => {
            if (cancelled) {
              tex.dispose();
              return;
            }
            cloudTex = tex;
            cloudGeo = new THREE.SphereGeometry(
              globe.getGlobeRadius() * 1.003,
              96,
              96,
            );
            cloudMat = new THREE.ShaderMaterial({
              uniforms: {
                cloudTex: { value: tex },
                sunDir: { value: SUN.clone() },
                useAlpha: { value: 1 },
              },
              vertexShader: VERT,
              fragmentShader: CLOUD_FRAG,
              transparent: true,
              depthWrite: false,
            });
            cloudMesh = new THREE.Mesh(cloudGeo, cloudMat);
            globe.scene().add(cloudMesh);
            if (!reducedRef.current) {
              const spin = () => {
                if (visibleRef.current && cloudMesh) {
                  cloudMesh.rotation.y += 0.00012;
                }
                cloudRaf = requestAnimationFrame(spin);
              };
              spin();
            }
          })
          .catch(() => undefined);

        // Apply initial layers & POV
        const initial = initialLayerDataRef.current;
        globe.pointsData(initial.countries);
        globe.ringsData(reducedRef.current ? [] : initial.rings);
        globe.arcsData(reducedRef.current ? [] : initial.arcs);
        globe.labelsData(initial.selected ? [initial.selected] : []);
        if (initial.selected) {
          globe.pointOfView(
            {
              lat: initial.selected.lat,
              lng: initial.selected.lng,
              altitude: SELECT_ALTITUDE,
            },
            0,
          );
        } else {
          globe.pointOfView(DEFAULT_POV, 0);
        }

        setReady(true);

        teardowns.push(() => {
          delete (
            wrap as HTMLDivElement & {
              __getScreenCoords?: (
                lat: number,
                lng: number,
              ) => { x: number; y: number };
            }
          ).__getScreenCoords;
          window.clearTimeout(resumeTimer.current);
          controls.removeEventListener("start", onStart);
          controls.removeEventListener("end", onEnd);
          document.removeEventListener("visibilitychange", onVisibility);
          ro.disconnect();
          io.disconnect();
          cancelAnimationFrame(cloudRaf);
          if (cloudMesh) {
            globe.scene().remove(cloudMesh);
          }
          cloudGeo?.dispose();
          cloudMat?.dispose();
          cloudTex?.dispose();
          earthMaterial.dispose();
          dayTex.dispose();
          nightTex.dispose();
          globeRef.current = null;
          globe._destructor();
        });
      } catch (error) {
        if (cancelled) return;
        console.error("[CountryGlobe] failed to initialise", error);
        setFailed(true);
        onFailureRef.current?.();
      }
    }

    void init();

    return () => {
      cancelled = true;
      for (const fn of teardowns) fn();
      teardowns.length = 0;
    };
  }, [basePath]);

  // Sync rotation toggle
  useEffect(() => {
    const c = globeRef.current?.controls();
    if (c) c.autoRotate = autoRotate && !reduced;
  }, [autoRotate, reduced]);

  // Sync theme labels
  useEffect(() => {
    const g = globeRef.current;
    if (!g || !ready) return;
    g.labelColor(() => "#ffffff");
    g.labelsData(selected ? [selected] : []);
  }, [ready, selected]);

  // Sync data layers & fly to selected country
  useEffect(() => {
    const g = globeRef.current;
    if (!g || !ready) return;

    g.pointsData(countries);
    g.ringsData(reduced ? [] : rings);
    g.arcsData(reduced ? [] : arcs);
    g.labelsData(selected ? [selected] : []);

    const selectionChanged =
      prevSelectionRef.current !== selectedIso ||
      prevNonceRef.current !== selectionNonce;
    prevSelectionRef.current = selectedIso;
    prevNonceRef.current = selectionNonce;

    if (selectionChanged && selected) {
      g.controls().autoRotate = false;
      g.pointOfView(
        { lat: selected.lat, lng: selected.lng, altitude: SELECT_ALTITUDE },
        1200,
      );
      window.clearTimeout(resumeTimer.current);
      resumeTimer.current = window.setTimeout(() => {
        g.controls().autoRotate = autoRotateRef.current && !reducedRef.current;
      }, 7000);
    }
  }, [
    countries,
    rings,
    arcs,
    selected,
    selectedIso,
    selectionNonce,
    reduced,
    ready,
  ]);

  // Explicit reset POV
  useEffect(() => {
    const g = globeRef.current;
    if (!g || !ready || prevResetRef.current === resetNonce) return;
    prevResetRef.current = resetNonce;
    g.pointOfView(
      selected
        ? { lat: selected.lat, lng: selected.lng, altitude: 2.15 }
        : DEFAULT_POV,
      900,
    );
  }, [resetNonce, ready, selected]);

  const stage =
    theme === "light"
      ? "radial-gradient(60% 60% at 50% 46%, #ffffff 0%, #eef0fb 58%, #e4e8f7 100%)"
      : "radial-gradient(60% 60% at 50% 46%, #141c38 0%, #0b1022 66%, #070a16 100%)";

  if (failed && fallback) return <>{fallback}</>;

  return (
    <div
      ref={wrapRef}
      className={cn(
        "relative mx-auto aspect-square w-full max-w-[760px] overflow-hidden rounded-2xl border border-line/60",
        className,
      )}
      style={{ background: stage, cursor: "grab" }}
      role="img"
      aria-label={`Interactive globe of countries coloured by ${metricLabel}. Use the country selector for keyboard access.`}
    >
      <div
        ref={hostRef}
        className="absolute inset-0 [&>canvas]:block [&>canvas]:size-full [&>canvas]:outline-none"
      />
      {!ready && (
        <div className="pointer-events-none absolute inset-0 grid place-items-center text-sm opacity-60">
          {failed ? "WebGL unavailable — 2D fallback" : "Loading globe…"}
        </div>
      )}
    </div>
  );
}
