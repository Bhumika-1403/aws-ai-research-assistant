import { useEffect, useMemo, useRef, useState } from "react";
import * as THREE from "three";

const REGION_COORDS = [
  { code: "us-east-1", lat: 39.0, lon: -77.5 },
  { code: "us-east-2", lat: 40.0, lon: -83.0 },
  { code: "us-west-2", lat: 45.5, lon: -122.6 },
  { code: "eu-west-1", lat: 53.3, lon: -6.2 },
  { code: "eu-central-1", lat: 50.1, lon: 8.6 },
  { code: "ap-south-1", lat: 19.0, lon: 72.8 },
  { code: "ap-southeast-1", lat: 1.3, lon: 103.8 },
  { code: "ap-southeast-2", lat: -33.8, lon: 151.2 },
];

const TECH_DOMAINS = [
  {
    id: "aws",
    title: "AWS Cloud & GenAI",
    keywords: ["aws", "bedrock", "lambda", "s3", "iam", "rds", "cloud", "serverless"],
    labels: [
      "Amazon Bedrock",
      "AWS Lambda",
      "IAM Roles",
      "Amazon S3",
      "API Gateway",
      "Amazon RDS",
      "CloudWatch",
      "OpenSearch",
    ],
  },
  {
    id: "ai",
    title: "AI & Academic Research",
    keywords: ["rag", "ai", "llm", "transformer", "paper", "phd", "quantum", "ml", "embedding"],
    labels: [
      "Transformers",
      "RAG Pipeline",
      "Embeddings",
      "OpenAlex",
      "arXiv Papers",
      "Attention",
      "Evaluation",
      "Vector Search",
    ],
  },
  {
    id: "fullstack",
    title: "Full-Stack Engineering",
    keywords: ["react", "fastapi", "vite", "python", "three", "sqlite", "api", "cors"],
    labels: [
      "React 19",
      "FastAPI",
      "Vite Proxy",
      "Three.js",
      "SQLite DB",
      "Pydantic",
      "REST JSON",
      "CORS Policy",
    ],
  },
];

function detectDomainIndex(topic) {
  const lowered = (topic || "").toLowerCase();
  if (!lowered) return null;
  const idx = TECH_DOMAINS.findIndex((domain) =>
    domain.keywords.some((kw) => lowered.includes(kw))
  );
  return idx >= 0 ? idx : 1;
}

function latLonToVector3(lat, lon, radius) {
  const phi = (90 - lat) * (Math.PI / 180);
  const theta = (lon + 180) * (Math.PI / 180);
  return new THREE.Vector3(
    -radius * Math.sin(phi) * Math.cos(theta),
    radius * Math.cos(phi),
    radius * Math.sin(phi) * Math.sin(theta)
  );
}

function isWebGLAvailable() {
  try {
    const canvas = document.createElement("canvas");
    return Boolean(
      window.WebGLRenderingContext &&
        (canvas.getContext("webgl") || canvas.getContext("experimental-webgl"))
    );
  } catch {
    return false;
  }
}

export default function ResearchGlobe3D({
  activeRegion = "us-east-1",
  activeTopic = "",
}) {
  const mountRef = useRef(null);
  const labelRefs = useRef([]);
  const pointerOffsetRef = useRef({ x: 0, y: 0 });
  const activeRegionRef = useRef(activeRegion);
  const [webglSupported, setWebglSupported] = useState(true);
  const [cycleIndex, setCycleIndex] = useState(0);

  const lockedDomainIndex = useMemo(() => detectDomainIndex(activeTopic), [activeTopic]);

  // Cycle smoothly between technology domains when no topic locks it, or let user click to switch
  useEffect(() => {
    if (lockedDomainIndex !== null) {
      setCycleIndex(lockedDomainIndex);
      return;
    }
    const timer = window.setInterval(() => {
      setCycleIndex((prev) => (prev + 1) % TECH_DOMAINS.length);
    }, 4500);
    return () => window.clearInterval(timer);
  }, [lockedDomainIndex]);

  const currentDomain = TECH_DOMAINS[cycleIndex % TECH_DOMAINS.length];

  useEffect(() => {
    activeRegionRef.current = activeRegion;
  }, [activeRegion]);

  useEffect(() => {
    if (!isWebGLAvailable()) {
      setWebglSupported(false);
      return;
    }

    const container = mountRef.current;
    if (!container) return;

    let animationId = 0;
    let renderer;

    try {
      const width = container.clientWidth || 340;
      const height = container.clientHeight || 270;

      const scene = new THREE.Scene();
      const camera = new THREE.PerspectiveCamera(42, width / height, 0.1, 100);
      camera.position.z = 3.6;

      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
      renderer.setSize(width, height);
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
      container.innerHTML = "";
      container.appendChild(renderer.domElement);

      const globeGroup = new THREE.Group();
      scene.add(globeGroup);

      const sphereGeo = new THREE.SphereGeometry(1.02, 32, 32);
      const sphereMat = new THREE.MeshPhongMaterial({
        color: 0x0a162b,
        emissive: 0x071a38,
        shininess: 35,
        transparent: true,
        opacity: 0.9,
      });
      globeGroup.add(new THREE.Mesh(sphereGeo, sphereMat));

      const wireGeo = new THREE.SphereGeometry(1.03, 22, 16);
      const wireMat = new THREE.MeshBasicMaterial({
        color: 0x1d4ed8,
        wireframe: true,
        transparent: true,
        opacity: 0.25,
      });
      globeGroup.add(new THREE.Mesh(wireGeo, wireMat));

      const ring1 = new THREE.Mesh(
        new THREE.RingGeometry(1.3, 1.315, 72),
        new THREE.MeshBasicMaterial({
          color: 0x22d3ee,
          side: THREE.DoubleSide,
          transparent: true,
          opacity: 0.28,
        })
      );
      ring1.rotation.x = Math.PI / 2.6;
      ring1.rotation.y = 0.3;
      globeGroup.add(ring1);

      const ring2 = new THREE.Mesh(
        new THREE.RingGeometry(1.44, 1.452, 72),
        new THREE.MeshBasicMaterial({
          color: 0x3b82f6,
          side: THREE.DoubleSide,
          transparent: true,
          opacity: 0.2,
        })
      );
      ring2.rotation.x = -Math.PI / 3.1;
      ring2.rotation.z = 0.4;
      globeGroup.add(ring2);

      // Particle cloud
      const particleCount = 160;
      const positions = new Float32Array(particleCount * 3);
      for (let i = 0; i < particleCount; i += 1) {
        const u = Math.random();
        const v = Math.random();
        const theta = 2 * Math.PI * u;
        const phi = Math.acos(2 * v - 1);
        const r = 1.12 + Math.random() * 0.4;
        positions[i * 3] = r * Math.sin(phi) * Math.cos(theta);
        positions[i * 3 + 1] = r * Math.cos(phi);
        positions[i * 3 + 2] = r * Math.sin(phi) * Math.sin(theta);
      }
      const particlesGeo = new THREE.BufferGeometry();
      particlesGeo.setAttribute("position", new THREE.BufferAttribute(positions, 3));
      globeGroup.add(
        new THREE.Points(
          particlesGeo,
          new THREE.PointsMaterial({
            color: 0x38bdf8,
            size: 0.02,
            transparent: true,
            opacity: 0.55,
          })
        )
      );

      const nodeMeshes = [];
      const nodeVectors = REGION_COORDS.map((region) => ({
        code: region.code,
        vec: latLonToVector3(region.lat, region.lon, 1.055),
      }));

      const nodeGeo = new THREE.SphereGeometry(0.036, 12, 12);
      nodeVectors.forEach(({ code, vec }) => {
        const mat = new THREE.MeshBasicMaterial({
          color: code === activeRegionRef.current ? 0x22d3ee : 0x60a5fa,
        });
        const mesh = new THREE.Mesh(nodeGeo, mat);
        mesh.position.copy(vec);
        mesh.userData = { code };
        globeGroup.add(mesh);
        nodeMeshes.push(mesh);
      });

      for (let i = 0; i < nodeVectors.length; i += 1) {
        const start = nodeVectors[i].vec;
        const end = nodeVectors[(i + 2) % nodeVectors.length].vec;
        const mid = start.clone().add(end).multiplyScalar(0.5).normalize().multiplyScalar(1.34);
        const curve = new THREE.QuadraticBezierCurve3(start, mid, end);
        const arcGeo = new THREE.BufferGeometry().setFromPoints(curve.getPoints(24));
        globeGroup.add(
          new THREE.Line(
            arcGeo,
            new THREE.LineBasicMaterial({
              color: 0x38bdf8,
              transparent: true,
              opacity: 0.36,
            })
          )
        );
      }

      scene.add(new THREE.AmbientLight(0x3b82f6, 0.9));
      const dirLight = new THREE.DirectionalLight(0x22d3ee, 1.4);
      dirLight.position.set(3, 2, 4);
      scene.add(dirLight);

      const handleResize = () => {
        if (!container || !renderer) return;
        const w = container.clientWidth || 340;
        const h = container.clientHeight || 270;
        camera.aspect = w / h;
        camera.updateProjectionMatrix();
        renderer.setSize(w, h);
      };

      window.addEventListener("resize", handleResize);
      let resizeObserver = null;
      if (typeof ResizeObserver !== "undefined") {
        resizeObserver = new ResizeObserver(handleResize);
        resizeObserver.observe(container);
      }

      const clock = new THREE.Clock();
      const worldPos = new THREE.Vector3();

      const animate = () => {
        const t = clock.getElapsedTime();
        globeGroup.rotation.y += 0.0032;
        globeGroup.rotation.x += (pointerOffsetRef.current.y * 0.35 - globeGroup.rotation.x) * 0.05;
        globeGroup.rotation.z += (pointerOffsetRef.current.x * -0.18 - globeGroup.rotation.z) * 0.05;
        ring1.rotation.z = t * 0.12;
        ring2.rotation.y = -t * 0.09;

        const w = container.clientWidth || 340;
        const h = container.clientHeight || 270;

        nodeMeshes.forEach((mesh, idx) => {
          const isSelected = mesh.userData.code === activeRegionRef.current;
          const pulse = isSelected ? 1.35 + Math.sin(t * 4) * 0.25 : 0.92;
          mesh.scale.setScalar(pulse);
          mesh.material.color.setHex(isSelected ? 0x22d3ee : 0x60a5fa);

          // Project 3D node position onto 2D container coordinates for dynamic tech labels
          const labelEl = labelRefs.current[idx];
          if (labelEl) {
            mesh.getWorldPosition(worldPos);
            const zDepth = worldPos.z;
            worldPos.project(camera);
            const x = (worldPos.x * 0.5 + 0.5) * w;
            const y = (-worldPos.y * 0.5 + 0.5) * h;
            const visible = zDepth > -0.18;
            labelEl.style.transform = `translate3d(${x.toFixed(1)}px, ${y.toFixed(1)}px, 0) translate(-50%, -130%)`;
            labelEl.style.opacity = visible ? (zDepth > 0.25 ? "0.96" : "0.48") : "0";
          }
        });

        renderer.render(scene, camera);
        animationId = window.requestAnimationFrame(animate);
      };
      animate();

      return () => {
        window.removeEventListener("resize", handleResize);
        if (resizeObserver) resizeObserver.disconnect();
        window.cancelAnimationFrame(animationId);
        renderer.dispose();
      };
    } catch {
      setWebglSupported(false);
    }
  }, []);

  function handlePointerMove(event) {
    const rect = event.currentTarget.getBoundingClientRect();
    const x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
    const y = ((event.clientY - rect.top) / rect.height) * 2 - 1;
    pointerOffsetRef.current = { x, y };
  }

  function handlePointerLeave() {
    pointerOffsetRef.current = { x: 0, y: 0 };
  }

  if (!webglSupported) {
    return (
      <div className="globe-fallback" aria-label="Research network visualization fallback">
        <div className="globe-fallback-orb">
          <span>{currentDomain.title}</span>
          <small>{currentDomain.labels.slice(0, 3).join(" · ")}</small>
          <small>Target Node: {activeRegion}</small>
        </div>
      </div>
    );
  }

  return (
    <div
      className="globe-wrapper"
      onMouseMove={handlePointerMove}
      onMouseLeave={handlePointerLeave}
      title="Move cursor to tilt the interactive 3D technology globe"
    >
      <div className="globe-stage">
        <div ref={mountRef} className="globe-canvas-host" />
        <div className="globe-labels-layer" aria-hidden="true">
          {currentDomain.labels.map((techLabel, idx) => (
            <span
              key={techLabel}
              ref={(el) => {
                labelRefs.current[idx] = el;
              }}
              className={`globe-tech-tag ${
                REGION_COORDS[idx]?.code === activeRegion ? "active-node" : ""
              }`}
            >
              {techLabel}
            </span>
          ))}
        </div>
      </div>

      <div className="globe-footer-bar">
        <div className="globe-caption">
          <span className="globe-dot" />
          <span>{currentDomain.title}</span>
        </div>
        <div className="globe-domain-dots" aria-label="Switch technology globe overlay">
          {TECH_DOMAINS.map((domain, idx) => (
            <button
              key={domain.id}
              type="button"
              className={`globe-domain-pill ${cycleIndex === idx ? "active" : ""}`}
              onClick={() => setCycleIndex(idx)}
              title={`Preview ${domain.title} nodes`}
            >
              {domain.id.toUpperCase()}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
