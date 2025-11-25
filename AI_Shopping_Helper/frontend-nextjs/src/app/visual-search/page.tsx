'use client'

import { useEffect } from 'react'
import { useRouter } from 'next/navigation'

/**
 * Visual Search Page - Redirects to main search page
 * 
 * This page now redirects to /search?mode=image
 * All visual search functionality is handled there.
 */
export default function VisualSearchPage() {
  const router = useRouter()
  
  useEffect(() => {
    // Redirect to search page with image mode
    router.replace('/search?mode=image')
  }, [router])
  
  // Show loading state while redirecting
  return (
    <div className="min-h-screen bg-slate-950 flex items-center justify-center">
      <div className="text-center">
        <div className="w-16 h-16 border-4 border-blue-500 border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
        <p className="text-white text-lg">Redirecting to Visual Search...</p>
      </div>
    </div>
  )
}
