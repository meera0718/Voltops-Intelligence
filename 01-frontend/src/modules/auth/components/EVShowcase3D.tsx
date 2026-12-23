import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Pause, Play, RotateCcw, Sparkles } from "lucide-react";
import type * as THREE_NS from "three";
import { EVSpecificationPanel } from "./EVSpecificationPanel";
import { VehicleCategorySelector } from "./VehicleCategorySelector";
import {
  EV_SHOWCASE_CONTENT,
  getVehicleProfile,
  SHOWCASE_SESSION_STORAGE_KEY,
  type EvHotspotSpec,
  type VehicleCategoryKey,
} from "./ev-showcase-data";

const FULL_REVOLUTION_SECONDS = 18;
const AUTO_ROTATION_RAD_PER_SEC = (Math.PI * 2) / FULL_REVOLUTION_SECONDS;

function usePrefersReducedMotion(): boolean {
  const [reduced, setReduced] = useState<boolean>(() => {
    if (typeof window === "undefined" || !window.matchMedia) return false;
    return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  });

  useEffect(() => {
    if (typeof window === "undefined" || !window.matchMedia) return;
    const mq = window.matchMedia("(prefers-reduced-motion: reduce)");
    const update = () => setReduced(mq.matches);
    mq.addEventListener?.("change", update);
    return () => mq.removeEventListener?.("change", update);
  }, []);

  return reduced;
}

function readStoredCategory(): VehicleCategoryKey {
  try {
    const raw = window.sessionStorage.getItem(SHOWCASE_SESSION_STORAGE_KEY);
    if (raw === "car" || raw === "scooter" || raw === "bike" || raw === "auto" || raw === "lorry") {
      return raw;
    }
  } catch {
    // ignore storage errors
  }
  return "car";
}

export const EVShowcase3D: React.FC = () => {
  const mountRef = useRef<HTMLDivElement | null>(null);
  const hotspotRefs = useRef<Record<string, HTMLButtonElement | null>>({});

  const prefersReducedMotion = usePrefersReducedMotion();
  const [selectedCategory, setSelectedCategory] = useState<VehicleCategoryKey>(readStoredCategory);
  const [specsOpen, setSpecsOpen] = useState(false);
  const [userPaused, setUserPaused] = useState(false);
  const [activeHotspot, setActiveHotspot] = useState<EvHotspotSpec | null>(null);
  const [fallbackActive, setFallbackActive] = useState(false);
  const [modelLoading, setModelLoading] = useState(true);
  const [rotationDegReadout, setRotationDegReadout] = useState(32);

  const profile = useMemo(() => getVehicleProfile(selectedCategory), [selectedCategory]);
  const profileRef = useRef(profile);
  profileRef.current = profile;

  const rotationYRef = useRef<number>(0.58);
  const transitionScaleRef = useRef<number>(1.0);
  const hoveringRef = useRef(false);
  const draggingRef = useRef(false);
  const lastPointerXRef = useRef(0);
  const pointerTravelRef = useRef(0);
  const specsOpenRef = useRef(specsOpen);
  const userPausedRef = useRef(userPaused);
  const reducedMotionRef = useRef(prefersReducedMotion);

  // Persistent Three.js scene refs across category switches
  const threeCtxRef = useRef<{
    THREE: typeof THREE_NS;
    vehicleGroup: THREE_NS.Group;
    camera: THREE_NS.PerspectiveCamera;
    cache: Map<string, THREE_NS.Group>;
    loadSeq: number;
  } | null>(null);

  specsOpenRef.current = specsOpen;
  userPausedRef.current = userPaused;
  reducedMotionRef.current = prefersReducedMotion;

  const isRotationActive = useMemo(
    () => !prefersReducedMotion && !userPaused && !specsOpen,
    [prefersReducedMotion, userPaused, specsOpen],
  );

  const handleSelectCategory = useCallback((next: VehicleCategoryKey) => {
    setSelectedCategory(next);
    setActiveHotspot(null);
    transitionScaleRef.current = 0.72;
    try {
      window.sessionStorage.setItem(SHOWCASE_SESSION_STORAGE_KEY, next);
    } catch {
      // ignore storage errors
    }
  }, []);

  const nudgeRotation = useCallback((deltaRad: number) => {
    rotationYRef.current += deltaRad;
    const deg = ((Math.round((rotationYRef.current * 180) / Math.PI) % 360) + 360) % 360;
    setRotationDegReadout(deg);
  }, []);

  // Initialize Three.js Studio Scene once cleanly
  useEffect(() => {
    const container = mountRef.current;
    if (!container) return;

    let hasWebGl = false;
    try {
      const probe = document.createElement("canvas");
      hasWebGl = Boolean(probe.getContext("webgl2") || probe.getContext("webgl"));
    } catch {
      hasWebGl = false;
    }
    if (!hasWebGl) {
      setFallbackActive(true);
      setModelLoading(false);
      return;
    }

    let disposed = false;
    let rafId = 0;
    let renderer: THREE_NS.WebGLRenderer | null = null;
    let scene: THREE_NS.Scene | null = null;
    let resizeObserver: ResizeObserver | null = null;

    const initScene = async () => {
      try {
        const THREE = await import("three");
        if (disposed || !mountRef.current) return;

        const width = Math.max(280, container.clientWidth || 560);
        const height = Math.max(240, container.clientHeight || 380);

        scene = new THREE.Scene();
        const camera = new THREE.PerspectiveCamera(34, width / height, 0.1, 100);
        camera.position.set(0.0, profileRef.current.cameraHeight, profileRef.current.cameraDistance);
        camera.lookAt(0, 0.65, 0);

        renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: "high-performance" });
        renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
        renderer.setSize(width, height);
        renderer.toneMapping = THREE.ACESFilmicToneMapping;
        renderer.toneMappingExposure = 1.28;
        renderer.domElement.className = "h-full w-full block outline-none";
        container.appendChild(renderer.domElement);

        scene.add(new THREE.AmbientLight(0xd9f5e6, 0.72));
        const keyLight = new THREE.DirectionalLight(0xf5eedc, 2.35);
        keyLight.position.set(5, 8, 5);
        scene.add(keyLight);

        const neonRim = new THREE.DirectionalLight(0x00e676, 1.9);
        neonRim.position.set(-5, 3.2, -4.5);
        scene.add(neonRim);

        const chartreuseFill = new THREE.PointLight(0xc1ff00, 1.25, 14);
        chartreuseFill.position.set(2.5, 1.6, 4.0);
        scene.add(chartreuseFill);

        const forestGlow = new THREE.PointLight(0x174d36, 2.1, 10);
        forestGlow.position.set(0, 0.35, 0);
        scene.add(forestGlow);

        const platformGroup = new THREE.Group();
        const baseDisc = new THREE.Mesh(
          new THREE.CylinderGeometry(2.75, 2.9, 0.05, 64),
          new THREE.MeshStandardMaterial({ color: 0x070d0a, metalness: 0.72, roughness: 0.32 }),
        );
        baseDisc.position.y = -0.025;
        platformGroup.add(baseDisc);

        const outerRing = new THREE.Mesh(
          new THREE.RingGeometry(2.62, 2.69, 72),
          new THREE.MeshBasicMaterial({ color: 0x00cc44, side: THREE.DoubleSide, transparent: true, opacity: 0.55 }),
        );
        outerRing.rotation.x = -Math.PI / 2;
        outerRing.position.y = 0.005;
        platformGroup.add(outerRing);

        const innerRingMat = new THREE.MeshBasicMaterial({
          color: 0xc1ff00,
          side: THREE.DoubleSide,
          transparent: true,
          opacity: 0.42,
        });
        const innerRing = new THREE.Mesh(new THREE.RingGeometry(2.15, 2.18, 72), innerRingMat);
        innerRing.rotation.x = -Math.PI / 2;
        innerRing.position.y = 0.006;
        platformGroup.add(innerRing);
        scene.add(platformGroup);

        const vehicleGroup = new THREE.Group();
        scene.add(vehicleGroup);

        threeCtxRef.current = {
          THREE,
          vehicleGroup,
          camera,
          cache: new Map(),
          loadSeq: 0,
        };

        const handleResize = () => {
          if (!renderer || !mountRef.current) return;
          const w = Math.max(240, mountRef.current.clientWidth);
          const h = Math.max(220, mountRef.current.clientHeight);
          camera.aspect = w / h;
          camera.updateProjectionMatrix();
          renderer.setSize(w, h);
        };
        resizeObserver = new ResizeObserver(handleResize);
        resizeObserver.observe(container);

        const tmpVec = new THREE.Vector3();
        let prevTime = performance.now();

        const animate = (now: number) => {
          if (disposed || !renderer || !scene) return;
          rafId = requestAnimationFrame(animate);

          const dt = Math.min(0.05, Math.max(0.0, (now - prevTime) / 1000));
          prevTime = now;
          if (document.visibilityState === "hidden") return;

          if (!reducedMotionRef.current && !userPausedRef.current && !specsOpenRef.current && !draggingRef.current) {
            const hoverFactor = hoveringRef.current ? 0.25 : 1.0;
            rotationYRef.current += AUTO_ROTATION_RAD_PER_SEC * hoverFactor * dt;
          }

          // Smooth category transition scale + camera distance lerp
          const targetScale = profileRef.current.modelScale;
          transitionScaleRef.current += (1.0 - transitionScaleRef.current) * Math.min(1.0, dt * 8.0);
          const effectiveScale = targetScale * transitionScaleRef.current;
          vehicleGroup.scale.setScalar(effectiveScale);
          vehicleGroup.rotation.y = rotationYRef.current;

          camera.position.z += (profileRef.current.cameraDistance - camera.position.z) * Math.min(1.0, dt * 5.0);
          camera.position.y += (profileRef.current.cameraHeight - camera.position.y) * Math.min(1.0, dt * 5.0);
          camera.lookAt(0, 0.65, 0);

          platformGroup.rotation.y = rotationYRef.current * 0.25;
          innerRingMat.opacity = specsOpenRef.current ? 0.85 : 0.42;
          neonRim.intensity = specsOpenRef.current ? 2.45 : 1.9;

          for (const hs of profileRef.current.hotspots) {
            const btn = hotspotRefs.current[hs.id];
            if (!btn) continue;
            tmpVec.set(hs.localPosition[0], hs.localPosition[1], hs.localPosition[2]);
            tmpVec.applyMatrix4(vehicleGroup.matrixWorld);
            tmpVec.project(camera);
            const xPct = (tmpVec.x * 0.5 + 0.5) * 100;
            const yPct = (-tmpVec.y * 0.5 + 0.5) * 100;
            const inFront = tmpVec.z < 1.0 && xPct > 5 && xPct < 95 && yPct > 6 && yPct < 94;
            btn.style.left = `${xPct.toFixed(2)}%`;
            btn.style.top = `${yPct.toFixed(2)}%`;
            btn.style.opacity = inFront ? "1" : "0";
            btn.style.pointerEvents = inFront ? "auto" : "none";
          }

          renderer.render(scene, camera);
        };

        rafId = requestAnimationFrame(animate);
      } catch {
        if (!disposed) {
          setFallbackActive(true);
          setModelLoading(false);
        }
      }
    };

    void initScene();

    return () => {
      disposed = true;
      threeCtxRef.current = null;
      if (rafId) cancelAnimationFrame(rafId);
      resizeObserver?.disconnect();
      if (scene) {
        scene.traverse((obj) => {
          const mesh = obj as THREE_NS.Mesh;
          mesh.geometry?.dispose?.();
          if (Array.isArray(mesh.material)) {
            mesh.material.forEach((m) => m.dispose?.());
          } else {
            mesh.material?.dispose?.();
          }
        });
      }
      if (renderer) {
        renderer.dispose();
        renderer.domElement?.parentNode?.removeChild(renderer.domElement);
      }
    };
  }, []);

  // Swap GLB model cleanly whenever selectedCategory changes
  useEffect(() => {
    const ctx = threeCtxRef.current;
    if (!ctx || fallbackActive) return;

    const { vehicleGroup, cache } = ctx;
    const seq = ++ctx.loadSeq;
    let cancelled = false;

    const mountModel = async () => {
      try {
        setModelLoading(true);
        let modelRoot = cache.get(profile.key);
        if (!modelRoot) {
          const { GLTFLoader } = await import("three/examples/jsm/loaders/GLTFLoader.js");
          const loader = new GLTFLoader();
          modelRoot = await new Promise<THREE_NS.Group>((resolve, reject) => {
            loader.load(profile.glbAsset, (gltf) => resolve(gltf.scene), undefined, reject);
          });
          cache.set(profile.key, modelRoot);
        }
        if (cancelled || seq !== ctx.loadSeq) return;
        vehicleGroup.clear();
        vehicleGroup.add(modelRoot);
        transitionScaleRef.current = 0.72;
        setModelLoading(false);
      } catch {
        if (!cancelled) {
          setFallbackActive(true);
          setModelLoading(false);
        }
      }
    };

    void mountModel();
    return () => {
      cancelled = true;
    };
  }, [profile, fallbackActive]);

  const handlePointerDown = (e: React.PointerEvent<HTMLDivElement>) => {
    draggingRef.current = true;
    lastPointerXRef.current = e.clientX;
    pointerTravelRef.current = 0;
    e.currentTarget.setPointerCapture?.(e.pointerId);
  };

  const handlePointerMove = (e: React.PointerEvent<HTMLDivElement>) => {
    if (!draggingRef.current) return;
    const dx = e.clientX - lastPointerXRef.current;
    lastPointerXRef.current = e.clientX;
    pointerTravelRef.current += Math.abs(dx);
    if (dx !== 0) nudgeRotation(dx * 0.0085);
  };

  const handlePointerUp = (e: React.PointerEvent<HTMLDivElement>) => {
    if (!draggingRef.current) return;
    draggingRef.current = false;
    e.currentTarget.releasePointerCapture?.(e.pointerId);
    if (pointerTravelRef.current < 6) {
      setSpecsOpen((prev) => !prev);
    }
  };

  return (
    <div className="relative flex h-full w-full flex-col justify-between gap-3 px-4 py-6 sm:px-6 lg:px-10 lg:py-7">
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0"
        style={{
          background:
            "radial-gradient(ellipse 75% 58% at 52% 48%, rgba(23, 77, 54, 0.34) 0%, rgba(0, 230, 118, 0.08) 46%, rgba(5, 8, 7, 0.96) 80%)",
        }}
      />

      {/* Category Selector & Brand Caption */}
      <div className="relative z-10 flex flex-col items-center gap-3 text-center">
        <VehicleCategorySelector selected={selectedCategory} onSelect={handleSelectCategory} />
        <p className="inline-flex items-center gap-2 text-xs font-semibold tracking-wider text-[#C1FF00] uppercase">
          <Sparkles className="h-3.5 w-3.5 text-[#00E676]" aria-hidden="true" />
          {EV_SHOWCASE_CONTENT.caption}
        </p>
      </div>

      {/* Central 360 Viewport */}
      <div className="relative z-10 flex flex-1 flex-col items-center justify-center">
        <div
          role="region"
          aria-label={`Interactive 360-degree ${profile.categoryName} showcase. Drag to rotate or click to view specifications.`}
          tabIndex={0}
          onKeyDown={(e) => {
            if (e.key === "ArrowLeft") {
              e.preventDefault();
              nudgeRotation(-0.35);
            } else if (e.key === "ArrowRight") {
              e.preventDefault();
              nudgeRotation(0.35);
            } else if (e.key === "Enter" || e.key === " ") {
              e.preventDefault();
              setSpecsOpen((prev) => !prev);
            }
          }}
          onMouseEnter={() => {
            hoveringRef.current = true;
          }}
          onMouseLeave={() => {
            hoveringRef.current = false;
            draggingRef.current = false;
          }}
          onPointerDown={handlePointerDown}
          onPointerMove={handlePointerMove}
          onPointerUp={handlePointerUp}
          style={{ touchAction: "pan-y" }}
          className={`relative h-[250px] w-full max-w-[660px] cursor-grab select-none rounded-2xl border transition-colors active:cursor-grabbing sm:h-[320px] lg:h-[380px] ${
            specsOpen
              ? "border-[#C1FF00]/65 shadow-[0_0_32px_rgba(193,255,0,0.14)]"
              : "border-[#174D36]/55 hover:border-[#00E676]/55"
          }`}
        >
          {!fallbackActive && <div ref={mountRef} className="h-full w-full" />}

          {!fallbackActive && modelLoading && (
            <div className="pointer-events-none absolute inset-0 flex items-center justify-center text-xs font-medium text-[#A7B27B]">
              Loading {profile.categoryName} 3D Model...
            </div>
          )}

          {fallbackActive && (
            <div className="relative flex h-full w-full items-center justify-center overflow-hidden rounded-2xl p-4">
              <img
                src={profile.fallbackSvg}
                alt={`${profile.vehicleName} (${profile.categoryName}) showcase`}
                className="max-h-full w-auto object-contain transition-transform duration-300"
                style={{
                  transform: `perspective(900px) rotateY(${Math.sin((rotationDegReadout * Math.PI) / 180) * 14}deg)`,
                }}
              />
            </div>
          )}

          {/* Hotspots */}
          {profile.hotspots.map((hs, idx) => (
            <button
              key={`${profile.key}-${hs.id}`}
              ref={(el) => {
                hotspotRefs.current[hs.id] = el;
              }}
              type="button"
              onPointerDown={(e) => e.stopPropagation()}
              onClick={(e) => {
                e.stopPropagation();
                setActiveHotspot((prev) => (prev?.id === hs.id ? null : hs));
              }}
              style={
                fallbackActive
                  ? { left: `${22 + idx * 18}%`, top: `${idx % 2 === 0 ? 60 : 34}%` }
                  : undefined
              }
              aria-label={`Inspect ${hs.label} hotspot`}
              className={`absolute -translate-x-1/2 -translate-y-1/2 rounded-full border px-2 py-0.5 text-[10px] font-bold tracking-wide transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#C1FF00] ${
                activeHotspot?.id === hs.id
                  ? "border-[#C1FF00] bg-[#C1FF00] text-[#050807] shadow-[0_0_16px_#C1FF00]"
                  : "border-[#00E676]/70 bg-[#050807]/85 text-[#C1FF00] hover:border-[#C1FF00] hover:bg-[#0D2F20]"
              }`}
            >
              {hs.label}
            </button>
          ))}

          {activeHotspot && (
            <div
              role="status"
              onPointerDown={(e) => e.stopPropagation()}
              className="absolute bottom-3 left-3 right-3 z-20 rounded-xl border border-[#00E676]/55 bg-[#050807]/95 p-3 text-left shadow-xl sm:left-4 sm:right-auto sm:max-w-xs"
            >
              <div className="flex items-center justify-between gap-2">
                <p className="text-xs font-bold text-[#C1FF00]">{activeHotspot.title}</p>
                <button
                  type="button"
                  onClick={() => setActiveHotspot(null)}
                  className="text-[11px] font-semibold text-[#A7B27B] hover:text-[#F5EEDC]"
                >
                  Close
                </button>
              </div>
              <p className="mt-1 text-[11px] leading-relaxed text-[#F5EEDC]/85">
                {activeHotspot.description}
              </p>
            </div>
          )}
        </div>

        {/* Accessible Controls */}
        <div className="mt-3 flex flex-wrap items-center justify-center gap-2 text-[11px] text-[#9BB5A7]">
          <button
            type="button"
            onClick={() => setUserPaused((p) => !p)}
            aria-label={isRotationActive ? "Pause 360 rotation" : "Resume 360 rotation"}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[#174D36] bg-[#080F0C] px-2.5 py-1 font-medium text-[#F5EEDC] transition-colors hover:border-[#00E676]"
          >
            {isRotationActive ? (
              <>
                <Pause className="h-3 w-3 text-[#C1FF00]" /> Pause 360°
              </>
            ) : (
              <>
                <Play className="h-3 w-3 text-[#00E676]" /> Rotate 360°
              </>
            )}
          </button>

          <button
            type="button"
            onClick={() => {
              rotationYRef.current = 0.58;
              setRotationDegReadout(32);
            }}
            aria-label="Reset vehicle angle"
            className="inline-flex items-center gap-1.5 rounded-lg border border-[#174D36] bg-[#080F0C] px-2.5 py-1 font-medium text-[#F5EEDC] transition-colors hover:border-[#00E676]"
          >
            <RotateCcw className="h-3 w-3 text-[#00CC44]" /> Reset View
          </button>

          <button
            type="button"
            onClick={() => setSpecsOpen((o) => !o)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[#C1FF00]/50 bg-[#0D2F20]/70 px-3 py-1 font-semibold text-[#C1FF00] transition-colors hover:bg-[#174D36]"
          >
            {specsOpen ? "Hide EV Specs" : `Inspect ${profile.categoryName}`}
          </button>

          <span className="hidden sm:inline text-[#6B8578]">
            {prefersReducedMotion ? "Reduced motion active · Drag to rotate" : "Drag to rotate · Click vehicle for specs"}
          </span>
        </div>

        {/* Dynamic Specification Panel */}
        <div className="mt-3 w-full max-w-[660px]">
          <EVSpecificationPanel
            profile={profile}
            isOpen={specsOpen}
            onClose={() => {
              setSpecsOpen(false);
              setUserPaused(false);
            }}
          />
        </div>
      </div>

      {/* Bottom Pills & Statement */}
      <div className="relative z-10 flex flex-col items-center gap-2 text-center">
        <div className="flex flex-wrap items-center justify-center gap-2">
          {EV_SHOWCASE_CONTENT.pills.map((pill) => (
            <span
              key={pill}
              className="rounded-full border border-[#174D36] bg-[#080F0C]/90 px-2.5 py-0.5 text-[10px] font-bold tracking-widest text-[#F5EEDC]/80"
            >
              {pill}
            </span>
          ))}
        </div>
        <p className="text-[11px] font-medium tracking-wide text-[#9BB5A7]">
          &ldquo;{EV_SHOWCASE_CONTENT.brandStatement}&rdquo;
        </p>
      </div>
    </div>
  );
};
