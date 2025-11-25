// Corrected import path to shared axios instance
// Previously './api' which does not exist in services directory caused module-not-found 500 errors
import api from '@/lib/api'

export interface Product {
  id: string
  name: string
  description: string
  price: number
  currency: string
  image_url: string
  category: string
  brand?: string
  rating?: number
  reviews_count?: number
  url: string
}

export interface SearchResponse {
  results: Product[]
  total: number
  query: string
  search_time: number
}

export interface VisualSearchResponse {
  results: Product[]
  total: number
  search_time: number
}

export interface DetectedObject {
  class: string
  confidence: number
  bbox: [number, number, number, number] // [x1, y1, x2, y2]
}

export interface ObjectDetectionResponse {
  status: string
  total_objects: number
  objects: DetectedObject[]
  processing_time_ms: number
  model: string
  device: string
}

export interface YoloStatus {
  model: string
  device: string
  classes: number
  optimization: string
  is_loaded: boolean
}

export interface VisualSearchWithBboxResponse {
  product_ids: number[]
  similarity_scores: number[]
  total_results: number
  performance: {
    total_ms: number
    crop_ms?: number
    embedding_ms: number
    search_ms: number
  }
}

/**
 * Text search for products
 */
export async function searchProducts(
  query: string,
  category?: string,
  limit: number = 20
): Promise<SearchResponse> {
  const response = await api.post('/api/search', {
    query,
    category,
    limit,
  })
  return response.data
}

/**
 * Semantic search using preprocessing engine (multilingual)
 * Uses the advanced 11-stage pipeline with intfloat/e5-base-v2 embeddings
 */
export async function semanticSearch(
  query: string,
  top_k: number = 20,
  include_metadata: boolean = true
): Promise<SearchResponse> {
  const response = await api.post('/api/semantic-search', {
    query,
    top_k,
    include_metadata,
  })
  
  return {
    results: response.data.products || [],
    total: response.data.count || 0,
    query: response.data.query_info?.original_query || query,
    search_time: response.data.metrics?.total_latency_ms || 0,  // Use backend preprocessing time (accurate)
  }
}

/**
 * Visual search using image with CLIP
 */
export async function visualSearch(
  imageFile: File,
  category?: string,
  limit: number = 20
): Promise<VisualSearchResponse> {
  const formData = new FormData()
  formData.append('file', imageFile)
  if (category) {
    formData.append('category', category)
  }
  formData.append('top_k', limit.toString())

  const response = await api.post('/api/visual/search_by_image', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  })
  
  return {
    results: response.data.results || [],
    total: response.data.total_results || 0,
    search_time: response.data.search_time || 0,
  }
}

/**
 * Get product by ID
 */
export async function getProduct(id: string): Promise<Product> {
  const response = await api.get(`/api/products/${id}`)
  return response.data
}

/**
 * Get trending products
 */
export async function getTrendingProducts(limit: number = 10): Promise<Product[]> {
  const response = await api.get('/api/trending', {
    params: { limit },
  })
  return response.data
}

/**
 * Get product categories
 */
export async function getCategories(): Promise<string[]> {
  const response = await api.get('/api/categories')
  return response.data
}

/**
 * Detect objects in an image using YOLOv8
 */
export async function detectObjects(
  imageFile: File,
  confidenceThreshold: number = 0.15,
  maxDetections: number = 50
): Promise<ObjectDetectionResponse> {
  const formData = new FormData()
  formData.append('file', imageFile)

  const response = await api.post(
    `/api/visual/detect-objects?confidence=${confidenceThreshold}&max_detections=${maxDetections}`,
    formData,
    {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    }
  )
  
  return response.data
}

/**
 * Visual search with optional bounding box (YOLOv8 + CLIP + FAISS)
 * Returns product IDs and similarity scores
 */
export async function visualSearchWithBbox(
  imageFile: File,
  bbox?: [number, number, number, number],
  category?: string,
  topK: number = 500
): Promise<VisualSearchWithBboxResponse> {
  const formData = new FormData()
  formData.append('file', imageFile)  // Changed from 'image' to 'file'
  
  if (bbox) {
    formData.append('bbox', JSON.stringify(bbox))
  }
  
  if (category) {
    formData.append('category', category)
  }
  
  formData.append('top_k', topK.toString())

  const response = await api.post('/api/visual/visual-search', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  })
  
  return response.data
}

/**
 * Get YOLOv8 model status
 */
export async function getYoloStatus(): Promise<YoloStatus> {
  const response = await api.get('/api/visual/yolo-status')
  return response.data
}

/**
 * Get products by IDs (for converting visual search results to full products)
 */
export async function getProductsByIds(productIds: number[]): Promise<Product[]> {
  if (productIds.length === 0) return []
  
  const response = await api.post('/api/products/batch', {
    product_ids: productIds
  })
  
  return response.data
}
