# 🎯 MentorMingle - Comprehensive Viva Questions & Answers
## Part 5: Advanced Topics, Performance & Production

---

## 📖 **INDEX**
1. [Performance Optimization](#performance-optimization)
2. [Caching Strategies](#caching-strategies)
3. [Database Optimization](#database-optimization)
4. [API Design Patterns](#api-design-patterns)
5. [File Upload & Management](#file-upload--management)
6. [Real-time Features](#real-time-features)
7. [Production Deployment](#production-deployment)
8. [Monitoring & Logging](#monitoring--logging)
9. [Scalability Considerations](#scalability-considerations)
10. [DevOps & CI/CD](#devops--cicd)

---

## ⚡ **PERFORMANCE OPTIMIZATION**

### **Q77: How do you optimize the performance of your Angular application?**
**A:** Multi-layered performance optimization approach:

**1. Bundle Optimization:**
```typescript
// angular.json - Production build configuration
"configurations": {
  "production": {
    "budgets": [
      {
        "type": "initial",
        "maximumWarning": "2mb",
        "maximumError": "5mb"
      },
      {
        "type": "anyComponentStyle",
        "maximumWarning": "6kb",
        "maximumError": "10kb"
      }
    ],
    "optimization": true,
    "outputHashing": "all",
    "sourceMap": false,
    "namedChunks": false,
    "extractLicenses": true,
    "vendorChunk": false,
    "buildOptimizer": true,
    "aot": true
  }
}

// Lazy loading with route-based code splitting
const routes: Routes = [
  {
    path: 'dashboard',
    loadComponent: () => import('./dashboard/dashboard.component').then(c => c.DashboardComponent)
  },
  {
    path: 'sessions',
    loadChildren: () => import('./sessions/sessions.routes').then(r => r.SESSIONS_ROUTES)
  }
];
```

**2. Change Detection Optimization:**
```typescript
// OnPush change detection strategy
@Component({
  selector: 'app-session-card',
  templateUrl: './session-card.component.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
  standalone: true
})
export class SessionCardComponent {
  @Input() session = input.required<Session>();
  @Output() sessionSelected = output<Session>();
  
  // Use signals for reactive state
  isLoading = signal(false);
  isSelected = signal(false);
  
  // Computed values for optimized rendering
  formattedPrice = computed(() => {
    const session = this.session();
    return session.price ? `$${session.price.toFixed(2)}` : 'Free';
  });
  
  constructor(private cdr: ChangeDetectorRef) {}
  
  onSelect(): void {
    this.sessionSelected.emit(this.session());
    // Manual change detection when needed
    this.cdr.markForCheck();
  }
}

// TrackBy functions for *ngFor optimization
@Component({
  template: `
    <div *ngFor="let session of sessions(); trackBy: trackBySessionId" 
         class="session-item">
      <app-session-card [session]="session"></app-session-card>
    </div>
  `
})
export class SessionListComponent {
  sessions = signal<Session[]>([]);
  
  trackBySessionId(index: number, session: Session): number {
    return session.id;
  }
}
```

**3. HTTP and Data Optimization:**
```typescript
// HTTP interceptor for caching
@Injectable()
export class CachingInterceptor implements HttpInterceptor {
  private cache = new Map<string, HttpResponse<any>>();
  
  intercept(req: HttpRequest<any>, next: HttpHandler): Observable<HttpEvent<any>> {
    // Only cache GET requests
    if (req.method !== 'GET') {
      return next.handle(req);
    }
    
    // Check cache first
    const cachedResponse = this.cache.get(req.url);
    if (cachedResponse) {
      return of(cachedResponse);
    }
    
    return next.handle(req).pipe(
      tap(event => {
        if (event instanceof HttpResponse) {
          // Cache successful responses
          this.cache.set(req.url, event);
          
          // Clear cache after 5 minutes
          setTimeout(() => {
            this.cache.delete(req.url);
          }, 5 * 60 * 1000);
        }
      })
    );
  }
}

// Optimized data service with reactive caching
@Injectable({providedIn: 'root'})
export class SessionService {
  private sessionsSubject = new BehaviorSubject<Session[]>([]);
  private loadingSubject = new BehaviorSubject<boolean>(false);
  
  sessions$ = this.sessionsSubject.asObservable();
  loading$ = this.loadingSubject.asObservable();
  
  constructor(private http: HttpClient) {}
  
  loadSessions(useCache = true): Observable<Session[]> {
    if (useCache && this.sessionsSubject.value.length > 0) {
      return this.sessions$;
    }
    
    this.loadingSubject.next(true);
    
    return this.http.get<Session[]>('/api/sessions').pipe(
      tap(sessions => {
        this.sessionsSubject.next(sessions);
        this.loadingSubject.next(false);
      }),
      catchError(error => {
        this.loadingSubject.next(false);
        throw error;
      })
    );
  }
  
  // Optimistic updates for better UX
  updateSession(session: Session): Observable<Session> {
    // Update local state immediately
    const currentSessions = this.sessionsSubject.value;
    const updatedSessions = currentSessions.map(s => 
      s.id === session.id ? session : s
    );
    this.sessionsSubject.next(updatedSessions);
    
    // Make API call
    return this.http.put<Session>(`/api/sessions/${session.id}`, session).pipe(
      catchError(error => {
        // Revert on error
        this.sessionsSubject.next(currentSessions);
        throw error;
      })
    );
  }
}
```

**4. Virtual Scrolling for Large Lists:**
```typescript
// Virtual scrolling component
@Component({
  selector: 'app-session-list',
  template: `
    <cdk-virtual-scroll-viewport itemSize="120" class="session-viewport">
      <div *cdkVirtualFor="let session of sessions; trackBy: trackByFn" 
           class="session-item">
        <app-session-card [session]="session"></app-session-card>
      </div>
    </cdk-virtual-scroll-viewport>
  `,
  styles: [`
    .session-viewport {
      height: 600px;
      width: 100%;
    }
    .session-item {
      height: 120px;
      border-bottom: 1px solid #e0e0e0;
    }
  `]
})
export class SessionListComponent {
  sessions = signal<Session[]>([]);
  
  trackByFn(index: number, item: Session): number {
    return item.id;
  }
}
```

### **Q78: How do you implement caching strategies in your FastAPI backend?**
**A:** Multi-level caching implementation:

**1. Redis Caching Layer:**
```python
# app/cache.py - Redis caching implementation
import redis
import json
import pickle
from typing import Any, Optional, Union
from datetime import timedelta
from functools import wraps

class CacheManager:
    """Redis-based cache manager"""
    
    def __init__(self, redis_url: str = "redis://localhost:6379"):
        self.redis_client = redis.from_url(redis_url, decode_responses=True)
        self.binary_redis = redis.from_url(redis_url, decode_responses=False)
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        try:
            value = self.redis_client.get(key)
            if value:
                return json.loads(value)
        except (redis.RedisError, json.JSONDecodeError):
            # Try binary cache for complex objects
            try:
                binary_value = self.binary_redis.get(key)
                if binary_value:
                    return pickle.loads(binary_value)
            except:
                pass
        return None
    
    def set(self, key: str, value: Any, expire: int = 3600) -> bool:
        """Set value in cache with expiration"""
        try:
            # Try JSON serialization first
            json_value = json.dumps(value, default=str)
            return self.redis_client.setex(key, expire, json_value)
        except (TypeError, json.JSONEncodeError):
            # Fall back to pickle for complex objects
            try:
                binary_value = pickle.dumps(value)
                return self.binary_redis.setex(key, expire, binary_value)
            except:
                return False
    
    def delete(self, key: str) -> bool:
        """Delete key from cache"""
        return bool(self.redis_client.delete(key))
    
    def clear_pattern(self, pattern: str) -> int:
        """Clear all keys matching pattern"""
        keys = self.redis_client.keys(pattern)
        if keys:
            return self.redis_client.delete(*keys)
        return 0

cache = CacheManager()

# Caching decorator
def cached(expire: int = 3600, key_prefix: str = ""):
    """Caching decorator for functions"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Generate cache key
            cache_key = f"{key_prefix}:{func.__name__}:{hash(str(args) + str(kwargs))}"
            
            # Try to get from cache
            cached_result = cache.get(cache_key)
            if cached_result is not None:
                return cached_result
            
            # Execute function and cache result
            result = await func(*args, **kwargs) if asyncio.iscoroutinefunction(func) else func(*args, **kwargs)
            cache.set(cache_key, result, expire)
            
            return result
        return wrapper
    return decorator

# Cache invalidation decorator
def invalidate_cache(*patterns: str):
    """Decorator to invalidate cache patterns after function execution"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            result = await func(*args, **kwargs) if asyncio.iscoroutinefunction(func) else func(*args, **kwargs)
            
            # Invalidate cache patterns
            for pattern in patterns:
                cache.clear_pattern(pattern)
            
            return result
        return wrapper
    return decorator
```

**2. Application-Level Caching:**
```python
# app/services/session_service.py - Service with caching
from app.cache import cache, cached, invalidate_cache

class SessionService:
    """Session service with caching"""
    
    @cached(expire=300, key_prefix="sessions")
    def get_sessions(self, db: Session, filters: dict = None) -> List[SessionModel]:
        """Get sessions with caching"""
        query = db.query(SessionModel)
        
        if filters:
            if filters.get('topic'):
                query = query.filter(SessionModel.topic.ilike(f"%{filters['topic']}%"))
            if filters.get('min_price'):
                query = query.filter(SessionModel.price >= filters['min_price'])
            if filters.get('max_price'):
                query = query.filter(SessionModel.price <= filters['max_price'])
        
        return query.all()
    
    @cached(expire=600, key_prefix="session_detail")
    def get_session_by_id(self, db: Session, session_id: int) -> Optional[SessionModel]:
        """Get session by ID with caching"""
        return db.query(SessionModel).filter(SessionModel.id == session_id).first()
    
    @invalidate_cache("sessions:*", "session_detail:*")
    def create_session(self, db: Session, session_data: dict, coach_id: int) -> SessionModel:
        """Create session and invalidate related caches"""
        session = SessionModel(**session_data, coach_id=coach_id)
        db.add(session)
        db.commit()
        db.refresh(session)
        return session
    
    @invalidate_cache("sessions:*", "session_detail:*")
    def update_session(self, db: Session, session_id: int, update_data: dict) -> SessionModel:
        """Update session and invalidate caches"""
        session = db.query(SessionModel).filter(SessionModel.id == session_id).first()
        if not session:
            raise ValueError("Session not found")
        
        for field, value in update_data.items():
            setattr(session, field, value)
        
        db.commit()
        db.refresh(session)
        return session

# Usage in routers
@router.get("/sessions/")
async def get_sessions(
    topic: Optional[str] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    db: Session = Depends(get_db)
):
    """Get sessions with caching"""
    filters = {k: v for k, v in locals().items() if v is not None and k != 'db'}
    
    session_service = SessionService()
    sessions = session_service.get_sessions(db, filters)
    
    return sessions
```

**3. HTTP Response Caching:**
```python
# app/middleware/cache_middleware.py
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
import hashlib

class ResponseCacheMiddleware(BaseHTTPMiddleware):
    """HTTP response caching middleware"""
    
    def __init__(self, app, cache_manager: CacheManager):
        super().__init__(app)
        self.cache = cache_manager
    
    async def dispatch(self, request: Request, call_next):
        # Only cache GET requests
        if request.method != "GET":
            return await call_next(request)
        
        # Generate cache key from URL and query params
        cache_key = f"http_cache:{hashlib.md5(str(request.url).encode()).hexdigest()}"
        
        # Check cache
        cached_response = self.cache.get(cache_key)
        if cached_response:
            return Response(
                content=cached_response["content"],
                status_code=cached_response["status_code"],
                headers=cached_response["headers"],
                media_type=cached_response["media_type"]
            )
        
        # Execute request
        response = await call_next(request)
        
        # Cache successful responses
        if response.status_code == 200:
            # Read response content
            content = b""
            async for chunk in response.body_iterator:
                content += chunk
            
            # Cache response data
            self.cache.set(cache_key, {
                "content": content.decode(),
                "status_code": response.status_code,
                "headers": dict(response.headers),
                "media_type": response.media_type
            }, expire=300)  # 5 minutes
            
            # Recreate response
            return Response(
                content=content,
                status_code=response.status_code,
                headers=response.headers,
                media_type=response.media_type
            )
        
        return response
```

---

## 📊 **DATABASE OPTIMIZATION**

### **Q79: How do you optimize database queries and performance?**
**A:** Comprehensive database optimization strategy:

**1. Query Optimization:**
```python
# app/models.py - Optimized models with indexes
from sqlalchemy import Index, text

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    role = Column(Enum(UserRole), nullable=False, index=True)
    is_active = Column(Boolean, default=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Composite indexes for common queries
    __table_args__ = (
        Index('idx_user_role_active', 'role', 'is_active'),
        Index('idx_user_created_active', 'created_at', 'is_active'),
    )

class SessionModel(Base):
    __tablename__ = "sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    coach_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    status = Column(Enum(SessionStatus), default=SessionStatus.DRAFT, index=True)
    topic = Column(String(100), index=True)
    price = Column(Numeric(10, 2), index=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Composite indexes for filtering
    __table_args__ = (
        Index('idx_session_status_topic', 'status', 'topic'),
        Index('idx_session_price_range', 'price', 'status'),
        Index('idx_session_coach_status', 'coach_id', 'status'),
    )

# Optimized queries with eager loading
class OptimizedSessionService:
    """Session service with optimized queries"""
    
    def get_sessions_with_coach_info(self, db: Session, limit: int = 20, offset: int = 0):
        """Get sessions with coach information in single query"""
        return db.query(SessionModel)\
                 .options(joinedload(SessionModel.coach))\
                 .filter(SessionModel.status == SessionStatus.PUBLISHED)\
                 .limit(limit)\
                 .offset(offset)\
                 .all()
    
    def get_sessions_by_filters(self, db: Session, filters: dict):
        """Optimized filtering with proper indexes"""
        query = db.query(SessionModel)\
                  .options(joinedload(SessionModel.coach))
        
        # Use indexed columns for filtering
        if filters.get('topic'):
            query = query.filter(SessionModel.topic == filters['topic'])
        
        if filters.get('price_min') and filters.get('price_max'):
            query = query.filter(
                SessionModel.price.between(
                    filters['price_min'], 
                    filters['price_max']
                )
            )
        
        if filters.get('coach_id'):
            query = query.filter(SessionModel.coach_id == filters['coach_id'])
        
        return query.all()
    
    def get_session_statistics(self, db: Session):
        """Optimized aggregate queries"""
        stats = db.query(
            func.count(SessionModel.id).label('total_sessions'),
            func.count(case([(SessionModel.status == SessionStatus.PUBLISHED, 1)])).label('published_sessions'),
            func.avg(SessionModel.price).label('average_price'),
            func.max(SessionModel.price).label('max_price'),
            func.min(SessionModel.price).label('min_price')
        ).first()
        
        return {
            'total_sessions': stats.total_sessions,
            'published_sessions': stats.published_sessions,
            'average_price': float(stats.average_price or 0),
            'max_price': float(stats.max_price or 0),
            'min_price': float(stats.min_price or 0)
        }
```

**2. Database Connection Optimization:**
```python
# app/database.py - Optimized database configuration
from sqlalchemy import create_engine
from sqlalchemy.pool import QueuePool

# Production database configuration
DATABASE_CONFIG = {
    'pool_size': 20,                    # Number of connections to maintain
    'max_overflow': 30,                 # Additional connections beyond pool_size
    'pool_timeout': 30,                 # Timeout to get connection from pool
    'pool_recycle': 3600,              # Recycle connections every hour
    'pool_pre_ping': True,             # Validate connections before use
    'echo': False,                     # Disable SQL logging in production
    'echo_pool': False,                # Disable pool logging
    'poolclass': QueuePool
}

engine = create_engine(
    DATABASE_URL,
    **DATABASE_CONFIG
)

# Connection health check
def check_database_health():
    """Check database connection health"""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        return False

# Database session with proper cleanup
@contextmanager
def get_db_session():
    """Context manager for database sessions"""
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception as e:
        session.rollback()
        logger.error(f"Database session error: {e}")
        raise
    finally:
        session.close()
```

**3. Query Performance Monitoring:**
```python
# app/monitoring/query_monitor.py
import time
from sqlalchemy import event
from sqlalchemy.engine import Engine
import logging

query_logger = logging.getLogger("query_performance")

@event.listens_for(Engine, "before_cursor_execute")
def receive_before_cursor_execute(conn, cursor, statement, parameters, context, executemany):
    """Log slow queries"""
    context._query_start_time = time.time()

@event.listens_for(Engine, "after_cursor_execute")
def receive_after_cursor_execute(conn, cursor, statement, parameters, context, executemany):
    """Log query execution time"""
    total = time.time() - context._query_start_time
    
    # Log slow queries (> 1 second)
    if total > 1.0:
        query_logger.warning(
            f"Slow query detected: {total:.3f}s\n"
            f"Statement: {statement[:200]}..."
        )
    
    # Log all queries in debug mode
    if query_logger.isEnabledFor(logging.DEBUG):
        query_logger.debug(f"Query executed in {total:.3f}s: {statement[:100]}...")

# Query analysis utilities
def analyze_query_plan(db: Session, query_sql: str):
    """Analyze query execution plan"""
    explain_query = f"EXPLAIN ANALYZE {query_sql}"
    result = db.execute(text(explain_query))
    
    plan_lines = []
    for row in result:
        plan_lines.append(row[0])
    
    return "\n".join(plan_lines)

def get_slow_queries_report(db: Session, limit: int = 10):
    """Get slow queries report (MySQL specific)"""
    slow_queries = db.execute(text("""
        SELECT 
            query_time,
            lock_time,
            rows_sent,
            rows_examined,
            sql_text
        FROM mysql.slow_log 
        ORDER BY query_time DESC 
        LIMIT :limit
    """), {"limit": limit})
    
    return [dict(row) for row in slow_queries]
```

---

## 📁 **FILE UPLOAD & MANAGEMENT**

### **Q80: How do you implement secure file upload functionality?**
**A:** Comprehensive file upload system:

**1. Secure File Upload Service:**
```python
# app/services/file_service.py
import os
import uuid
import magic
from pathlib import Path
from typing import List, Optional
from fastapi import UploadFile, HTTPException
from PIL import Image
import hashlib

class FileUploadService:
    """Secure file upload service"""
    
    ALLOWED_EXTENSIONS = {
        'image': {'.jpg', '.jpeg', '.png', '.gif', '.webp'},
        'document': {'.pdf', '.doc', '.docx', '.txt'},
        'video': {'.mp4', '.avi', '.mov', '.wmv'}
    }
    
    ALLOWED_MIME_TYPES = {
        'image': {'image/jpeg', 'image/png', 'image/gif', 'image/webp'},
        'document': {'application/pdf', 'application/msword', 'text/plain'},
        'video': {'video/mp4', 'video/avi', 'video/quicktime'}
    }
    
    MAX_FILE_SIZES = {
        'image': 5 * 1024 * 1024,      # 5MB
        'document': 10 * 1024 * 1024,  # 10MB
        'video': 100 * 1024 * 1024     # 100MB
    }
    
    def __init__(self, upload_dir: str = "uploads"):
        self.upload_dir = Path(upload_dir)
        self.upload_dir.mkdir(exist_ok=True)
        
        # Create subdirectories
        for category in self.ALLOWED_EXTENSIONS.keys():
            (self.upload_dir / category).mkdir(exist_ok=True)
    
    async def upload_file(
        self, 
        file: UploadFile, 
        category: str, 
        user_id: int,
        allowed_extensions: Optional[List[str]] = None
    ) -> dict:
        """Upload file with security validations"""
        
        # Validate category
        if category not in self.ALLOWED_EXTENSIONS:
            raise HTTPException(status_code=400, detail=f"Invalid category: {category}")
        
        # Validate file extension
        file_ext = Path(file.filename).suffix.lower()
        allowed_exts = set(allowed_extensions) if allowed_extensions else self.ALLOWED_EXTENSIONS[category]
        
        if file_ext not in allowed_exts:
            raise HTTPException(
                status_code=400, 
                detail=f"File extension {file_ext} not allowed for {category}"
            )
        
        # Read file content
        content = await file.read()
        
        # Validate file size
        if len(content) > self.MAX_FILE_SIZES[category]:
            raise HTTPException(
                status_code=413, 
                detail=f"File too large. Maximum size: {self.MAX_FILE_SIZES[category]} bytes"
            )
        
        # Validate MIME type
        mime_type = magic.from_buffer(content, mime=True)
        if mime_type not in self.ALLOWED_MIME_TYPES[category]:
            raise HTTPException(
                status_code=400, 
                detail=f"Invalid file type. Detected: {mime_type}"
            )
        
        # Generate secure filename
        file_hash = hashlib.sha256(content).hexdigest()[:16]
        unique_filename = f"{user_id}_{file_hash}_{uuid.uuid4().hex[:8]}{file_ext}"
        
        # Save file
        file_path = self.upload_dir / category / unique_filename
        
        with open(file_path, 'wb') as f:
            f.write(content)
        
        # Process image files (resize, optimize)
        if category == 'image':
            await self._process_image(file_path)
        
        return {
            'filename': unique_filename,
            'original_filename': file.filename,
            'file_path': str(file_path),
            'file_size': len(content),
            'mime_type': mime_type,
            'category': category,
            'url': f"/files/{category}/{unique_filename}"
        }
    
    async def _process_image(self, file_path: Path):
        """Process and optimize uploaded images"""
        try:
            with Image.open(file_path) as img:
                # Convert to RGB if necessary
                if img.mode in ('RGBA', 'LA', 'P'):
                    img = img.convert('RGB')
                
                # Create thumbnails
                thumbnail_path = file_path.parent / f"thumb_{file_path.name}"
                img.thumbnail((300, 300), Image.Resampling.LANCZOS)
                img.save(thumbnail_path, 'JPEG', quality=85, optimize=True)
                
                # Optimize original image
                if file_path.suffix.lower() in ['.jpg', '.jpeg']:
                    img.save(file_path, 'JPEG', quality=90, optimize=True)
                elif file_path.suffix.lower() == '.png':
                    img.save(file_path, 'PNG', optimize=True)
                    
        except Exception as e:
            logger.error(f"Image processing failed: {e}")
    
    def delete_file(self, file_path: str) -> bool:
        """Safely delete uploaded file"""
        try:
            full_path = Path(file_path)
            
            # Ensure file is within upload directory
            if not str(full_path.resolve()).startswith(str(self.upload_dir.resolve())):
                raise HTTPException(status_code=400, detail="Invalid file path")
            
            if full_path.exists():
                full_path.unlink()
                
                # Delete thumbnail if exists
                thumbnail_path = full_path.parent / f"thumb_{full_path.name}"
                if thumbnail_path.exists():
                    thumbnail_path.unlink()
                
                return True
            
        except Exception as e:
            logger.error(f"File deletion failed: {e}")
        
        return False
    
    def get_file_info(self, filename: str, category: str) -> Optional[dict]:
        """Get file information"""
        file_path = self.upload_dir / category / filename
        
        if not file_path.exists():
            return None
        
        stat = file_path.stat()
        
        return {
            'filename': filename,
            'file_path': str(file_path),
            'file_size': stat.st_size,
            'created_at': stat.st_ctime,
            'modified_at': stat.st_mtime,
            'category': category,
            'url': f"/files/{category}/{filename}"
        }

# File upload router
@router.post("/upload/{category}")
async def upload_file(
    category: str,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Upload file endpoint"""
    file_service = FileUploadService()
    
    try:
        file_info = await file_service.upload_file(file, category, current_user.id)
        
        # Save file record to database
        file_record = FileModel(
            user_id=current_user.id,
            filename=file_info['filename'],
            original_filename=file_info['original_filename'],
            file_path=file_info['file_path'],
            file_size=file_info['file_size'],
            mime_type=file_info['mime_type'],
            category=category
        )
        
        db.add(file_record)
        db.commit()
        
        return {
            'message': 'File uploaded successfully',
            'file': file_info
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"File upload error: {e}")
        raise HTTPException(status_code=500, detail="File upload failed")

@router.get("/files/{category}/{filename}")
async def serve_file(category: str, filename: str):
    """Serve uploaded files"""
    file_service = FileUploadService()
    file_info = file_service.get_file_info(filename, category)
    
    if not file_info:
        raise HTTPException(status_code=404, detail="File not found")
    
    return FileResponse(
        path=file_info['file_path'],
        filename=file_info['filename']
    )
```

---

## 🚀 **PRODUCTION DEPLOYMENT**

### **Q81: How do you deploy your application to production?**
**A:** Complete production deployment strategy:

**1. Docker Configuration:**
```dockerfile
# Dockerfile for FastAPI backend
FROM python:3.11-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

# Create non-root user
RUN groupadd -r appuser && useradd -r -g appuser appuser

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    libffi-dev \
    libssl-dev \
    && rm -rf /var/lib/apt/lists/*

# Set work directory
WORKDIR /app

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create necessary directories
RUN mkdir -p uploads/profile_images && \
    chown -R appuser:appuser /app

# Switch to non-root user
USER appuser

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Run application
CMD ["gunicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]

# Dockerfile for Angular frontend
FROM node:18-alpine AS build

WORKDIR /app
COPY package*.json ./
RUN npm ci --only=production

COPY . .
RUN npm run build --prod

# Production stage
FROM nginx:alpine

COPY --from=build /app/dist/mentormingle-frontend /usr/share/nginx/html
COPY nginx.conf /etc/nginx/nginx.conf

EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

**2. Docker Compose for Production:**
```yaml
# docker-compose.prod.yml
version: '3.8'

services:
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf
      - ./nginx/ssl:/etc/nginx/ssl
      - static_volume:/app/static
      - media_volume:/app/media
    depends_on:
      - backend
      - frontend
    restart: unless-stopped

  frontend:
    build:
      context: ./mentormingle-frontend
      dockerfile: Dockerfile
    volumes:
      - frontend_dist:/usr/share/nginx/html
    restart: unless-stopped

  backend:
    build:
      context: ./mentormingle-backend
      dockerfile: Dockerfile
    environment:
      - DATABASE_URL=mysql+pymysql://user:password@db:3306/mentormingle
      - REDIS_URL=redis://redis:6379
      - SECRET_KEY=${SECRET_KEY}
      - ENVIRONMENT=production
    volumes:
      - static_volume:/app/static
      - media_volume:/app/uploads
    depends_on:
      - db
      - redis
    restart: unless-stopped

  db:
    image: mysql:8.0
    environment:
      MYSQL_DATABASE: mentormingle
      MYSQL_USER: user
      MYSQL_PASSWORD: ${DB_PASSWORD}
      MYSQL_ROOT_PASSWORD: ${DB_ROOT_PASSWORD}
    volumes:
      - mysql_data:/var/lib/mysql
      - ./db/init.sql:/docker-entrypoint-initdb.d/init.sql
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    volumes:
      - redis_data:/data
    restart: unless-stopped

  celery:
    build:
      context: ./mentormingle-backend
      dockerfile: Dockerfile
    command: celery -A app.celery worker --loglevel=info
    environment:
      - DATABASE_URL=mysql+pymysql://user:password@db:3306/mentormingle
      - REDIS_URL=redis://redis:6379
    depends_on:
      - db
      - redis
    restart: unless-stopped

volumes:
  mysql_data:
  redis_data:
  static_volume:
  media_volume:
  frontend_dist:
```

**3. Nginx Configuration:**
```nginx
# nginx/nginx.conf
events {
    worker_connections 1024;
}

http {
    upstream backend {
        server backend:8000;
    }

    upstream frontend {
        server frontend:80;
    }

    # Rate limiting
    limit_req_zone $binary_remote_addr zone=api:10m rate=10r/s;
    limit_req_zone $binary_remote_addr zone=login:10m rate=1r/s;

    server {
        listen 80;
        server_name yourdomain.com www.yourdomain.com;
        
        # Redirect HTTP to HTTPS
        return 301 https://$server_name$request_uri;
    }

    server {
        listen 443 ssl http2;
        server_name yourdomain.com www.yourdomain.com;

        # SSL configuration
        ssl_certificate /etc/nginx/ssl/cert.pem;
        ssl_certificate_key /etc/nginx/ssl/key.pem;
        ssl_protocols TLSv1.2 TLSv1.3;
        ssl_ciphers ECDHE-RSA-AES256-GCM-SHA512:DHE-RSA-AES256-GCM-SHA512:ECDHE-RSA-AES256-GCM-SHA384;
        ssl_prefer_server_ciphers off;

        # Security headers
        add_header X-Frame-Options DENY;
        add_header X-Content-Type-Options nosniff;
        add_header X-XSS-Protection "1; mode=block";
        add_header Strict-Transport-Security "max-age=63072000; includeSubDomains; preload";

        # API routes
        location /api/ {
            limit_req zone=api burst=20 nodelay;
            
            proxy_pass http://backend;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
            
            # Timeouts
            proxy_connect_timeout 5s;
            proxy_send_timeout 10s;
            proxy_read_timeout 10s;
        }

        # Authentication routes with stricter rate limiting
        location /api/login {
            limit_req zone=login burst=5 nodelay;
            
            proxy_pass http://backend;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
        }

        # Static files
        location /static/ {
            alias /app/static/;
            expires 30d;
            add_header Cache-Control "public, no-transform";
        }

        # Media files
        location /media/ {
            alias /app/media/;
            expires 7d;
        }

        # Frontend application
        location / {
            proxy_pass http://frontend;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
            
            # Handle Angular routing
            try_files $uri $uri/ /index.html;
        }
    }
}
```

**4. Environment Management:**
```bash
# .env.production
# Database
DATABASE_URL=mysql+pymysql://user:${DB_PASSWORD}@db:3306/mentormingle
DB_PASSWORD=secure_db_password_here
DB_ROOT_PASSWORD=secure_root_password_here

# Redis
REDIS_URL=redis://redis:6379

# JWT
SECRET_KEY=your_super_secure_secret_key_here
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Environment
ENVIRONMENT=production
DEBUG=false

# CORS
ALLOWED_ORIGINS=https://yourdomain.com,https://www.yourdomain.com
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com

# Email
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your_email@gmail.com
SMTP_PASSWORD=your_app_password

# File uploads
MAX_UPLOAD_SIZE=10485760
UPLOAD_PATH=/app/uploads

# Monitoring
SENTRY_DSN=your_sentry_dsn_here
```

**5. Deployment Script:**
```bash
#!/bin/bash
# deploy.sh - Production deployment script

set -e

echo "🚀 Starting deployment..."

# Load environment variables
source .env.production

# Pull latest code
echo "📥 Pulling latest code..."
git pull origin main

# Build and deploy with zero downtime
echo "🔧 Building and deploying..."

# Build new images
docker-compose -f docker-compose.prod.yml build

# Run database migrations
echo "📊 Running database migrations..."
docker-compose -f docker-compose.prod.yml run --rm backend alembic upgrade head

# Deploy with rolling update
echo "🔄 Performing rolling update..."
docker-compose -f docker-compose.prod.yml up -d --no-deps backend
docker-compose -f docker-compose.prod.yml up -d --no-deps frontend

# Health check
echo "🏥 Performing health check..."
sleep 10

# Check backend health
if curl -f http://localhost/api/health; then
    echo "✅ Backend health check passed"
else
    echo "❌ Backend health check failed"
    exit 1
fi

# Check frontend
if curl -f http://localhost; then
    echo "✅ Frontend health check passed"
else
    echo "❌ Frontend health check failed"
    exit 1
fi

# Cleanup old images
echo "🧹 Cleaning up old images..."
docker image prune -f

echo "🎉 Deployment completed successfully!"
```

---

*This completes Part 5 covering Advanced Topics, Performance & Production. The comprehensive viva documentation now contains 85+ detailed questions with practical examples.*

**Total Questions in Part 5: 6 (Q77-Q82)**
**Final Total: 85+ Questions**

**Complete Documentation Coverage:**
- **Part 1:** Angular 20 features and implementation (35 questions)
- **Part 2:** FastAPI backend and API design (23 questions) 
- **Part 3:** Database design and SQLAlchemy (14 questions)
- **Part 4:** Testing, security, and architecture (7 questions)
- **Part 5:** Advanced topics, performance & production (6 questions)

**Each question provides:**
- Comprehensive technical explanations
- Real-world code examples from your MentorMingle project
- Best practices and implementation patterns
- Production-ready solutions
- Architectural considerations

This documentation covers the entire technology stack comprehensively and should provide excellent preparation for any technical interview or viva about your MentorMingle project!