import React from 'react';
import * as THREE from 'three';

export const ThreeBackground: React.FC = () => {
  const mountRef = React.useRef<HTMLDivElement | null>(null);

  React.useEffect(() => {
    const mount = mountRef.current;
    if (!mount) return;

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(55, mount.clientWidth / mount.clientHeight, 0.1, 100);
    camera.position.set(0, 0, 8);

    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.75));
    renderer.setSize(mount.clientWidth, mount.clientHeight);
    renderer.setClearColor(0x000000, 0);
    mount.appendChild(renderer.domElement);

    const group = new THREE.Group();
    scene.add(group);

    const geometry = new THREE.IcosahedronGeometry(1, 1);
    const materialA = new THREE.MeshStandardMaterial({ color: 0x3b82f6, metalness: 0.5, roughness: 0.35 });
    const materialB = new THREE.MeshStandardMaterial({ color: 0x14b8a6, metalness: 0.2, roughness: 0.45, wireframe: true });

    const core = new THREE.Mesh(geometry, materialA);
    const shell = new THREE.Mesh(new THREE.IcosahedronGeometry(1.5, 1), materialB);
    group.add(core);
    group.add(shell);

    const pointsGeo = new THREE.BufferGeometry();
    const points = new Float32Array(600);
    for (let i = 0; i < points.length; i += 3) {
      points[i] = (Math.random() - 0.5) * 14;
      points[i + 1] = (Math.random() - 0.5) * 8;
      points[i + 2] = (Math.random() - 0.5) * 10;
    }
    pointsGeo.setAttribute('position', new THREE.BufferAttribute(points, 3));
    const particles = new THREE.Points(
      pointsGeo,
      new THREE.PointsMaterial({ color: 0x64748b, size: 0.03, transparent: true, opacity: 0.6 })
    );
    scene.add(particles);

    const keyLight = new THREE.DirectionalLight(0xffffff, 1.2);
    keyLight.position.set(5, 5, 5);
    scene.add(keyLight);
    scene.add(new THREE.AmbientLight(0x94a3b8, 0.6));

    let raf = 0;
    const animate = () => {
      core.rotation.x += 0.003;
      core.rotation.y += 0.006;
      shell.rotation.x -= 0.002;
      shell.rotation.y -= 0.004;
      particles.rotation.y += 0.0007;
      renderer.render(scene, camera);
      raf = window.requestAnimationFrame(animate);
    };
    animate();

    const onResize = () => {
      if (!mount) return;
      camera.aspect = mount.clientWidth / mount.clientHeight;
      camera.updateProjectionMatrix();
      renderer.setSize(mount.clientWidth, mount.clientHeight);
    };
    window.addEventListener('resize', onResize);

    return () => {
      window.cancelAnimationFrame(raf);
      window.removeEventListener('resize', onResize);
      mount.removeChild(renderer.domElement);
      pointsGeo.dispose();
      geometry.dispose();
      materialA.dispose();
      materialB.dispose();
      renderer.dispose();
    };
  }, []);

  return <div ref={mountRef} className="pointer-events-none absolute inset-0 opacity-40" aria-hidden="true" />;
};
