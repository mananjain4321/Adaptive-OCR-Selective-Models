import React, { useMemo, useRef } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import * as THREE from 'three';

const NetworkMesh: React.FC = () => {
  const pointsRef = useRef<THREE.Points>(null);
  const linesRef = useRef<THREE.LineSegments>(null);

  const { pointGeometry, lineGeometry } = useMemo(() => {
    const count = 140;
    const positions = new Float32Array(count * 3);
    const vectors: THREE.Vector3[] = [];

    for (let i = 0; i < count; i++) {
      const x = (Math.random() - 0.5) * 18;
      const y = (Math.random() - 0.5) * 10;
      const z = (Math.random() - 0.5) * 12;
      positions[i * 3] = x;
      positions[i * 3 + 1] = y;
      positions[i * 3 + 2] = z;
      vectors.push(new THREE.Vector3(x, y, z));
    }

    const lineVertices: number[] = [];
    for (let i = 0; i < vectors.length; i++) {
      for (let j = i + 1; j < vectors.length; j++) {
        if (vectors[i].distanceTo(vectors[j]) < 2.2) {
          lineVertices.push(vectors[i].x, vectors[i].y, vectors[i].z);
          lineVertices.push(vectors[j].x, vectors[j].y, vectors[j].z);
        }
      }
    }

    const pointGeometry = new THREE.BufferGeometry();
    pointGeometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));

    const lineGeometry = new THREE.BufferGeometry();
    lineGeometry.setAttribute('position', new THREE.Float32BufferAttribute(lineVertices, 3));

    return { pointGeometry, lineGeometry };
  }, []);

  useFrame((state) => {
    const t = state.clock.elapsedTime;
    if (pointsRef.current) {
      pointsRef.current.rotation.y = t * 0.045;
      pointsRef.current.rotation.x = Math.sin(t * 0.2) * 0.08;
    }
    if (linesRef.current) {
      linesRef.current.rotation.y = -t * 0.03;
      linesRef.current.rotation.z = Math.cos(t * 0.15) * 0.03;
    }
  });

  return (
    <>
      <points ref={pointsRef} geometry={pointGeometry}>
        <pointsMaterial color="#7dd3fc" size={0.04} transparent opacity={0.85} />
      </points>
      <lineSegments ref={linesRef} geometry={lineGeometry}>
        <lineBasicMaterial color="#60a5fa" transparent opacity={0.18} />
      </lineSegments>
    </>
  );
};

export const NeuralBackground: React.FC = () => {
  return (
    <div className="pointer-events-none absolute inset-0">
      <Canvas
        dpr={[1, 1.5]}
        camera={{ position: [0, 0, 11], fov: 58 }}
        gl={{ antialias: true, alpha: true, powerPreference: 'high-performance' }}
      >
        <color attach="background" args={['#020617']} />
        <fog attach="fog" args={['#020617', 10, 22]} />
        <ambientLight intensity={0.7} />
        <directionalLight position={[3, 4, 5]} intensity={1.4} color="#93c5fd" />
        <directionalLight position={[-4, -2, 3]} intensity={0.8} color="#22d3ee" />
        <NetworkMesh />
      </Canvas>
      <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top,rgba(56,189,248,0.16),transparent_46%),radial-gradient(ellipse_at_bottom,rgba(14,116,144,0.16),transparent_52%)]" />
    </div>
  );
};

