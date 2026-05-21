import React from 'react';
import { motion } from 'framer-motion';
import { Link } from 'react-router-dom';

export const Landing: React.FC = () => {
  const containerVariants = {
    hidden: { opacity: 0 },
    visible: {
      opacity: 1,
      transition: {
        staggerChildren: 0.2,
      },
    },
  };

  const itemVariants = {
    hidden: { opacity: 0, y: 20 },
    visible: {
      opacity: 1,
      y: 0,
      transition: { duration: 0.5 },
    },
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 text-white">
      {/* Navigation */}
      <nav className="fixed w-full top-0 z-50 bg-slate-900/80 backdrop-blur border-b border-slate-700">
        <div className="max-w-7xl mx-auto px-4 py-4 flex justify-between items-center">
          <div className="text-2xl font-bold text-transparent bg-clip-text bg-gradient-to-r from-blue-400 to-purple-500">
            OCR AI
          </div>
          <Link
            to="/dashboard"
            className="px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition"
          >
            Launch App
          </Link>
        </div>
      </nav>

      {/* Hero Section */}
      <motion.div
        className="pt-32 pb-20 px-4"
        variants={containerVariants}
        initial="hidden"
        animate="visible"
      >
        <div className="max-w-4xl mx-auto text-center">
          <motion.h1
            variants={itemVariants}
            className="text-6xl font-bold mb-6 text-transparent bg-clip-text bg-gradient-to-r from-blue-400 via-purple-400 to-pink-400"
          >
            Enterprise-Grade OCR Platform
          </motion.h1>

          <motion.p
            variants={itemVariants}
            className="text-xl text-slate-300 mb-8 max-w-2xl mx-auto"
          >
            Multi-engine document intelligence with real-time processing, GPU acceleration, and
            production-ready architecture.
          </motion.p>

          <motion.div
            variants={itemVariants}
            className="flex gap-4 justify-center"
          >
            <Link
              to="/dashboard"
              className="px-8 py-3 bg-gradient-to-r from-blue-600 to-purple-600 rounded-lg hover:shadow-lg hover:shadow-blue-500/50 transition font-semibold"
            >
              Get Started
            </Link>
            <a
              href="#features"
              className="px-8 py-3 border border-purple-500 rounded-lg hover:bg-purple-500/10 transition font-semibold"
            >
              Learn More
            </a>
          </motion.div>
        </div>
      </motion.div>

      {/* Features Section */}
      <motion.div
        id="features"
        className="py-20 px-4 bg-slate-800/50"
        variants={containerVariants}
        initial="hidden"
        whileInView="visible"
        viewport={{ once: true }}
      >
        <div className="max-w-6xl mx-auto">
          <h2 className="text-4xl font-bold text-center mb-16">Powerful Features</h2>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            {[
              {
                icon: '⚡',
                title: 'GPU Acceleration',
                description: 'CUDA-optimized processing for lightning-fast OCR extraction',
              },
              {
                icon: '🔄',
                title: 'Multi-Engine',
                description: '12+ OCR engines including PaddleOCR, Tesseract, EasyOCR & more',
              },
              {
                icon: '📊',
                title: 'Real-Time Progress',
                description: 'Live extraction progress with confidence scores and metrics',
              },
              {
                icon: '📄',
                title: 'Editable Export',
                description: 'Export to Word documents with preserved layout and formatting',
              },
              {
                icon: '📈',
                title: 'Benchmarking',
                description: 'Compare OCR engine accuracy and performance',
              },
              {
                icon: '🌐',
                title: 'Multilingual',
                description: 'Support for 11+ languages with automatic detection',
              },
            ].map((feature, idx) => (
              <motion.div
                key={idx}
                variants={itemVariants}
                className="p-6 bg-slate-700/50 rounded-lg border border-slate-600 hover:border-purple-500 transition"
                whileHover={{ y: -5 }}
              >
                <div className="text-4xl mb-4">{feature.icon}</div>
                <h3 className="text-xl font-semibold mb-2">{feature.title}</h3>
                <p className="text-slate-400">{feature.description}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </motion.div>

      {/* OCR Engines */}
      <motion.div
        className="py-20 px-4"
        variants={containerVariants}
        initial="hidden"
        whileInView="visible"
        viewport={{ once: true }}
      >
        <div className="max-w-6xl mx-auto">
          <h2 className="text-4xl font-bold text-center mb-16">Supported OCR Engines</h2>

          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {[
              'PaddleOCR',
              'Tesseract',
              'EasyOCR',
              'Surya OCR',
              'TrOCR',
              'DocTR',
              'MMOCR',
              'RapidOCR',
            ].map((engine, idx) => (
              <motion.div
                key={idx}
                variants={itemVariants}
                className="p-4 bg-slate-700/50 rounded-lg border border-slate-600 text-center hover:border-blue-500 transition"
                whileHover={{ scale: 1.05 }}
              >
                {engine}
              </motion.div>
            ))}
          </div>
        </div>
      </motion.div>

      {/* CTA Section */}
      <motion.div
        className="py-20 px-4 bg-gradient-to-r from-blue-600/20 to-purple-600/20 border-y border-slate-700"
        variants={containerVariants}
        initial="hidden"
        whileInView="visible"
        viewport={{ once: true }}
      >
        <div className="max-w-2xl mx-auto text-center">
          <motion.h2 variants={itemVariants} className="text-3xl font-bold mb-6">
            Ready to Transform Your Documents?
          </motion.h2>
          <motion.p
            variants={itemVariants}
            className="text-lg text-slate-300 mb-8"
          >
            Upload your PDF or image and extract text with industry-leading OCR engines.
          </motion.p>
          <motion.div variants={itemVariants}>
            <Link
              to="/dashboard"
              className="px-8 py-3 bg-gradient-to-r from-blue-600 to-purple-600 rounded-lg hover:shadow-lg hover:shadow-blue-500/50 transition font-semibold inline-block"
            >
              Start Free
            </Link>
          </motion.div>
        </div>
      </motion.div>

      {/* Footer */}
      <footer className="py-8 px-4 border-t border-slate-700">
        <div className="max-w-6xl mx-auto text-center text-slate-400">
          <p>© 2024 OCR AI Platform. Enterprise-grade document intelligence.</p>
        </div>
      </footer>
    </div>
  );
};
