'use client'

import { useState, useRef, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { FiX, FiCheck, FiTarget } from 'react-icons/fi'

interface DetectedObject {
  bbox: [number, number, number, number] // [x1, y1, x2, y2]
  center?: [number, number] // [x, y] for dot placement (Myntra-style)
  class: string
  confidence: number
}

interface ObjectSelectorProps {
  imageUrl: string
  detectedObjects: DetectedObject[]
  onObjectSelect: (object: DetectedObject) => void
  onCancel: () => void
}

export default function EnhancedObjectSelector({ 
  imageUrl, 
  detectedObjects, 
  onObjectSelect,
  onManualCrop,
  onCancel 
}: ObjectSelectorProps) {
  const [selectedObject, setSelectedObject] = useState<DetectedObject | null>(null)
  const [hoveredObject, setHoveredObject] = useState<DetectedObject | null>(null)
  const [imageDimensions, setImageDimensions] = useState({ width: 0, height: 0 })
  const imageRef = useRef<HTMLImageElement>(null)
  const containerRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const handleImageLoad = () => {
      if (imageRef.current) {
        setImageDimensions({
          width: imageRef.current.clientWidth,
          height: imageRef.current.clientHeight,
        })
      }
    }

    const img = imageRef.current
    if (img) {
      if (img.complete) {
        handleImageLoad()
      } else {
        img.addEventListener('load', handleImageLoad)
      }
    }

    return () => {
      if (img) {
        img.removeEventListener('load', handleImageLoad)
      }
    }
  }, [imageUrl])

  // Manual crop removed for Myntra-style tap-only flow

  // Get scaled bbox for display
  const getScaledBbox = (bbox: [number, number, number, number]) => {
    if (!imageRef.current || imageDimensions.width === 0) return bbox
    
    const scaleX = imageDimensions.width / imageRef.current.naturalWidth
    const scaleY = imageDimensions.height / imageRef.current.naturalHeight
    
    return [
      bbox[0] * scaleX,
      bbox[1] * scaleY,
      bbox[2] * scaleX,
      bbox[3] * scaleY,
    ] as [number, number, number, number]
  }

  const handleAutoSelect = (object: DetectedObject) => {
    setSelectedObject(object)
    onObjectSelect(object)
  }

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4"
      onClick={(e) => {
        if (e.target === e.currentTarget) onCancel()
      }}
    >
      <motion.div
        initial={{ scale: 0.9, opacity: 0 }}
        animate={{ scale: 1, opacity: 1 }}
        exit={{ scale: 0.9, opacity: 0 }}
        className="glass-card w-full max-w-6xl max-h-[90vh] overflow-hidden flex flex-col"
      >
        {/* Header */}
        <div className="flex items-center justify-between p-6 border-b border-slate-700/50">
          <div>
            <h2 className="text-2xl font-bold text-white font-outfit flex items-center gap-2">
              <FiTarget className="w-6 h-6 text-blue-400" />
              Select Product to Search
            </h2>
            <p className="text-slate-400 text-sm mt-1">
              {`${detectedObjects.length} objects detected - Click a dot to select`}
            </p>
          </div>
          
          <div className="flex items-center gap-3">
            <button
              onClick={onCancel}
              className="p-2 rounded-full bg-red-500/20 text-red-400 hover:bg-red-500/30 transition-colors"
            >
              <FiX className="w-6 h-6" />
            </button>
          </div>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-auto p-6">
          <div className="grid lg:grid-cols-3 gap-6">
            {/* Image Preview */}
            <div className="lg:col-span-2">
              <div className="glass-card p-4">
                <div 
                  ref={containerRef}
                  className="relative bg-slate-900/50 rounded-xl overflow-hidden cursor-default"
                >
                  <img
                    ref={imageRef}
                    src={imageUrl}
                    alt="Product"
                    className="w-full h-auto max-h-[60vh] object-contain"
                    draggable={false}
                  />

                  {/* Auto-detected objects overlay - Myntra style with dots */}
                  {imageDimensions.width > 0 && detectedObjects.map((obj, idx) => {
                    const [x1, y1, x2, y2] = getScaledBbox(obj.bbox)
                    const width = x2 - x1
                    const height = y2 - y1
                    
                    // Calculate center for dot placement
                    const centerX = obj.center 
                      ? obj.center[0] * (imageDimensions.width / (imageRef.current?.naturalWidth || 1))
                      : x1 + width / 2
                    const centerY = obj.center
                      ? obj.center[1] * (imageDimensions.height / (imageRef.current?.naturalHeight || 1))
                      : y1 + height / 2
                    
                    const isHovered = hoveredObject === obj
                    const isSelected = selectedObject === obj

                    return (
                      <motion.div
                        key={idx}
                        initial={{ opacity: 0, scale: 0 }}
                        animate={{ opacity: 1, scale: 1 }}
                        transition={{ delay: idx * 0.05, type: 'spring' }}
                        className="absolute"
                        style={{
                          left: centerX - 20,
                          top: centerY - 20,
                        }}
                      >
                        {/* Myntra-style clickable dot/pin */}
                        <motion.button
                          className={`relative w-10 h-10 rounded-full flex items-center justify-center cursor-pointer transition-all ${
                            isSelected
                              ? 'bg-green-500 shadow-lg shadow-green-500/50 scale-125'
                              : isHovered
                              ? 'bg-blue-500 shadow-lg shadow-blue-500/50 scale-110'
                              : 'bg-purple-500/90 shadow-lg shadow-purple-500/30'
                          }`}
                          onMouseEnter={() => setHoveredObject(obj)}
                          onMouseLeave={() => setHoveredObject(null)}
                          onClick={() => handleAutoSelect(obj)}
                          whileHover={{ scale: 1.3 }}
                          whileTap={{ scale: 0.9 }}
                        >
                          {/* Pin icon or number */}
                          <span className="text-white font-bold text-sm">
                            {isSelected ? '✓' : idx + 1}
                          </span>
                          
                          {/* Pulsing ring on hover/select */}
                          {(isHovered || isSelected) && (
                            <motion.div
                              className={`absolute inset-0 rounded-full border-2 ${
                                isSelected ? 'border-green-400' : 'border-blue-400'
                              }`}
                              initial={{ scale: 1, opacity: 1 }}
                              animate={{ scale: 1.8, opacity: 0 }}
                              transition={{ repeat: Infinity, duration: 1.5 }}
                            />
                          )}
                        </motion.button>
                        
                        {/* Label on hover */}
                        {(isHovered || isSelected) && (
                          <motion.div
                            className={`absolute -top-10 left-1/2 -translate-x-1/2 px-3 py-1 rounded-lg text-xs font-semibold whitespace-nowrap ${
                              isSelected
                                ? 'bg-green-500 text-white'
                                : 'bg-blue-500 text-white'
                            }`}
                            initial={{ y: 5, opacity: 0 }}
                            animate={{ y: 0, opacity: 1 }}
                          >
                            {obj.class} ({(obj.confidence * 100).toFixed(0)}%)
                          </motion.div>
                        )}
                        
                        {/* Subtle bbox outline on hover only */}
                        {isHovered && (
                          <motion.div
                            className="absolute border-2 border-dashed border-blue-400/50"
                            style={{
                              left: x1 - centerX + 20,
                              top: y1 - centerY + 20,
                              width,
                              height,
                            }}
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                          />
                        )}
                      </motion.div>
                    )
                  })}

                  {/* Manual crop removed */}
                </div>

                {/* Instructions */}
                <div className="mt-4 flex items-center justify-between text-sm">
                  <div className="flex items-center gap-4 text-slate-400">
                    <div className="flex items-center gap-2">
                      <div className="w-3 h-3 bg-purple-500 rounded-full" />
                      <span>Tap any dot to search</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <div className="w-3 h-3 bg-blue-500 rounded-full" />
                      <span>Hover for details</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <div className="w-3 h-3 bg-green-500 rounded-full" />
                      <span>Selected</span>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            {/* Object List */}
            {(
              <div className="space-y-3">
                <h3 className="text-lg font-semibold text-white font-outfit">
                  Detected Objects ({detectedObjects.length})
                </h3>
                
                <div className="space-y-2 max-h-[60vh] overflow-y-auto pr-2 custom-scrollbar">
                  <AnimatePresence>
                    {detectedObjects.map((obj, idx) => {
                      const isSelected = selectedObject === obj
                      const isHovered = hoveredObject === obj
                      
                      return (
                        <motion.button
                          key={idx}
                          initial={{ opacity: 0, x: 20 }}
                          animate={{ opacity: 1, x: 0 }}
                          transition={{ delay: idx * 0.05 }}
                          onClick={() => handleAutoSelect(obj)}
                          onMouseEnter={() => setHoveredObject(obj)}
                          onMouseLeave={() => setHoveredObject(null)}
                          className={`w-full glass-card p-4 rounded-xl text-left transition-all ${
                            isSelected
                              ? 'border-2 border-green-500 bg-green-500/10'
                              : isHovered
                              ? 'border-2 border-blue-500 bg-blue-500/10'
                              : 'border border-slate-700/50 hover:border-blue-500/50'
                          }`}
                          whileHover={{ scale: 1.02 }}
                          whileTap={{ scale: 0.98 }}
                        >
                          <div className="flex items-start justify-between">
                            <div className="flex-1">
                              <div className="flex items-center gap-2 mb-1">
                                <span className="text-white font-semibold capitalize">
                                  {obj.class}
                                </span>
                                {isSelected && (
                                  <FiCheck className="w-5 h-5 text-green-400" />
                                )}
                              </div>
                              <div className="flex items-center gap-3 text-xs text-slate-400">
                                <span>
                                  Confidence: {(obj.confidence * 100).toFixed(1)}%
                                </span>
                                <span>
                                  Size: {obj.bbox[2] - obj.bbox[0]} × {obj.bbox[3] - obj.bbox[1]}
                                </span>
                              </div>
                            </div>
                            
                            {/* Confidence bar */}
                            <div className="w-16">
                              <div className="h-2 bg-slate-700 rounded-full overflow-hidden">
                                <motion.div
                                  className={`h-full ${
                                    obj.confidence > 0.8
                                      ? 'bg-green-500'
                                      : obj.confidence > 0.5
                                      ? 'bg-yellow-500'
                                      : 'bg-red-500'
                                  }`}
                                  initial={{ width: 0 }}
                                  animate={{ width: `${obj.confidence * 100}%` }}
                                  transition={{ delay: idx * 0.05 + 0.2 }}
                                />
                              </div>
                            </div>
                          </div>
                        </motion.button>
                      )
                    })}
                  </AnimatePresence>
                </div>
              </div>
            )}
          </div>
        </div>
      </motion.div>
    </motion.div>
  )
}
