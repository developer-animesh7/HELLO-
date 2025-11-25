/**
 * PHASE 2: Myntra-Style Dot Overlay Component
 * 
 * Interactive dots appear on detected objects.
 * User taps dot → triggers visual search for that object.
 */

import React, { useState } from 'react';

interface DetectedObject {
  id: number;
  bbox: [number, number, number, number]; // [x1, y1, x2, y2]
  center: [number, number]; // [x, y]
  class: string;
  confidence: number;
}

interface DotOverlayProps {
  imageUrl: string;
  objects: DetectedObject[];
  onDotClick: (object: DetectedObject) => void;
  imageWidth: number;
  imageHeight: number;
}

export const DotOverlay: React.FC<DotOverlayProps> = ({
  imageUrl,
  objects,
  onDotClick,
  imageWidth,
  imageHeight,
}) => {
  const [hoveredId, setHoveredId] = useState<number | null>(null);

  return (
    <div 
      className="relative inline-block"
      style={{ width: imageWidth, height: imageHeight }}
    >
      {/* Original Image */}
      <img 
        src={imageUrl} 
        alt="Uploaded" 
        className="w-full h-full object-contain"
      />

      {/* SVG Overlay for Dots */}
      <svg
        className="absolute top-0 left-0 w-full h-full pointer-events-none"
        viewBox={`0 0 ${imageWidth} ${imageHeight}`}
      >
        {objects.map((obj) => {
          const [centerX, centerY] = obj.center;
          const isHovered = hoveredId === obj.id;

          return (
            <g key={obj.id}>
              {/* Pulsing Circle (Myntra Style) */}
              <circle
                cx={centerX}
                cy={centerY}
                r={isHovered ? 20 : 15}
                fill="rgba(255, 255, 255, 0.9)"
                stroke="#FF3F6C"
                strokeWidth="3"
                className="pointer-events-auto cursor-pointer transition-all duration-200"
                onMouseEnter={() => setHoveredId(obj.id)}
                onMouseLeave={() => setHoveredId(null)}
                onClick={() => onDotClick(obj)}
              />

              {/* Inner Dot */}
              <circle
                cx={centerX}
                cy={centerY}
                r={6}
                fill="#FF3F6C"
                className="pointer-events-none"
              />

              {/* Hover Tooltip */}
              {isHovered && (
                <g>
                  <rect
                    x={centerX - 60}
                    y={centerY - 50}
                    width="120"
                    height="30"
                    rx="5"
                    fill="rgba(0, 0, 0, 0.8)"
                    className="pointer-events-none"
                  />
                  <text
                    x={centerX}
                    y={centerY - 30}
                    textAnchor="middle"
                    fill="white"
                    fontSize="12"
                    fontWeight="600"
                    className="pointer-events-none"
                  >
                    {obj.class}
                  </text>
                </g>
              )}

              {/* Pulse Animation */}
              {!isHovered && (
                <circle
                  cx={centerX}
                  cy={centerY}
                  r="15"
                  fill="none"
                  stroke="#FF3F6C"
                  strokeWidth="2"
                  opacity="0"
                  className="pointer-events-none"
                >
                  <animate
                    attributeName="r"
                    from="15"
                    to="25"
                    dur="1.5s"
                    repeatCount="indefinite"
                  />
                  <animate
                    attributeName="opacity"
                    from="0.7"
                    to="0"
                    dur="1.5s"
                    repeatCount="indefinite"
                  />
                </circle>
              )}
            </g>
          );
        })}
      </svg>
    </div>
  );
};

/**
 * USAGE EXAMPLE:
 * 
 * const VisualSearchPage = () => {
 *   const [objects, setObjects] = useState<DetectedObject[]>([]);
 *   const [searchResults, setSearchResults] = useState([]);
 * 
 *   const handleImageUpload = async (file: File) => {
 *     const formData = new FormData();
 *     formData.append('file', file);
 * 
 *     // Step 1: Detect objects
 *     const response = await fetch('http://localhost:5000/api/visual/detect-objects', {
 *       method: 'POST',
 *       body: formData,
 *     });
 * 
 *     const data = await response.json();
 *     setObjects(data.objects); // Objects with center points
 *   };
 * 
 *   const handleDotClick = async (object: DetectedObject) => {
 *     const formData = new FormData();
 *     formData.append('file', originalFile); // Keep reference to original file
 * 
 *     const [x1, y1, x2, y2] = object.bbox;
 * 
 *     // Step 2: Search by crop
 *     const response = await fetch(
 *       `http://localhost:5000/api/visual/search-by-crop?x1=${x1}&y1=${y1}&x2=${x2}&y2=${y2}&padding=10&top_k=50`,
 *       {
 *         method: 'POST',
 *         body: formData,
 *       }
 *     );
 * 
 *     const data = await response.json();
 *     setSearchResults(data.results); // Display similar products
 *   };
 * 
 *   return (
 *     <div>
 *       <DotOverlay
 *         imageUrl={imageUrl}
 *         objects={objects}
 *         onDotClick={handleDotClick}
 *         imageWidth={800}
 *         imageHeight={600}
 *       />
 *       
 *       <ProductResults results={searchResults} />
 *     </div>
 *   );
 * };
 */
