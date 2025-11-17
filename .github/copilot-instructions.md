# AI Shopping Helper - Developer Guide

## Project Architecture

This is a full-stack AI-powered shopping assistant using **"Shopfront and Factory"** architecture:
- **Frontend (Shopfront)**: Next.js 15 with TypeScript, Tailwind CSS at `frontend-nextjs/`
- **Backend (Factory)**: FastAPI Python server at root level with modular components
- **Database**: File-based SQLite with ChromaDB for vector embeddings
- **AI**: Sentence Transformers (MiniLM) + semantic similarity for recommendations

## Key Components & Data Flow

### Backend Structure (`/backend/`)
- **`api/routes.py`**: FastAPI endpoints - main entry point for all operations
- **`scraping/product_scraper.py`**: Platform-specific scrapers (Amazon, Flipkart, Myntra)
- **`ai_scoring/quality_scorer.py`**: Category-specific quality scoring with weighted metrics
- **`ai/recommendations.py`**: Vector similarity engine using ChromaDB + SentenceTransformers
- **`database/`**: SQLite connection management and product storage
- **`utils/`**: Image processing and helpers

### Critical Workflows

**One-Click Launch**: `python run_project.py` handles complete setup:
- Virtual environment creation/activation  
- Dependency installation via `requirements.txt`
- Database initialization with default categories
- Starts both FastAPI backend (port 8000) and Next.js frontend (port 3000)

**Product Analysis Flow**:
1. Frontend sends URL/image to `/api/analyze`
2. `ProductScraper` extracts specs using platform-specific logic
3. `QualityScorer` calculates weighted scores using category scorecards
4. `RecommendationEngine` finds similar products via semantic embeddings
5. Returns structured analysis with alternatives and savings

**Testing**: Use `test_system.py` to verify database content and recommendation engine

## Development Patterns

### Configuration
- Settings in `config/settings.py` using python-decouple for environment variables
- SQLite database path: `data/shopping_assistant.db`
- ChromaDB vectors: `data/chroma_db/`
- Use `USE_CHROMA=false` to fallback to SQLite embeddings

### Database Schema
Products table with: `id, name, price, category, specs (JSON), platform, url, rating`
Categories are hardcoded in `db_connection.py` initialization

### Quality Scoring System
Category-specific scorecards in `quality_scorer.py`:
- **Headphones**: battery_life(30), driver_size(25), noise_cancellation(20)...  
- **Smartphones**: camera(25), battery(25), processor(20)...
- Each metric has reference values for normalization
- Weighted scoring produces 0-100 quality scores

### Frontend Integration
- TypeScript interfaces in `src/types/product.ts`
- Main component: `ProductAnalyzer` handles URL input
- Results display via `ProductResults` with savings calculations
- Direct API calls to `http://localhost:8000/api/`

### Error Handling
- Backend uses Python logging throughout
- Frontend displays errors via `ErrorMessage` component
- ChromaDB telemetry warnings are normal and harmless

## Working with AI Components

The recommendation engine requires model initialization:
```python
recommendation_engine.initialize_model()  # Downloads MiniLM model
recommendation_engine.initialize_vector_db()  # Sets up ChromaDB
```

For new categories, add scorecard to `QualityScorer.category_scorecards` with weighted features and reference values.

## Debug Commands
- `python test_system.py` - Test database and recommendations
- Backend logs show scraping/scoring details
- Frontend dev tools show API response structure
- Check `/docs` endpoint for API documentation
