'use client'

import { useState, useRef } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { FiCheck, FiX } from 'react-icons/fi'

interface DetectedObject {
  id: number
  bbox: [number, number, number, number] // [x1, y1, x2, y2]
  class: string
  confidence: number
}

interface ObjectSelectorProps {
  imageUrl: string
  detectedObjects: DetectedObject[]
  onObjectSelect: (object: DetectedObject) => void
  onCancel: () => void
}

export default function ObjectSelector({ 
  imageUrl, 
  detectedObjects, 
  onObjectSelect,
  onCancel 
}: ObjectSelectorProps) {
  const [selectedId, setSelectedId] = useState<number | null>(null)
  const [hoveredId, setHoveredId] = useState<number | null>(null)
  const [imageDimensions, setImageDimensions] = useState({ width: 0, height: 0 })
  const imageRef = useRef<HTMLImageElement>(null)

  const handleImageLoad = () => {
    if (imageRef.current) {
      setImageDimensions({
        width: imageRef.current.clientWidth,
        height: imageRef.current.clientHeight,
      })
    }
  }

  const handleSelect = (object: DetectedObject) => {
    setSelectedId(object.id)
    onObjectSelect(object)
  }

  // Calculate scale factors for bbox
  const getScaledBbox = (bbox: [number, number, number, number]) => {
    if (!imageRef.current || imageDimensions.width === 0) return bbox
    
    const scaleX = imageDimensions.width / imageRef.current.naturalWidth
    const scaleY = imageDimensions.height / imageRef.current.naturalHeight
    
    return [
      bbox[0] * scaleX,
      bbox[1] * scaleY,
      bbox[2] * scaleX,
      bbox[3] * scaleY,
    ]
  }

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/95 backdrop-blur-sm flex items-center justify-center p-4">
      <motion.div
        initial={{ opacity: 0, scale: 0.9 }}
        animate={{ opacity: 1, scale: 1 }}
        exit={{ opacity: 0, scale: 0.9 }}
        className="relative max-w-5xl w-full bg-slate-900 rounded-3xl shadow-2xl overflow-hidden border border-slate-700"
      >
        {/* Header */}
        <div className="bg-gradient-to-r from-blue-600/10 to-purple-600/10 border-b border-slate-700 p-6">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-2xl font-bold text-white font-outfit">Select Object to Search</h2>
              <p className="text-slate-400 mt-1">
                {detectedObjects.length} object{detectedObjects.length !== 1 ? 's' : ''} detected - click to select
              </p>
            </div>
            <button
              onClick={onCancel}
              className="p-2 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-white transition-colors"
            >
              <FiX className="w-6 h-6" />
            </button>
          </div>
        </div>

        {/* Image with Bounding Boxes */}
        <div className="p-6">
          <div className="relative inline-block max-w-full">
            <img
              ref={imageRef}
              src={imageUrl}
              alt="Uploaded"
              onLoad={handleImageLoad}
              className="max-w-full h-auto rounded-xl"
            />
            
            {/* Bounding Boxes Overlay */}
            {imageDimensions.width > 0 && detectedObjects.map((obj) => {
              const [x1, y1, x2, y2] = getScaledBbox(obj.bbox)
              const isSelected = selectedId === obj.id
              const isHovered = hoveredId === obj.id

              return (
                <motion.div
                  key={obj.id}
                  initial={{ opacity: 0, scale: 0.8 }}
                  animate={{ opacity: 1, scale: 1 }}
                  transition={{ delay: obj.id * 0.1 }}
                  className="absolute cursor-pointer group"
                  style={{
                    left: x1,
                    top: y1,
                    width: x2 - x1,
                    height: y2 - y1,
                  }}
                  onClick={() => handleSelect(obj)}
                  onMouseEnter={() => setHoveredId(obj.id)}
                  onMouseLeave={() => setHoveredId(null)}
                >
                  {/* Box Border */}
                  <div
                    className={`absolute inset-0 rounded-lg transition-all ${
                      isSelected
                        ? 'border-4 border-green-500 bg-green-500/10'
                        : isHovered
                        ? 'border-3 border-blue-400 bg-blue-400/10'
                        : 'border-2 border-purple-500 bg-purple-500/5'
                    }`}
                  />

                  {/* Label */}
                  <div
                    className={`absolute -top-8 left-0 px-3 py-1 rounded-lg text-sm font-semibold whitespace-nowrap transition-all ${
                      isSelected
                        ? 'bg-green-500 text-white'
                        : isHovered
                        ? 'bg-blue-500 text-white'
                        : 'bg-purple-600 text-white'
                    }`}
                  >
                    {isSelected && <FiCheck className="inline mr-1" />}
                    {obj.class} ({Math.round(obj.confidence * 100)}%)
                  </div>

                  {/* Selection Indicator */}
                  {isSelected && (
                    <motion.div
                      initial={{ scale: 0 }}
                      animate={{ scale: 1 }}
                      className="absolute -top-2 -right-2 w-8 h-8 bg-green-500 rounded-full flex items-center justify-center shadow-lg"
                    >
                      <FiCheck className="w-5 h-5 text-white" />
                    </motion.div>
                  )}
                </motion.div>
              )
            })}
          </div>
        </div>

        {/* Object List */}
        <div className="border-t border-slate-700 p-6 bg-slate-900/50">
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3">
            {detectedObjects.map((obj) => (
              <button
                key={obj.id}
                onClick={() => handleSelect(obj)}
                onMouseEnter={() => setHoveredId(obj.id)}
                onMouseLeave={() => setHoveredId(null)}
                className={`p-3 rounded-xl text-left transition-all ${
                  selectedId === obj.id
                    ? 'bg-green-500/20 border-2 border-green-500'
                    : hoveredId === obj.id
                    ? 'bg-blue-500/10 border-2 border-blue-500'
                    : 'bg-slate-800/50 border-2 border-slate-700 hover:border-purple-500'
                }`}
              >
                <div className="flex items-center justify-between mb-1">
                  <span className="font-semibold text-white capitalize">{obj.class}</span>
                  {selectedId === obj.id && (
                    <FiCheck className="w-4 h-4 text-green-400" />
                  )}
                </div>
                <div className="text-xs text-slate-400">
                  {Math.round(obj.confidence * 100)}% confidence
                </div>
              </button>
            ))}
          </div>
        </div>
      </motion.div>
    </div>
  )
}
