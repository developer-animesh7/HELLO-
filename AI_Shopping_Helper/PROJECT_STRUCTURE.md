# 🎨 HypeLens AI - Complete Project Structure

## 📁 Full Directory Layout

```
AI_Shopping_Helper/
│
├── backend/                          # Python Backend
│   ├── ai/                          # AI & Search Engine
│   │   ├── category_normalizer.py  # Category normalization
│   │   ├── exact_match_scorer.py   # Exact match scoring
│   │   ├── hybrid_search.py        # Hybrid search logic
│   │   ├── search_engine.py        # Main search engine
│   │   └── visual_search/          # Visual search module
│   │       ├── __init__.py
│   │       ├── api.py              # Visual search API
│   │       ├── pipeline.py         # Image processing pipeline
│   │       ├── web.py              # Web interface
│   │       └── README.md
│   │
│   ├── api/                         # API Routes
│   │   └── hybrid_search_routes.py # Search API endpoints
│   │
│   ├── database/                    # Database utilities
│   ├── scraping/                    # Web scraping tools
│   └── utils/                       # Helper functions
│
├── frontend-nextjs/                 # Next.js Frontend ⭐
│   ├── src/
│   │   ├── app/                    # Next.js 14 App Router
│   │   │   ├── layout.tsx          # Root layout + theme
│   │   │   ├── page.tsx            # Home page
│   │   │   └── globals.css         # Global styles
│   │   │
│   │   ├── components/             # React Components
│   │   │   ├── layout/
│   │   │   │   └── Header.tsx      # Navigation header
│   │   │   ├── home/
│   │   │   │   ├── HeroSection.tsx # Hero section
│   │   │   │   ├── SearchSection.tsx # Search interface
│   │   │   │   └── FeaturesSection.tsx # Features
│   │   │   └── providers/
│   │   │       └── ThemeProvider.tsx # Theme management
│   │   │
│   │   ├── lib/                    # Libraries
│   │   │   ├── api.ts             # Axios config
│   │   │   └── utils.ts           # Utilities
│   │   │
│   │   ├── services/               # API Services
│   │   │   └── productService.ts  # Product APIs
│   │   │
│   │   └── store/                  # State Management
│   │       └── useStore.ts        # Zustand stores
│   │
│   ├── public/                     # Static files
│   ├── .env.local                  # Environment vars
│   ├── .gitignore
│   ├── next.config.js
│   ├── package.json
│   ├── postcss.config.js
│   ├── tailwind.config.ts
│   ├── tsconfig.json
│   └── README.md
│
├── config/                          # Configuration
│   └── pipeline_config.env
│
├── data/                            # Data files
│   └── products.json
│
├── database/                        # Database
│   └── migrations/
│       └── normalize_categories.py
│
├── docs/                            # Documentation
│   ├── PROJECT_PROGRESS_REPORT.html
│   └── TECHNOLOGY_STACK.html
│
├── .env                             # Backend environment
├── .gitignore                       # Git ignore rules
├── add_bulk_products.py             # Bulk import script
├── check_categories.py              # Category checker
├── test_api_upload.py               # API tests
├── test_category_filter.py          # Category tests
└── test_smartphone_search.py        # Search tests
```

## 🎨 Frontend Features

### Dark/Light Mode
- Auto-detect system theme
- Smooth transitions
- Persistent preference
- Glass morphism in both modes

### Glass Morphism Effects
```css
.glass {
  background: rgba(255, 255, 255, 0.7);
  backdrop-filter: blur(20px);
  border: 1px solid rgba(255, 255, 255, 0.2);
}
```

### Animations
- **Framer Motion**: All component animations
- **Scroll Effects**: Fade in on scroll
- **Hover States**: Interactive elements
- **Page Transitions**: Smooth navigation

### Components Architecture

#### Layout Components
- `Header`: Sticky navigation with glass effect
- `Footer`: (To be added)
- `Layout`: Wrapper with providers

#### Home Components  
- `HeroSection`: Animated hero with stats
- `SearchSection`: Dual search (text/image)
- `FeaturesSection`: Features grid

#### Shared Components (Future)
- `ProductCard`: Product display
- `SearchBar`: Reusable search
- `ImageUpload`: Image upload UI
- `LoadingSpinner`: Loading states

## 🔌 Backend Integration

### API Endpoints

#### Search Endpoints
```typescript
POST /api/search
{
  query: string,
  category?: string,
  limit?: number
}

POST /api/visual-search
FormData {
  image: File,
  limit?: number
}
```

#### Product Endpoints
```typescript
GET /api/products/:id
GET /api/trending?limit=10
GET /api/categories
```

### Service Layer
Located in `src/services/productService.ts`:
- Type-safe API calls
- Error handling
- Response typing
- Reusable functions

### API Configuration
Located in `src/lib/api.ts`:
- Axios instance
- Base URL configuration
- Request/response interceptors
- Global error handling

## 🎯 State Management

### Zustand Stores

#### Search Store
```typescript
{
  recentSearches: string[],
  addRecentSearch: (query) => void,
  clearRecentSearches: () => void
}
```

#### Favorites Store
```typescript
{
  favorites: string[],
  toggleFavorite: (id) => void,
  isFavorite: (id) => boolean,
  clearFavorites: () => void
}
```

## 🚀 Development Workflow

### 1. Start Backend
```bash
cd backend
python -m uvicorn app:app --reload
```

### 2. Start Frontend
```bash
cd frontend-nextjs
npm run dev
```

### 3. Access
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

## 📱 Responsive Design

### Mobile (< 640px)
- Hamburger menu
- Stacked layouts
- Touch-optimized

### Tablet (640px - 1024px)
- Adaptive grid
- Collapsible sidebar
- Optimized spacing

### Desktop (> 1024px)
- Full navigation
- Multi-column layouts
- Hover effects

## 🎨 Design Inspirations

### Airbnb Design
- Editorial layouts
- Clean storytelling
- Scroll animations
- White space usage

### Obys Agency
- Bold typography
- Cinematic animations
- Artistic layouts
- Creative transitions

### Custom Elements
- Glass morphism
- Gradient overlays
- Floating elements
- Smooth scroll effects

## 🔧 Configuration Files

### Tailwind Config
- Custom colors
- Animations
- Utilities
- Components

### TypeScript Config
- Strict mode
- Path aliases
- Module resolution

### Next.js Config
- Image optimization
- Remote patterns
- React strict mode

## 📦 Dependencies

### Production
- next: Framework
- react: UI library
- framer-motion: Animations
- axios: HTTP client
- zustand: State management
- next-themes: Theme switching
- react-dropzone: File upload
- react-icons: Icons
- tailwind-merge: Class merging

### Development
- typescript: Type safety
- tailwindcss: Styling
- autoprefixer: CSS prefixing
- postcss: CSS processing

## 🎯 Next Steps

1. **Install dependencies** (in progress)
2. **Run development server**
3. **Connect to backend API**
4. **Test search functionality**
5. **Add more pages** (Search Results, Product Details)
6. **Add more components** (Product Cards, Filters)
7. **Optimize performance**
8. **Add analytics**

## 📚 Resources

- Next.js Docs: https://nextjs.org/docs
- Framer Motion: https://www.framer.com/motion/
- Tailwind CSS: https://tailwindcss.com/docs
- Zustand: https://docs.pmnd.rs/zustand

---

**Status**: ✅ Frontend structure created
**Next**: Install dependencies & start development server
